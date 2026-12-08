#!/usr/bin/env python3
"""
CSBL National Project & Performance Report Deck Builder (v2.1)
==============================================================
Reusable Navy Master PPTX template for:
  - 국가연구개발사업 연차평가 / 단계평가 / 최종평가 발표자료
  - 사업단 성과보고회 / 진도점검 / 연구성과발표회 발표자료

Design spec:
  - CSBL Navy Master (`research-proposal-deck-design` + `csbl-project-deck` v2.0
    + `csbl-gov-proposal-kit/references/deck_standard.md`)
  - 16:9 (13.333 x 7.500 in = 1920 x 1080 px, 1 pt = 2 px)
  - Strict single-family Navy palette (20 tokens, zero off-palette colors)
  - 5-level font scale (44 / 26 / 17 / 14 / 12 pt; 10.5 pt allowed for dense tables/footnotes)
  - Single Korean font family (`NanumSquare_ac` default; configurable to `Nanum Gothic`)
    with explicit <a:ea>/<a:cs> XML tags
  - Zero drop-shadows, sharp corners (radius=0), no speaker notes (Keynote safe)
"""
from __future__ import annotations

import os
from typing import Sequence, Union

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

# ── Strict CSBL Navy Master Color Tokens (20 exact hex codes) ────────────────
COLORS = {
    "navy":         RGBColor(0x0B, 0x2A, 0x5B),  # Primary: cover, title band, table head, h3
    "navy2":        RGBColor(0x0F, 0x31, 0x68),  # Cover right stripe 1 ONLY
    "navy3":        RGBColor(0x14, 0x3B, 0x7A),  # Cover right stripe 2 ONLY
    "blue":         RGBColor(0x1E, 0x4F, 0xA3),  # Secondary accent, h3 square, TOC no
    "em":           RGBColor(0x1A, 0x5F, 0xD0),  # Inline emphasis & key numbers (text only)
    "sky":          RGBColor(0x4A, 0x86, 0xD8),  # Horizontal accent rules, arrows
    "pale":         RGBColor(0xE9, 0xEF, 0xF8),  # Head-message, callout, highlight box fill
    "pale2":        RGBColor(0xF5, 0xF8, 0xFC),  # Card fill, facts strip, alt table row
    "hl":           RGBColor(0xDC, 0xE8, 0xFA),  # Table highlight row (at most 1/table)
    "mute_bg":      RGBColor(0xEE, 0xF1, 0xF5),  # Baseline / "Before" box fill
    "line":         RGBColor(0xC9, 0xD3, 0xE3),  # Borders, dividers, footer rule
    "gray":         RGBColor(0xA8, 0xB3, 0xC2),  # Neutral bar / muted shape fill
    "paper":        RGBColor(0xFB, 0xFC, 0xFE),  # Slide canvas & cover bottom panel
    "white":        RGBColor(0xFF, 0xFF, 0xFF),  # Figure panel canvas & table even row
    "text":         RGBColor(0x1F, 0x29, 0x37),  # Primary body text
    "muted":        RGBColor(0x5B, 0x66, 0x76),  # Captions, footnotes, labels, footer
    "on_dark":      RGBColor(0xF7, 0xF9, 0xFC),  # Primary text on navy/blue
    "on_dark_soft": RGBColor(0xC9, 0xD6, 0xEC),  # Subtitle/secondary text on navy
    "no":           RGBColor(0x7F, 0xA8, 0xE8),  # Section no in title band, cover eyebrow
    "rule_dark":    RGBColor(0x3C, 0x5A, 0x94),  # Vertical divider in title band
}

