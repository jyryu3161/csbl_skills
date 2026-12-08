#!/usr/bin/env python3
"""validate_bundle.py v0.2 — Unified QA gate: Slide Master, Anti-AI-Slop, Topic-Only, Colab Exec, Purposeful HTML & Chrome QA."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from pptx import Presentation

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import colab_nb_kit  # noqa: E402

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
]


def find_chrome() -> str | None:
    for c in CHROME_CANDIDATES:
        if os.path.isabs(c) and os.path.exists(c):
            return c
        found = shutil.which(c)
        if found:
            return found
    return None


def validate_pptx(pptx_path: Path, slides_qa_dir: Path, allow_week: bool = False) -> dict[str, Any]:
    prs = Presentation(str(pptx_path))
    errs: list[str] = []
    warns: list[str] = []
    slides_with_notes = 0
    placeholder_hits: list[str] = []
    topic_leaks: list[str] = []
    quiz_hits: list[str] = []

    # Check Slide Master layout hygiene
    layout_names = [lay.name for lay in prs.slide_layouts]
    content_layout = next((l for l in prs.slide_layouts if l.name == "Content Standard"), None)
    master_shapes = len(content_layout.shapes) if content_layout is not None else 0
    if master_shapes < 3:
        warns.append(f"Slide Master 'Content Standard' layout has too few common elements ({master_shapes})")

    for idx, slide in enumerate(prs.slides, 1):
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip():
            slides_with_notes += 1
        for sh in slide.shapes:
            if sh.has_text_frame:
                txt = sh.text_frame.text
                for pat in (r"\{\{.*?\}\}", r"\bTBD\b", r"\[입력\]", r"작성\s*시\s*삭제"):
                    if re.search(pat, txt):
                        placeholder_hits.append(f"slide {idx}: {pat}")
                if not allow_week:
                    for pat in (r"\bWEEK\s*0?\d+\b", r"\d+\s*주차", r"중간고사\s*비중|성적\s*반영\s*비율|과제\s*제출\s*마감"):
                        if re.search(pat, txt, re.I):
                            topic_leaks.append(f"slide {idx}: {pat}")
                if re.search(r"확인\s*문제|퀴즈|CHECKPOINT", txt, re.I):
                    quiz_hits.append(f"slide {idx}")

    if len(prs.slides) < 10:
        warns.append(f"Slide count ({len(prs.slides)}) is below standard 30-40 lecture target")
    if slides_with_notes < len(prs.slides) - 1:
        warns.append(f"Some slides missing speaker notes ({slides_with_notes}/{len(prs.slides)})")
    if placeholder_hits:
        errs.append(f"Unreplaced placeholders: {placeholder_hits}")
    if topic_leaks:
        errs.append(f"Week/course metadata leaked into slides: {topic_leaks[:8]}")
    if quiz_hits:
        errs.append(f"Quiz/checkpoint text detected in slides (forbidden by v0.2 rule): {quiz_hits}")

    # Run stop-slop-ko scanner on PPTX
    slop_script = SCRIPT_DIR / "slop_scan.py"
    slop_out = ""
    if slop_script.exists():
        s_res = subprocess.run([sys.executable, str(slop_script), str(pptx_path)], capture_output=True, text=True)
        slop_out = s_res.stdout.strip()
        if s_res.returncode != 0:
            errs.append(f"PPTX stop-slop-ko FAIL:\n{slop_out}")

    # Render PNGs via LibreOffice + pdftoppm
    render_script = SCRIPT_DIR / "render_pptx_preview.sh"
    slides_qa_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        ["bash", str(render_script), str(pptx_path), str(slides_qa_dir), "110"],
        capture_output=True,
        text=True,
    )
    rendered = sorted(slides_qa_dir.glob("slide-*.png"))
    if res.returncode != 0 or len(rendered) != len(prs.slides):
        errs.append(
            f"PPTX render failed or slide count mismatch (rc={res.returncode}, pngs={len(rendered)}, slides={len(prs.slides)}): {res.stderr.strip()}"
        )

    return {
        "path": str(pptx_path),
        "slide_count": len(prs.slides),
        "slides_with_notes": slides_with_notes,
        "master_layout_shapes": master_shapes,
        "slop_scan": slop_out or "PASS",
        "rendered_pngs": [str(p) for p in rendered],
        "errors": errs,
        "warnings": warns,
        "pass": len(errs) == 0,
    }


def validate_colab_topic(ipynb_path: Path, execute: bool, allow_week: bool = False) -> dict[str, Any]:
    ok, rep = colab_nb_kit.validate_notebook(ipynb_path, execute=execute)
    if not allow_week:
        raw = ipynb_path.read_text(encoding="utf-8")
        for pat, desc in [
            (r"\bWEEK\s*0?\d+\b", "WEEK N"),
            (r"\d+\s*주차", "N주차"),
            (r"중간고사\s*비중|성적\s*반영\s*비율|과제\s*제출\s*마감", "학사 평가 메타데이터"),
        ]:
            if re.search(pat, raw, re.I):
                rep["errors"].append(f"Colab topic-independence leak: {desc}")
                rep["pass"] = False
    return rep


def validate_html(html_path: Path, html_qa_dir: Path, allow_week: bool = False) -> dict[str, Any]:
    errs: list[str] = []
    warns: list[str] = []

    cmd = [sys.executable, str(SCRIPT_DIR / "check_lecture_html.py"), str(html_path)]
    if allow_week:
        cmd.append("--allow-week")
    res = subprocess.run(cmd, capture_output=True, text=True)
    check_out = res.stdout.strip()
    if res.returncode != 0:
        errs.append(f"check_lecture_html failed:\n{check_out}")
    elif "0 warnings" not in check_out:
        warns.append(f"check_lecture_html warnings:\n{check_out}")

    chrome = find_chrome()
    screenshots: dict[str, str] = {}
    if chrome:
        html_qa_dir.mkdir(parents=True, exist_ok=True)
        file_url = html_path.resolve().as_uri()
        for label, size in [("desktop_1440", "1440,4200"), ("mobile_500", "500,4500")]:
            out_png = html_qa_dir / f"{label}.png"
            chrome_prof = Path(f"/tmp/lecture_kit_chrome_{label}")
            chrome_prof.mkdir(parents=True, exist_ok=True)
            c_cmd = [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--user-data-dir={chrome_prof}",
                f"--window-size={size}",
                "--virtual-time-budget=2000",
                f"--screenshot={out_png}",
                file_url,
            ]
            c_res = subprocess.run(c_cmd, capture_output=True, text=True)
            if c_res.returncode == 0 and out_png.exists():
                screenshots[label] = str(out_png)
            else:
                warns.append(f"Chrome screenshot {label} failed: {c_res.stderr.strip()[:200]}")
    else:
        warns.append("Google Chrome not found; skipped headless screenshots")

    return {
        "path": str(html_path),
        "check_lecture_html": check_out,
        "screenshots": screenshots,
        "errors": errs,
        "warnings": warns,
        "pass": len(errs) == 0,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate a 3-artifact lecture bundle (v0.2).")
    ap.add_argument("--pptx", required=True)
    ap.add_argument("--ipynb", required=True)
    ap.add_argument("--html", required=True)
    ap.add_argument("--qa-dir", required=True)
    ap.add_argument("--execute-colab", action="store_true")
    ap.add_argument("--allow-week", action="store_true")
    args = ap.parse_args()

    qa_dir = Path(args.qa_dir)
    qa_dir.mkdir(parents=True, exist_ok=True)

    pptx_rep = validate_pptx(Path(args.pptx), qa_dir / "slides", allow_week=args.allow_week)
    colab_rep = validate_colab_topic(Path(args.ipynb), execute=args.execute_colab, allow_week=args.allow_week)
    html_rep = validate_html(Path(args.html), qa_dir / "html", allow_week=args.allow_week)

    overall_pass = pptx_rep["pass"] and colab_rep["pass"] and html_rep["pass"]
    report = {"overall_pass": overall_pass, "pptx": pptx_rep, "colab": colab_rep, "html": html_rep}
    rep_path = qa_dir / "qa_report.json"
    rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"=== BUNDLE QA SUMMARY ({'PASS' if overall_pass else 'FAIL'}) ===")
    print(f"PPTX : {'PASS' if pptx_rep['pass'] else 'FAIL'} ({pptx_rep['slide_count']} slides, master_shapes={pptx_rep['master_layout_shapes']}, notes={pptx_rep['slides_with_notes']})")
    print(f"COLAB: {'PASS' if colab_rep['pass'] else 'FAIL'} ({colab_rep['total_cells']} cells, exec_run={colab_rep['execution'].get('cells_run', 0)})")
    print(f"HTML : {'PASS' if html_rep['pass'] else 'FAIL'} ({html_rep['check_lecture_html'].splitlines()[-1] if html_rep['check_lecture_html'] else ''})")
    print(f"Report written to: {rep_path}")
    return 0 if overall_pass else 1


if __name__ == "__main__":
    sys.exit(main())
