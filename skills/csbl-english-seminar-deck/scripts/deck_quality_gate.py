#!/usr/bin/env python3
"""
CSBL Unified Presentation QA Scoring Gate v2.0 (100-Point Rubric, >= 95.0 PASS)
===============================================================================
Shared multi-checklist auditor and scorer for BOTH:
  - English Academic Seminar decks (`--lang en`, Arial, 111-paper `style_rules.py` SSOT)
  - Korean National Project / Report decks (`--lang ko`, NanumSquare_ac, `csbl-korean-writing-style`)

Scoring Rubric (100.0 pts total):
  Axis 1. Design, Layout, Slide Master & Human Editability (30.0 pts)
    - D1 (5.0): Slide Master chrome, live <a:fld type='slidenum'>, named layouts, theme font
    - D2 (5.0): Native OOXML Title Placeholders (<p:ph type='title'|'ctrTitle' hasCustomPrompt='1'>)
    - D3 (4.0): Strict slide bounds (13.333 x 7.500 in) & font-size floor (>= 10 pt tables, >= 9.5 pt min)
    - D4 (5.0): Exact font-metric overflow check (PIL.ImageFont on Arial / NanumSquare_ac)
    - D5 (4.0): Strict token palette compliance & single font-family consistency
    - D6 (2.0): Keynote safety (no notes_slide XML) & zero drop-shadows
    - D7 (5.0): Human Editability — flat single-object design (<= 14 shapes/slide, ZERO stacked
                text-on-rect decorative layers, ZERO loose accent slivers on slides)

  Axis 2. Language & Academic Writing Style (25.0 pts)
    - [EN] L1 (6.0) punctuation (em-dash/semicolon/,,); L2 (7.0) 111-paper banned AI/informal diction
           & prose 'versus'; L3 (5.0) inanimate 's & telegraphic slips; L4 (4.0) zero Hangul &
           italicized Latin terms (in vivo/in vitro/in silico); L5 (3.0) assertion-title conciseness
    - [KO] L1 (6.0) anti-AI-slop clichés & em-dash; L2 (7.0) 개조식 ending consistency;
           L3 (5.0) translationese check; L4 (4.0) typo & missing-glyph U+2212 check; L5 (3.0) title conciseness

  Axis 3. Content Integrity & Factual Fidelity (25.0 pts)
    - C1 (10.0): Source numerical fidelity (--orig exact significant-number match)
    - C2 (5.0): Complete presentation narrative arc (Cover, Outline, Sections, Summary, Ack, Thank You)
    - C3 (5.0): Explicit methodological caveats / limitations / validation rigor
    - C4 (5.0): Figure aspect-ratio integrity (<=3.5% distortion), resolution, native PPTX tables only

  Axis 4. Visual Rendering & Polish (20.0 pts)
    - V1 (5.0): PDF font embedding verification (pdffonts, zero unexpected fallback fonts)
    - V2 (4.5): Rendered PNG edge-clipping & margin safety pixel scan
    - V3 (4.5): Whitespace / ink-density balance across rendered slides
    - V4 (6.0): Visual PNG inspection sign-off (--visual-checked; mathematically required for >=95 PASS)

PASS Gate (STRICT):
  - Total score >= 95.0 / 100.0
  - Every axis >= 85.0% of its maximum score
  - Zero HIGH-severity defects
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lxml import etree
from PIL import Image, ImageFont
from pptx import Presentation

# ── Dynamically Resolve CSBL 111-Paper Style Rules SSOT (Zero Hardcoded Paths) ─
def _load_style_rules():
    candidates = [
        Path(__file__).resolve().parents[2] / "csbl-academic-paper-style-editor" / "scripts",
        Path.home() / ".gemini" / "config" / "skills" / "csbl-academic-paper-style-editor" / "scripts",
        Path.home() / ".claude" / "skills" / "csbl-academic-paper-style-editor" / "scripts",
        Path.home() / ".agents" / "skills" / "csbl-academic-paper-style-editor" / "scripts",
    ]
    for cdir in candidates:
        try:
            has_file = (cdir / "style_rules.py").is_file()
        except OSError:
            has_file = False
        if has_file:
            sys.path.insert(0, str(cdir))
            import style_rules  # type: ignore
            return (
                style_rules.BANNED_AI_RE,
                style_rules.PROSE_VERSUS_RE,
                style_rules.SEMICOLON_CLAUSE_RE,
                style_rules.find_inanimate_possessives,
                style_rules.find_telegraphic_slips,
            )
    banned = re.compile(
        r"\b(?:attained|surpassed|lowered|benchmarked|conferred|underscored|precluded|"
        r"amortiz\w*|indispensable|albeit|delve[sd]?|tapestry|paramount|holistic|"
        r"multifaceted|leverag(?:e[sd]?|ing)|merit(?:s)?\s+consideration|depressed|"
        r"pinpoint(?:ed|ing|s)?|trail(?:ed|ing|s)?|roughly|outpac(?:e[sd]?|ing)|"
        r"bolster(?:ed|ing|s)?|showcas(?:e[sd]?|ing)|paradigm)\b"
        r"|\b(?:Critically|Nevertheless),",
        re.I,
    )
    versus = re.compile(r"(?<!-)\bversus\b(?!-)", re.I)
    semi = re.compile(r";\s+(?:however|therefore|thus|whereas|although|while)\b", re.I)
    inanim_re = re.compile(
        r"\b(?:model|study|dataset|method|framework|paper|algorithm|system|compound|drug|"
        r"encoder|network|assay|cohort|site|experiment|analysis|result|figure|table)['’]s\b",
        re.I,
    )
    tele_re = re.compile(r"(?<!\w)~\s*\d|\bvs\.(?!\w)|\bvs\s+\w", re.I)

    def _fb_inanim(text: str):
        return [{"token": m.group(0), "advice": "Rewrite inanimate possessive using 'of the ...'"} for m in inanim_re.finditer(text)]

    def _fb_tele(text: str, hard_only: bool = False):
        return [{"token": m.group(0), "hard": True, "advice": "Avoid telegraphic '~N' or 'vs' in prose"} for m in tele_re.finditer(text)]

    return banned, versus, semi, _fb_inanim, _fb_tele


BANNED_AI_RE, PROSE_VERSUS_RE, SEMICOLON_CLAUSE_RE, find_inanimate_possessives, find_telegraphic_slips = _load_style_rules()

EMU_PER_IN = 914400
PT_PER_IN = 72.0

PALETTE_EN = {
    "13294B", "0072B2", "8EC5FC", "009E73", "EEF8F5", "B45309", "FDF6EE",
    "1B2430", "5A6776", "D5DEE6", "E5EBF1", "F5F8FC", "E6F1FA", "FFFFFF",
}
PALETTE_KO = {
    "0B2A5B", "0F3168", "143B7A", "1E4FA3", "1A5FD0", "4A86D8",
    "E9EFF8", "F5F8FC", "DCE8FA", "EEF1F5", "C9D3E3", "A8B3C2",
    "FBFCFE", "FFFFFF", "1F2937", "5B6676", "F7F9FC", "C9D6EC",
    "7FA8E8", "3C5A94",
    "13294B", "0072B2", "009E73", "B45309", "0F766E",
}

ARIAL_PATHS = {
    (False, False): "/System/Library/Fonts/Supplemental/Arial.ttf",
    (True, False): "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    (False, True): "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
    (True, True): "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf",
}
_USER_FONTS = Path.home() / "Library" / "Fonts"
NANUM_PATHS = {
    (False, False): str(_USER_FONTS / "NanumSquare_acR.ttf"),
    (True, False): str(_USER_FONTS / "NanumSquare_acB.ttf"),
    (False, True): str(_USER_FONTS / "NanumSquare_acR.ttf"),
    (True, True): str(_USER_FONTS / "NanumSquare_acEB.ttf"),
}

HANGUL_RE = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")
LATIN_BIO_RE = re.compile(r"\b(?:in\s+vivo|in\s+vitro|in\s+silico)\b", re.I)
KO_AI_SLOP_RE = re.compile(
    r"(?:혁신적(?:인|으로)?|획기적(?:인|으로)?|극대화(?:하|할|함)?|압도적(?:인|으로)?|"
    r"선도적(?:인|으로)?|패러다임\s*전환|유기적\s*협력|시너지\s*창출|다각적(?:인|으로)?|"
    r"전례\s*없는|글로벌\s*톱티어)"
)
KO_PROSE_END_RE = re.compile(r"(?:입니다|습니다|한다|된다|이다|했다|였다|있다|없다)\.\s*$")
KO_TRANS_RE = re.compile(r"(?:에\s*대해(?:서)?|에\s*대한|되어지[는고며]|가지고\s*있)")
ASCII_PIPE_TABLE_RE = re.compile(r"^\s*\|.+\|\s*$", re.M)


@dataclass
class Finding:
    slide: int  # 0 = Master/Deck-level
    severity: str  # HIGH, MED, LOW
    code: str
    message: str


@dataclass
class CheckResult:
    code: str
    label: str
    max_pts: float
    earned_pts: float
    note: str = ""


@dataclass
class AxisScore:
    name: str
    max_pts: float
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def earned_pts(self) -> float:
        return round(sum(c.earned_pts for c in self.checks), 2)

    @property
    def pct(self) -> float:
        return round((self.earned_pts / self.max_pts) * 100.0, 1) if self.max_pts else 0.0


def Inches_emu(val: float) -> int:
    return int(round(val * EMU_PER_IN))


def measure_text_in(text: str, bold: bool, italic: bool, pt: float, lang: str) -> float:
    table = ARIAL_PATHS if lang == "en" else NANUM_PATHS
    p = table.get((bold, italic), table[(False, False)])
    if os.path.exists(p):
        f = ImageFont.truetype(p, max(8, int(round(pt * 2.0))))
        bb = f.getbbox(text)
        return ((bb[2] - bb[0]) if bb else 0) / 144.0
    factor = 0.54 if lang == "en" else 0.88
    return (len(text) * pt * factor) / PT_PER_IN


def extract_all_text_and_numbers(pptx_path: str) -> tuple[str, set[str], bool]:
    prs = Presentation(pptx_path)
    chunks: list[str] = []
    for slide in prs.slides:
        for shp in slide.shapes:
            if shp.has_text_frame and shp.text_frame.text.strip():
                chunks.append(shp.text_frame.text)
            if shp.has_table:
                for row in shp.table.rows:
                    for cell in row.cells:
                        t = cell.text.strip()
                        if t:
                            chunks.append(t)
    joined = "\n".join(chunks)
    has_ko = bool(HANGUL_RE.search(joined))
    cleaned = re.sub(r"(?<!\d)(?:19|20)\d\d[.\-/]\d{1,2}[.\-/]\d{1,2}(?!\d)", "", joined)
    cleaned = re.sub(r"(?<!\d)(?:19|20)\d\d(?:년|(?![\d]))", "", cleaned)
    nums = set(re.findall(r"(?<![\d.])\d+(?:,\d+)*(?:\.\d+)?%?(?![\d])", cleaned))
    sig_nums = {
        n for n in nums
        if ("." in n or "%" in n or "," in n or (n.isdigit() and int(n) > 30))
    }
    return joined, sig_nums, has_ko


def detect_language(pptx_path: str) -> str:
    txt, _, _ = extract_all_text_and_numbers(pptx_path)
    ko_chars = len(HANGUL_RE.findall(txt))
    en_chars = len(re.findall(r"[A-Za-z]", txt))
    return "ko" if ko_chars > en_chars * 0.25 else "en"


def check_theme_font(prs: Presentation) -> str | None:
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for rel in prs.slide_master.part.rels.values():
        if "theme" in rel.reltype:
            root = etree.fromstring(rel.target_part.blob)
            lat = root.find(f".//{{{a_ns}}}fontScheme/{{{a_ns}}}majorFont/{{{a_ns}}}latin")
            if lat is not None:
                return lat.get("typeface")
    return None


def _overlap_ratio_inner(inner: tuple[int, int, int, int], outer: tuple[int, int, int, int]) -> float:
    """Fraction of `inner` box area contained inside `outer` box."""
    ix0, iy0, ix1, iy1 = inner
    ox0, oy0, ox1, oy1 = outer
    iw = max(0, ix1 - ix0)
    ih = max(0, iy1 - iy0)
    area = iw * ih
    if area <= 0:
        return 0.0
    dx = max(0, min(ix1, ox1) - max(ix0, ox0))
    dy = max(0, min(iy1, oy1) - max(iy0, oy0))
    return (dx * dy) / area


def score_deck(
    pptx_path: str,
    lang: str = "auto",
    orig_path: str | None = None,
    preview_dir: str | None = None,
    visual_checked: bool = False,
) -> dict[str, Any]:
    if lang == "auto":
        lang = detect_language(pptx_path)

    prs = Presentation(pptx_path)
    n_slides = len(prs.slides)
    sw, sh = prs.slide_width, prs.slide_height
    palette = PALETTE_EN if lang == "en" else PALETTE_KO
    expected_font = "Arial" if lang == "en" else "NanumSquare_ac"

    findings: list[Finding] = []

    def add(slide: int, sev: str, code: str, msg: str):
        findings.append(Finding(slide, sev, code, msg))

    # =========================================================================
    # AXIS 1: DESIGN, LAYOUT, SLIDE MASTER & HUMAN EDITABILITY (30.0 pts)
    # =========================================================================
    ax_design = AxisScore("Design, Slide Master & Editability", 30.0)

    # D1 (5.0): Slide Master, Auto Slide Number, Named Layouts, Theme Font
    d1 = 5.0
    sm_xml = prs.slide_master._element.xml
    has_slidenum = 'type="slidenum"' in sm_xml
    if not has_slidenum:
        add(0, "HIGH", "D1", "Slide Master missing live OOXML <a:fld type='slidenum'> automatic page number")
        d1 -= 2.5
    layout_map = {lay.name: lay for lay in prs.slide_layouts}
    if lang == "en":
        missing_lays = [r for r in ("Seminar_Cover", "Seminar_Content", "Seminar_Divider", "Seminar_Closing") if r not in layout_map]
        if missing_lays:
            add(0, "HIGH", "D1", f"Missing required English Seminar Slide Layouts: {missing_lays}")
            d1 -= 1.5
        for cname in ("Seminar_Cover", "Seminar_Closing"):
            if cname in layout_map and layout_map[cname]._element.get("showMasterSp") != "0":
                add(0, "HIGH", "D1", f"{cname} must set showMasterSp='0' to hide page number on Cover/Closing")
                d1 -= 0.75
        if "Seminar_Content" in layout_map:
            cxml = layout_map["Seminar_Content"]._element.xml
            if "ContentHeaderRule" not in cxml or "ContentFooterRule" not in cxml:
                add(0, "HIGH", "D1", "Seminar_Content layout missing shared header/footer hairline rules")
                d1 -= 1.0
    else:
        if "MasterFooterText" not in sm_xml and len(prs.slide_master.shapes) < 2:
            add(0, "MED", "D1", "Korean Slide Master lacks shared chrome/footer shapes")
            d1 -= 1.5
    theme_font = check_theme_font(prs)
    if theme_font and theme_font.lower() == "calibri":
        add(0, "LOW", "D1", f"Theme fontScheme still uses Office default 'Calibri' instead of '{expected_font}'")
        d1 -= 0.5
    ax_design.checks.append(CheckResult("D1", "Slide Master, Auto SlideNum & Named Layouts", 5.0, max(0.0, round(d1, 2)),
                                        f"slidenum={'OK' if has_slidenum else 'MISSING'}, themeFont={theme_font}"))

    # D2 (5.0): Native Title Placeholders across layouts & slides
    d2 = 5.0
    slides_with_title_ph = sum(1 for sl in prs.slides if sl.shapes.title is not None)
    ph_ratio = slides_with_title_ph / max(1, n_slides)
    layouts_with_custom_prompt = sum(1 for lay in prs.slide_layouts if 'hasCustomPrompt="1"' in lay._element.xml)
    if slides_with_title_ph == 0:
        add(0, "HIGH", "D2", f"0/{n_slides} slides use native Slide Master Title Placeholders (<p:ph type='title'|'ctrTitle'>)")
        d2 = 0.0
    elif ph_ratio < 0.90:
        add(0, "MED", "D2", f"Only {slides_with_title_ph}/{n_slides} slides use native Title Placeholders")
        d2 = round(5.0 * ph_ratio, 2)
    if layouts_with_custom_prompt == 0 and slides_with_title_ph > 0:
        add(0, "LOW", "D2", "Layout placeholders lack hasCustomPrompt='1' attribute")
        d2 = max(0.0, round(d2 - 0.5, 2))
    ax_design.checks.append(CheckResult("D2", "Native Title Placeholders (Auto-Prompt on Delete)", 5.0, d2,
                                        f"{slides_with_title_ph}/{n_slides} slides active, {layouts_with_custom_prompt} layouts w/ custom prompt"))

    # Per-slide pass for D3–D7, Language, and Content
    oob_cnt = 0
    small_font_cnt = 0
    tight_box_cnt = 0
    severe_overflow_cnt = 0
    off_palette_slides = 0
    multi_font_slides = 0
    notes_slide_cnt = 0
    shadow_slides = 0
    all_font_fams: set[str] = set()

    # D7 Editability counters
    stacked_slides = 0
    stacked_pairs_total = 0
    sliver_slides = 0
    bloated_med_slides = 0
    bloated_high_slides = 0
    shape_counts: list[int] = []

    # Language counters
    l_emdash = l_semi = l_double_comma = l_banned_ai = l_versus = 0
    l_inanimate = l_tele_hard = l_tele_soft = l_hangul_leak = l_latin_roman = l_title_long = 0
    ko_slop = ko_prose_end = ko_trans = ko_u2212 = ko_title_long = 0

    # Content counters
    ascii_pipe_cnt = fig_distort_cnt = fig_lowres_cnt = fig_total_cnt = 0

    def inspect_text_lang(si: int, txt: str, is_kicker: bool = False, is_title: bool = False):
        nonlocal l_emdash, l_semi, l_double_comma, l_banned_ai, l_versus
        nonlocal l_inanimate, l_tele_hard, l_tele_soft, l_hangul_leak, l_title_long
        nonlocal ko_slop, ko_prose_end, ko_trans, ko_u2212, ko_title_long, ascii_pipe_cnt
        if not txt.strip():
            return
        if ASCII_PIPE_TABLE_RE.search(txt):
            ascii_pipe_cnt += 1
            add(si, "HIGH", "C4", f"ASCII pipe table detected in textbox (use native PPTX table): '{txt[:40]}'")
        if ",," in txt:
            l_double_comma += 1
            add(si, "HIGH", "L1", f"Double comma typo ',,': '{txt[:45]}'")
        if "—" in txt:
            l_emdash += 1
            add(si, "HIGH", "L1", f"Em-dash '—' found: '{txt[:45]}'")

        if lang == "en":
            for m in BANNED_AI_RE.finditer(txt):
                l_banned_ai += 1
                add(si, "HIGH", "L2", f"Banned AI/informal diction '{m.group(0)}': '{txt[:45]}'")
            if re.search(r"\bparadigm\b", txt, re.I):
                l_banned_ai += 1
                add(si, "HIGH", "L2", f"Banned cliché 'paradigm': '{txt[:45]}'")
            for m in PROSE_VERSUS_RE.finditer(txt):
                l_versus += 1
                add(si, "HIGH", "L2", f"Prose 'versus' (use 'compared with'): '{txt[:45]}'")
            for m in SEMICOLON_CLAUSE_RE.finditer(txt):
                l_semi += 1
                add(si, "MED", "L1", f"Clause-splicing semicolon '{m.group(0)}': '{txt[:45]}'")
            for hit in find_inanimate_possessives(txt):
                l_inanimate += 1
                add(si, "HIGH", "L3", f"Inanimate possessive '{hit['token']}': {hit['advice']}")
            for hit in find_telegraphic_slips(txt):
                if hit.get("hard"):
                    l_tele_hard += 1
                    add(si, "HIGH", "L3", f"Telegraphic slip '{hit['token']}': {hit['advice']}")
                else:
                    l_tele_soft += 1
                    add(si, "MED", "L3", f"Soft telegraphic slip '{hit['token']}': {hit['advice']}")
            if HANGUL_RE.search(txt):
                l_hangul_leak += 1
                add(si, "HIGH", "L4", f"Leaked Korean text in English deck: '{txt[:45]}'")
            if is_title and si not in (1, n_slides):
                t_clean = txt.strip()
                if len(t_clean) > 120 or t_clean.endswith("."):
                    l_title_long += 1
                    add(si, "LOW", "L5", f"Headline length/punctuation slip ({len(t_clean)} chars): '{t_clean[:50]}'")
        else:
            for m in KO_AI_SLOP_RE.finditer(txt):
                ko_slop += 1
                add(si, "HIGH", "L1", f"Korean AI-slop cliché '{m.group(0)}': '{txt[:45]}'")
            if "\u2212" in txt:
                ko_u2212 += 1
                add(si, "HIGH", "L4", f"Missing-glyph Unicode minus U+2212 in NanumSquare_ac deck: '{txt[:40]}'")
            if not is_title and not is_kicker:
                for line in txt.splitlines():
                    ln = line.strip()
                    if len(ln) > 14 and KO_PROSE_END_RE.search(ln):
                        ko_prose_end += 1
                        add(si, "MED", "L2", f"Prose ending (~다./~습니다.) in 개조식 slide body: '{ln[:45]}'")
            for m in KO_TRANS_RE.finditer(txt):
                ko_trans += 1
                add(si, "LOW", "L3", f"Translationese phrasing '{m.group(0)}': '{txt[:45]}'")
            if is_title and si not in (1, n_slides):
                if len(txt.strip()) > 72:
                    ko_title_long += 1
                    add(si, "LOW", "L5", f"Korean title > 72 chars ({len(txt.strip())}): '{txt.strip()[:45]}'")

    for idx, slide in enumerate(prs.slides, 1):
        if slide.has_notes_slide:
            notes_slide_cnt += 1
            add(idx, "HIGH", "D6", "notes_slide XML present (Keynote hang risk)")

        n_shp = len(slide.shapes)
        shape_counts.append(n_shp)
        if n_shp > 22:
            bloated_high_slides += 1
            add(idx, "HIGH", "D7", f"Severe object bloat ({n_shp} shapes > 22) — hard to edit in PowerPoint")
        elif n_shp > 14:
            bloated_med_slides += 1
            add(idx, "MED", "D7", f"High object count ({n_shp} shapes > 14) — consolidate cards/tables for easier editing")

        slide_fams: set[str] = set()
        off_cols: set[str] = set()
        has_shadow = False

        # Collect boxes for D7 stacking & sliver audit
        empty_bg_rects: list[tuple[int, int, int, int, str]] = []
        text_boxes: list[tuple[int, int, int, int, str]] = []
        slide_slivers = 0

        for shp in slide.shapes:
            x0, y0 = shp.left or 0, shp.top or 0
            w_e, h_e = shp.width or 0, shp.height or 0
            x1, y1 = x0 + w_e, y0 + h_e
            if x0 < -5000 or y0 < -5000 or x1 > sw + 5000 or y1 > sh + 5000:
                oob_cnt += 1
                add(idx, "HIGH", "D3", f"Shape '{shp.name}' outside slide bounds")

            sxml = shp._element.xml
            if "outerShdw" in sxml or ('effectRef idx="' in sxml and 'effectRef idx="0"' not in sxml):
                has_shadow = True

            try:
                if shp.fill.type == 1:
                    c = str(shp.fill.fore_color.rgb)
                    if c not in palette:
                        off_cols.add(c)
            except Exception:
                pass

            # Classify empty decorative rectangles vs slivers for D7
            has_txt = shp.has_text_frame and bool(shp.text_frame.text.strip())
            if shp.shape_type == 1 and not has_txt:  # AUTO_SHAPE with no text
                is_arrow = ('prst="rightArrow"' in sxml or 'prst="leftArrow"' in sxml or 'prst="downArrow"' in sxml)
                if not is_arrow:
                    w_in, h_in = w_e / EMU_PER_IN, h_e / EMU_PER_IN
                    if min(w_in, h_in) < 0.08 and max(w_in, h_in) >= 0.15:
                        slide_slivers += 1
                    elif w_in >= 0.5 and h_in >= 0.3:
                        empty_bg_rects.append((x0, y0, x1, y1, shp.name))

            if has_txt:
                text_boxes.append((x0, y0, x1, y1, shp.name))

            # Picture aspect-ratio & resolution check (C4)
            if shp.shape_type == 13:  # PICTURE
                fig_total_cnt += 1
                try:
                    im = Image.open(io.BytesIO(shp.image.blob))
                    iw, ih = im.size
                    nat_ratio = iw / max(1, ih)
                    disp_ratio = w_e / max(1, h_e)
                    if "srcRect" not in sxml:
                        err = abs(disp_ratio / nat_ratio - 1.0)
                        if err > 0.035:
                            fig_distort_cnt += 1
                            add(idx, "HIGH", "C4", f"Figure aspect distortion {err*100:.1f}% (native {nat_ratio:.2f} vs disp {disp_ratio:.2f})")
                    if min(iw, ih) < 200 and w_e > Inches_emu(3.0):
                        fig_lowres_cnt += 1
                        add(idx, "LOW", "C4", f"Low-resolution large figure ({iw}x{ih}px)")
                except Exception:
                    pass

            # Text frame checks
            if has_txt:
                tf = shp.text_frame
                is_title = (slide.shapes.title is not None and shp._element is slide.shapes.title._element)
                is_kicker = (shp.top is not None and (shp.top / EMU_PER_IN) < 0.48 and tf.text.strip().isupper())
                inspect_text_lang(idx, tf.text, is_kicker=is_kicker, is_title=is_title)

                if lang == "en" and not is_kicker and not tf.text.strip().isupper():
                    for p in tf.paragraphs:
                        for r in p.runs:
                            if r.text and not r.font.italic and LATIN_BIO_RE.search(r.text):
                                if not r.text.isupper():
                                    l_latin_roman += 1
                                    add(idx, "MED", "L4", f"Unitalicized Latin term in run: '{r.text[:45]}'")

                box_w = (w_e - (tf.margin_left or 0) - (tf.margin_right or 0)) / EMU_PER_IN
                box_h = (h_e - (tf.margin_top or 0) - (tf.margin_bottom or 0)) / EMU_PER_IN
                need_h = 0.0
                for p in tf.paragraphs:
                    runs = [r for r in p.runs if r.text]
                    if not runs:
                        continue
                    max_pt = 0.0
                    pw = 0.0
                    for r in runs:
                        pt = r.font.size.pt if r.font.size else 13.0
                        max_pt = max(max_pt, pt)
                        if pt < 9.45:
                            small_font_cnt += 1
                            add(idx, "HIGH", "D3", f"Font {pt}pt < 9.5pt: '{r.text[:25]}'")
                        if r.font.name:
                            slide_fams.add(r.font.name)
                            all_font_fams.add(r.font.name)
                        try:
                            c = str(r.font.color.rgb)
                            if c not in palette:
                                off_cols.add(c)
                        except Exception:
                            pass
                        pw += measure_text_in(r.text, bool(r.font.bold), bool(r.font.italic), pt, lang)
                    lines_est = max(1, math.ceil((pw * 1.05) / max(box_w, 0.1) - 1e-6)) if tf.word_wrap is not False else 1
                    ls = p.line_spacing if isinstance(p.line_spacing, float) else 1.25
                    sa = p.space_after.pt if p.space_after else 0.0
                    need_h += (lines_est * max_pt * ls + sa) / PT_PER_IN
                if box_h > 0 and need_h > box_h + 0.35:
                    severe_overflow_cnt += 1
                    add(idx, "HIGH", "D4", f"Severe vertical overflow ({need_h:.2f}in > {box_h:.2f}in): '{tf.text[:38]}'")
                elif box_h > 0 and need_h > box_h + 0.12:
                    tight_box_cnt += 1
                    add(idx, "MED", "D4", f"Box height tight ({need_h:.2f}in > {box_h:.2f}in): '{tf.text[:38]}'")

            # Table checks
            if shp.has_table:
                for row in shp.table.rows:
                    for cell in row.cells:
                        txt = cell.text.strip()
                        if txt:
                            inspect_text_lang(idx, txt)
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                if not r.text.strip():
                                    continue
                                pt = r.font.size.pt if r.font.size else 11.5
                                if pt < 9.95:
                                    small_font_cnt += 1
                                    add(idx, "HIGH", "D3", f"Table font {pt}pt < 10.0pt: '{r.text[:20]}'")
                                if r.font.name:
                                    slide_fams.add(r.font.name)
                                    all_font_fams.add(r.font.name)
                                try:
                                    c = str(r.font.color.rgb)
                                    if c not in palette:
                                        off_cols.add(c)
                                except Exception:
                                    pass

        # D7: Detect stacked text-on-rect layers on this slide
        slide_stacked = 0
        for tb_box in text_boxes:
            for bg_box in empty_bg_rects:
                if _overlap_ratio_inner(tb_box[:4], bg_box[:4]) >= 0.80:
                    slide_stacked += 1
                    break
        if slide_stacked > 0:
            stacked_slides += 1
            stacked_pairs_total += slide_stacked
            sev = "HIGH" if slide_stacked >= 3 else "MED"
            add(idx, sev, "D7", f"Stacked text-on-rect layers ({slide_stacked} textboxes overlaid on empty bg rects) — put text inside single filled shape")
        if slide_slivers > 0:
            sliver_slides += 1
            add(idx, "MED", "D7", f"{slide_slivers} loose decorative accent sliver(s) on slide — keep chrome on Slide Master/Layout or table borders")

        if off_cols:
            off_palette_slides += 1
            add(idx, "HIGH", "D5", f"Off-palette colors: {sorted(off_cols)}")
        if len(slide_fams) > 1:
            multi_font_slides += 1
            add(idx, "MED", "D5", f"Multiple font families on slide: {sorted(slide_fams)}")
        if has_shadow:
            shadow_slides += 1
            add(idx, "MED", "D6", "Drop-shadow or non-zero effectRef detected")

    d3 = max(0.0, round(4.0 - oob_cnt * 1.5 - small_font_cnt * 1.0, 2))
    d4 = max(0.0, round(5.0 - severe_overflow_cnt * 2.0 - tight_box_cnt * 0.75, 2))
    d5 = max(0.0, round(4.0 - off_palette_slides * 1.5 - multi_font_slides * 0.5 - (0.5 if len(all_font_fams) > 1 else 0.0), 2))
    d6 = max(0.0, round(2.0 - (2.0 if notes_slide_cnt else 0.0) - shadow_slides * 0.5, 2))
    d7 = max(0.0, round(
        5.0
        - stacked_slides * 1.0
        - sliver_slides * 0.5
        - bloated_high_slides * 1.5
        - bloated_med_slides * 0.5,
        2,
    ))
    max_shapes = max(shape_counts) if shape_counts else 0
    avg_shapes = round(sum(shape_counts) / max(1, len(shape_counts)), 1)

    ax_design.checks.extend([
        CheckResult("D3", "Slide Bounds & Typography Floor (>=10pt tables)", 4.0, d3,
                    f"oob={oob_cnt}, small_font={small_font_cnt}"),
        CheckResult("D4", "Exact Font-Metric Overflow Check", 5.0, d4,
                    f"severe={severe_overflow_cnt}, tight={tight_box_cnt}"),
        CheckResult("D5", "Token Palette & Single Font Family", 4.0, d5,
                    f"off_palette_slides={off_palette_slides}, fonts={sorted(all_font_fams)}"),
        CheckResult("D6", "Keynote Safety & Zero Drop-Shadows", 2.0, d6,
                    f"notes_slides={notes_slide_cnt}, shadow_slides={shadow_slides}"),
        CheckResult("D7", "Human Editability (Flat Objects, Zero Stacking)", 5.0, d7,
                    f"avg={avg_shapes}, max={max_shapes} shapes/slide, stacked_pairs={stacked_pairs_total}, slivers={sliver_slides}"),
    ])

    # =========================================================================
    # AXIS 2: LANGUAGE & ACADEMIC WRITING QUALITY (25.0 pts)
    # =========================================================================
    ax_lang = AxisScore(f"Language & Style ({'EN 111-Paper Standard' if lang == 'en' else 'KO CSBL Writing Standard'})", 25.0)
    if lang == "en":
        l1 = max(0.0, round(6.0 - l_emdash * 2.0 - l_double_comma * 2.0 - l_semi * 1.0, 2))
        l2 = max(0.0, round(7.0 - l_banned_ai * 2.0 - l_versus * 2.0, 2))
        l3 = max(0.0, round(5.0 - l_inanimate * 1.5 - l_tele_hard * 1.5 - l_tele_soft * 0.7, 2))
        l4 = max(0.0, round(4.0 - l_hangul_leak * 2.0 - l_latin_roman * 0.5, 2))
        l5 = max(0.0, round(3.0 - l_title_long * 0.5, 2))
        ax_lang.checks.extend([
            CheckResult("L1", "Punctuation Purity (Zero Em-Dash/Semicolon/,,)", 6.0, l1,
                        f"emdash={l_emdash}, semi={l_semi}, double_comma={l_double_comma}"),
            CheckResult("L2", "111-Paper Academic Diction & Anti-AI-Slop", 7.0, l2,
                        f"banned_ai={l_banned_ai}, prose_versus={l_versus}"),
            CheckResult("L3", "Scientific Grammar (No Inanimate 's / Telegraphic Slips)", 5.0, l3,
                        f"inanimate={l_inanimate}, tele_hard={l_tele_hard}, tele_soft={l_tele_soft}"),
            CheckResult("L4", "Language Purity (Zero Hangul) & Latin Italics", 4.0, l4,
                        f"hangul_leak={l_hangul_leak}, unitalicized_latin={l_latin_roman}"),
            CheckResult("L5", "Assertion-Headline Conciseness", 3.0, l5,
                        f"headline_slips={l_title_long}"),
        ])
    else:
        l1 = max(0.0, round(6.0 - ko_slop * 2.0 - l_emdash * 2.0, 2))
        l2 = max(0.0, round(7.0 - ko_prose_end * 0.7, 2))
        l3 = max(0.0, round(5.0 - ko_trans * 0.5, 2))
        l4 = max(0.0, round(4.0 - l_double_comma * 2.0 - ko_u2212 * 1.5, 2))
        l5 = max(0.0, round(3.0 - ko_title_long * 0.5, 2))
        ax_lang.checks.extend([
            CheckResult("L1", "Anti-AI-Slop Clichés & Punctuation", 6.0, l1,
                        f"ko_slop={ko_slop}, emdash={l_emdash}"),
            CheckResult("L2", "개조식 Nominalized Ending Consistency", 7.0, l2,
                        f"prose_ending_lines={ko_prose_end}"),
            CheckResult("L3", "Zero Translationese Phrasing", 5.0, l3,
                        f"translationese_hits={ko_trans}"),
            CheckResult("L4", "Typo & NanumSquare_ac Glyph Safety", 4.0, l4,
                        f"double_comma={l_double_comma}, u2212={ko_u2212}"),
            CheckResult("L5", "Headline Conciseness", 3.0, l5,
                        f"long_titles={ko_title_long}"),
        ])

    # =========================================================================
    # AXIS 3: CONTENT INTEGRITY & FACTUAL FIDELITY (25.0 pts)
    # =========================================================================
    ax_content = AxisScore("Content Integrity & Factual Fidelity", 25.0)
    full_text, new_nums, _ = extract_all_text_and_numbers(pptx_path)

    if orig_path and os.path.exists(orig_path):
        _, orig_nums, orig_has_ko = extract_all_text_and_numbers(orig_path)
        missing = sorted(orig_nums - new_nums)
        mode_lbl = ("Mode A (KO->EN)" if orig_has_ko else "Mode B (EN->EN)") if lang == "en" else "KO Source Sync"
        if missing:
            add(0, "HIGH", "C1", f"{len(missing)}/{len(orig_nums)} source numbers missing: {', '.join(missing[:10])}")
        c1 = max(0.0, round(10.0 - len(missing) * 2.5, 2))
        c1_note = f"{mode_lbl}: {len(orig_nums) - len(missing)}/{len(orig_nums)} exact match"
    else:
        c1 = 9.0 if len(new_nums) >= 5 else 7.0
        c1_note = f"Self-audit mode (--orig omitted; {len(new_nums)} quantitative tokens)"
    ax_content.checks.append(CheckResult("C1", "Source Numerical Fidelity (Zero Drift)", 10.0, c1, c1_note))

    c2 = 5.0
    lower_txt = full_text.lower()
    if lang == "en":
        arc_reqs = [
            ("Outline/Agenda", r"\b(?:outline|agenda|overview|roadmap)\b"),
            ("Summary/Take-Home", r"\b(?:take-home|summary|conclusions?)\b"),
            ("Acknowledgements", r"\backnowledgements?\b"),
            ("Thank You Closing", r"\bthank\s+you\b"),
        ]
    else:
        arc_reqs = [
            ("목차/개요", r"(?:목차|발표\s*개요|연구\s*개요|contents)"),
            ("핵심결과/성과", r"(?:성과|결과|검증|비교)"),
            ("결론/요약", r"(?:결론|요약|향후|계획|종합)"),
        ]
    missing_arc = [lbl for lbl, pat in arc_reqs if not re.search(pat, lower_txt)]
    for lbl in missing_arc:
        add(0, "MED", "C2", f"Missing expected narrative element: {lbl}")
        c2 -= 1.0
    ax_content.checks.append(CheckResult("C2", "Complete Presentation Narrative Arc", 5.0, max(0.0, c2),
                                         "Complete" if not missing_arc else f"Missing: {', '.join(missing_arc)}"))

    caveat_re = (
        r"\b(?:limitation|caveat|excluded|small-sample|held-out|sealed|unseen\s+scaffold|caution|confound)\b"
        if lang == "en"
        else r"(?:한계|주의|제외|소표본|외부\s*검증|보수적|해석\s*주의)"
    )
    caveat_hits = len(re.findall(caveat_re, lower_txt))
    c3 = 5.0 if caveat_hits >= 3 else (3.5 if caveat_hits >= 1 else 2.0)
    if caveat_hits < 1:
        add(0, "MED", "C3", "No explicit methodological caveats, exclusions, or limitation disclosures detected")
    ax_content.checks.append(CheckResult("C3", "Methodological Transparency & Caveats", 5.0, c3,
                                         f"{caveat_hits} explicit caveat/validation disclosures"))

    c4 = max(0.0, round(5.0 - fig_distort_cnt * 1.5 - ascii_pipe_cnt * 2.0 - fig_lowres_cnt * 0.5, 2))
    ax_content.checks.append(CheckResult("C4", "Figure Aspect Integrity & Native Tables", 5.0, c4,
                                         f"figures={fig_total_cnt}, distorted={fig_distort_cnt}, ascii_tables={ascii_pipe_cnt}"))

    # =========================================================================
    # AXIS 4: VISUAL RENDERING & POLISH (20.0 pts)
    # =========================================================================
    ax_visual = AxisScore("Visual Rendering & Inspection", 20.0)
    v1 = v2 = v3 = 0.0
    v4 = 6.0 if visual_checked else 0.0
    v1_note = v2_note = v3_note = "Preview dir not provided"
    v4_note = "Confirmed (--visual-checked)" if visual_checked else "PENDING visual PNG inspection (--visual-checked required for >=95 PASS)"

    if not visual_checked:
        add(0, "MED", "V4", "Visual inspection sign-off not set (--visual-checked required after reviewing rendered PNGs)")

    if preview_dir and os.path.isdir(preview_dir):
        pdfs = sorted(glob.glob(os.path.join(preview_dir, "*.pdf")))
        if pdfs:
            v1 = 5.0
            try:
                out = subprocess.check_output(["pdffonts", pdfs[0]], text=True, stderr=subprocess.STDOUT)
                font_names = []
                for ln in out.splitlines()[2:]:
                    parts = ln.split()
                    if parts:
                        raw_fn = parts[0]
                        clean_fn = raw_fn.split("+", 1)[1] if "+" in raw_fn else raw_fn
                        font_names.append(clean_fn)
                bad_fallbacks = [fn for fn in font_names if any(b in fn for b in ("DejaVu", "Liberation", "Carlito", "Calibri"))]
                has_expected = any(("Arial" in fn) if lang == "en" else ("Nanum" in fn) for fn in font_names)
                if not has_expected:
                    add(0, "HIGH", "V1", f"Expected font '{expected_font}' not embedded in PDF: {sorted(set(font_names))}")
                    v1 -= 3.0
                if bad_fallbacks:
                    add(0, "HIGH", "V1", f"Unexpected fallback fonts in rendered PDF: {sorted(set(bad_fallbacks))}")
                    v1 -= 2.0
                v1_note = f"Embedded PDF fonts: {', '.join(sorted(set(font_names)))}"
            except Exception as e:
                v1 = 2.5
                v1_note = f"pdffonts error: {e}"
                add(0, "MED", "V1", f"Could not run pdffonts: {e}")
        else:
            add(0, "MED", "V1", f"No PDF found in preview dir '{preview_dir}'")

        pngs = sorted(glob.glob(os.path.join(preview_dir, "slide-*.png")))
        if pngs:
            v2 = 4.5
            v3 = 4.5
            edge_issues = density_issues = 0
            ink_ratios: list[float] = []
            for p_idx, png in enumerate(pngs, 1):
                im = Image.open(png).convert("RGB")
                W, H = im.size
                small = im.resize((W // 2, H // 2))
                sw_p, sh_p = small.size
                px = small.load()
                non_white = 0
                for yy in range(sh_p):
                    for xx in range(sw_p):
                        r, g, b = px[xx, yy]
                        if r < 245 or g < 245 or b < 245:
                            non_white += 1
                ink = non_white / max(1, sw_p * sh_p)
                ink_ratios.append(ink)

                bottom_ink = 0
                x_start = int(sw_p * 0.06)
                x_end = int(sw_p * 0.88)
                for yy in range(sh_p - 4, sh_p):
                    for xx in range(x_start, x_end):
                        r, g, b = px[xx, yy]
                        if r < 235 or g < 235 or b < 235:
                            bottom_ink += 1
                if bottom_ink > (x_end - x_start) * 0.15:
                    edge_issues += 1
                    add(p_idx, "MED", "V2", f"Bottom-edge content near clip boundary ({os.path.basename(png)})")

                if ink > 0.62 and p_idx not in (1, len(pngs)):
                    density_issues += 1
                    add(p_idx, "LOW", "V3", f"High ink density ({ink*100:.1f}%) — check whitespace")
                elif ink < 0.015:
                    density_issues += 1
                    add(p_idx, "MED", "V3", f"Nearly empty slide ({ink*100:.1f}% ink)")

            v2 = max(0.0, round(4.5 - edge_issues * 0.75, 2))
            v3 = max(0.0, round(4.5 - density_issues * 0.5, 2))
            avg_ink = (sum(ink_ratios) / len(ink_ratios)) * 100.0
            v2_note = f"{len(pngs)} PNGs scanned, edge_issues={edge_issues}"
            v3_note = f"Mean ink={avg_ink:.1f}% (range {min(ink_ratios)*100:.1f}%–{max(ink_ratios)*100:.1f}%), outliers={density_issues}"
        else:
            add(0, "MED", "V2", f"No slide-*.png files found in preview dir '{preview_dir}'")
    else:
        add(0, "MED", "V1", "No --preview-dir supplied; render PPTX to PDF+PNG first to score Visual Axis")

    ax_visual.checks.extend([
        CheckResult("V1", "PDF Font Embedding (Zero Unintended Fallbacks)", 5.0, v1, v1_note),
        CheckResult("V2", "Rendered PNG Edge & Margin Safety Scan", 4.5, v2, v2_note),
        CheckResult("V3", "Whitespace & Visual Density Balance", 4.5, v3, v3_note),
        CheckResult("V4", "Visual PNG Inspection Sign-Off", 6.0, v4, v4_note),
    ])

    axes = [ax_design, ax_lang, ax_content, ax_visual]
    total_score = round(sum(a.earned_pts for a in axes), 2)
    high_cnt = sum(1 for f in findings if f.severity == "HIGH")
    med_cnt = sum(1 for f in findings if f.severity == "MED")
    low_cnt = sum(1 for f in findings if f.severity == "LOW")
    min_axis_pct = min(a.pct for a in axes)

    passed = (total_score >= 95.0) and (high_cnt == 0) and (min_axis_pct >= 85.0)

    return {
        "file": os.path.basename(pptx_path),
        "path": os.path.abspath(pptx_path),
        "slides": n_slides,
        "lang": lang,
        "total_score": total_score,
        "pass_threshold": 95.0,
        "min_axis_pct": min_axis_pct,
        "status": "PASS" if passed else "FAIL",
        "counts": {"HIGH": high_cnt, "MED": med_cnt, "LOW": low_cnt},
        "axes": [
            {
                "name": a.name,
                "earned": a.earned_pts,
                "max": a.max_pts,
                "pct": a.pct,
                "checks": [
                    {
                        "code": c.code,
                        "label": c.label,
                        "earned": c.earned_pts,
                        "max": c.max_pts,
                        "note": c.note,
                    }
                    for c in a.checks
                ],
            }
            for a in axes
        ],
        "findings": [
            {"slide": f.slide, "severity": f.severity, "code": f.code, "message": f.message}
            for f in findings
        ],
    }


def render_markdown(res: dict[str, Any]) -> str:
    lines = [
        f"# CSBL Presentation QA Scorecard — `{res['file']}`",
        "",
        f"- **Result**: **{res['status']}** (**{res['total_score']:.2f} / 100.00**, Pass Gate: `>= 95.0`, Every Axis `>= 85%`, `0 HIGH`)",
        f"- **Language Mode**: `{res['lang'].upper()}` | **Slides**: `{res['slides']}` | **Defects**: `HIGH={res['counts']['HIGH']}`, `MED={res['counts']['MED']}`, `LOW={res['counts']['LOW']}`",
        "",
        "## Axis Summary",
        "",
        "| Axis | Score | Max | % | Gate (>=85%) |",
        "| :--- | ---: | ---: | ---: | :---: |",
    ]
    for a in res["axes"]:
        g = "PASS" if a["pct"] >= 85.0 else "FAIL"
        lines.append(f"| {a['name']} | {a['earned']:.2f} | {a['max']:.1f} | {a['pct']:.1f}% | {g} |")
    lines.append(f"| **TOTAL** | **{res['total_score']:.2f}** | **100.0** | **{res['total_score']:.1f}%** | **{res['status']}** |")

    lines.extend(["", "## Detailed Checklist Breakdown", ""])
    for a in res["axes"]:
        lines.append(f"### {a['name']} ({a['earned']:.2f} / {a['max']:.1f})")
        lines.append("")
        lines.append("| Code | Checklist Item | Score | Max | Verification Evidence |")
        lines.append("| :---: | :--- | ---: | ---: | :--- |")
        for c in a["checks"]:
            lines.append(f"| `{c['code']}` | {c['label']} | {c['earned']:.2f} | {c['max']:.1f} | {c['note']} |")
        lines.append("")

    lines.append("## Findings")
    lines.append("")
    if res["findings"]:
        for f in res["findings"]:
            tag = "MST" if f["slide"] == 0 else f"S{f['slide']:02d}"
            lines.append(f"- `[{tag}]` **[{f['severity']}]** `{f['code']}`: {f['message']}")
    else:
        lines.append("- None (0 HIGH, 0 MED, 0 LOW).")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="CSBL Unified 100-Point Presentation QA Scoring Gate (>=95 PASS)")
    ap.add_argument("pptx", help="Target PPTX file to audit and score")
    ap.add_argument("--lang", choices=["auto", "en", "ko"], default="auto", help="Language rubric (default: auto)")
    ap.add_argument("--orig", default=None, help="Optional source PPTX for 100% numerical fidelity check")
    ap.add_argument("--preview-dir", default=None, help="Directory with rendered PDF and slide-*.png previews")
    ap.add_argument("--visual-checked", action="store_true", help="Confirm rendered PNGs have been visually inspected")
    ap.add_argument("--report-md", default=None, help="Optional path to write Markdown QA scorecard")
    ap.add_argument("--json", dest="json_out", default=None, help="Optional path to write JSON QA scorecard")
    args = ap.parse_args()

    res = score_deck(
        args.pptx,
        lang=args.lang,
        orig_path=args.orig,
        preview_dir=args.preview_dir,
        visual_checked=args.visual_checked,
    )

    print(f"=== CSBL QA Gate [{res['lang'].upper()}]: {res['file']} ({res['slides']} slides) ===")
    print(f"STATUS: {res['status']}  |  SCORE: {res['total_score']:.2f} / 100.00  |  HIGH={res['counts']['HIGH']} MED={res['counts']['MED']} LOW={res['counts']['LOW']}")
    for a in res["axes"]:
        print(f"  - {a['name']}: {a['earned']:.2f} / {a['max']:.1f} ({a['pct']:.1f}%)")
        for c in a["checks"]:
            print(f"      [{c['code']}] {c['earned']:.2f}/{c['max']:.1f}  {c['label']}  ({c['note']})")
    if res["findings"]:
        print("\nFindings:")
        for f in res["findings"][:30]:
            tag = "MST" if f["slide"] == 0 else f"S{f['slide']:02d}"
            print(f"  [{tag}] [{f['severity']:4s}] {f['code']}: {f['message']}")
        if len(res["findings"]) > 30:
            print(f"  ... ({len(res['findings']) - 30} more findings in report)")

    if args.report_md:
        with open(args.report_md, "w", encoding="utf-8") as fp:
            fp.write(render_markdown(res))
        print(f"\nSaved Markdown scorecard: {args.report_md}")
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fp:
            json.dump(res, fp, ensure_ascii=False, indent=2)
        print(f"Saved JSON scorecard: {args.json_out}")

    sys.exit(0 if res["status"] == "PASS" else 2)


if __name__ == "__main__":
    main()
