#!/usr/bin/env python3
"""lecture_deck_kit v2.4 — Editable University Academic Slide Master PPTX builder (+ Native LaTeX OMML Equations).

Design & Editability Guarantees (Stanford/MIT/Beamer Metropolis aesthetic):
1. Native PowerPoint Title Placeholders (<p:ph type="title"/>) on Cover, Section Divider, and
   Content Standard layouts: clearing a title leaves PowerPoint's native "Click to add title" box intact.
2. Clean minimal Slide Master: thin top bar, ONE continuous raised header hairline (y=1.00 in),
   ONE subtle footer hairline (y=7.00 in), optional author credit, and live <a:fld type="slidenum">.
3. Zero stacked/overlapping shapes for effortless professor editing:
   - Every card is ONE single shape with internal text_frame (never 4 stacked rectangles/textboxes).
   - Every code box is ONE single shape with internal text_frame.
   - Image borders use native picture.line (never a separate rectangle behind the image).
   - Body intro (`lead`) + bullets live cleanly together or non-overlapping below y=1.18 in.
   - Zero bottom colored bridge boxes; zero decorative floating divider lines inside slides.
4. Professional LaTeX Math (`add_equation`):
   - Embeds native PowerPoint editable OMML (`<mc:Choice Requires="a14">`) compiled from LaTeX via
     `pandoc`, paired with a 600-dpi Computer Modern LaTeX PNG `<mc:Fallback>` for lossless preview.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import latex_math_kit  # noqa: E402

A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

THEMES = {
    "ko": {
        "font": "Nanum Gothic",
        "mono": "Menlo",
        "primary": RGBColor(0x1B, 0x36, 0x5D),       # Deep Oxford Navy
        "primary_hex": "1B365D",
        "secondary": RGBColor(0x33, 0x5C, 0x85),     # Academic Slate Blue
        "secondary_hex": "335C85",
        "accent": RGBColor(0x9B, 0x2C, 0x2C),        # Classic Academic Crimson (restrained)
        "accent_hex": "9B2C2C",
        "dark": RGBColor(0x16, 0x24, 0x3A),
        "dark_hex": "16243A",
        "acc": RGBColor(0x1B, 0x36, 0x5D),
        "acc2": RGBColor(0x33, 0x5C, 0x85),
        "acc3": RGBColor(0x9B, 0x2C, 0x2C),
        "ink": RGBColor(0x11, 0x18, 0x27),           # Crisp Near-Black
        "ink_hex": "111827",
        "body": RGBColor(0x2D, 0x37, 0x48),          # High-Contrast Dark Slate
        "body_hex": "2D3748",
        "muted": RGBColor(0x64, 0x74, 0x8B),         # Cool Academic Gray
        "muted_hex": "64748B",
        "rule": RGBColor(0xCB, 0xD5, 0xE1),          # Clean Hairline Gray
        "rule_hex": "CBD5E1",
        "faint_rule_hex": "E2E8F0",
        "panel": RGBColor(0xF8, 0xFA, 0xFC),         # Whisper-Quiet Paper Tint
        "panel_hex": "F8FAFC",
        "section_bg_hex": "F6F8FB",                  # Calm Off-White Section Canvas
        "tint": RGBColor(0xED, 0xF2, 0xF7),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
        "white_hex": "FFFFFF",
        "code_bg": RGBColor(0x16, 0x1E, 0x2E),
        "code_fg": RGBColor(0xE2, 0xE8, 0xF0),
    },
    "en": {
        "font": "Arial",
        "mono": "Menlo",
        "primary": RGBColor(0x1B, 0x36, 0x5D),
        "primary_hex": "1B365D",
        "secondary": RGBColor(0x33, 0x5C, 0x85),
        "secondary_hex": "335C85",
        "accent": RGBColor(0x8C, 0x15, 0x15),
        "accent_hex": "8C1515",
        "dark": RGBColor(0x16, 0x24, 0x3A),
        "dark_hex": "16243A",
        "acc": RGBColor(0x1B, 0x36, 0x5D),
        "acc2": RGBColor(0x33, 0x5C, 0x85),
        "acc3": RGBColor(0x8C, 0x15, 0x15),
        "ink": RGBColor(0x11, 0x18, 0x27),
        "ink_hex": "111827",
        "body": RGBColor(0x2D, 0x37, 0x48),
        "body_hex": "2D3748",
        "muted": RGBColor(0x64, 0x74, 0x8B),
        "muted_hex": "64748B",
        "rule": RGBColor(0xCB, 0xD5, 0xE1),
        "rule_hex": "CBD5E1",
        "faint_rule_hex": "E2E8F0",
        "panel": RGBColor(0xF8, 0xFA, 0xFC),
        "panel_hex": "F8FAFC",
        "section_bg_hex": "F6F8FB",
        "tint": RGBColor(0xED, 0xF2, 0xF7),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
        "white_hex": "FFFFFF",
        "code_bg": RGBColor(0x16, 0x1E, 0x2E),
        "code_fg": RGBColor(0xE2, 0xE8, 0xF0),
    },
}


def _emu(inches: float) -> int:
    return int(round(inches * 914400))


def _set_font(run, name: str):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(f"{A_NS}{tag.split(':')[1]}")
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", name)


def _disable_bullet(paragraph):
    """Explicitly set <a:buNone/> so placeholders never render stray bullet dots."""
    pPr = paragraph._p.get_or_add_pPr()
    for tag in ("buNone", "buAutoNum", "buChar", "buBlip"):
        old = pPr.find(f"{A_NS}{tag}")
        if old is not None:
            pPr.remove(old)
    pPr.append(OxmlElement("a:buNone"))


def _clear_shape_shadow(sh):
    """Disable both direct and theme-style drop shadows (PowerPoint & LibreOffice)."""
    sh.shadow.inherit = False
    spPr = sh._element.spPr
    old_eff = spPr.find(f"{A_NS}effectLst")
    if old_eff is not None:
        spPr.remove(old_eff)
    spPr.append(OxmlElement("a:effectLst"))
    style = sh._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if style is not None:
        eff_ref = style.find(f"{A_NS}effectRef")
        if eff_ref is not None:
            eff_ref.set("idx", "0")


def _style_placeholder(
    sh,
    x: float,
    y: float,
    w: float,
    h: float,
    sz_pt: float,
    hex_col: str,
    font: str,
    bold: bool = True,
    align: str = "l",
    anchor: str = "b",
):
    sh.left = Inches(x)
    sh.top = Inches(y)
    sh.width = Inches(w)
    sh.height = Inches(h)
    txBody = sh._element.txBody
    bodyPr = txBody.find(f"{A_NS}bodyPr")
    if bodyPr is not None:
        bodyPr.set("anchor", anchor)
        bodyPr.set("lIns", "36000")
        bodyPr.set("rIns", "36000")
        bodyPr.set("tIns", "18000")
        bodyPr.set("bIns", "18000")
        bodyPr.set("wrap", "square")

    old_lst = txBody.find(f"{A_NS}lstStyle")
    if old_lst is not None:
        txBody.remove(old_lst)
    sz = int(round(sz_pt * 100))
    b_attr = "1" if bold else "0"
    new_lst = parse_xml(
        f"""<a:lstStyle {nsdecls("a")}>
          <a:lvl1pPr algn="{align}" marL="0" indent="0">
            <a:buNone/>
            <a:defRPr lang="ko-KR" sz="{sz}" b="{b_attr}">
              <a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill>
              <a:latin typeface="{font}"/><a:ea typeface="{font}"/><a:cs typeface="{font}"/>
            </a:defRPr>
          </a:lvl1pPr>
        </a:lstStyle>"""
    )
    txBody.insert(1, new_lst)


def _xml_rect(sp_id: int, name: str, x: float, y: float, w: float, h: float, hex_fill: str):
    return parse_xml(
        f"""<p:sp {nsdecls("a", "p", "r")}>
          <p:nvSpPr>
            <p:cNvPr id="{sp_id}" name="{xml_escape(name)}"/>
            <p:cNvSpPr/>
            <p:nvPr/>
          </p:nvSpPr>
          <p:spPr>
            <a:xfrm><a:off x="{_emu(x)}" y="{_emu(y)}"/><a:ext cx="{_emu(w)}" cy="{_emu(h)}"/></a:xfrm>
            <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
            <a:solidFill><a:srgbClr val="{hex_fill}"/></a:solidFill>
            <a:ln><a:noFill/></a:ln>
          </p:spPr>
        </p:sp>"""
    )


def _xml_textbox(
    sp_id: int,
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    hex_col: str,
    sz_pt: float = 9.2,
    bold: bool = False,
    align: str = "l",
    font: str = "Nanum Gothic",
    is_slidenum: bool = False,
):
    sz = int(round(sz_pt * 100))
    b_attr = "1" if bold else "0"
    if is_slidenum:
        run_xml = f"""<a:fld id="{{11111111-2222-3333-4444-555555555555}}" type="slidenum">
          <a:rPr lang="ko-KR" sz="{sz}" b="{b_attr}"><a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill><a:latin typeface="{font}"/><a:ea typeface="{font}"/></a:rPr>
          <a:t>‹#›</a:t>
        </a:fld>"""
    else:
        run_xml = f"""<a:r>
          <a:rPr lang="ko-KR" sz="{sz}" b="{b_attr}"><a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill><a:latin typeface="{font}"/><a:ea typeface="{font}"/></a:rPr>
          <a:t>{xml_escape(text)}</a:t>
        </a:r>"""
    return parse_xml(
        f"""<p:sp {nsdecls("a", "p", "r")}>
          <p:nvSpPr>
            <p:cNvPr id="{sp_id}" name="{xml_escape(name)}"/>
            <p:cNvSpPr txBox="1"/>
            <p:nvPr/>
          </p:nvSpPr>
          <p:spPr>
            <a:xfrm><a:off x="{_emu(x)}" y="{_emu(y)}"/><a:ext cx="{_emu(w)}" cy="{_emu(h)}"/></a:xfrm>
            <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
            <a:noFill/>
          </p:spPr>
          <p:txBody>
            <a:bodyPr wrap="square" lIns="36000" tIns="18000" rIns="36000" bIns="18000"/>
            <a:lstStyle/>
            <a:p><a:pPr algn="{align}"/>{run_xml}</a:p>
          </p:txBody>
        </p:sp>"""
    )


def _set_solid_bg(layout_or_master, hex_color: str):
    bg = layout_or_master.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor.from_string(hex_color)


class LectureDeck:
    """Clean, high-editability University Academic Slide Master PPTX builder (16:9)."""

    def __init__(self, lang: str = "ko", footer: str = "", show_slide_number: bool = True):
        self.lang = lang if lang in THEMES else "ko"
        self.T = THEMES[self.lang]
        self.footer = footer.strip()
        self.show_slide_number = show_slide_number

        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)

        self._setup_slide_master_layouts()

    def _setup_slide_master_layouts(self):
        font = self.T["font"]
        _set_solid_bg(self.prs.slide_master, self.T["white_hex"])

        # 1. Cover Layout (slide_layouts[0]) — native Title(0) & Subtitle(1) placeholders
        self.layout_cover = self.prs.slide_layouts[0]
        self.layout_cover.name = "Lecture Cover"
        _set_solid_bg(self.layout_cover, self.T["white_hex"])
        for sh in list(self.layout_cover.shapes):
            if sh.is_placeholder and sh.placeholder_format.idx == 0:
                _style_placeholder(sh, 1.05, 1.85, 11.20, 1.75, sz_pt=38, hex_col=self.T["primary_hex"], font=font, bold=True, anchor="b")
            elif sh.is_placeholder and sh.placeholder_format.idx == 1:
                _style_placeholder(sh, 1.05, 4.18, 11.20, 1.15, sz_pt=16.5, hex_col=self.T["body_hex"], font=font, bold=False, anchor="t")
            else:
                sh._element.getparent().remove(sh._element)

        cov_tree = self.layout_cover._element.cSld.spTree
        cov_tree.insert(2, _xml_rect(201, "CoverLeftSpine", 0, 0, 0.32, 7.5, self.T["primary_hex"]))
        cov_tree.insert(3, _xml_rect(202, "CoverAccentRule", 1.05, 3.88, 3.40, 0.032, self.T["accent_hex"]))

        # 2. Section Divider Layout (slide_layouts[2]) — native Title(0) & Subtitle(1) placeholders
        self.layout_section = self.prs.slide_layouts[2]
        self.layout_section.name = "Section Divider"
        _set_solid_bg(self.layout_section, self.T["section_bg_hex"])
        for sh in list(self.layout_section.shapes):
            if sh.is_placeholder and sh.placeholder_format.idx == 0:
                _style_placeholder(sh, 1.05, 2.45, 11.20, 1.25, sz_pt=32, hex_col=self.T["primary_hex"], font=font, bold=True, anchor="b")
            elif sh.is_placeholder and sh.placeholder_format.idx == 1:
                _style_placeholder(sh, 1.05, 4.12, 11.00, 1.15, sz_pt=15.5, hex_col=self.T["body_hex"], font=font, bold=False, anchor="t")
            else:
                sh._element.getparent().remove(sh._element)

        sec_tree = self.layout_section._element.cSld.spTree
        sec_tree.insert(2, _xml_rect(301, "SectionLeftSpine", 0, 0, 0.20, 7.5, self.T["primary_hex"]))
        sec_tree.insert(3, _xml_rect(302, "SectionAccentRule", 1.05, 3.88, 2.40, 0.032, self.T["accent_hex"]))
        if self.footer:
            sec_tree.append(
                _xml_textbox(303, "SectionFooterCredit", 1.05, 6.98, 9.8, 0.30, self.footer, self.T["muted_hex"], sz_pt=9.2, font=font)
            )

        # 3. Content Standard Layout (slide_layouts[5]: Title Only)
        #    -> Native Title Placeholder + thin top bar + ONE raised header rule (y=1.00) + ONE footer rule (y=7.00)
        self.layout_content = self.prs.slide_layouts[5]
        self.layout_content.name = "Content Standard"
        _set_solid_bg(self.layout_content, self.T["white_hex"])
        for sh in list(self.layout_content.shapes):
            if sh.is_placeholder and sh.placeholder_format.idx == 0:
                _style_placeholder(sh, 0.72, 0.22, 11.89, 0.70, sz_pt=23.5, hex_col=self.T["primary_hex"], font=font, bold=True, anchor="b")
            else:
                sh._element.getparent().remove(sh._element)

        cnt_tree = self.layout_content._element.cSld.spTree
        cnt_tree.insert(2, _xml_rect(401, "MasterTopBar", 0, 0, 13.333, 0.042, self.T["primary_hex"]))
        cnt_tree.insert(3, _xml_rect(402, "MasterHeaderRule", 0.72, 1.00, 11.89, 0.015, self.T["rule_hex"]))
        cnt_tree.insert(4, _xml_rect(403, "MasterFooterRule", 0.72, 7.00, 11.89, 0.010, self.T["faint_rule_hex"]))
        if self.footer:
            cnt_tree.append(
                _xml_textbox(404, "MasterFooterCredit", 0.72, 7.05, 9.8, 0.28, self.footer, self.T["muted_hex"], sz_pt=9.2, font=font)
            )
        if self.show_slide_number:
            cnt_tree.append(
                _xml_textbox(405, "MasterSlideNumber", 11.60, 7.05, 1.01, 0.28, "", self.T["primary_hex"], sz_pt=9.2, bold=True, align="r", font=font, is_slidenum=True)
            )

    def _fill_placeholder_text(self, ph_shape, text: str, sz_pt: float | None = None, bold: bool | None = None, color: RGBColor | None = None):
        tf = ph_shape.text_frame
        tf.word_wrap = True
        tf.clear()
        for i, line in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            _disable_bullet(p)
            r = p.add_run()
            r.text = line
            if sz_pt is not None:
                r.font.size = Pt(sz_pt)
            if bold is not None:
                r.font.bold = bold
            if color is not None:
                r.font.color.rgb = color
            _set_font(r, self.T["font"])

    def tb(
        self,
        slide,
        x,
        y,
        w,
        h,
        text,
        size=14,
        bold=False,
        color=None,
        mono=False,
        align=PP_ALIGN.LEFT,
        valign=MSO_ANCHOR.TOP,
        line_spacing=1.28,
        space_after=4,
    ):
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

    def add_bullets(
        self,
        slide,
        x,
        y,
        w,
        h,
        items: list[tuple[str, str]],
        size=13.5,
        space_after=8,
        line_spacing=1.28,
        intro: str = "",
    ):
        """Single unified textbox supporting an optional intro sentence + clean bullets (1 shape total)."""
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Pt(4)
        tf.margin_top = tf.margin_bottom = Pt(2)
        first = True

        if intro:
            p0 = tf.paragraphs[0]
            p0.line_spacing = 1.28
            p0.space_after = Pt(space_after + 4)
            ri = p0.add_run()
            ri.text = intro
            ri.font.size = Pt(size + 0.5)
            ri.font.bold = False
            ri.font.color.rgb = self.T["ink"]
            _set_font(ri, self.T["font"])
            first = False

        for lead, body in items:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.line_spacing = line_spacing
            p.space_after = Pt(space_after)
            r0 = p.add_run()
            r0.text = "• "
            r0.font.size = Pt(size)
            r0.font.bold = True
            r0.font.color.rgb = self.T["accent"]
            _set_font(r0, self.T["font"])
            if lead:
                r1 = p.add_run()
                r1.text = lead + (": " if body else "")
                r1.font.size = Pt(size)
                r1.font.bold = True
                r1.font.color.rgb = self.T["ink"]
                _set_font(r1, self.T["font"])
            if body:
                r2 = p.add_run()
                r2.text = body
                r2.font.size = Pt(size)
                r2.font.bold = False
                r2.font.color.rgb = self.T["body"]
                _set_font(r2, self.T["font"])
        return box

    def add_card(
        self,
        slide,
        x,
        y,
        w,
        h,
        title: str,
        body: str,
        subtitle_tag: str = "",
        accent=None,
        fill=None,
        title_size=14.0,
        body_size=12.8,
    ):
        """SINGLE-SHAPE editable academic card: 1 rectangle with internal title + optional tag + body.

        Moving, resizing, or editing text in PowerPoint operates on ONE unified object (zero stacked layers).
        """
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill or self.T["panel"]
        sh.line.color.rgb = self.T["rule"]
        sh.line.width = Pt(0.85)
        _clear_shape_shadow(sh)

        tf = sh.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = Inches(0.20)
        tf.margin_top = Inches(0.18)
        tf.margin_bottom = Inches(0.14)

        p0 = tf.paragraphs[0]
        p0.alignment = PP_ALIGN.LEFT
        p0.space_after = Pt(6 if subtitle_tag else 8)
        rt = p0.add_run()
        rt.text = title
        rt.font.size = Pt(title_size)
        rt.font.bold = True
        rt.font.color.rgb = accent or self.T["primary"]
        _set_font(rt, self.T["font"])

        if subtitle_tag:
            pt = tf.add_paragraph()
            pt.alignment = PP_ALIGN.LEFT
            pt.space_after = Pt(9)
            rtag = pt.add_run()
            rtag.text = subtitle_tag
            rtag.font.size = Pt(11.5)
            rtag.font.bold = True
            rtag.font.color.rgb = self.T["accent"]
            _set_font(rtag, self.T["font"])

        for line in body.split("\n"):
            p = tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 1.30
            p.space_after = Pt(4 if line.strip() else 2)
            rb = p.add_run()
            rb.text = line
            rb.font.size = Pt(body_size)
            rb.font.bold = False
            rb.font.color.rgb = self.T["body"]
            _set_font(rb, self.T["font"])
        return sh

    def add_cover(self, kicker: str, title: str, subtitle: str, author_line: str = "", notes: str = ""):
        s = self.prs.slides.add_slide(self.layout_cover)
        if kicker:
            self.tb(s, 1.05, 1.35, 11.0, 0.36, kicker, size=11.5, bold=True, color=self.T["accent"], mono=True)
        t_lines = title.split("\n")
        sz = 34 if (len(t_lines) >= 3 or max(len(x) for x in t_lines) > 22) else 38
        self._fill_placeholder_text(s.shapes.title, title, sz_pt=sz, bold=True, color=self.T["primary"])
        for ph in s.placeholders:
            if ph.placeholder_format.idx == 1:
                self._fill_placeholder_text(ph, subtitle, sz_pt=16.5, bold=False, color=self.T["body"])
                break
        if author_line:
            self.tb(s, 1.05, 6.45, 11.0, 0.40, author_line, size=12.5, bold=False, color=self.T["muted"])
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def add_section_divider(self, part_tag: str, title: str, lead: str, notes: str = ""):
        s = self.prs.slides.add_slide(self.layout_section)
        if part_tag:
            self.tb(s, 1.05, 1.98, 11.0, 0.38, part_tag, size=13.0, bold=True, color=self.T["accent"], mono=True)
        self._fill_placeholder_text(s.shapes.title, title, sz_pt=32, bold=True, color=self.T["primary"])
        for ph in s.placeholders:
            if ph.placeholder_format.idx == 1:
                self._fill_placeholder_text(ph, lead, sz_pt=15.5, bold=False, color=self.T["body"])
                break
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def add_slide(self, title: str, lead: str = "", notes: str = ""):
        """Content slide using real Slide Master Title Placeholder + raised header rule (y=1.00 in).

        If `lead` is given, it is placed inside the slide body BELOW the rule (y=1.18 in).
        """
        s = self.prs.slides.add_slide(self.layout_content)
        t_sz = 21.5 if len(title) > 38 else 24.0
        self._fill_placeholder_text(s.shapes.title, title, sz_pt=t_sz, bold=True, color=self.T["primary"])

        body_y = 1.24
        if lead:
            self.tb(s, 0.72, 1.18, 11.89, 0.44, lead, size=13.8, bold=False, color=self.T["body"], space_after=0)
            body_y = 1.74
        s._body_y = body_y

        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def add_figure_slide(
        self,
        title: str,
        lead: str,
        img_path: str,
        caption: str,
        bullets: list[tuple[str, str]] | None = None,
        mode: str = "top_fig",
        notes: str = "",
    ):
        """High-editability visual slide: ONLY 3-4 non-overlapping objects total (Title + Lead + Image + Bullets)."""
        s = self.add_slide(title=title, lead=lead, notes=notes)
        top_y = getattr(s, "_body_y", 1.74)
        bot_limit = 6.76  # clean academic bottom margin, zero bottom colored boxes

        if mode == "full_fig" or not bullets:
            self.add_image_fit(s, 0.72, top_y, 11.89, bot_limit - top_y, img_path, caption=caption)
        elif mode == "split_left_fig":
            # Generous whitespace gap (no floating vertical divider line to clutter editing!)
            self.add_image_fit(s, 0.72, top_y + 0.06, 6.65, bot_limit - top_y - 0.12, img_path, caption=caption)
            self.add_bullets(s, 7.75, top_y + 0.14, 4.86, bot_limit - top_y - 0.20, bullets, size=13.2, space_after=12)
        elif mode == "split_right_fig":
            self.add_bullets(s, 0.72, top_y + 0.14, 4.86, bot_limit - top_y - 0.20, bullets, size=13.2, space_after=12)
            self.add_image_fit(s, 5.82, top_y + 0.06, 6.79, bot_limit - top_y - 0.12, img_path, caption=caption)
        else:  # top_fig
            avail = bot_limit - top_y
            ratio = 0.58 if len(bullets) >= 4 else 0.63
            fig_h = avail * ratio
            self.add_image_fit(s, 0.72, top_y, 11.89, fig_h, img_path, caption=caption)
            bul_y = top_y + fig_h + 0.16
            self.add_bullets(s, 0.72, bul_y, 11.89, bot_limit - bul_y, bullets, size=12.8, space_after=6)
        return s

    def add_table(self, slide, x, y, w, h, headers, rows, col_ratios, hl_row=None, font_size=12.0):
        tbl_sh = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tbl_sh.table
        tbl.first_row = True
        for j, r in enumerate(col_ratios):
            tbl.columns[j].width = Inches(w * r)
        for j, htxt in enumerate(headers):
            c = tbl.cell(0, j)
            c.fill.solid()
            c.fill.fore_color.rgb = self.T["primary"]
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = c.margin_right = Inches(0.10)
            c.margin_top = c.margin_bottom = Inches(0.06)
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
                c.margin_left = c.margin_right = Inches(0.10)
                c.margin_top = c.margin_bottom = Inches(0.06)
                p = c.text_frame.paragraphs[0]
                run = p.add_run()
                run.text = str(val)
                run.font.size = Pt(font_size)
                run.font.bold = bool(is_hl or j == 0)
                run.font.color.rgb = self.T["primary"] if j == 0 else self.T["body"]
                _set_font(run, self.T["font"])
        return tbl_sh

    def add_image_fit(self, slide, x, y, w, h, img_path: str, caption: str = "", border: bool = False):
        """Insert scaled image with optional native border directly ON the picture (zero stacked rect behind it)."""
        cap_h = 0.28 if caption else 0.0
        avail_h = max(0.5, h - cap_h - (0.06 if caption else 0.0))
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
        pic = slide.shapes.add_picture(img_path, Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))
        if border:
            pic.line.color.rgb = self.T["rule"]
            pic.line.width = Pt(0.75)
        if caption:
            cap_y = py + ph + 0.06
            self.tb(slide, x, cap_y, w, cap_h, caption, size=10.2, color=self.T["muted"], align=PP_ALIGN.CENTER, space_after=0)
        return pic

    def add_code_box(self, slide, x, y, w, h, code: str, title: str = "", font_size=11.0):
        """SINGLE-SHAPE editable code block: 1 rectangle containing optional title line + code text."""
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = self.T["code_bg"]
        sh.line.color.rgb = self.T["primary"]
        sh.line.width = Pt(0.75)
        _clear_shape_shadow(sh)

        tf = sh.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = Inches(0.18)
        tf.margin_top = tf.margin_bottom = Inches(0.14)

        first = True
        if title:
            p0 = tf.paragraphs[0]
            p0.alignment = PP_ALIGN.LEFT
            p0.space_after = Pt(8)
            r0 = p0.add_run()
            r0.text = f"# {title}"
            r0.font.size = Pt(font_size)
            r0.font.bold = True
            r0.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)
            _set_font(r0, self.T["mono"])
            first = False

        for line in code.split("\n"):
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 1.24
            p.space_after = Pt(0)
            r = p.add_run()
            r.text = line
            r.font.size = Pt(font_size)
            r.font.color.rgb = self.T["code_fg"]
            _set_font(r, self.T["mono"])
        return sh

    def add_equation(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        latex: str,
        font_size_pt: float = 17.0,
        color_hex: str | None = None,
        mode: str = "hybrid",
        panel: bool = True,
    ):
        """Insert a professional LaTeX equation (native PowerPoint OMML + 600-dpi Computer Modern fallback)."""
        col_hex = color_hex or self.T["primary_hex"]
        p_fill = self.T["panel"] if panel else None
        p_border = self.T["rule"] if panel else None
        return latex_math_kit.add_latex_equation(
            slide,
            x,
            y,
            w,
            h,
            latex,
            font_size_pt=font_size_pt,
            color_hex=col_hex,
            mode=mode,
            panel_fill=p_fill,
            panel_border=p_border,
        )

    def save(self, path: str):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.prs.save(path)