# ── Typography Scale (1920x1080 -> 13.333x7.5 in; 1 pt = 2 px) ───────────────
FS_COVER = Pt(44)    # 88px: Cover title & Divider number only
FS_H2    = Pt(26)    # 52px: Slide title, Section no, Divider title, TOC no
FS_H3    = Pt(17)    # 34px: Subsection heading, Cover meta value, Cover subtitle
FS_BODY  = Pt(14)    # 28px: Body, Head-message, Card title, Facts value
FS_SMALL = Pt(12)    # 24px: Table, Label, Footer, Panel header, Dense bullets
FS_NOTE  = Pt(10.5)  # 21px: Footnotes & dense 10-col tables (strict floor >= 10.5pt)

# ── Master Coordinates (inches) ──────────────────────────────────────────────
SLIDE_W   = 13.333
SLIDE_H   = 7.500
MARGIN_X  = 0.667    # 96px
CONTENT_W = 12.000   # 1728px
BAND_H    = 0.778    # 112px
SKY_H     = 0.042    # 6px
MSG_TOP   = 0.972    # 140px
MSG_H     = 0.472    # 68px
BODY_TOP  = 1.58     # Body starts cleanly below head-message
BODY_BOT  = 6.39     # 920px strict content ceiling
FOOT_LINE = 6.597    # 950px footer divider line

_STYLE_MAP = {
    "normal":    (False, COLORS["text"]),
    "bold":      (True,  COLORS["navy"]),
    "key":       (True,  COLORS["em"]),
    "blue":      (True,  COLORS["blue"]),
    "muted":     (False, COLORS["muted"]),
    "muted_b":   (True,  COLORS["muted"]),
    "dark":      (True,  COLORS["on_dark"]),
    "dark_soft": (False, COLORS["on_dark_soft"]),
}

RichSegments = Sequence[tuple[str, str]]
CellValue = Union[str, RichSegments]


def set_run_font(run, font_name: str = "NanumSquare_ac") -> None:
    """Apply consistent Latin + East Asian (<a:ea>) + Complex Script (<a:cs>) font."""
    run.font.name = font_name
    rPr = run._r.get_or_add_rPr()
    a_ns = rPr.nsmap["a"]
    for tag in ("ea", "cs"):
        for existing in rPr.findall(f"{{{a_ns}}}{tag}"):
            rPr.remove(existing)
        el = OxmlElement(f"a:{tag}")
        el.set("typeface", font_name)
        rPr.append(el)


def strip_shadow(shape) -> None:
    """Remove PowerPoint default shape shadows so Keynote/PowerPoint/LO render flat."""
    shape.shadow.inherit = False
    sp = shape._element
    p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    style = sp.find(f"{{{p_ns}}}style")
    if style is not None:
        eff = style.find(f"{{{a_ns}}}effectRef")
        if eff is not None:
            eff.set("idx", "0")
    spPr = sp.find(f"{{{p_ns}}}spPr")
    if spPr is not None:
        old = spPr.find(f"{{{a_ns}}}effectLst")
        if old is not None:
            spPr.remove(old)
        spPr.append(OxmlElement("a:effectLst"))


def _set_cell_border(cell, color: str = "C9D3E3", sz: str = "6",
                     edges: tuple[str, ...] = ("lnL", "lnR", "lnT", "lnB")) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for old in tcPr.findall(f"{{{a_ns}}}{edge}"):
            tcPr.remove(old)
        ln = OxmlElement(f"a:{edge}")
        if edge in edges:
            ln.set("w", str(int(sz) * 1270))
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            ln.set("algn", "ctr")
            solid = OxmlElement("a:solidFill")
            rgb = OxmlElement("a:srgbClr")
            rgb.set("val", color)
            solid.append(rgb)
            ln.append(solid)
        else:
            ln.append(OxmlElement("a:noFill"))
        tcPr.append(ln)


