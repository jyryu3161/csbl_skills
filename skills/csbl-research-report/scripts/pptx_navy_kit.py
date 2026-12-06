#!/usr/bin/env python3
"""
Reusable Navy Master PPTX builder (research-proposal-deck-design spec).
Works for any research topic with automatic Korean <a:ea>/<a:cs> font setup,
zero drop-shadows, 5-level typography, and aspect-ratio-preserving figure grids.
"""
from __future__ import annotations

import os
from typing import Sequence
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement

# Exact color tokens from research-proposal-deck-design/SKILL.md
COLORS = {
    "navy":         RGBColor(0x0B, 0x2A, 0x5B),
    "navy2":        RGBColor(0x0F, 0x31, 0x68),
    "navy3":        RGBColor(0x14, 0x3B, 0x7A),
    "blue":         RGBColor(0x1E, 0x4F, 0xA3),
    "em":           RGBColor(0x1A, 0x5F, 0xD0),
    "sky":          RGBColor(0x4A, 0x86, 0xD8),
    "pale":         RGBColor(0xE9, 0xEF, 0xF8),
    "pale2":        RGBColor(0xF5, 0xF8, 0xFC),
    "hl":           RGBColor(0xDC, 0xE8, 0xFA),
    "mute_bg":      RGBColor(0xEE, 0xF1, 0xF5),
    "line":         RGBColor(0xC9, 0xD3, 0xE3),
    "gray":         RGBColor(0xA8, 0xB3, 0xC2),
    "paper":        RGBColor(0xFB, 0xFC, 0xFE),
    "white":        RGBColor(0xFF, 0xFF, 0xFF),
    "text":         RGBColor(0x1F, 0x29, 0x37),
    "muted":        RGBColor(0x5B, 0x66, 0x76),
    "on_dark":      RGBColor(0xF7, 0xF9, 0xFC),
    "on_dark_soft": RGBColor(0xC9, 0xD6, 0xEC),
    "no":           RGBColor(0x7F, 0xA8, 0xE8),
    "rule_dark":    RGBColor(0x3C, 0x5A, 0x94),
}

# 5-level font scale (1920x1080 -> 13.333x7.5 in; pt = px / 2)
FS_COVER = Pt(44)   # 88px: Cover title, Divider number only
FS_H2    = Pt(26)   # 52px: Slide title, Section number, Divider title, TOC number
FS_H3    = Pt(17)   # 34px: Subsection heading, Cover meta value, Cover subtitle
FS_BODY  = Pt(14)   # 28px: Body, Head-message, Card title, Facts value
FS_SMALL = Pt(12)   # 24px: Table, Caption, Footer, Panel header, Label

MARGIN_X  = 0.667   # 96px
CONTENT_W = 12.000  # 1728px
BODY_TOP  = 1.60    # below head-message
BODY_BOT  = 6.39    # 920px strict bottom ceiling

_STYLE_MAP = {
    "normal":    (False, COLORS["text"]),
    "bold":      (True,  COLORS["navy"]),
    "key":       (True,  COLORS["em"]),
    "muted":     (False, COLORS["muted"]),
    "dark":      (True,  COLORS["on_dark"]),
    "dark_soft": (False, COLORS["on_dark_soft"]),
}


def set_run_font(run, font_name: str = "Nanum Gothic") -> None:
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


def _set_cell_border(cell, color: str = "C9D3E3", sz: str = "6") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        ln = OxmlElement(f"a:{edge}")
        ln.set("w", str(int(sz) * 1270))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solid = OxmlElement("a:solidFill")
        rgb = OxmlElement("a:srgbClr")
        rgb.set("val", color)
        solid.append(rgb)
        ln.append(solid)
        tcPr.append(ln)


