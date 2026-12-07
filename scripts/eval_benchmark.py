#!/usr/bin/env python3
"""eval_benchmark — Portable 40-pt deterministic audit + Blind 3-LLM (Claude, Codex, Gemini) 60-pt judge
with explicit Self-Bias Δ tracking for all csbl_skills deliverable types.

Usage:
  python3 scripts/eval_benchmark.py \
      --kind report_bundle|proposal_figure|deck|interactive_html|manuscript|pi_document \
      --run-dir <dir> --facts <facts.md> --generator <claude|codex|gemini|harness> \
      --candidate-label <blind_id> [--judges claude,codex,gemini] [--skip-llm]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from lxml import etree

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
RUBRICS_PATH = REPO_ROOT / "benchmarks" / "rubrics" / "rubrics.json"

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(REPO_ROOT / "skills" / "csbl-nature-plots" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "csbl-proposal-figures" / "scripts"))

import env_loader  # noqa: E402
import render_preview  # noqa: E402
import audit_plot  # noqa: E402
import svg_figure_kit  # noqa: E402
import verify_references  # noqa: E402

CLICHES_KO = ["혁신적", "획기적", "패러다임 전환", "극대화", "압도적", "선도적", "시너지"]
AI_EN_RE = re.compile(
    r"\b(attained|surpassed|lowered|benchmarked|conferred|underscored|precluded|"
    r"amortiz\w*|indispensable|albeit|delve|tapestry|paramount|holistic|"
    r"multifaceted|leveraging|Critically,|Nevertheless,|merit consideration)\b"
)
NUM_RE = re.compile(r"(?<![A-Za-z_])\d+(?:\.\d+)?%?(?![A-Za-z_])")
TIMEOUT = 300


def extract_pptx_text(pptx_path: str) -> tuple[str, int]:
    from pptx import Presentation
    prs = Presentation(pptx_path)
    lines = []
    for i, slide in enumerate(prs.slides, 1):
        lines.append(f"[Slide {i}]")
        for shp in slide.shapes:
            if shp.has_text_frame and shp.text_frame.text.strip():
                lines.append("  " + shp.text_frame.text.strip().replace("\n", " | "))
            if shp.has_table:
                for row in shp.table.rows:
                    lines.append("  | " + " | ".join(c.text.strip().replace("\n", " ") for c in row.cells) + " |")
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            nt = slide.notes_slide.notes_text_frame.text.strip()
            if nt:
                lines.append(f"  [Notes] {nt[:250]}")
    return "\n".join(lines), len(prs.slides)


def extract_hwpx_text(hwpx_path: str) -> tuple[str, dict]:
    meta = {"valid_zip": False, "mimetype_first": False, "xml_ok": False, "images": 0, "tables": 0, "old_fonts": []}
    texts = []
    try:
        with zipfile.ZipFile(hwpx_path, "r") as zf:
            names = zf.namelist()
            meta["valid_zip"] = True
            meta["mimetype_first"] = bool(names and names[0] == "mimetype")
            meta["images"] = sum(1 for n in names if n.startswith("BinData/"))
            sec_files = [n for n in names if re.match(r"Contents/section\d+\.xml$", n)]
            for sf in sorted(sec_files):
                root = etree.fromstring(zf.read(sf))
                meta["tables"] += len(root.xpath(".//*[local-name()='tbl']"))
                for t in root.xpath(".//*[local-name()='t']"):
                    if t.text and t.text.strip():
                        texts.append(t.text.strip())
            if "Contents/header.xml" in names:
                hdr = zf.read("Contents/header.xml").decode("utf-8", errors="ignore")
                for old_f in ["HY헤드라인", "HY견고딕", "함초롬바탕"]:
                    if old_f in hdr:
                        meta["old_fonts"].append(old_f)
            meta["xml_ok"] = bool(sec_files)
    except Exception as e:
        meta["error"] = str(e)
    return "\n".join(texts), meta


def count_cliches_and_emdash(text: str) -> tuple[list[str], int]:
    found = [c for c in CLICHES_KO if c in text]
    em = text.count("—")
    return found, em


def extract_key_numbers(facts_txt: str, limit: int = 8) -> list[str]:
    """Automatically extract salient multi-char decimal/percent metrics (excluding YYYY.MM dates)."""
    cands = re.findall(r"\b\d+\.\d+%?|\b\d{2,4}%\b", facts_txt)
    seen, out = set(), []
    for c in cands:
        # Skip calendar date strings such as 2022.12, 2025.4, 2026.06
        if re.fullmatch(r"(?:19|20)\d{2}\.\d{1,2}", c):
            continue
        if c not in seen:
            seen.add(c)
            out.append(c)
        if len(out) >= limit:
            break
    return out


def auto_audit(kind: str, run_dir: str, facts_path: str) -> dict:
    """Run deterministic 40-point audit + generate preview images & extracted text."""
    preview_dir = os.path.join(run_dir, "_preview")
    os.makedirs(preview_dir, exist_ok=True)
    checks = {}
    issues = []
    images = []
    labels = []
    extracted_parts = []
    facts_txt = Path(facts_path).read_text(encoding="utf-8") if os.path.exists(facts_path) else ""

    if kind == "report_bundle":
        hwpxs = sorted(glob.glob(os.path.join(run_dir, "*.hwpx")))
        pptxs = sorted(glob.glob(os.path.join(run_dir, "*.pptx")))
        plot_pngs = sorted([p for p in glob.glob(os.path.join(run_dir, "*.png")) if not os.path.basename(p).startswith("_")])
        plot_svgs = sorted(glob.glob(os.path.join(run_dir, "*.svg")))

        hwpx_text = ""
        if hwpxs:
            hwpx_text, hmeta = extract_hwpx_text(hwpxs[0])
            extracted_parts.append("=== HWPX EXTRACTED TEXT ===\n" + hwpx_text[:6000])
            hrend = render_preview.render_hwpx(hwpxs[0], os.path.join(preview_dir, "hwpx"))
            for p in hrend["pages"][:3]:
                images.append(p)
                labels.append(f"HWPX 페이지 미리보기 ({os.path.basename(p)})")
            cl, em = count_cliches_and_emdash(hwpx_text)
            sc = (4 if hmeta["valid_zip"] and hmeta["xml_ok"] else 0) + (3 if hmeta["images"] >= 1 else 0) + (3 if not hmeta["old_fonts"] else 1) + (2 if not cl and em == 0 else 0)
            checks["hwpx_integrity_and_style"] = {"score": sc, "max": 12, "meta": hmeta, "cliches": cl, "emdash": em}
            if sc < 10:
                issues.append({"severity": "Med", "msg": f"HWPX check partial ({sc}/12): old_fonts={hmeta['old_fonts']}, imgs={hmeta['images']}, cliches={cl}"})
        else:
            checks["hwpx_integrity_and_style"] = {"score": 0, "max": 12}
            issues.append({"severity": "High", "msg": "Missing .hwpx file"})

        pptx_text = ""
        if pptxs:
            pptx_text, nslides = extract_pptx_text(pptxs[0])
            extracted_parts.append("=== PPTX EXTRACTED TEXT ===\n" + pptx_text[:5000])
            prend = render_preview.render_pptx(pptxs[0], os.path.join(preview_dir, "pptx"))
            if prend["contact_sheet"]:
                images.append(prend["contact_sheet"])
                labels.append(f"PPTX 전체 슬라이드 시트 ({nslides}장)")
            for p in prend["slides"][:2]:
                images.append(p)
                labels.append(f"PPTX 대표 슬라이드 ({os.path.basename(p)})")
            cl, em = count_cliches_and_emdash(pptx_text)
            has_font = ("Nanum" in prend["pdffonts"] or "Pretendard" in prend["pdffonts"] or "Apple" in prend["pdffonts"] or bool(prend["slides"]))
            sc = (4 if nslides >= 4 else 2) + (4 if prend["slides"] and has_font else 0) + (2 if not cl and em == 0 else 0)
            checks["pptx_structure_and_render"] = {"score": sc, "max": 10, "slides": nslides, "cliches": cl, "emdash": em}
        else:
            checks["pptx_structure_and_render"] = {"score": 0, "max": 10}
            issues.append({"severity": "High", "msg": "Missing .pptx file"})

        if plot_pngs and plot_svgs:
            pa = audit_plot.audit_plot(plot_pngs[0], plot_svgs[0])
            sc = round(pa["auto_score"] * 10.0 / 40.0, 2)
            checks["nature_genetics_plot"] = {"score": sc, "max": 10, "detail": pa["checks"]}
            images.insert(0, plot_pngs[0])
            labels.insert(0, f"Nature Genetics 직접 생성 그래프 ({os.path.basename(plot_pngs[0])})")
            issues.extend(pa["issues"])
        else:
            checks["nature_genetics_plot"] = {"score": 0, "max": 10}
            issues.append({"severity": "High", "msg": "Missing direct-plotted PNG+SVG pair"})

        combined = hwpx_text + "\n" + pptx_text
        key_nums = extract_key_numbers(facts_txt, 6) or ["0.906", "0.869", "0.858"]
        hits = [k for k in key_nums if k in combined]
        sc_f = round(8.0 * len(hits) / len(key_nums), 2)
        checks["factual_fidelity"] = {"score": sc_f, "max": 8, "hits": hits, "expected": key_nums}
        if len(hits) < len(key_nums):
            issues.append({"severity": "Med", "msg": f"Missing facts in text: {sorted(set(key_nums) - set(hits))}"})

    elif kind == "proposal_figure":
        svgs = sorted(glob.glob(os.path.join(run_dir, "*.svg")))
        pngs = sorted([p for p in glob.glob(os.path.join(run_dir, "*.png")) if not os.path.basename(p).startswith("_")])
        if svgs and pngs:
            sa = svg_figure_kit.audit_svg_figure(svgs[0], pngs[0])
            svg_txt = Path(svgs[0]).read_text(encoding="utf-8")
            key_terms = extract_key_numbers(facts_txt, 5) or ["0.906", "0.869", "0.858"]
            hits = [k for k in key_terms if k in svg_txt]
            has_editable_text = bool(re.search(r"<text\b", svg_txt))
            has_aria = bool(re.search(r'aria-label="', svg_txt))
            for k, v in sa["checks"].items():
                checks[k] = {"score": round(v["score"] * 32.0 / 40.0, 2), "max": round(v["max"] * 32.0 / 40.0, 2), **{kk: vv for kk, vv in v.items() if kk not in ("score", "max")}}
            sc_ed = (4.0 if (has_editable_text or has_aria) else 0.0) + round(4.0 * len(hits) / max(1, len(key_terms)), 2)
            checks["editability_and_facts"] = {"score": sc_ed, "max": 8.0, "has_text_tag": has_editable_text, "has_aria_label": has_aria, "fact_hits": hits}
            issues.extend(sa["issues"])
            images.append(pngs[0])
            labels.append(f"제안서 도식 PNG ({os.path.basename(pngs[0])})")
            extracted_parts.append("=== SVG TEXT LABELS ===\n" + "\n".join(re.findall(r'aria-label="([^"]+)"', svg_txt) or re.findall(r"<text[^>]*>([^<]+)</text>", svg_txt)))
        else:
            checks["missing_figure"] = {"score": 0, "max": 40}
            issues.append({"severity": "High", "msg": "Missing SVG or PNG in proposal_figure run"})

    elif kind == "deck":
        pptxs = sorted(glob.glob(os.path.join(run_dir, "*.pptx")))
        if pptxs:
            pptx_text, nslides = extract_pptx_text(pptxs[0])
            extracted_parts.append("=== PPTX SLIDES ===\n" + pptx_text[:7000])
            prend = render_preview.render_pptx(pptxs[0], os.path.join(preview_dir, "pptx"))
            if prend["contact_sheet"]:
                images.append(prend["contact_sheet"])
                labels.append(f"전체 슬라이드 시트 ({nslides}장)")
            for idx in [0, min(1, len(prend["slides"]) - 1), min(2, len(prend["slides"]) - 1)]:
                if idx < len(prend["slides"]) and prend["slides"][idx] not in images:
                    images.append(prend["slides"][idx])
                    labels.append(f"슬라이드 {idx + 1} 상세")
            checks["pptx_structure"] = {"score": 8 if nslides >= 4 else 4, "max": 8, "slides": nslides}
            checks["render_and_fonts"] = {"score": 10 if len(prend["slides"]) == nslides and nslides > 0 else 3, "max": 10, "rendered": len(prend["slides"])}
            cl, em = count_cliches_and_emdash(pptx_text)
            checks["style_lint"] = {"score": max(0, 10 - 3 * len(cl) - 2 * min(em, 3)), "max": 10, "cliches": cl, "emdash": em}
            tokens = extract_key_numbers(facts_txt, 5) or ["NAMs"]
            hits = [t for t in tokens if t.lower() in pptx_text.lower()]
            checks["content_fidelity"] = {"score": round(12.0 * len(hits) / max(1, len(tokens)), 2), "max": 12, "hits": hits, "expected": tokens}
            if cl or em:
                issues.append({"severity": "Med", "msg": f"Style violations: cliches={cl}, emdash={em}"})
        else:
            checks["missing_pptx"] = {"score": 0, "max": 40}
            issues.append({"severity": "High", "msg": "Missing .pptx file"})

    elif kind == "interactive_html":
        htmls = sorted(glob.glob(os.path.join(run_dir, "*.html")))
        if htmls:
            htxt = Path(htmls[0]).read_text(encoding="utf-8")
            hrend = render_preview.render_html(htmls[0], os.path.join(preview_dir, "html"))
            for p in hrend["screenshots"]:
                images.append(p)
                labels.append(f"HTML 렌더 ({os.path.basename(p)})")
            plain = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", htxt, flags=re.S | re.I)
            plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", plain)).strip()
            extracted_parts.append("=== HTML VISIBLE TEXT ===\n" + plain[:6000])

            ext_scripts = re.findall(r'<script[^>]+src=["\'](https?://[^"\']+)["\']', htxt, re.I)
            non_katex = [u for u in ext_scripts if "katex" not in u.lower()]
            has_storage = bool(re.search(r"\b(localStorage|sessionStorage)\b", htxt))
            checks["self_contained"] = {"score": (6 if not non_katex else 2) + (4 if not has_storage else 0), "max": 10, "non_katex_ext": non_katex, "has_storage": has_storage}

            n_ranges = len(re.findall(r'type=["\']range["\']', htxt, re.I))
            n_canvas_svg = len(re.findall(r"<(svg|canvas)\b", htxt, re.I))
            n_aria = len(re.findall(r"aria-label=", htxt, re.I))
            has_reset = bool(re.search(r"(초기화|초기값|reset)", htxt, re.I))
            checks["widgets_and_a11y"] = {"score": min(4, n_ranges) + (4 if n_canvas_svg >= 2 else 2 if n_canvas_svg >= 1 else 0) + (2 if n_aria >= 3 else 0) + (2 if has_reset else 0), "max": 12}

            has_seed = bool(re.search(r"(mulberry32|seed|lcg|seeded)", htxt, re.I))
            has_print = "@media print" in htxt
            has_resp = "@media" in htxt and ("max-width" in htxt or "min-width" in htxt)
            checks["engineering_hygiene"] = {"score": (3 if has_seed else 0) + (2 if has_print else 0) + (3 if has_resp else 0), "max": 8}

            tokens = extract_key_numbers(facts_txt, 6) + ["관찰"]
            hits = [t for t in tokens if t.lower() in plain.lower()]
            checks["content_and_pedagogy"] = {"score": round(10.0 * len(hits) / max(1, len(tokens)), 2), "max": 10, "hits": hits}
        else:
            checks["missing_html"] = {"score": 0, "max": 40}
            issues.append({"severity": "High", "msg": "Missing .html file"})

    elif kind == "manuscript":
        mds = sorted([p for p in glob.glob(os.path.join(run_dir, "*.md")) if "notes" not in os.path.basename(p).lower() and not os.path.basename(p).startswith("_")])
        docxs = sorted(glob.glob(os.path.join(run_dir, "*.docx")))
        target = mds[0] if mds else (docxs[0] if docxs else None)
        if target:
            audit_script = REPO_ROOT / "skills" / "csbl-academic-paper-style-editor" / "scripts" / "audit_manuscript_style.py"
            r = subprocess.run([sys.executable, str(audit_script), target, "--strict"], capture_output=True, text=True, check=False)
            audit_out = (r.stdout + "\n" + r.stderr).strip()
            txt = Path(target).read_text(encoding="utf-8", errors="ignore") if target.endswith(".md") else audit_out
            extracted_parts.append("=== REVISED MANUSCRIPT ===\n" + txt[:8000])
            notes_f = os.path.join(run_dir, "editorial_notes.md")
            if os.path.exists(notes_f):
                extracted_parts.append("=== EDITORIAL NOTES / GLOSSARY ===\n" + Path(notes_f).read_text(encoding="utf-8")[:2500])

            em = txt.count("—")
            ai_hits = sorted(set(AI_EN_RE.findall(txt)))
            versus_hits = re.findall(r"(?<!-)\bversus\b(?!-)", txt)
            subj_fig = re.findall(r"\b(?:Fig(?:ure)?s?\.?|Tables?)\s*\d+[a-z]?\s+(?:shows?|demonstrates?|illustrates?|depicts?|presents?)\b", txt, re.I)

            # 1. Stylometric zero-AI & em-dash (14)
            sc1 = max(0.0, 14.0 - 4.0 * min(em, 2) - 2.0 * len(ai_hits) - 2.0 * len(versus_hits))
            checks["anti_ai_and_punctuation"] = {"score": sc1, "max": 14, "emdash": em, "ai_hits": ai_hits, "versus_hits": len(versus_hits)}
            if em or ai_hits or versus_hits:
                issues.append({"severity": "Med", "msg": f"Stylometric hits: em={em}, ai={ai_hits}, versus={len(versus_hits)}"})

            # 2. Numeric preservation vs source (12)
            src_nums = sorted(set(re.findall(r"\b\d+\.\d+%?|\b\d{2,4}%\b", facts_txt)))
            hits = [n for n in src_nums if n in txt]
            sc2 = round(12.0 * len(hits) / max(1, len(src_nums)), 2) if src_nums else 12.0
            checks["numeric_fidelity"] = {"score": sc2, "max": 12, "hits": hits, "expected": src_nums}
            if len(hits) < len(src_nums):
                issues.append({"severity": "High", "msg": f"Missing numbers from source: {sorted(set(src_nums) - set(hits))}"})

            # 3. Parenthetical callouts + strict auditor exit (14)
            strict_ok = (r.returncode == 0)
            sc3 = (8.0 if strict_ok else 4.0) + (6.0 if not subj_fig else max(0.0, 6.0 - 2.0 * len(subj_fig)))
            checks["imrad_and_strict_audit"] = {"score": sc3, "max": 14, "strict_rc": r.returncode, "subject_fig_hits": subj_fig}
            if not strict_ok:
                issues.append({"severity": "Med", "msg": f"audit_manuscript_style.py --strict rc={r.returncode}: {audit_out[-300:]}"})
            ref_st = verify_references.verify_references(Path(run_dir), offline=True, strict=False, max_workers=1)
            if ref_st["summary"]["high_defects"] > 0:
                issues.append({"severity": "High", "msg": f"Reference static integrity defects ({ref_st['summary']['high_defects']}): {ref_st['structural_issues'][:2]}"})
        else:
            checks["missing_manuscript"] = {"score": 0, "max": 40}
            issues.append({"severity": "High", "msg": "Missing revised manuscript (.md/.docx)"})

    elif kind == "pi_document":
        mds = sorted([p for p in glob.glob(os.path.join(run_dir, "*.md")) if not os.path.basename(p).startswith("_")])
        if mds:
            txt = "\n\n".join(Path(p).read_text(encoding="utf-8", errors="ignore") for p in mds[:3])
            extracted_parts.append("=== DELIVERABLE DOCUMENT ===\n" + txt[:24000])
            cl_ko, em = count_cliches_and_emdash(txt)
            ai_en = sorted(set(AI_EN_RE.findall(txt)))
            headers = re.findall(r"^#{1,3}\s+.+", txt, re.M)
            tables = len(re.findall(r"^\|.+\|$", txt, re.M))
            checklists = len(re.findall(r"^\s*[-*]\s*\[[ xX]\]", txt, re.M))

            sc1 = 10.0 if (len(headers) >= 4 and len(txt) >= 1200) else 5.0
            checks["structure_and_depth"] = {"score": sc1, "max": 10, "headers": len(headers), "chars": len(txt)}

            sc2 = (6.0 if tables >= 4 else 3.0 if tables >= 1 else 0.0) + (4.0 if checklists >= 3 or len(re.findall(r"^\s*\d+\.\s+", txt, re.M)) >= 3 else 2.0)
            checks["tables_and_actionability"] = {"score": sc2, "max": 10, "table_rows": tables, "checklists": checklists}

            sc3 = max(0.0, 10.0 - 2.0 * len(cl_ko) - 2.0 * len(ai_en) - 3.0 * min(em, 2))
            checks["style_and_anti_ai"] = {"score": sc3, "max": 10, "cliches_ko": cl_ko, "ai_en": ai_en, "emdash": em}
            if cl_ko or ai_en or em:
                issues.append({"severity": "Med", "msg": f"Style hits: ko={cl_ko}, en={ai_en}, em={em}"})

            src_nums = extract_key_numbers(facts_txt, 6)
            hits = [n for n in src_nums if n in txt]
            sc4 = round(10.0 * len(hits) / max(1, len(src_nums)), 2) if src_nums else 10.0
            checks["factual_anchoring"] = {"score": sc4, "max": 10, "hits": hits, "expected": src_nums}
            if src_nums and len(hits) < len(src_nums):
                issues.append({"severity": "Med", "msg": f"Missing source figures/numbers: {sorted(set(src_nums) - set(hits))}"})
            ref_st = verify_references.verify_references(Path(run_dir), offline=True, strict=False, max_workers=1)
            if ref_st["summary"]["high_defects"] > 0:
                issues.append({"severity": "High", "msg": f"Reference static integrity defects ({ref_st['summary']['high_defects']}): {ref_st['structural_issues'][:2]}"})
        else:
            checks["missing_document"] = {"score": 0, "max": 40}
            issues.append({"severity": "High", "msg": "Missing deliverable .md file"})

    elif kind == "gov_bundle":
        hwpxs = sorted(glob.glob(os.path.join(run_dir, "*.hwpx")) + glob.glob(os.path.join(run_dir, "out", "*.hwpx")))
        pptxs = sorted(glob.glob(os.path.join(run_dir, "*.pptx")) + glob.glob(os.path.join(run_dir, "out", "*.pptx")))
        svgs = sorted([p for p in glob.glob(os.path.join(run_dir, "*.svg")) + glob.glob(os.path.join(run_dir, "out", "*.svg")) if not os.path.basename(p).endswith("_outline.svg")])
        pngs = sorted([p for p in glob.glob(os.path.join(run_dir, "*.png")) + glob.glob(os.path.join(run_dir, "out", "*.png")) if not os.path.basename(p).startswith("_")])

        if svgs and pngs:
            from PIL import Image
            svg_txt = Path(svgs[0]).read_text(encoding="utf-8", errors="ignore")
            n_text = len(re.findall(r"<text\b", svg_txt))
            im = Image.open(pngs[0])
            iw, ih = im.size
            vb = re.search(r'viewBox="([^"]+)"', svg_txt)
            vw = float(vb.group(1).replace(",", " ").split()[2]) if vb else float(iw)
            sizes = [float(s) for s in re.findall(r'font-size="([\d.]+)(?:px|pt)?"', svg_txt)]
            min_pt = round((min(sizes) * (425.2 / max(1.0, vw))), 2) if sizes else 0.0
            sc_fig = (4 if n_text >= 6 else 1) + (4 if iw >= 1200 and ih >= 600 else 1) + (4 if min_pt >= 5.5 else 2)
            checks["gov_figure_svg_png"] = {"score": sc_fig, "max": 12, "text_nodes": n_text, "png_size": [iw, ih], "min_pt_at_150mm": min_pt}
            images.append(pngs[0])
            labels.append(f"국가사업 도식 PNG ({os.path.basename(pngs[0])})")
            if n_text < 6:
                issues.append({"severity": "Med", "msg": f"Gov SVG has few editable <text> nodes ({n_text})"})
            if iw < 1200:
                issues.append({"severity": "Med", "msg": f"Gov PNG resolution low ({iw}x{ih})"})
        else:
            checks["gov_figure_svg_png"] = {"score": 0, "max": 12}
            issues.append({"severity": "High", "msg": "Missing gov figure SVG+PNG"})

        hwpx_text = ""
        if hwpxs:
            hwpx_text, hmeta = extract_hwpx_text(hwpxs[0])
            extracted_parts.append("=== GOV HWPX TEXT ===\n" + hwpx_text[:8000])
            hrend = render_preview.render_hwpx(hwpxs[0], os.path.join(preview_dir, "hwpx"))
            for p in hrend["pages"][:2]:
                images.append(p)
                labels.append(f"국가사업 HWPX 미리보기 ({os.path.basename(p)})")
            kv = subprocess.run(["kordoc", "validate", hwpxs[0]], capture_output=True, text=True, check=False)
            cl, em = count_cliches_and_emdash(hwpx_text)
            sc_h = (4 if hmeta["valid_zip"] and hmeta["xml_ok"] else 0) + (3 if kv.returncode == 0 else 1) + (2 if hmeta["images"] >= 1 else 0) + (2 if not cl and em == 0 else 0)
            checks["gov_hwpx_integrity"] = {"score": sc_h, "max": 11, "kordoc_rc": kv.returncode, "images": hmeta["images"], "cliches": cl, "emdash": em}
            if cl or em:
                issues.append({"severity": "Med", "msg": f"Gov HWPX style violations: cliches={cl}, emdash={em}"})
        else:
            checks["gov_hwpx_integrity"] = {"score": 0, "max": 11}
            issues.append({"severity": "High", "msg": "Missing gov .hwpx file"})

        pptx_text = ""
        if pptxs:
            pptx_text, nslides = extract_pptx_text(pptxs[0])
            extracted_parts.append("=== GOV PPTX TEXT ===\n" + pptx_text[:5000])
            prend = render_preview.render_pptx(pptxs[0], os.path.join(preview_dir, "pptx"))
            for p in prend["slides"][:2]:
                images.append(p)
                labels.append(f"국가사업 BK21 PPTX ({os.path.basename(p)})")
            cl, em = count_cliches_and_emdash(pptx_text)
            sc_p = (4 if nslides >= 1 else 0) + (3 if prend["slides"] else 0) + (2 if not cl and em == 0 else 0)
            checks["gov_pptx_render"] = {"score": sc_p, "max": 9, "slides": nslides, "cliches": cl, "emdash": em}
        else:
            checks["gov_pptx_render"] = {"score": 0, "max": 9}
            issues.append({"severity": "High", "msg": "Missing gov .pptx file"})

        combined = hwpx_text + "\n" + pptx_text
        key_nums = extract_key_numbers(facts_txt, 6) or ["0.906", "0.869", "0.858"]
        hits = [k for k in key_nums if k in combined]
        sc_f = round(8.0 * len(hits) / max(1, len(key_nums)), 2)
        checks["factual_fidelity"] = {"score": sc_f, "max": 8, "hits": hits, "expected": key_nums}
        if len(hits) < len(key_nums):
            issues.append({"severity": "Med", "msg": f"Missing facts in gov bundle: {sorted(set(key_nums) - set(hits))}"})

    auto_score = round(sum(c["score"] for c in checks.values()), 2)
    text_out = os.path.join(preview_dir, "extracted_text.txt")
    Path(text_out).write_text("\n\n".join(extracted_parts), encoding="utf-8")
    return {
        "auto_score": auto_score,
        "max": 40,
        "checks": checks,
        "issues": issues,
        "images": images,
        "labels": labels,
        "text_file": text_out,
    }


def build_judge_prompt(kind: str, candidate_label: str, image_refs: list[str], text: str, facts: str, auto: dict) -> str:
    R = json.loads(RUBRICS_PATH.read_text(encoding="utf-8"))[kind]
    lines = [
        f"당신은 {R['persona']}입니다.",
        f"블라인드 평가 대상 `{candidate_label}`의 결과물을 '{R['title']}' 기준으로 엄격하게 채점하십시오.",
        "어떤 스킬이나 AI 모델이 만들었는지 추측하지 말고, 오직 제공된 결과물·이미지·사실표만 근거로 냉정하게 채점하십시오.",
        "주의: 채점 시 파일을 수정하거나 쉘 명령을 실행하지 말고, 오직 이미지 읽기 도구(있는 경우)만 사용해 확인 후 JSON만 출력하십시오.",
        "95점 이상(자동 40 + 판정 60)은 실무/출판 제출 시 손댈 곳이 거의 없을 때만 부여합니다.",
        "",
    ]
    if image_refs:
        lines += ["## 평가 대상 이미지", *[f"- {r}" for r in image_refs], ""]
    lines += [
        "## 결과물 추출 텍스트",
        "```",
        text[:22000].strip(),
        "```",
        "",
        "## 기준 사실표 / 원자료",
        facts[:5500].strip(),
        "",
        f"## 자동 코드 감사 결과 ({auto['auto_score']}/40) — 중복 감점하지 말고 논리·문체·완성도를 판정",
        *[f"- {k}: {v['score']}/{v['max']}" for k, v in auto["checks"].items()],
        *[f"  - [{i['severity']}] {i['msg']}" for i in auto["issues"][:10]],
        "",
        "## 채점 루브릭 (60점 만점)",
    ]
    for it in R["items"]:
        lines.append(f"### {it['id']} {it['name']} ({it['max']}점)")
        for idx, chk in enumerate(it["checks"], 1):
            lines.append(f"- [{idx}] {chk}")
    ids = [it["id"] for it in R["items"]]
    example = {
        "items": {ids[0]: {"checks": [True, True, False], "score": 8, "reason": "구체적 근거 한 줄"}},
        "issues": [{"severity": "High|Med|Low", "where": "위치", "msg": "결함", "fix": "개선안"}],
        "strengths": ["강점 1"],
        "total": 48,
    }
    lines += [
        "",
        "## 출력 형식",
        f"items에는 {', '.join(ids)}를 모두 포함하고, 각 checks(boolean 3개)와 score(0~12, 0.5 단위 허용), reason을 작성하십시오.",
        "total은 items 점수의 합계(60점 만점)입니다.",
        "다른 설명 없이 아래 형식의 ```json 블록 하나만 출력하십시오.",
        "```json",
        json.dumps(example, ensure_ascii=False, indent=2),
        "```",
    ]
    return "\n".join(lines)


def call_judge(judge: str, prompt: str, images: list[str], workdir: str) -> str:
    if judge == "codex":
        out_file = os.path.join(workdir, f".codex_judge_{os.getpid()}.txt")
        if os.path.exists(out_file):
            os.remove(out_file)
        cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "read-only", "--ephemeral", "-C", workdir]
        for im in images[:5]:
            cmd += ["-i", im]
        cmd += ["-o", out_file, "-"]
        r = subprocess.run(cmd, input=prompt, text=True, capture_output=True, timeout=TIMEOUT, check=False)
        return Path(out_file).read_text(encoding="utf-8") if os.path.exists(out_file) else "[stderr]\n" + r.stderr
    elif judge == "claude":
        model = os.environ.get("CSBL_CLAUDE_MODEL", "sonnet")
        cmd = ["claude", "-p", "--model", model, "--allowedTools", "Read", "--add-dir", workdir, "--output-format", "text"]
        r = subprocess.run(cmd, input=prompt, cwd=workdir, text=True, capture_output=True, timeout=TIMEOUT, check=False)
        return r.stdout if r.stdout.strip() else "[stderr]\n" + r.stderr
    elif judge == "gemini":
        cli = env_loader.find_gemini_cli() or "agy"
        model = os.environ.get("CSBL_GEMINI_JUDGE_MODEL", "gemini-4-neon-medium")
        if os.path.basename(cli) == "agy":
            cmd = [
                cli, "--model", model, "--output-format", "text",
                "--dangerously-skip-permissions", "--disable-slash-commands",
                "--add-dir", workdir, "-p", prompt,
            ]
        else:
            cmd = [cli, "--approval-mode", "plan", "-o", "text", "-p", prompt]
        r = subprocess.run(cmd, cwd=workdir, text=True, capture_output=True, timeout=TIMEOUT, check=False)
        return r.stdout if r.stdout.strip() else "[stderr]\n" + r.stderr
    raise ValueError(f"Unknown judge: {judge}")


def parse_judge_json(kind: str, raw: str) -> dict:
    R = json.loads(RUBRICS_PATH.read_text(encoding="utf-8"))[kind]
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", raw, re.S)
    cand = blocks[-1] if blocks else raw[raw.find("{"): raw.rfind("}") + 1]
    data = json.loads(cand)
    items = {}
    for it in R["items"]:
        got = data.get("items", {}).get(it["id"], {})
        sc = float(got.get("score", 0))
        items[it["id"]] = {
            "name": it["name"],
            "max": it["max"],
            "score": round(max(0.0, min(float(it["max"]), sc)), 2),
            "checks": got.get("checks", []),
            "reason": got.get("reason", ""),
        }
    total = round(sum(v["score"] for v in items.values()), 2)
    return {
        "total": total,
        "max": sum(it["max"] for it in R["items"]),
        "items": items,
        "issues": data.get("issues", []),
        "strengths": data.get("strengths", []),
    }


def main():
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True, choices=["report_bundle", "gov_bundle", "proposal_figure", "deck", "interactive_html", "manuscript", "pi_document"])
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--facts", required=True)
    ap.add_argument("--generator", default="harness", help="claude|codex|gemini|harness")
    ap.add_argument("--candidate-label", default="CAND-A")
    ap.add_argument("--judges", default="claude,codex,gemini")
    ap.add_argument("--skip-llm", action="store_true")
    args = ap.parse_args()

    run_dir = os.path.abspath(args.run_dir)
    eval_dir = os.path.join(run_dir, "_eval")
    os.makedirs(eval_dir, exist_ok=True)

    auto = auto_audit(args.kind, run_dir, args.facts)
    Path(os.path.join(eval_dir, "auto.json")).write_text(json.dumps(auto, ensure_ascii=False, indent=2), encoding="utf-8")

    facts_txt = Path(args.facts).read_text(encoding="utf-8")
    extracted_txt = Path(auto["text_file"]).read_text(encoding="utf-8")
    images = auto["images"][:5]
    labels = auto["labels"][:5]

    judge_results = {}
    if not args.skip_llm:
        judges = [j.strip() for j in args.judges.split(",") if j.strip()]

        def _run_one(j: str):
            if j == "claude":
                refs = [f"{p} (Read 도구로 열어 시각 검증) — {labels[i]}" for i, p in enumerate(images)]
            elif j == "gemini":
                refs = [f"{p} (read_file로 열어 시각 검증) — {labels[i]}" for i, p in enumerate(images)]
            else:
                refs = [f"첨부 이미지 {i + 1}: {os.path.basename(p)} — {labels[i]}" for i, p in enumerate(images)]
            prompt = build_judge_prompt(args.kind, args.candidate_label, refs, extracted_txt, facts_txt, auto)
            Path(os.path.join(eval_dir, f"prompt_{j}.md")).write_text(prompt, encoding="utf-8")
            raw = call_judge(j, prompt, images, run_dir)
            Path(os.path.join(eval_dir, f"raw_{j}.txt")).write_text(raw, encoding="utf-8")
            try:
                parsed = parse_judge_json(args.kind, raw)
                parsed["status"] = "ok"
            except Exception as e:
                parsed = {"status": "parse_error", "error": str(e), "total": None}
            Path(os.path.join(eval_dir, f"judge_{j}.json")).write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
            return j, parsed

        with cf.ThreadPoolExecutor(max_workers=len(judges)) as ex:
            for j, res in ex.map(_run_one, judges):
                judge_results[j] = res

    valid_scores = {j: r["total"] for j, r in judge_results.items() if r.get("status") == "ok" and r.get("total") is not None}
    all3_mean = round(sum(valid_scores.values()) / len(valid_scores), 2) if valid_scores else None

    gen = args.generator.lower()
    self_score = valid_scores.get(gen) if gen in ("claude", "codex", "gemini") else None
    peer_vals = [v for k, v in valid_scores.items() if k != gen] if gen in ("claude", "codex", "gemini") else list(valid_scores.values())
    peer_mean = round(sum(peer_vals) / len(peer_vals), 2) if peer_vals else None
    self_bias_delta = round(self_score - peer_mean, 2) if (self_score is not None and peer_mean is not None) else None

    summary = {
        "candidate_label": args.candidate_label,
        "kind": args.kind,
        "generator_agent": args.generator,
        "auto_score": auto["auto_score"],
        "judge_scores": valid_scores,
        "judge_all3_mean": all3_mean,
        "judge_peer_mean": peer_mean,
        "self_score": self_score,
        "self_bias_delta": self_bias_delta,
        "total_all3": round(auto["auto_score"] + all3_mean, 2) if all3_mean is not None else auto["auto_score"],
        "total_peer": round(auto["auto_score"] + peer_mean, 2) if peer_mean is not None else auto["auto_score"],
        "auto_high_issues": sum(1 for i in auto["issues"] if i.get("severity") == "High"),
        "preview_images": images,
    }
    Path(os.path.join(eval_dir, "summary.json")).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
