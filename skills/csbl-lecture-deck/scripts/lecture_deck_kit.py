#!/usr/bin/env python3
"""lecture_deck_kit v2.0 — Programmatic KO (SSU) & EN (EMI Academic) lecture deck builder with zero-overlap geometry."""
from __future__ import annotations

import os
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

THEMES = {
    "ko": {
        "font": "Nanum Gothic",
        "mono": "Consolas",
        "dark": RGBColor(0x06, 0x28, 0x3A),
        "acc": RGBColor(0x00, 0x58, 0x7C),
        "acc2": RGBColor(0x00, 0x8E, 0xAA),
        "acc3": RGBColor(0x64, 0xCC, 0xC9),
        "ink": RGBColor(0x06, 0x28, 0x3A),
        "body": RGBColor(0x2F, 0x3B, 0x44),
        "muted": RGBColor(0x5F, 0x6E, 0x78),
        "rule": RGBColor(0xD3, 0xDB, 0xDF),
        "panel": RGBColor(0xF1, 0xF5, 0xF6),
        "tint": RGBColor(0xE8, 0xF3, 0xF7),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
    },
    "en": {
        "font": "Arial",
        "mono": "Consolas",
        "dark": RGBColor(0x16, 0x2B, 0x4D),
        "acc": RGBColor(0x16, 0x2B, 0x4D),
        "acc2": RGBColor(0x1D, 0x5B, 0x9E),
        "acc3": RGBColor(0x56, 0xB4, 0xE9),
        "ink": RGBColor(0x16, 0x2B, 0x4D),
        "body": RGBColor(0x22, 0x28, 0x31),
        "muted": RGBColor(0x5A, 0x67, 0x76),
        "rule": RGBColor(0xD5, 0xDE, 0xE8),
        "panel": RGBColor(0xF5, 0xF8, 0xFC),
        "tint": RGBColor(0xE9, 0xF0, 0xF8),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
    },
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


class LectureDeck:
    """Clean, anti-AI-slop programmatic lecture PPTX builder (16:9 widescreen)."""

    def __init__(self, lang: str = "ko", footer: str = ""):
        self.lang = lang if lang in THEMES else "ko"
        self.T = THEMES[self.lang]
        self.footer = footer
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.blank = self.prs.slide_layouts[6]
        self.page_num = 0

    def rect(self, slide, x, y, w, h, fill, line=None, line_pt=0.75):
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

    def tb(self, slide, x, y, w, h, text, size=14, bold=False, color=None, mono=False,
           align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.28, space_after=4):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = Pt(4)
        tf.margin_top = tf.margin_bottom = Pt(2)
        fname = self.T["mono"] if mono else self.T["font"]
        col = color or self.T["body"]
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
            _set_font(r, fname)
        return box

    def add_cover(self, kicker: str, title: str, subtitle: str, meta: str):
        s = self.prs.slides.add_slide(self.blank)
        if self.lang == "ko":
            # SSU dark declarative cover
            self.rect(s, 0, 0, 13.333, 7.5, self.T["dark"])
            self.tb(s, 0.85, 1.1, 11.4, 0.4, kicker, size=12, bold=True, color=self.T["acc3"], mono=True)
            t_lines = title.split("\n")
            sz = 34 if (len(t_lines) >= 3 or max(len(x) for x in t_lines) > 22) else 38
            self.tb(s, 0.85, 1.75, 11.5, 2.0, title, size=sz, bold=True, color=self.T["white"], line_spacing=1.18)
            self.rect(s, 0.85, 4.05, 11.5, 0.018, self.T["acc3"])
            self.tb(s, 0.85, 4.35, 11.5, 1.1, subtitle, size=15.5, color=RGBColor(0xDC, 0xE6, 0xEA))
            self.tb(s, 0.85, 6.45, 11.5, 0.45, meta, size=12, color=self.T["acc3"])
        else:
            # Clean academic EMI cover (left navy bar + crisp white canvas)
            self.rect(s, 0, 0, 13.333, 7.5, self.T["white"])
            self.rect(s, 0, 0, 0.36, 7.5, self.T["dark"])
            self.tb(s, 1.0, 1.25, 11.2, 0.4, kicker, size=12.5, bold=True, color=self.T["acc2"], mono=True)
            t_lines = title.split("\n")
            sz = 32 if (len(t_lines) >= 3 or max(len(x) for x in t_lines) > 42) else 36
            self.tb(s, 1.0, 1.85, 11.4, 2.0, title, size=sz, bold=True, color=self.T["dark"], line_spacing=1.16)
            self.rect(s, 1.0, 4.15, 5.8, 0.04, self.T["acc2"])
            self.tb(s, 1.0, 4.45, 11.2, 1.15, subtitle, size=16.5, color=self.T["muted"])
            self.tb(s, 1.0, 6.45, 11.2, 0.45, meta, size=13, bold=True, color=self.T["dark"])
        return s

    def add_slide(self, kicker: str, title: str, lead: str, notes: str = ""):
        """Standard content slide with guaranteed non-overlapping 1-line kicker -> title -> lead -> hairline."""
        self.page_num += 1
        s = self.prs.slides.add_slide(self.blank)
        self.rect(s, 0, 0, 13.333, 7.5, self.T["white"])
        # Wide 1-line kicker (11.8in wide so it NEVER wraps into title!)
        self.tb(s, 0.72, 0.32, 11.8, 0.28, kicker, size=10.5, bold=True, color=self.T["acc2"], mono=True, space_after=0)
        t_sz = 22 if len(title) > 48 else 25
        self.tb(s, 0.72, 0.62, 11.85, 0.54, title, size=t_sz, bold=True, color=self.T["ink"], space_after=0)
        self.tb(s, 0.72, 1.18, 11.85, 0.42, lead, size=13, color=self.T["muted"], space_after=0)
        self.rect(s, 0.72, 1.66, 11.89, 0.015, self.T["rule"])
        # Footer
        self.rect(s, 0.72, 6.92, 11.89, 0.012, self.T["rule"])
        self.tb(s, 0.72, 6.98, 10.6, 0.32, self.footer, size=10, color=self.T["muted"], space_after=0)
        self.tb(s, 11.6, 6.98, 1.0, 0.32, str(self.page_num), size=10, bold=True, color=self.T["acc"], align=PP_ALIGN.RIGHT, space_after=0)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def add_table(self, slide, x, y, w, h, headers, rows, col_ratios, hl_row=None, font_size=12):
        tbl_sh = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tbl_sh.table
        tbl.first_row = True
        for j, r in enumerate(col_ratios):
            tbl.columns[j].width = Inches(w * r)
        for j, htxt in enumerate(headers):
            c = tbl.cell(0, j)
            c.fill.solid()
            c.fill.fore_color.rgb = self.T["acc"]
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = c.margin_right = Inches(0.08)
            p = c.text_frame.paragraphs[0]
            run = p.add_run()
            run.text = htxt
            run.font.size = Pt(font_size)
            run.font.bold = True
            run.font.color.rgb = self.T["white"]
            _set_font(run, self.T["font"])
        for i, row in enumerate(rows):
            is_hl = (hl_row is not None and i == hl_row)
            bg = self.T["tint"] if is_hl else (self.T["white"] if i % 2 == 0 else self.T["panel"])
            for j, val in enumerate(row):
                c = tbl.cell(i + 1, j)
                c.fill.solid()
                c.fill.fore_color.rgb = bg
                c.vertical_anchor = MSO_ANCHOR.MIDDLE
                c.margin_left = c.margin_right = Inches(0.08)
                p = c.text_frame.paragraphs[0]
                run = p.add_run()
                run.text = str(val)
                run.font.size = Pt(font_size)
                run.font.bold = bool(is_hl or j == 0)
                run.font.color.rgb = self.T["ink"] if (is_hl or j == 0) else self.T["body"]
                _set_font(run, self.T["font"])
        return tbl_sh

    def add_image_fit(self, slide, x, y, w, h, img_path: str, caption: str = ""):
        cap_h = 0.30 if caption else 0.0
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
            self.tb(slide, x, y + avail_h + 0.03, w, cap_h, caption, size=10.5, color=self.T["muted"], align=PP_ALIGN.CENTER, space_after=0)

    def add_equation_box(self, slide, x, y, w, h, eq_text: str, note: str = ""):
        self.rect(slide, x, y, w, h, self.T["panel"], self.T["rule"], 0.75)
        self.rect(slide, x, y, 0.055, h, self.T["acc"])
        self.tb(slide, x + 0.18, y + 0.08, w - 0.28, h - (0.34 if note else 0.14), eq_text,
                size=14, bold=True, color=self.T["ink"], mono=True, valign=MSO_ANCHOR.MIDDLE)
        if note:
            self.tb(slide, x + 0.18, y + h - 0.32, w - 0.28, 0.28, note, size=11, color=self.T["muted"], space_after=0)

    def save(self, path: str):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.prs.save(path)