class NavyReportDeck:
    """Reusable CSBL Navy Master slide deck builder for national R&D reports."""

    def __init__(self, footer_text: str, font_name: str = "NanumSquare_ac"):
        self.prs = Presentation()
        self.prs.slide_width = Inches(SLIDE_W)
        self.prs.slide_height = Inches(SLIDE_H)
        self.blank = self.prs.slide_layouts[6]
        self.footer_text = footer_text
        self.font_name = font_name
        self.page_num = 0
        self.embedded_figures: list[str] = []

    def _new_slide(self):
        return self.prs.slides.add_slide(self.blank)

    def set_bg(self, slide, color: RGBColor) -> None:
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = color

    # ── Low-level primitives ─────────────────────────────────────────────────
    def add_rect(self, slide, x: float, y: float, w: float, h: float,
                 fill: RGBColor | None = None, border: RGBColor | None = None,
                 border_pt: float = 0.75):
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        strip_shadow(sh)
        if fill is not None:
            sh.fill.solid()
            sh.fill.fore_color.rgb = fill
        else:
            sh.fill.background()
        if border is not None:
            sh.line.color.rgb = border
            sh.line.width = Pt(border_pt)
        else:
            sh.line.fill.background()
        return sh

    def add_oval(self, slide, x: float, y: float, d: float,
                 fill: RGBColor = COLORS["navy"], text: str = "",
                 font_size=FS_SMALL, text_color: RGBColor = COLORS["on_dark"]):
        sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
        strip_shadow(sh)
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
        sh.line.fill.background()
        if text:
            tf = sh.text_frame
            tf.word_wrap = False
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = text
            set_run_font(r, self.font_name)
            r.font.size = font_size
            r.font.bold = True
            r.font.color.rgb = text_color
        return sh

    def add_arrow_right(self, slide, x: float, y: float, w: float = 0.28, h: float = 0.22,
                        fill: RGBColor = COLORS["sky"]):
        sh = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
        strip_shadow(sh)
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
        sh.line.fill.background()
        return sh

    def add_textbox(self, slide, x: float, y: float, w: float, h: float, text: str = "",
                    size=FS_BODY, bold: bool = False, color: RGBColor = COLORS["text"],
                    align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing: float = 1.32,
                    word_wrap: bool = True):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = word_wrap
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        if text:
            for li, line_txt in enumerate(text.split("\n")):
                p = tf.paragraphs[0] if li == 0 else tf.add_paragraph()
                p.alignment = align
                p.line_spacing = line_spacing
                r = p.add_run()
                r.text = line_txt
                set_run_font(r, self.font_name)
                r.font.size = size
                r.font.bold = bold
                r.font.color.rgb = color
        return tb

    def add_rich_lines(self, slide, x: float, y: float, w: float, h: float,
                       lines: Sequence[RichSegments],
                       size=FS_BODY, line_spacing: float = 1.30,
                       space_after=Pt(4), valign=MSO_ANCHOR.TOP,
                       align=PP_ALIGN.LEFT):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        for idx, segs in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            p.space_after = space_after
            for txt, st in segs:
                r = p.add_run()
                r.text = txt
                set_run_font(r, self.font_name)
                r.font.size = size
                b, col = _STYLE_MAP.get(st, (False, COLORS["text"]))
                r.font.bold = b
                r.font.color.rgb = col
        return tb

    # ── Master Slide Layouts (L0 / L1 / L2 / Body Master) ────────────────────
    def add_cover(self, eyebrow: str, title: str, subtitle: str,
                  meta_items: Sequence[tuple],
                  logo_path: str | None = None,
                  title_size=None):
        """
        L0 Cover slide:
          - Navy top 3/4 (y=0..5.583) + 2 right tone stripes (x=9.306..13.333)
          - Sky rule (y=5.583..5.625)
          - White metadata panel (y=5.625..7.500) with 2~4 columns + optional right logo
        Each item in `meta_items` can be `(label, value)` or `(label, value, subtext)`.
        """
        s = self._new_slide()
        self.set_bg(s, COLORS["navy"])
        self.add_rect(s, 9.306, 0, 2.014, 5.583, fill=COLORS["navy2"])
        self.add_rect(s, 11.320, 0, 2.013, 5.583, fill=COLORS["navy3"])
        self.add_rect(s, 0, 5.583, SLIDE_W, SKY_H, fill=COLORS["sky"])
        self.add_rect(s, 0, 5.625, SLIDE_W, 1.875, fill=COLORS["paper"])

        # Top sky accent bar & eyebrow
        self.add_rect(s, MARGIN_X, 0.92, 0.667, 0.056, fill=COLORS["sky"])
        if eyebrow:
            self.add_textbox(s, MARGIN_X, 1.12, 8.2, 0.34, eyebrow, size=FS_SMALL,
                             bold=True, color=COLORS["no"])

        # Title strictly left of x=9.306 stripe (max width 8.35 in)
        t_lines = title.split("\n")
        longest = max((len(x) for x in t_lines), default=0)
        if title_size is None:
            if len(t_lines) >= 3 or longest > 20:
                title_size = Pt(34)
            elif longest > 16:
                title_size = Pt(38)
            else:
                title_size = FS_COVER
        self.add_textbox(s, MARGIN_X, 1.62, 8.35, 2.35, title, size=title_size,
                         bold=True, color=COLORS["on_dark"], line_spacing=1.24)

        if subtitle:
            self.add_textbox(s, MARGIN_X, 4.30, 8.35, 0.85, subtitle, size=FS_H3,
                             color=COLORS["on_dark_soft"], line_spacing=1.35)

        # Bottom white metadata panel
        has_logo = bool(logo_path and os.path.exists(logo_path))
        logo_slot_w = 2.95 if has_logo else 0.0
        meta_total_w = CONTENT_W - (logo_slot_w + 0.30 if has_logo else 0.0)

        if meta_items:
            mw = meta_total_w / len(meta_items)
            for i, item in enumerate(meta_items):
                mk = item[0]
                mv = item[1]
                msub = item[2] if len(item) >= 3 else ""
                mx = MARGIN_X + i * mw
                if i > 0:
                    self.add_rect(s, mx - 0.14, 5.96, 0.014, 1.12, fill=COLORS["line"])
                off = 0.14 if i > 0 else 0.0
                col_inner_w = mw - off - 0.18
                self.add_textbox(s, mx + off, 5.96, col_inner_w, 0.26, mk,
                                 size=FS_SMALL, color=COLORS["muted"])
                val_sz = Pt(15) if len(mv) > 15 else FS_H3
                self.add_textbox(s, mx + off, 6.26, col_inner_w, 0.44, mv,
                                 size=val_sz, bold=True, color=COLORS["navy"], line_spacing=1.20)
                if msub:
                    self.add_textbox(s, mx + off, 6.72, col_inner_w, 0.34, msub,
                                     size=FS_SMALL, color=COLORS["muted"])

        if has_logo:
            # Place institutional logo cleanly in the rightmost slot (max height 0.46in)
            div_x = MARGIN_X + meta_total_w + 0.10
            self.add_rect(s, div_x, 5.96, 0.014, 1.12, fill=COLORS["line"])
            slot_x = div_x + 0.24
            slot_w = CONTENT_W - (slot_x - MARGIN_X)
            slot_h = 0.44  # <= 64px spec
            iw, ih = Image.open(logo_path).size
            ratio = iw / ih
            if slot_w / slot_h > ratio:
                ph = slot_h
                pw = ph * ratio
            else:
                pw = slot_w
                ph = pw / ratio
            px = slot_x + (slot_w - pw) / 2.0
            py = 5.625 + (1.875 - ph) / 2.0
            s.shapes.add_picture(logo_path, Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))
        return s

    def add_body_slide(self, sec_no: str, title: str, head_msg: str | None = None,
                       show_page: bool = True, title_size=FS_H2):
        """Standard body slide with fixed Navy Master header band, sky rule, head-message, and footer."""
        self.page_num += 1
        s = self._new_slide()
        self.set_bg(s, COLORS["paper"])
        self.add_rect(s, 0, 0, SLIDE_W, BAND_H, fill=COLORS["navy"])
        self.add_rect(s, 0, BAND_H, SLIDE_W, SKY_H, fill=COLORS["sky"])

        no_w = 0.54 if len(sec_no) <= 2 else (0.68 if len(sec_no) <= 3 else 0.88)
        self.add_textbox(s, MARGIN_X, 0.13, no_w, 0.52, sec_no, size=FS_H2, bold=True,
                         color=COLORS["no"], valign=MSO_ANCHOR.MIDDLE, word_wrap=False)
        div_x = MARGIN_X + no_w + 0.14
        self.add_rect(s, div_x, 0.22, 0.014, 0.34, fill=COLORS["rule_dark"])
        self.add_textbox(s, div_x + 0.18, 0.13, 12.667 - (div_x + 0.18), 0.52, title,
                         size=title_size, bold=True, color=COLORS["on_dark"],
                         valign=MSO_ANCHOR.MIDDLE)

        if head_msg:
            self.add_rect(s, MARGIN_X, MSG_TOP, CONTENT_W, MSG_H, fill=COLORS["pale"])
            self.add_rect(s, MARGIN_X, MSG_TOP, 0.056, MSG_H, fill=COLORS["navy"])
            self.add_textbox(s, MARGIN_X + 0.18, MSG_TOP, CONTENT_W - 0.24, MSG_H, head_msg,
                             size=FS_BODY, bold=True, color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)

        self.add_rect(s, MARGIN_X, FOOT_LINE, CONTENT_W, 0.014, fill=COLORS["line"])
        self.add_textbox(s, MARGIN_X, 6.72, 10.6, 0.34, self.footer_text, size=FS_SMALL,
                         color=COLORS["muted"], valign=MSO_ANCHOR.MIDDLE)
        if show_page:
            self.add_textbox(s, 11.7, 6.72, 0.967, 0.34, str(self.page_num), size=FS_SMALL,
                             bold=True, color=COLORS["navy"], align=PP_ALIGN.RIGHT,
                             valign=MSO_ANCHOR.MIDDLE)
        return s

    def add_toc(self, items: Sequence[tuple[str, str, str]],
                callout_title: str | None = None,
                callout_lines: Sequence[RichSegments] | None = None):
        """L1 Table of contents (3~6 rows) with optional summary callout at bottom."""
        s = self.add_body_slide("00", "발표 목차", head_msg=None)
        n = len(items)
        ty = 1.28 if n >= 4 else 1.42
        row_step = 1.15 if n <= 3 else (0.92 if n <= 4 else (0.80 if n == 5 else 0.72))
        row_h = 0.80 if n <= 3 else 0.64
        for idx, (no, tt, td) in enumerate(items):
            self.add_textbox(s, MARGIN_X, ty, 0.90, row_h, no, size=FS_H2, bold=True,
                             color=COLORS["blue"], valign=MSO_ANCHOR.MIDDLE)
            self.add_textbox(s, MARGIN_X + 1.05, ty, 4.15, row_h, tt, size=FS_H3, bold=True,
                             color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)
            self.add_textbox(s, MARGIN_X + 5.35, ty, 6.65, row_h, td, size=FS_BODY,
                             color=COLORS["muted"], valign=MSO_ANCHOR.MIDDLE, line_spacing=1.35)
            ty += row_step
            if idx < n - 1:
                self.add_rect(s, MARGIN_X, ty - (row_step - row_h) / 2.0, CONTENT_W, 0.012,
                              fill=COLORS["line"])
        if callout_title and callout_lines:
            self.add_callout(s, MARGIN_X, 5.02, CONTENT_W, 1.34, callout_title, callout_lines,
                             font_size=FS_SMALL)
        return s

    def add_divider(self, sec_no: str, title: str, desc: str = ""):
        """L2 Section divider (solid navy, no right stripes or white panel)."""
        self.page_num += 1
        s = self._new_slide()
        self.set_bg(s, COLORS["navy"])
        self.add_textbox(s, MARGIN_X, 2.15, 4.0, 0.92, sec_no, size=FS_COVER, bold=True,
                         color=COLORS["no"])
        self.add_rect(s, MARGIN_X, 3.22, 0.667, 0.056, fill=COLORS["sky"])
        self.add_textbox(s, MARGIN_X, 3.50, 11.6, 0.68, title, size=FS_H2, bold=True,
                         color=COLORS["on_dark"])
        if desc:
            self.add_textbox(s, MARGIN_X, 4.28, 11.4, 0.95, desc, size=FS_BODY,
                             color=COLORS["on_dark_soft"], line_spacing=1.45)
        return s

    # ── Reusable Content Components ──────────────────────────────────────────
    def add_h3(self, slide, x: float, y: float, w: float, text: str) -> None:
        self.add_rect(slide, x, y + 0.07, 0.10, 0.16, fill=COLORS["blue"])
        self.add_textbox(slide, x + 0.18, y, w - 0.18, 0.30, text, size=FS_H3, bold=True,
                         color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)

    def add_facts_strip(self, slide, y: float, items: Sequence[tuple[str, str, str]],
                        h: float = 0.86, x: float = MARGIN_X, w: float = CONTENT_W,
                        val_size=FS_BODY) -> None:
        """L4 key facts strip: 3~4 columns, 1 label line + 1 bold key value line."""
        self.add_rect(slide, x, y, w, 0.032, fill=COLORS["navy"])
        self.add_rect(slide, x, y + 0.032, w, h - 0.032,
                      fill=COLORS["pale2"], border=COLORS["line"], border_pt=0.75)
        col_w = w / len(items)
        for i, (k, v, sub) in enumerate(items):
            cx = x + i * col_w
            if i > 0:
                self.add_rect(slide, cx, y + 0.11, 0.012, h - 0.20, fill=COLORS["line"])
            # Render label at 12pt muted, value at val_size key blue
            tb = slide.shapes.add_textbox(Inches(cx + 0.16), Inches(y + 0.07),
                                          Inches(col_w - 0.26), Inches(h - 0.12))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)

            p1 = tf.paragraphs[0]
            p1.line_spacing = 1.15
            p1.space_after = Pt(2)
            r1 = p1.add_run()
            r1.text = k
            set_run_font(r1, self.font_name)
            r1.font.size = FS_SMALL
            r1.font.bold = False
            r1.font.color.rgb = COLORS["muted"]

            p2 = tf.add_paragraph()
            p2.line_spacing = 1.15
            r2 = p2.add_run()
            r2.text = v
            set_run_font(r2, self.font_name)
            r2.font.size = val_size
            r2.font.bold = True
            r2.font.color.rgb = COLORS["em"]
            if sub:
                r3 = p2.add_run()
                r3.text = "  " + sub
                set_run_font(r3, self.font_name)
                r3.font.size = FS_SMALL
                r3.font.bold = False
                r3.font.color.rgb = COLORS["muted"]

    def add_callout(self, slide, x: float, y: float, w: float, h: float, title: str,
                    lines: Sequence[RichSegments], font_size=FS_SMALL,
                    line_spacing: float = 1.28) -> None:
        """Pale blue callout box with thick left navy accent bar."""
        self.add_rect(slide, x, y, w, h, fill=COLORS["pale"])
        self.add_rect(slide, x, y, 0.050, h, fill=COLORS["navy"])
        all_lines = ([[(title, "bold")]] if title else []) + list(lines)
        valign = MSO_ANCHOR.MIDDLE if not title else MSO_ANCHOR.TOP
        top_pad = 0.05 if not title else 0.10
        self.add_rich_lines(slide, x + 0.18, y + top_pad, w - 0.28, h - 2 * top_pad,
                            all_lines, size=font_size, line_spacing=line_spacing,
                            space_after=Pt(2.5 if title else 2), valign=valign)

    def add_summary_box(self, slide, x: float, y: float, w: float, h: float, title: str,
                        bullet_lines: Sequence[RichSegments], font_size=FS_SMALL,
                        line_spacing: float = 1.32, space_after=Pt(5),
                        top_accent: RGBColor = COLORS["navy"]) -> None:
        """Pale2 structured card with top navy accent strip + title + single-textbox bullet list."""
        self.add_rect(slide, x, y, w, h, fill=COLORS["pale2"], border=COLORS["line"], border_pt=0.75)
        self.add_rect(slide, x, y, w, 0.045, fill=top_accent)
        self.add_textbox(slide, x + 0.18, y + 0.09, w - 0.34, 0.30, title, size=FS_BODY,
                         bold=True, color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)
        self.add_rect(slide, x + 0.18, y + 0.42, w - 0.36, 0.010, fill=COLORS["line"])
        self.add_rich_lines(slide, x + 0.18, y + 0.50, w - 0.34, h - 0.58, bullet_lines,
                            size=font_size, line_spacing=line_spacing, space_after=space_after)

    def add_flow_steps(self, slide, x: float, y: float, w: float, h: float,
                       steps: Sequence[tuple[str, str, str]]) -> None:
        """L7 Horizontal 3~5 step process flow with numbered navy circles & sky arrows."""
        n = len(steps)
        arrow_w = 0.26
        gap = 0.10
        box_w = (w - (n - 1) * (arrow_w + 2 * gap)) / n
        for i, (num, title, desc) in enumerate(steps):
            bx = x + i * (box_w + arrow_w + 2 * gap)
            self.add_rect(slide, bx, y, box_w, h, fill=COLORS["pale2"],
                          border=COLORS["line"], border_pt=0.75)
            self.add_rect(slide, bx, y, box_w, 0.040, fill=COLORS["navy"] if i == 0 else COLORS["blue"])
            self.add_oval(slide, bx + 0.14, y + 0.14, 0.28, fill=COLORS["navy"], text=num,
                          font_size=FS_SMALL)
            self.add_textbox(slide, bx + 0.48, y + 0.12, box_w - 0.58, 0.32, title,
                             size=FS_BODY, bold=True, color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)
            self.add_textbox(slide, bx + 0.14, y + 0.50, box_w - 0.26, h - 0.58, desc,
                             size=FS_SMALL, color=COLORS["text"], line_spacing=1.28)
            if i < n - 1:
                ax = bx + box_w + gap
                ay = y + (h - 0.20) / 2.0
                self.add_arrow_right(slide, ax, ay, w=arrow_w, h=0.20, fill=COLORS["sky"])

    def add_fig_panel(self, slide, x: float, y: float, w: float, h: float,
                      img_path: str, label: str = "", sub: str = "",
                      pad: float = 0.06) -> None:
        """White bordered figure panel with optional 1-line header bar and aspect-ratio-safe image."""
        if not os.path.exists(img_path):
            raise FileNotFoundError(f"Figure not found: {img_path}")
        self.embedded_figures.append(os.path.abspath(img_path))

        header_h = 0.30 if label else 0.0
        self.add_rect(slide, x, y, w, h, fill=COLORS["white"], border=COLORS["line"], border_pt=0.75)
        if label:
            self.add_rect(slide, x, y, w, header_h, fill=COLORS["pale2"],
                          border=COLORS["line"], border_pt=0.5)
            segs = [(label, "bold")] + ([("  |  " + sub, "muted")] if sub else [])
            self.add_rich_lines(slide, x + 0.12, y + 0.02, w - 0.22, header_h - 0.04, [segs],
                                size=FS_SMALL, line_spacing=1.1, space_after=Pt(0),
                                valign=MSO_ANCHOR.MIDDLE)

        avail_w = w - 2 * pad
        avail_h = h - header_h - 2 * pad
        iw, ih = Image.open(img_path).size
        ratio = iw / ih
        if avail_w / avail_h > ratio:
            ph = avail_h
            pw = ph * ratio
        else:
            pw = avail_w
            ph = pw / ratio
        px = x + pad + (avail_w - pw) / 2.0
        py = y + header_h + pad + (avail_h - ph) / 2.0
        slide.shapes.add_picture(img_path, Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))

    def add_table(self, slide, x: float, y: float, w: float, h: float,
                  headers: Sequence[str], rows: Sequence[Sequence[CellValue]],
                  col_ratios: Sequence[float], hl_row: int | None = None,
                  font_size=FS_SMALL, aligns=None, bold_first_col: bool = True,
                  cell_pad_x: float = 0.07, cell_pad_v: float = 0.03):
        """
        Navy Master native table with rich cell formatting.
        Each cell can be a plain string or list of `(text, style)` tuples
        (e.g. `[("0.177 → ", "normal"), ("0.184", "key")]`).
        """
        tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers),
                                           Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tbl_shape.table
        tbl.first_row = True
        tbl.horz_banding = False
        ratio_sum = sum(col_ratios)
        for j, r in enumerate(col_ratios):
            tbl.columns[j].width = Inches(w * (r / ratio_sum))

        # Header row
        for j, htxt in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = COLORS["navy"]
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(cell_pad_x)
            cell.margin_top = cell.margin_bottom = Inches(cell_pad_v + 0.01)
            _set_cell_border(cell, "0B2A5B", "6")
            p = cell.text_frame.paragraphs[0]
            p.alignment = aligns[j] if aligns else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = htxt
            set_run_font(run, self.font_name)
            run.font.size = font_size
            run.font.bold = True
            run.font.color.rgb = COLORS["on_dark"]

        # Body rows
        for i, row in enumerate(rows):
            is_hl = (hl_row is not None and i == hl_row)
            bg = COLORS["hl"] if is_hl else (COLORS["white"] if i % 2 == 0 else COLORS["pale2"])
            for j, val in enumerate(row):
                cell = tbl.cell(i + 1, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = bg
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(cell_pad_x)
                cell.margin_top = cell.margin_bottom = Inches(cell_pad_v)
                _set_cell_border(cell, "C9D3E3", "5")
                p = cell.text_frame.paragraphs[0]
                p.alignment = aligns[j] if aligns else PP_ALIGN.LEFT
                if isinstance(val, (list, tuple)):
                    for seg_txt, seg_st in val:
                        run = p.add_run()
                        run.text = str(seg_txt)
                        set_run_font(run, self.font_name)
                        run.font.size = font_size
                        b, col = _STYLE_MAP.get(seg_st, (False, COLORS["text"]))
                        run.font.bold = b
                        run.font.color.rgb = col
                else:
                    run = p.add_run()
                    run.text = str(val)
                    set_run_font(run, self.font_name)
                    run.font.size = font_size
                    is_lead = is_hl or (bold_first_col and j == 0)
                    run.font.bold = is_lead
                    run.font.color.rgb = COLORS["navy"] if is_lead else COLORS["text"]
        return tbl_shape

    def add_footnote(self, slide, text: str, y: float = 6.32,
                     x: float = MARGIN_X, w: float = CONTENT_W) -> None:
        """Consistent muted footnote cleanly above the footer divider line (y=6.597)."""
        self.add_textbox(slide, x, y, w, 0.24, text, size=FS_NOTE, color=COLORS["muted"],
                         valign=MSO_ANCHOR.MIDDLE, line_spacing=1.15)

    def save(self, out_path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        self.prs.save(out_path)
