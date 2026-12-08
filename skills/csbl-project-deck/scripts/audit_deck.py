#!/usr/bin/env python3
"""
CSBL Navy Report Deck Automated Quality Auditor
===============================================
Checks every slide against CSBL Navy Master + Korean writing style gates:
  - D1: Minimum font size (>= 10.5 pt everywhere)
  - D2: Strict slide bounds (0..13.333 x 0..7.500 in)
  - D3: Actual font-width overflow & 1-line title / head-message wrap check
  - D5: Head-message presence, length (<= 62 chars), and 개조식 ending
  - D6: Footer & page number presence on body slides
  - D7: Strict 20-color Navy Master palette compliance
  - D8: Single consistent font family + <a:ea> Korean font tags
  - D9: CSBL style lint (banned AI clichés, em-dash in prose, double punctuation)
  - D10: Keynote safety (no notes_slide XML)
"""
from __future__ import annotations

import math
import os
import re
import sys

from PIL import ImageFont
from pptx import Presentation

EMU_PER_IN = 914400
PT_PER_IN = 72.0

NAVY_PALETTE = {
    "0B2A5B", "0F3168", "143B7A", "1E4FA3", "1A5FD0", "4A86D8",
    "E9EFF8", "F5F8FC", "DCE8FA", "EEF1F5", "C9D3E3", "A8B3C2",
    "FBFCFE", "FFFFFF", "1F2937", "5B6676", "F7F9FC", "C9D6EC",
    "7FA8E8", "3C5A94",
}

BANNED_CLICHES = [
    "혁신적", "획기적", "패러다임 전환", "극대화", "시너지",
    "선도적", "압도적", "유기적 협력", "다각적",
]

FONT_PATHS = {
    ("NanumSquare_ac", False): os.path.expanduser("~/Library/Fonts/NanumSquare_acR.ttf"),
    ("NanumSquare_ac", True):  os.path.expanduser("~/Library/Fonts/NanumSquare_acB.ttf"),
}


def _load_pil_font(font_name: str, bold: bool, pt: float):
    px = max(8, int(round(pt * 2.0)))  # measure at 144 dpi (2 px per pt)
    p = FONT_PATHS.get((font_name, bold))
    if p and os.path.exists(p):
        return ImageFont.truetype(p, px)
    return None


def measure_text_in(text: str, font_name: str, bold: bool, pt: float) -> float:
    f = _load_pil_font(font_name, bold, pt)
    if f is not None:
        bbox = f.getbbox(text)
        w_px = (bbox[2] - bbox[0]) if bbox else 0
        return w_px / 144.0
    # Fallback heuristic
    w_pt = sum((1.0 if ord(c) > 127 else 0.56) * pt for c in text)
    return w_pt / PT_PER_IN