class NavyDeck:
    """Domain-agnostic Navy Master slide deck builder."""

    def __init__(self, footer_text: str, font_name: str = "Nanum Gothic"):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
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

    def add_textbox(self, slide, x: float, y: float, w: float, h: float, text: str = "",
                    size=FS_BODY, bold: bool = False, color: RGBColor = COLORS["text"],
                    align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing: float = 1.35):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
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
                       lines: Sequence[Sequence[tuple[str, str]]],
                       size=FS_BODY, line_spacing: float = 1.32,
                       space_after=Pt(4), valign=MSO_ANCHOR.TOP):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        for idx, segs in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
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

    # ── Master layouts ────────────────────────────────────────────────────────
    def add_cover(self, eyebrow: str, title: str, subtitle: str,
                  meta_items: Sequence[tuple[str, str]]):
        """L0 Cover slide (navy top 3/4 + right stripes + sky rule + white metadata panel)."""
        s = self._new_slide()
        self.set_bg(s, COLORS["navy"])
        self.add_rect(s, 9.306, 0, 2.014, 5.583, fill=COLORS["navy2"])
        self.add_rect(s, 11.320, 0, 2.013, 5.583, fill=COLORS["navy3"])
        self.add_rect(s, 0, 5.583, 13.333, 0.042, fill=COLORS["sky"])
        self.add_rect(s, 0, 5.625, 13.333, 1.875, fill=COLORS["paper"])

        self.add_rect(s, MARGIN_X, 1.05, 0.667, 0.056, fill=COLORS["sky"])
        if eyebrow:
            self.add_textbox(s, MARGIN_X, 1.24, 8.4, 0.36, eyebrow, size=FS_SMALL,
                             bold=True, color=COLORS["no"])
        # v2.0 fix: auto-scale cover title font to prevent 3-line overlap with subtitle
        t_lines = title.split("\n")
        longest = max((len(x) for x in t_lines), default=0)
        cover_sz = Pt(34) if (len(t_lines) >= 3 or longest > 22) else Pt(40) if longest > 17 else FS_COVER
        self.add_textbox(s, MARGIN_X, 1.72, 8.5, 2.25, title, size=cover_sz,
                         bold=True, color=COLORS["on_dark"], line_spacing=1.16)
        if subtitle:
            self.add_textbox(s, MARGIN_X, 4.35, 8.6, 0.85, subtitle, size=FS_H3,
                             color=COLORS["on_dark_soft"], line_spacing=1.30)

        if meta_items:
            mw = CONTENT_W / len(meta_items)
            for i, (mk, mv) in enumerate(meta_items):
                mx = MARGIN_X + i * mw
                if i > 0:
                    self.add_rect(s, mx - 0.14, 5.84, 0.014, 1.32, fill=COLORS["line"])
                off = 0.14 if i > 0 else 0
                self.add_textbox(s, mx + off, 5.84, mw - 0.24, 0.28, mk, size=FS_SMALL, color=COLORS["muted"])
                val_sz = Pt(13) if len(mv) > 22 else Pt(15)
                self.add_textbox(s, mx + off, 6.14, mw - 0.24, 1.05, mv, size=val_sz, bold=True,
                                 color=COLORS["navy"], line_spacing=1.22)
        return s

    def add_body_slide(self, sec_no: str, title: str, head_msg: str | None = None, show_page: bool = True):
        """Standard body slide with fixed Navy Master band, sky rule, optional head-message, and footer."""
        self.page_num += 1
        s = self._new_slide()
        self.set_bg(s, COLORS["paper"])
        self.add_rect(s, 0, 0, 13.333, 0.778, fill=COLORS["navy"])
        self.add_rect(s, 0, 0.778, 13.333, 0.042, fill=COLORS["sky"])

        no_w = 0.85 if len(sec_no) <= 3 else 1.05
        self.add_textbox(s, MARGIN_X, 0.13, no_w, 0.52, sec_no, size=FS_H2, bold=True,
                         color=COLORS["no"], valign=MSO_ANCHOR.MIDDLE)
        div_x = MARGIN_X + no_w + 0.10
        self.add_rect(s, div_x, 0.22, 0.014, 0.34, fill=COLORS["rule_dark"])
        self.add_textbox(s, div_x + 0.16, 0.13, 12.667 - (div_x + 0.16), 0.52, title,
                         size=FS_H2, bold=True, color=COLORS["on_dark"], valign=MSO_ANCHOR.MIDDLE)

        if head_msg:
            self.add_rect(s, MARGIN_X, 0.972, CONTENT_W, 0.472, fill=COLORS["pale"])
            self.add_rect(s, MARGIN_X, 0.972, 0.056, 0.472, fill=COLORS["navy"])
            self.add_textbox(s, MARGIN_X + 0.18, 0.972, CONTENT_W - 0.26, 0.472, head_msg,
                             size=FS_BODY, bold=True, color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)

        self.add_rect(s, MARGIN_X, 6.597, CONTENT_W, 0.014, fill=COLORS["line"])
        self.add_textbox(s, MARGIN_X, 6.72, 10.6, 0.35, self.footer_text, size=FS_SMALL,
                         color=COLORS["muted"], valign=MSO_ANCHOR.MIDDLE)
        if show_page:
            self.add_textbox(s, 11.7, 6.72, 0.967, 0.35, str(self.page_num), size=FS_SMALL,
                             bold=True, color=COLORS["navy"], align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
        return s

    def add_toc(self, items: Sequence[tuple[str, str, str]], callout_title: str | None = None,
                callout_lines: Sequence[Sequence[tuple[str, str]]] | None = None):
        """L1 Table of contents (up to 6 rows)."""
        s = self.add_body_slide("00", "목차", head_msg=None)
        ty = 1.25
        row_step = 0.85 if len(items) <= 5 else 0.76
        for idx, (no, tt, td) in enumerate(items):
            self.add_textbox(s, MARGIN_X, ty, 0.90, 0.62, no, size=FS_H2, bold=True,
                             color=COLORS["blue"], valign=MSO_ANCHOR.MIDDLE)
            self.add_textbox(s, MARGIN_X + 1.05, ty, 3.65, 0.62, tt, size=FS_H3, bold=True,
                             color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)
            self.add_textbox(s, MARGIN_X + 4.85, ty, 7.15, 0.62, td, size=FS_SMALL,
                             color=COLORS["muted"], valign=MSO_ANCHOR.MIDDLE, line_spacing=1.32)
            ty += row_step
            if idx < len(items) - 1:
                self.add_rect(s, MARGIN_X, ty - 0.10, CONTENT_W, 0.010, fill=COLORS["line"])
        if callout_title and callout_lines:
            self.add_callout(s, MARGIN_X, 5.58, CONTENT_W, 0.78, callout_title, callout_lines)
        return s

    def add_divider(self, sec_no: str, title: str, desc: str = ""):
        """L2 Section divider (solid navy, no stripes or bottom panel)."""
        self.page_num += 1
        s = self._new_slide()
        self.set_bg(s, COLORS["navy"])
        self.add_textbox(s, MARGIN_X, 2.25, 4.0, 0.90, sec_no, size=FS_COVER, bold=True, color=COLORS["no"])
        self.add_rect(s, MARGIN_X, 3.28, 0.667, 0.056, fill=COLORS["sky"])
        self.add_textbox(s, MARGIN_X, 3.55, 11.5, 0.65, title, size=FS_H2, bold=True, color=COLORS["on_dark"])
        if desc:
            self.add_textbox(s, MARGIN_X, 4.30, 11.2, 0.85, desc, size=FS_BODY,
                             color=COLORS["on_dark_soft"], line_spacing=1.45)
        return s

    # ── Reusable content components ───────────────────────────────────────────
    def add_h3(self, slide, x: float, y: float, w: float, text: str) -> None:
        self.add_rect(slide, x, y + 0.07, 0.10, 0.16, fill=COLORS["blue"])
        self.add_textbox(slide, x + 0.18, y, w - 0.18, 0.32, text, size=FS_H3, bold=True,
                         color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)

    def add_facts_strip(self, slide, y: float, items: Sequence[tuple[str, str, str]], h: float = 0.92) -> None:
        """L4 key facts strip (v2.0): generous 0.92in height & compact subtext to prevent wrapping overflow."""
        self.add_rect(slide, MARGIN_X, y, CONTENT_W, 0.028, fill=COLORS["navy"])
        self.add_rect(slide, MARGIN_X, y + 0.028, CONTENT_W, h - 0.028,
                      fill=COLORS["pale2"], border=COLORS["line"], border_pt=0.75)
        col_w = CONTENT_W / len(items)
        for i, (k, v, sub) in enumerate(items):
            cx = MARGIN_X + i * col_w
            if i > 0:
                self.add_rect(slide, cx, y + 0.10, 0.010, h - 0.18, fill=COLORS["line"])
            segs = [[(k, "muted")], [(v, "key")] + ([(" " + sub, "muted")] if sub else [])]
            self.add_rich_lines(slide, cx + 0.14, y + 0.06, col_w - 0.22, h - 0.10, segs,
                                size=Pt(12.5), line_spacing=1.20, space_after=Pt(2), valign=MSO_ANCHOR.MIDDLE)

    def add_callout(self, slide, x: float, y: float, w: float, h: float, title: str,
                    lines: Sequence[Sequence[tuple[str, str]]]) -> None:
        self.add_rect(slide, x, y, w, h, fill=COLORS["pale"])
        self.add_rect(slide, x, y, 0.045, h, fill=COLORS["navy"])
        all_lines = ([[(title, "bold")]] if title else []) + list(lines)
        valign = MSO_ANCHOR.MIDDLE if not title else MSO_ANCHOR.TOP
        top_pad = 0.04 if not title else 0.10
        self.add_rich_lines(slide, x + 0.18, y + top_pad, w - 0.28, h - 2 * top_pad,
                            all_lines, size=FS_SMALL, line_spacing=1.32,
                            space_after=Pt(2 if not title else 3), valign=valign)

    def add_summary_box(self, slide, x: float, y: float, w: float, h: float, title: str,
                        bullet_lines: Sequence[Sequence[tuple[str, str]]]) -> None:
        self.add_rect(slide, x, y, w, h, fill=COLORS["pale2"], border=COLORS["line"], border_pt=0.75)
        self.add_rect(slide, x, y, w, 0.042, fill=COLORS["navy"])
        self.add_textbox(slide, x + 0.16, y + 0.07, w - 0.32, 0.28, title, size=FS_BODY,
                         bold=True, color=COLORS["navy"], valign=MSO_ANCHOR.MIDDLE)
        self.add_rich_lines(slide, x + 0.16, y + 0.38, w - 0.28, h - 0.44, bullet_lines,
                            size=FS_SMALL, line_spacing=1.24, space_after=Pt(2.5))

    def add_fig_panel(self, slide, x: float, y: float, w: float, h: float,
                      img_path: str, label: str, sub: str = "") -> None:
        """White bordered figure panel with 1-line header bar and aspect-ratio-preserved image."""
        if not os.path.exists(img_path):
            raise FileNotFoundError(f"Figure not found: {img_path}")
        self.embedded_figures.append(os.path.abspath(img_path))

        header_h = 0.28
        self.add_rect(slide, x, y, w, h, fill=COLORS["white"], border=COLORS["line"], border_pt=0.75)
        self.add_rect(slide, x, y, w, header_h, fill=COLORS["pale2"], border=COLORS["line"], border_pt=0.5)
        segs = [(label, "bold")] + ([("  " + sub, "muted")] if sub else [])
        self.add_rich_lines(slide, x + 0.10, y + 0.02, w - 0.18, header_h - 0.04, [segs],
                            size=FS_SMALL, line_spacing=1.1, space_after=Pt(0), valign=MSO_ANCHOR.MIDDLE)

        pad = 0.05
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
                  headers: Sequence[str], rows: Sequence[Sequence[str]],
                  col_ratios: Sequence[float], hl_row: int | None = None,
                  font_size=FS_SMALL, aligns=None):
        tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers),
                                           Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tbl_shape.table
        tbl.first_row = True
        tbl.horz_banding = False
        for j, r in enumerate(col_ratios):
            tbl.columns[j].width = Inches(w * r)

        for j, htxt in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = COLORS["navy"]
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            _set_cell_border(cell, "0B2A5B", "6")
            p = cell.text_frame.paragraphs[0]
            p.alignment = aligns[j] if aligns else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = htxt
            set_run_font(run, self.font_name)
            run.font.size = font_size
            run.font.bold = True
            run.font.color.rgb = COLORS["on_dark"]

        for i, row in enumerate(rows):
            is_hl = (hl_row is not None and i == hl_row)
            bg = COLORS["hl"] if is_hl else (COLORS["white"] if i % 2 == 0 else COLORS["pale2"])
            for j, val in enumerate(row):
                cell = tbl.cell(i + 1, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = bg
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(0.08)
                cell.margin_top = cell.margin_bottom = Inches(0.03)
                _set_cell_border(cell, "C9D3E3", "5")
                p = cell.text_frame.paragraphs[0]
                p.alignment = aligns[j] if aligns else PP_ALIGN.LEFT
                run = p.add_run()
                run.text = str(val)
                set_run_font(run, self.font_name)
                run.font.size = font_size
                run.font.bold = is_hl or (j == 0)
                run.font.color.rgb = COLORS["navy"] if (is_hl or j == 0) else COLORS["text"]
        return tbl_shape

    def save(self, out_path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        self.prs.save(out_path)
