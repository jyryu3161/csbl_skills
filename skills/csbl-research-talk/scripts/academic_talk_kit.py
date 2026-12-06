#!/usr/bin/env python3
"""academic_talk_kit v2.0 — International conference assertion-evidence PPTX builder (zero header overflow, native tables)."""
from __future__ import annotations

import os
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

C = {
    "navy": RGBColor(0x13, 0x29, 0x4B),
    "blue": RGBColor(0x00, 0x72, 0xB2),
    "sky": RGBColor(0x8E, 0xC5, 0xFC),
    "teal": RGBColor(0x00, 0x9E, 0x73),
    "teal_bg": RGBColor(0xEE, 0xF8, 0xF5),
    "amber": RGBColor(0xB4, 0x53, 0x09),
    "ink": RGBColor(0x1B, 0x24, 0x30),
    "muted": RGBColor(0x5A, 0x67, 0x76),
    "rule": RGBColor(0xD5, 0xDE, 0xE6),
    "tint": RGBColor(0xF5, 0xF8, 0xFC),
    "hl": RGBColor(0xE6, 0xF1, 0xFA),
    "white": RGBColor(0xFF, 0xFF, 0xFF),
}


def _set_font(run, name: str):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(f"{{{rPr.nsmap['a']}}}{tag.split(':')[1]}")
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", name)


class AcademicTalkDeck:
    """Assertion-evidence conference oral deck builder (7-8 slide arc, auto-fit cover, native tables)."""

    def __init__(self, footer: str = "", font: str = "Arial"):
        self.footer = footer
        self.font = font
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.blank = self.prs.slide_layouts[6]
        self.page = 0

    def rect(self, slide, x, y, w, h, fill, line=None, line_pt=0.8):
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
        if line is None:
            sh.line.fill.background()
        else:
            sh.line.color.rgb = line
            sh.line.width = Pt(line_pt)
        sh.shadow.inherit = False
        return sh

    def tb(self, slide, x, y, w, h, text, size=14, bold=False, color=None, align=PP_ALIGN.LEFT,
           valign=MSO_ANCHOR.TOP, line_spacing=1.26, space_after=4):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = Pt(4)
        tf.margin_top = tf.margin_bottom = Pt(2)
        col = color or C["ink"]
        for i, line in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            p.space_after = Pt(space_after)
            r = p.add_run()
            r.text = line
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = col
            _set_font(r, self.font)
        return box

    def add_cover(self, venue: str, title: str, key_finding: str, affiliation: str):
        s = self.prs.slides.add_slide(self.blank)
        self.rect(s, 0, 0, 13.333, 7.5, C["white"])
        # Generous 2.85in navy banner + auto-scaled title so text NEVER overflows outside the header!
        self.rect(s, 0, 0, 13.333, 2.85, C["navy"])
        self.rect(s, 0, 2.85, 13.333, 0.05, C["blue"])
        self.tb(s, 0.85, 0.42, 11.6, 0.36, venue, size=12, bold=True, color=C["sky"], space_after=0)
        sz = 26 if len(title) > 95 else 30 if len(title) > 65 else 34
        self.tb(s, 0.85, 0.90, 11.6, 1.75, title, size=sz, bold=True, color=C["white"], line_spacing=1.18, valign=MSO_ANCHOR.MIDDLE)
        self.rect(s, 0.85, 3.35, 11.6, 2.05, C["tint"], C["rule"], 0.8)
        self.rect(s, 0.85, 3.35, 0.07, 2.05, C["blue"])
        self.tb(s, 1.12, 3.50, 11.1, 0.34, "KEY FINDING", size=11, bold=True, color=C["blue"], space_after=0)
        self.tb(s, 1.12, 3.88, 11.1, 1.38, key_finding, size=16.5, color=C["ink"], line_spacing=1.34)
        self.tb(s, 0.85, 6.25, 11.6, 0.55, affiliation, size=13, bold=True, color=C["muted"])
        return s

    def add_slide(self, section: str, assertion: str, notes: str = ""):
        self.page += 1
        s = self.prs.slides.add_slide(self.blank)
        self.rect(s, 0, 0, 13.333, 7.5, C["white"])
        self.tb(s, 0.70, 0.28, 11.9, 0.26, section, size=10.5, bold=True, color=C["blue"], space_after=0)
        sz = 20 if len(assertion) > 85 else 22
        self.tb(s, 0.70, 0.56, 11.9, 0.68, assertion, size=sz, bold=True, color=C["navy"], line_spacing=1.15, space_after=0)
        self.rect(s, 0.70, 1.30, 11.93, 0.016, C["rule"])
        self.rect(s, 0.70, 6.95, 11.93, 0.012, C["rule"])
        self.tb(s, 0.70, 7.01, 10.6, 0.30, self.footer, size=9.8, color=C["muted"], space_after=0)
        self.tb(s, 11.6, 7.01, 1.0, 0.30, str(self.page), size=10, bold=True, color=C["navy"], align=PP_ALIGN.RIGHT, space_after=0)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def add_card(self, slide, x, y, w, h, title: str, body: str, accent=None, bg=None):
        self.rect(slide, x, y, w, h, bg or C["tint"], C["rule"], 0.8)
        self.rect(slide, x, y, w, 0.05, accent or C["blue"])
        self.tb(slide, x + 0.18, y + 0.14, w - 0.36, 0.36, title, size=15, bold=True, color=C["navy"], space_after=2)
        self.tb(slide, x + 0.18, y + 0.52, w - 0.36, h - 0.62, body, size=13.5, color=C["ink"], line_spacing=1.30)

    def add_table(self, slide, x, y, w, h, headers, rows, col_ratios, hl_row=None, font_size=12.5):
        tsh = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tsh.table
        tbl.first_row = True
        for j, r in enumerate(col_ratios):
            tbl.columns[j].width = Inches(w * r)
        for j, htxt in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = C["navy"]
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.08)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = htxt
            r.font.size = Pt(font_size)
            r.font.bold = True
            r.font.color.rgb = C["white"]
            _set_font(r, self.font)
        for i, row in enumerate(rows):
            is_hl = (hl_row is not None and i == hl_row)
            bg = C["hl"] if is_hl else (C["white"] if i % 2 == 0 else C["tint"])
            for j, val in enumerate(row):
                cell = tbl.cell(i + 1, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = bg
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(0.08)
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                r = p.add_run()
                r.text = str(val)
                r.font.size = Pt(font_size)
                r.font.bold = bool(is_hl or j == 0)
                r.font.color.rgb = C["navy"] if (is_hl or j == 0) else C["ink"]
                _set_font(r, self.font)
        return tsh

    def add_image_fit(self, slide, x, y, w, h, img_path: str, caption: str = ""):
        cap_h = 0.28 if caption else 0.0
        avail_h = h - cap_h
        iw, ih = Image.open(img_path).size
        ratio = iw / ih
        if w / avail_h > ratio:
            ph = avail_h
            pw = ph * ratio
        else:
            pw = w
            ph = pw / ratio
        px = x + (w - pw) / 2.0
        py = y + (avail_h - ph) / 2.0
        slide.shapes.add_picture(img_path, Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))
        if caption:
            self.tb(slide, x, y + avail_h + 0.02, w, cap_h, caption, size=10.5, color=C["muted"], align=PP_ALIGN.CENTER, space_after=0)

    def save(self, path: str):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.prs.save(path)
