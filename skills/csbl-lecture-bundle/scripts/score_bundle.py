#!/usr/bin/env python3
"""score_bundle.py — Automated 40-pt objective grader + Goldfish packet builder + 100-pt round gate."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import colab_nb_kit  # noqa: E402

WEIGHTS_A = {"A1": 10.0, "A2": 8.0, "A3": 8.0, "A4": 8.0, "A5": 6.0}
WEIGHTS_B = {"B1": 15.0, "B2": 15.0, "B3": 10.0, "B4": 10.0, "B5": 10.0}
ALL_WEIGHTS = {**WEIGHTS_A, **WEIGHTS_B}


def run_slop_scan(path: Path, prose: bool = False) -> tuple[int, int, str]:
    slop = SCRIPT_DIR / "slop_scan.py"
    if not slop.exists():
        return 0, 0, "slop_scan.py not found"
    cmd = [sys.executable, str(slop), str(path), "--info"]
    if prose:
        cmd.append("--prose")
    res = subprocess.run(cmd, capture_output=True, text=True)
    out = res.stdout.strip()
    m = re.search(r"WARN\s+(\d+),\s*INFO\s+(\d+)", out)
    warns = int(m.group(1)) if m else (0 if res.returncode == 0 else 1)
    infos = int(m.group(2)) if m else 0
    return warns, infos, out


def check_topic_leaks(text: str) -> list[str]:
    leaks = []
    for pat, label in [
        (r"\bWEEK\s*0?\d+\b", "WEEK N"),
        (r"\d+\s*주차", "N주차"),
        (r"중간고사\s*비중|성적\s*반영\s*비율|과제\s*제출\s*마감", "학사 평가 메타데이터"),
    ]:
        if re.search(pat, text, re.I):
            leaks.append(label)
    return leaks


def analyze_pptx(pptx_path: Path, allow_week: bool = False) -> dict[str, Any]:
    prs = Presentation(str(pptx_path))
    n_slides = len(prs.slides)
    content_layout = next((l for l in prs.slide_layouts if l.name == "Content Standard"), None)
    master_shapes = len(content_layout.shapes) if content_layout is not None else 0
    has_title_placeholder = bool(
        content_layout is not None
        and any(sh.is_placeholder and sh.placeholder_format.idx == 0 for sh in content_layout.shapes)
    )

    slides_outline: list[dict[str, Any]] = []
    content_char_counts: list[int] = []
    overdense_slides: list[int] = []
    visual_content_slides = 0
    total_content_slides = 0
    slides_with_notes = 0
    unique_img_hashes: set[int] = set()
    quiz_slides: list[int] = []
    all_text_parts: list[str] = []

    content_shape_counts: list[int] = []
    overlapping_slides: list[int] = []
    omml_equation_count = 0
    M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

    for idx, slide in enumerate(prs.slides, 1):
        layout_name = slide.slide_layout.name
        is_divider = (idx == 1) or ("Divider" in layout_name) or ("Cover" in layout_name)
        has_pic = False
        has_tbl = False
        has_code = False
        slide_ommls = slide._element.findall(f".//{{{M_NS}}}oMath")
        has_eq = len(slide_ommls) > 0
        omml_equation_count += len(slide_ommls)
        texts: list[str] = []
        boxes: list[tuple[int, int, int, int]] = []

        for sh in slide.shapes:
            if sh.left is not None and sh.top is not None and sh.width and sh.height:
                boxes.append((int(sh.left), int(sh.top), int(sh.left + sh.width), int(sh.top + sh.height)))
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                has_pic = True
                unique_img_hashes.add(hash(sh.image.blob))
            elif sh.has_table:
                has_tbl = True
                for row in sh.table.rows:
                    row_txt = " | ".join(c.text.strip().replace("\n", " ") for c in row.cells)
                    texts.append(row_txt)
            elif sh.has_text_frame:
                t = sh.text_frame.text.strip()
                if t:
                    texts.append(t)
                    if "def " in t or "class " in t or ">>>" in t:
                        has_code = True

        # Check pairwise bounding-box overlap (> 0.08 in tolerance) for PowerPoint editability
        tol = int(0.08 * 914400)
        has_overlap = False
        for i in range(len(boxes)):
            ax0, ay0, ax1, ay1 = boxes[i]
            for j in range(i + 1, len(boxes)):
                bx0, by0, bx1, by1 = boxes[j]
                if (ax0 + tol < bx1) and (bx0 + tol < ax1) and (ay0 + tol < by1) and (by0 + tol < ay1):
                    has_overlap = True
                    break
            if has_overlap:
                break
        if not is_divider:
            content_shape_counts.append(len(slide.shapes))
            if has_overlap:
                overlapping_slides.append(idx)

        notes = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        if notes:
            slides_with_notes += 1

        joined = "\n".join(texts)
        all_text_parts.append(joined)
        if re.search(r"확인\s*문제|퀴즈|CHECKPOINT", joined, re.I):
            quiz_slides.append(idx)

        char_len = len(re.sub(r"\s+", "", joined))
        if not is_divider:
            total_content_slides += 1
            content_char_counts.append(char_len)
            if char_len > 380:
                overdense_slides.append(idx)
            if has_pic or has_tbl or has_code or has_eq:
                visual_content_slides += 1

        slides_outline.append({
            "slide": idx,
            "layout": layout_name,
            "chars": char_len,
            "visuals": [v for v, ok in [("image", has_pic), ("table", has_tbl), ("code", has_code), ("latex_omml", has_eq)] if ok],
            "text": texts,
            "notes": notes,
        })

    avg_chars = sum(content_char_counts) / max(1, len(content_char_counts))
    visual_ratio = visual_content_slides / max(1, total_content_slides)
    notes_ratio = slides_with_notes / max(1, n_slides)
    leaks = [] if allow_week else check_topic_leaks("\n".join(all_text_parts))
    slop_w, slop_i, slop_raw = run_slop_scan(pptx_path, prose=False)

    # Check custom/supplementary figures alongside PPTX
    fig_dir = pptx_path.parent / "figures"
    custom_figs = sorted(fig_dir.glob("*.png")) if fig_dir.exists() else []

    avg_shapes = sum(content_shape_counts) / max(1, len(content_shape_counts))
    # Score A1 (10 pts): Slide Master + native Title placeholder + editability (0 overlap) + 30-40 slides + density + notes
    a1 = 0.0
    if master_shapes >= 4 and has_title_placeholder and len(overlapping_slides) == 0 and avg_shapes <= 6.5:
        a1 += 3.0
    elif master_shapes >= 4 and has_title_placeholder:
        a1 += 2.5
    elif master_shapes >= 4:
        a1 += 2.0
    elif master_shapes >= 2:
        a1 += 1.0
    if 30 <= n_slides <= 40:
        a1 += 3.0
    elif 25 <= n_slides <= 45:
        a1 += 2.0
    elif 15 <= n_slides < 25:
        a1 += 1.0
    if avg_chars <= 240 and len(overdense_slides) == 0:
        a1 += 2.0
    elif avg_chars <= 290 and len(overdense_slides) <= 2:
        a1 += 1.5
    elif avg_chars <= 340:
        a1 += 1.0
    a1 += 2.0 if notes_ratio >= 0.95 else (1.0 if notes_ratio >= 0.70 else 0.0)

    # Score A2 (8 pts)
    a2 = 0.0
    if visual_ratio >= 0.75:
        a2 += 4.0
    elif visual_ratio >= 0.60:
        a2 += 3.0
    elif visual_ratio >= 0.45:
        a2 += 2.0
    if len(unique_img_hashes) >= 10 and len(custom_figs) >= 2:
        a2 += 4.0
    elif len(unique_img_hashes) >= 6:
        a2 += 3.0
    elif len(unique_img_hashes) >= 3:
        a2 += 2.0

    return {
        "n_slides": n_slides,
        "master_shapes": master_shapes,
        "has_title_placeholder": has_title_placeholder,
        "avg_content_shapes": round(avg_shapes, 1),
        "overlapping_slides": overlapping_slides,
        "omml_equations": omml_equation_count,
        "avg_content_chars": round(avg_chars, 1),
        "overdense_slides": overdense_slides,
        "visual_ratio": round(visual_ratio, 3),
        "unique_images": len(unique_img_hashes),
        "custom_figures": [p.name for p in custom_figs],
        "notes_ratio": round(notes_ratio, 3),
        "quiz_slides": quiz_slides,
        "topic_leaks": leaks,
        "slop_warns": slop_w,
        "slop_infos": slop_i,
        "slop_raw": slop_raw,
        "score_A1": round(a1, 2),
        "score_A2": round(a2, 2),
        "all_text": "\n".join(all_text_parts),
        "outline": slides_outline,
    }


def analyze_colab(ipynb_path: Path, execute: bool = True, allow_week: bool = False) -> dict[str, Any]:
    ok, rep = colab_nb_kit.validate_notebook(ipynb_path, execute=execute)
    nb = json.loads(ipynb_path.read_text(encoding="utf-8"))
    cells = nb.get("cells", [])

    code_lengths: list[int] = []
    assert_count = 0
    class_count = 0
    has_todo = False
    has_details = False
    all_text_parts: list[str] = []
    cell_summaries: list[dict[str, Any]] = []

    for idx, c in enumerate(cells, 1):
        src = "".join(c.get("source", []))
        all_text_parts.append(src)
        ctype = c.get("cell_type")
        if ctype == "code":
            non_empty = [ln for ln in src.splitlines() if ln.strip() and not ln.strip().startswith("#")]
            tags = c.get("metadata", {}).get("tags", [])
            if "student-todo" not in tags:
                code_lengths.append(len(non_empty))
            else:
                has_todo = True
            assert_count += len(re.findall(r"\bassert\b", src))
            class_count += len(re.findall(r"^\s*class\s+\w+", src, re.M))
        else:
            if "<details" in src:
                has_details = True
        cell_summaries.append({"cell": idx, "type": ctype, "tags": c.get("metadata", {}).get("tags", []), "source": src})

    avg_code_lines = sum(code_lengths) / max(1, len(code_lengths))
    max_code_lines = max(code_lengths) if code_lengths else 0
    leaks = [] if allow_week else check_topic_leaks("\n".join(all_text_parts))

    # Score A3 (8 pts)
    a3 = 0.0
    if ok and assert_count >= 3:
        a3 += 3.0
    elif ok:
        a3 += 2.0
    # Ponytail conciseness (avg <= 25 non-empty lines, max <= 42, <= 2 classes)
    if avg_code_lines <= 25 and max_code_lines <= 42 and class_count <= 2:
        a3 += 3.0
    elif avg_code_lines <= 35 and class_count <= 4:
        a3 += 2.0
    else:
        a3 += 1.0
    # Pedagogical completeness (intuition cells + textbook code + TODO + collapsible solution)
    if len(code_lengths) >= 5 and has_todo and has_details:
        a3 += 2.0
    elif len(code_lengths) >= 4:
        a3 += 1.5

    colab_latex_count = len(re.findall(r"\$\$[\s\S]+?\$\$|(?<!\$)\$(?!\$)[^$\n]+?(?<!\$)\$", "\n".join(all_text_parts)))
    return {
        "exec_pass": ok,
        "errors": rep["errors"],
        "total_cells": len(cells),
        "runnable_code_cells": len(code_lengths),
        "avg_code_lines": round(avg_code_lines, 1),
        "max_code_lines": max_code_lines,
        "assert_count": assert_count,
        "class_count": class_count,
        "has_todo": has_todo,
        "has_details": has_details,
        "latex_equations": colab_latex_count,
        "topic_leaks": leaks,
        "score_A3": round(a3, 2),
        "all_text": "\n".join(all_text_parts),
        "cells": cell_summaries,
    }


def analyze_html(html_path: Path, allow_week: bool = False) -> dict[str, Any]:
    raw = html_path.read_text(encoding="utf-8")
    body_no_script = re.sub(r"<script.*?</script>", "", raw, flags=re.S | re.I)
    body_no_style = re.sub(r"<style.*?</style>", "", body_no_script, flags=re.S | re.I)
    plain_text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body_no_style)).strip()

    ext_js = [u for u in re.findall(r'<script[^>]+src=["\'](https?://[^"\']+)["\']', raw, re.I) if "katex" not in u.lower()]
    banned_apis = [lbl for pat, lbl in [(r"\blocalStorage\b", "localStorage"), (r"\bsessionStorage\b", "sessionStorage"), (r"\bMath\.random\s*\(", "Math.random()")] if re.search(pat, raw)]
    widgets = re.findall(r'<figure[^>]*class="[^"]*widget[^"]*"(.*?)</figure>', raw, re.S)
    n_aria = len(re.findall(r"aria-label=", raw, re.I))
    has_print = "@media print" in raw
    has_resp = "max-width" in raw
    missing_secs = [sid for sid in ("goals", "summary", "glossary", "sources") if f'id="{sid}"' not in raw]
    figcap_ok = all("<figcaption" in w for w in widgets) and len(widgets) > 0
    leaks = [] if allow_week else check_topic_leaks(plain_text)
    slop_w, slop_i, slop_raw = run_slop_scan(html_path, prose=True)

    # Score A4 (8 pts)
    a4 = 0.0
    if not ext_js and not banned_apis and has_print and has_resp:
        a4 += 2.0
    if 2 <= len(widgets) <= 4 and n_aria >= 6 and figcap_ok:
        a4 += 3.0
    elif len(widgets) >= 2 and figcap_ok:
        a4 += 2.0
    if len(plain_text) >= 2500 and not missing_secs:
        a4 += 3.0
    elif len(plain_text) >= 1600 and len(missing_secs) <= 1:
        a4 += 2.0

    mathml_count = len(re.findall(r"<math\b[^>]*>.*?</math>", raw, re.S | re.I))
    return {
        "plain_text_chars": len(plain_text),
        "widgets": len(widgets),
        "aria_count": n_aria,
        "mathml_equations": mathml_count,
        "ext_js": ext_js,
        "banned_apis": banned_apis,
        "missing_sections": missing_secs,
        "topic_leaks": leaks,
        "slop_warns": slop_w,
        "slop_infos": slop_i,
        "slop_raw": slop_raw,
        "score_A4": round(a4, 2),
        "plain_text": plain_text,
    }


def _extract_topic_terms(pptx_outline: list[dict[str, Any]], max_terms: int = 10) -> list[str]:
    """Dynamically extract core topic terms from PPTX slide titles (topic-agnostic, particle-stripped)."""
    stop = {
        "학습", "목표", "기초", "배경", "핵심", "요약", "정의", "구조", "원리", "이해", "실습",
        "예시", "비교", "설계", "구현", "개요", "적용", "활용", "주의", "한계", "단계", "방법",
        "동작", "개념", "과정", "방식", "해부도", "스펙트럼", "분야", "대표", "응용", "골격",
        "가지", "무엇", "어떻게", "직접", "만드는", "최소", "분류", "결합", "차이", "특징",
        "PART", "THE", "AND", "FOR", "WITH", "FROM", "INTO", "OVER", "WHAT", "WHY", "HOW",
    }
    particle_re = re.compile(r"(에서|으로|까지|부터|처럼|보다|의|은|는|이|가|을|를|와|과|로|도|만)$")
    freq: dict[str, int] = {}
    for sl in pptx_outline:
        if not sl.get("text"):
            continue
        title = sl["text"][0]
        for raw_tok in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}|[가-힣]{2,7}", title):
            tok = particle_re.sub("", raw_tok) if re.search(r"[가-힣]", raw_tok) else raw_tok
            if len(tok) < 2 or tok in stop or tok.upper() in stop:
                continue
            freq[tok] = freq.get(tok, 0) + 1
    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return [t for t, _ in ranked[:max_terms]] or ["학습"]


def compute_part_a(
    pptx_path: Path,
    ipynb_path: Path,
    html_path: Path,
    storyboard_path: Path | None,
    execute_colab: bool = True,
    allow_week: bool = False,
) -> dict[str, Any]:
    p_rep = analyze_pptx(pptx_path, allow_week=allow_week)
    c_rep = analyze_colab(ipynb_path, execute=execute_colab, allow_week=allow_week)
    h_rep = analyze_html(html_path, allow_week=allow_week)

    # Cross-artifact concept alignment (A5) — topic-agnostic dynamic concept extraction from PPTX titles
    core_terms = _extract_topic_terms(p_rep["outline"], max_terms=10)
    covered_all = sum(
        1 for t in core_terms
        if (t.lower() in p_rep["all_text"].lower())
        and (t.lower() in c_rep["all_text"].lower())
        and (t.lower() in h_rep["plain_text"].lower())
    )
    coverage = covered_all / len(core_terms)
    has_storyboard = bool(storyboard_path and storyboard_path.exists() and storyboard_path.stat().st_size > 400)

    total_slop_w = p_rep["slop_warns"] + h_rep["slop_warns"]
    total_slop_i = p_rep["slop_infos"] + h_rep["slop_infos"]

    a5 = 0.0
    if total_slop_w == 0 and total_slop_i <= 3:
        a5 += 3.0
    elif total_slop_w == 0:
        a5 += 2.5
    if has_storyboard and coverage >= 0.85:
        a5 += 3.0
    elif has_storyboard and coverage >= 0.65:
        a5 += 2.0
    elif coverage >= 0.65:
        a5 += 1.5

    hard_blockers: list[dict[str, str]] = []
    if p_rep["topic_leaks"] or c_rep["topic_leaks"] or h_rep["topic_leaks"]:
        hard_blockers.append({
            "code": "HB-1",
            "detail": f"Topic/week leak: pptx={p_rep['topic_leaks']}, colab={c_rep['topic_leaks']}, html={h_rep['topic_leaks']}",
        })
    if p_rep["quiz_slides"]:
        hard_blockers.append({"code": "HB-2", "detail": f"Quiz/checkpoint detected in PPTX slides: {p_rep['quiz_slides']}"})
    if not c_rep["exec_pass"]:
        hard_blockers.append({"code": "HB-3", "detail": f"Colab validation/execution failed: {c_rep['errors']}"})
    if total_slop_w > 0:
        hard_blockers.append({"code": "HB-4", "detail": f"stop-slop-ko WARNs: pptx={p_rep['slop_warns']}, html={h_rep['slop_warns']}"})

    scores_a = {
        "A1": p_rep["score_A1"],
        "A2": p_rep["score_A2"],
        "A3": c_rep["score_A3"],
        "A4": h_rep["score_A4"],
        "A5": round(a5, 2),
    }
    part_a_total = round(sum(scores_a.values()), 2)

    return {
        "scores_A": scores_a,
        "part_A_total": part_a_total,
        "part_A_max": 40.0,
        "hard_blockers_auto": hard_blockers,
        "cross_alignment": {
            "has_storyboard": has_storyboard,
            "concept_coverage": round(coverage, 3),
            "slop_warns": total_slop_w,
            "slop_infos": total_slop_i,
        },
        "pptx": {k: v for k, v in p_rep.items() if k not in ("all_text", "outline")},
        "colab": {k: v for k, v in c_rep.items() if k not in ("all_text", "cells")},
        "html": {k: v for k, v in h_rep.items() if k != "plain_text"},
        "_raw": {"pptx_outline": p_rep["outline"], "colab_cells": c_rep["cells"], "html_text": h_rep["plain_text"]},
    }


def write_goldfish_packet(packet_path: Path, round_num: int, auto_rep: dict[str, Any], source_md: Path | None, storyboard_md: Path | None, qa_dir: Path):
    lines = [
        f"# Goldfish Independent Lecture Audit Packet — Round {round_num}",
        "",
        "## 0. Automated Objective Summary (Part A = 40 pts)",
        f"- Part A Score: **{auto_rep['part_A_total']} / 40.0** (`{auto_rep['scores_A']}`)",
        f"- Auto Hard Blockers: `{auto_rep['hard_blockers_auto']}`",
        f"- PPTX Stats: `{auto_rep['pptx']['n_slides']}` slides, master shapes=`{auto_rep['pptx']['master_shapes']}`, avg chars=`{auto_rep['pptx']['avg_content_chars']}`, visual ratio=`{auto_rep['pptx']['visual_ratio']}`, slop WARNs=`{auto_rep['pptx']['slop_warns']}` / INFOs=`{auto_rep['pptx']['slop_infos']}`",
        f"- Colab Stats: `{auto_rep['colab']['total_cells']}` cells, avg code lines=`{auto_rep['colab']['avg_code_lines']}`, max code lines=`{auto_rep['colab']['max_code_lines']}`, asserts=`{auto_rep['colab']['assert_count']}`, exec=`{auto_rep['colab']['exec_pass']}`",
        f"- HTML Stats: `{auto_rep['html']['plain_text_chars']}` prose chars, `{auto_rep['html']['widgets']}` widgets, slop WARNs=`{auto_rep['html']['slop_warns']}` / INFOs=`{auto_rep['html']['slop_infos']}`",
        "",
        "## Reference Paths for Visual Inspection",
        f"- Source SSOT: `{source_md}`",
        f"- Storyboard: `{storyboard_md}`",
        f"- Slide PNGs dir: `{qa_dir / 'slides'}`",
        f"- HTML screenshots: `{qa_dir / 'html' / 'desktop_1440.png'}` and `{qa_dir / 'html' / 'mobile_500.png'}`",
        "",
        "---",
        "",
        "## 1. PPTX Full Slide-by-Slide Content & Notes",
    ]
    for s in auto_rep["_raw"]["pptx_outline"]:
        vis = ", ".join(s["visuals"]) if s["visuals"] else "text-only"
        lines.append(f"### Slide {s['slide']:02d} [{s['layout']}] ({s['chars']} chars, visuals: {vis})")
        for t in s["text"]:
            lines.append(f"- {t.replace(chr(10), ' / ')}")
        if s["notes"]:
            lines.append(f"- *[Notes]* {s['notes']}")
        lines.append("")

    lines.append("---")
    lines.append("## 2. Colab Notebook Cells")
    for c in auto_rep["_raw"]["colab_cells"]:
        lines.append(f"### Cell {c['cell']:02d} ({c['type']} {c['tags']})")
        fence = "python" if c["type"] == "code" else "markdown"
        lines.append(f"```{fence}\n{c['source']}\n```")
        lines.append("")

    lines.append("---")
    lines.append("## 3. Interactive HTML Narrative Text")
    lines.append(auto_rep["_raw"]["html_text"])
    lines.append("")

    packet_path.parent.mkdir(parents=True, exist_ok=True)
    packet_path.write_text("\n".join(lines), encoding="utf-8")


def write_review_summary(rounds_dir: Path, target_score: float):
    rfiles = sorted(rounds_dir.glob("round_*.json"))
    rounds = [json.loads(p.read_text(encoding="utf-8")) for p in rfiles]
    if not rounds:
        return

    lines = [
        "# 강의자료 라운드별 품질 검수 리포트 (Lecture Quality Review Summary)",
        "",
        f"- **통과 기준**: 총점 **≥ {target_score:.1f} / 100.0**, Hard Blocker **0건**, 모든 세부 지표(A1~A5, B1~B5) 각 배점의 **80% 이상**",
        f"- **진행 라운드 수**: {len(rounds)} 라운드",
        f"- **최종 판정**: **{'PASS (완료 기준 충족)' if rounds[-1]['verdict'] == 'PASS' else 'FAIL (추가 개선 필요)'}**",
        "",
        "## 1. 라운드별 점수 추이",
        "",
        "| 라운드 | Part A (자동 40) | Part B (Goldfish 60) | 총점 (100) | Hard Blocker | 과락 항목 | 판정 |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for r in rounds:
        fb = ", ".join(r["below_floor_dims"]) if r["below_floor_dims"] else "없음"
        lines.append(
            f"| Round {r['round']} | {r['part_A_total']:.1f} | {r['part_B_total']:.1f} | **{r['total_score']:.1f}** | {len(r['hard_blockers'])} | {fb} | **{r['verdict']}** |"
        )

    latest = rounds[-1]
    lines.extend([
        "",
        f"## 2. 최종 라운드(Round {latest['round']}) 세부 지표 점수",
        "",
        "| 지표 | 영역 | 점수 / 만점 | 달성률 | 통과(≥80%) |",
        "|---|---|---:|---:|:---:|",
    ])
    labels = {
        "A1": "슬라이드 마스터·분량·호흡",
        "A2": "시각 자료 비중과 다양성",
        "A3": "Colab Ponytail 간결성·실행성",
        "A4": "Interactive HTML 목적성·해설",
        "A5": "3종 정합성 및 반-AI-Slop",
        "B1": "학생 관점 논리 흐름과 연결성",
        "B2": "기초 배경 보강 및 설명의 쉬움",
        "B3": "학술적 정확성과 원자료 충실도",
        "B4": "시각·인터랙션·실습 교육 효과",
        "B5": "한국어 자연스러움과 교수자 톤",
    }
    merged_scores = {**latest["scores_A"], **latest["scores_B"]}
    for k in ("A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5"):
        sc = merged_scores.get(k, 0.0)
        mx = ALL_WEIGHTS[k]
        pct = (sc / mx) * 100.0
        ok = "PASS" if pct >= 80.0 else "FAIL"
        lines.append(f"| `{k}` | {labels[k]} | {sc:.1f} / {mx:.0f} | {pct:.1f}% | {ok} |")

    lines.append("")
    lines.append("## 3. 라운드별 Goldfish 심사 소견 및 개선 사항")
    for r in rounds:
        lines.append(f"\n### Round {r['round']} ({r['total_score']:.1f} / 100 · {r['verdict']})")
        if r.get("critic_summary"):
            lines.append(f"> {r['critic_summary']}")
        findings = r.get("findings", [])
        if findings:
            for f in findings:
                lines.append(
                    f"- **[{f.get('severity', 'Note')} · {f.get('dimension', '')} · {f.get('triage', '')}]** "
                    f"`{f.get('artifact', '')} @ {f.get('location', '')}`: {f.get('issue', '')} -> {f.get('fix', '')}"
                )
        else:
            lines.append("- 잔여 주요 결함 없음.")

    (rounds_dir / "review_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Score a lecture bundle (40-pt automated + 60-pt Goldfish Critic) and track rounds.")
    ap.add_argument("--pptx", required=True)
    ap.add_argument("--ipynb", required=True)
    ap.add_argument("--html", required=True)
    ap.add_argument("--qa-dir", required=True)
    ap.add_argument("--storyboard", default="")
    ap.add_argument("--source-md", default="")
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--target", type=float, default=95.0)
    ap.add_argument("--critic-json", default="", help="Optional path to Goldfish Critic JSON to compute final 100-pt round verdict")
    ap.add_argument("--no-exec-colab", action="store_true")
    ap.add_argument("--allow-week", action="store_true")
    args = ap.parse_args()

    qa_dir = Path(args.qa_dir)
    rounds_dir = qa_dir / "review_rounds"
    rounds_dir.mkdir(parents=True, exist_ok=True)

    sb = Path(args.storyboard) if args.storyboard else None
    src_md = Path(args.source_md) if args.source_md else None

    auto_rep = compute_part_a(
        Path(args.pptx),
        Path(args.ipynb),
        Path(args.html),
        sb,
        execute_colab=(not args.no_exec_colab),
        allow_week=args.allow_week,
    )

    packet_path = rounds_dir / f"goldfish_packet_r{args.round:02d}.md"
    write_goldfish_packet(packet_path, args.round, auto_rep, src_md, sb, qa_dir)

    auto_clean = {k: v for k, v in auto_rep.items() if k != "_raw"}
    (rounds_dir / f"auto_r{args.round:02d}.json").write_text(
        json.dumps(auto_clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if not args.critic_json:
        print(f"ROUND {args.round} PART A: {auto_rep['part_A_total']:.1f} / 40.0 | Auto Blockers: {len(auto_rep['hard_blockers_auto'])}")
        print(f"Scores A: {auto_rep['scores_A']}")
        print(f"Goldfish packet ready: {packet_path}")
        return 0

    critic = json.loads(Path(args.critic_json).read_text(encoding="utf-8"))
    raw_b = critic.get("scores", {})
    scores_b = {k: round(min(WEIGHTS_B[k], max(0.0, float(raw_b.get(k, 0.0)))), 2) for k in WEIGHTS_B}
    part_b_total = round(sum(scores_b.values()), 2)
    total_score = round(auto_rep["part_A_total"] + part_b_total, 2)

    all_blockers = list(auto_rep["hard_blockers_auto"]) + list(critic.get("hard_blockers", []))
    merged = {**auto_rep["scores_A"], **scores_b}
    below_floor = [k for k, sc in merged.items() if (sc / ALL_WEIGHTS[k]) < 0.80]

    verdict = "PASS" if (total_score >= args.target and len(all_blockers) == 0 and len(below_floor) == 0) else "FAIL"

    round_payload = {
        "round": args.round,
        "target_score": args.target,
        "scores_A": auto_rep["scores_A"],
        "part_A_total": auto_rep["part_A_total"],
        "scores_B": scores_b,
        "part_B_total": part_b_total,
        "total_score": total_score,
        "hard_blockers": all_blockers,
        "below_floor_dims": below_floor,
        "verdict": verdict,
        "findings": critic.get("findings", []),
        "strengths": critic.get("strengths", []),
        "critic_summary": critic.get("summary", ""),
        "metrics": {
            "pptx": auto_rep["pptx"],
            "colab": auto_rep["colab"],
            "html": auto_rep["html"],
            "cross_alignment": auto_rep["cross_alignment"],
        },
    }
    out_round = rounds_dir / f"round_{args.round:02d}.json"
    out_round.write_text(json.dumps(round_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_review_summary(rounds_dir, args.target)

    print(
        f"=== ROUND {args.round} VERDICT: {verdict} | TOTAL {total_score:.1f} / 100.0 "
        f"(A={auto_rep['part_A_total']:.1f}/40 + B={part_b_total:.1f}/60) | "
        f"Blockers={len(all_blockers)} | BelowFloor={below_floor} ==="
    )
    print(f"Summary updated: {rounds_dir / 'review_summary.md'}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