def audit_pptx(pptx_path: str) -> tuple[int, list[str]]:
    prs = Presentation(pptx_path)
    sw, sh = prs.slide_width, prs.slide_height
    issues: list[str] = []
    high_cnt = 0

    def add(slide_i: int, sev: str, code: str, msg: str):
        nonlocal high_cnt
        if sev == "HIGH":
            high_cnt += 1
        issues.append(f"[S{slide_i:02d}] [{sev:4s}] {code}: {msg}")

    for idx, slide in enumerate(prs.slides, 1):
        # D10: Keynote safety (no notes slide)
        if slide.has_notes_slide:
            add(idx, "HIGH", "D10", "notes_slide present (Keynote hang risk)")

        # Detect slide type
        is_cover = (idx == 1)
        bg_hex = None
        try:
            if slide.background.fill.type == 1:
                bg_hex = str(slide.background.fill.fore_color.rgb)
        except Exception:
            pass
        is_divider = (not is_cover and bg_hex == "0B2A5B")

        all_runs = []
        font_families = set()
        off_colors = set()

        for shp in slide.shapes:
            # D2: bounds
            x0, y0 = shp.left or 0, shp.top or 0
            x1, y1 = x0 + (shp.width or 0), y0 + (shp.height or 0)
            if x0 < -5000 or y0 < -5000 or x1 > sw + 5000 or y1 > sh + 5000:
                add(idx, "HIGH", "D2", f"Shape '{shp.name}' outside slide bounds")

            # D7: shape fill color
            try:
                if shp.fill.type == 1:
                    c = str(shp.fill.fore_color.rgb)
                    if c not in NAVY_PALETTE:
                        off_colors.add(c)
            except Exception:
                pass

            # Text frames
            if shp.has_text_frame and shp.text_frame.text.strip():
                tf = shp.text_frame
                box_w_in = (shp.width - (tf.margin_left or 0) - (tf.margin_right or 0)) / EMU_PER_IN
                box_h_in = (shp.height - (tf.margin_top or 0) - (tf.margin_bottom or 0)) / EMU_PER_IN
                need_h_in = 0.0

                for p in tf.paragraphs:
                    runs = [r for r in p.runs if r.text]
                    if not runs:
                        continue
                    max_pt = 0.0
                    para_w_in = 0.0
                    for r in runs:
                        all_runs.append((shp, p, r))
                        pt = r.font.size.pt if r.font.size else 14.0
                        max_pt = max(max_pt, pt)
                        fname = r.font.name or "NanumSquare_ac"
                        font_families.add(fname)
                        rpr = r._r.find("{http://schemas.openxmlformats.org/drawingml/2006/main}rPr")
                        if rpr is not None:
                            ea = rpr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}ea")
                            if ea is not None and ea.get("typeface"):
                                font_families.add(ea.get("typeface"))
                        if pt < 10.5 - 1e-6:
                            add(idx, "HIGH", "D1", f"Font {pt}pt < 10.5pt: '{r.text[:25]}'")
                        try:
                            c = str(r.font.color.rgb)
                            if c not in NAVY_PALETTE:
                                off_colors.add(c)
                        except Exception:
                            pass
                        para_w_in += measure_text_in(r.text, fname, bool(r.font.bold), pt)

                    lines_est = max(1, math.ceil(para_w_in / max(box_w_in, 0.1) - 1e-6)) if tf.word_wrap is not False else 1
                    ls = p.line_spacing if isinstance(p.line_spacing, float) else 1.25
                    sa_pt = (p.space_after.pt if p.space_after else 0.0)
                    need_h_in += (lines_est * max_pt * ls + sa_pt) / PT_PER_IN

                    # Head-message or slide-title single-line wrap check
                    top_in = (shp.top or 0) / EMU_PER_IN
                    if not is_cover and not is_divider and len(tf.paragraphs) == 1 and max_pt >= 14.0 and top_in < 1.55:
                        if para_w_in > box_w_in * 0.99:
                            add(idx, "HIGH", "D3",
                                f"Title/Head-msg wraps ({para_w_in:.2f}in > {box_w_in:.2f}in): '{p.text[:35]}'")

                if need_h_in > box_h_in + 0.10 and box_h_in > 0:
                    add(idx, "MED", "D3",
                        f"Box height tight ({need_h_in:.2f}in > {box_h_in:.2f}in): '{tf.text[:30]}'")

                # D9: style lint on prose
                full_txt = tf.text
                for cl in BANNED_CLICHES:
                    if cl in full_txt:
                        add(idx, "HIGH", "D9", f"Banned AI cliché '{cl}' found")
                if ",," in full_txt:
                    add(idx, "HIGH", "D9", f"Double comma typo found: '{full_txt[:40]}'")
                if "—" in full_txt:
                    add(idx, "MED", "D9", f"Em-dash '—' in prose: '{full_txt[:40]}'")

            # Tables
            if shp.has_table:
                tbl = shp.table
                for row in tbl.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                if not r.text.strip():
                                    continue
                                pt = r.font.size.pt if r.font.size else 12.0
                                if pt < 10.5 - 1e-6:
                                    add(idx, "HIGH", "D1", f"Table font {pt}pt < 10.5pt: '{r.text[:20]}'")
                                if r.font.name:
                                    font_families.add(r.font.name)
                                try:
                                    c = str(r.font.color.rgb)
                                    if c not in NAVY_PALETTE:
                                        off_colors.add(c)
                                except Exception:
                                    pass

        # D5 & D6 on body slides (not cover, not divider, not TOC)
        is_toc = any(
            (shp.top or 0) / EMU_PER_IN < 0.7 and "목차" in r.text
            for shp, _, r in all_runs
        )
        if not is_cover and not is_divider and not is_toc:
            hm_runs = [
                r for shp, _, r in all_runs
                if r.font.bold and r.font.size and abs(r.font.size.pt - 14.0) < 0.1
                and 0.90 <= (shp.top or 0) / EMU_PER_IN <= 1.50
            ]
            if not hm_runs:
                add(idx, "HIGH", "D5", "Missing 14pt bold head-message")
            else:
                hm = "".join(r.text for r in hm_runs).strip()
                if not re.search(r"(임|함|음|됨|중|필요|시급)$", hm):
                    add(idx, "MED", "D5", f"Head-message not 개조식: '...{hm[-14:]}'")
                if len(hm) > 62:
                    add(idx, "MED", "D5", f"Head-message too long ({len(hm)} > 62 chars): '{hm}'")

            # Footer + page number
            has_footer = any((shp.top or 0) / EMU_PER_IN > 6.60 and len(r.text.strip()) > 6
                             for shp, _, r in all_runs)
            has_pg = any((shp.top or 0) / EMU_PER_IN > 6.60 and re.fullmatch(r"\d{1,3}", r.text.strip())
                         for shp, _, r in all_runs)
            if not has_footer:
                add(idx, "HIGH", "D6", "Missing footer text")
            if not has_pg:
                add(idx, "HIGH", "D6", "Missing page number")

        if off_colors:
            add(idx, "HIGH", "D7", f"Off-palette colors: {sorted(off_colors)}")
        if len(font_families) > 1:
            add(idx, "MED", "D8", f"Multiple font families: {sorted(font_families)}")

    return high_cnt, issues


def main():
    if len(sys.argv) < 2:
        print("Usage: audit_deck.py <deck.pptx>", file=sys.stderr)
        sys.exit(1)
    high_cnt, issues = audit_pptx(sys.argv[1])
    prs = Presentation(sys.argv[1])
    print(f"=== CSBL Navy Deck Audit: {os.path.basename(sys.argv[1])} ({len(prs.slides)} slides) ===")
    print(f"HIGH issues: {high_cnt} | Total findings: {len(issues)}")
    for line in issues:
        print(" ", line)
    sys.exit(0 if high_cnt == 0 else 2)


if __name__ == "__main__":
    main()
