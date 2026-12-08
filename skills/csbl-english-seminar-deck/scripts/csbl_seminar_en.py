#!/usr/bin/env python3
"""
CSBL English Academic Seminar Deck Builder (v3.0 — Human-Editable Flat Architecture)
====================================================================================
Reusable PPTX template for international conferences, invited talks, and English
academic seminars from CSBL (Soongsil University).

Key Engineering Principles (v3.0):
  1. True PowerPoint Slide Master & 4 Named Slide Layouts (`CSBL_Seminar_Master`):
     - `Seminar_Cover`   (showMasterSp=0): sleek left spine + centered accent bar on Layout,
       4 native placeholders (`ctrTitle`, `subTitle`, Venue `idx=11`, Date `idx=12`).
     - `Seminar_Content` (showMasterSp=1): header/footer hairlines on Layout, reusable lab
       footer (`CSBL, Soongsil University`) & live `<a:fld type="slidenum">` on Master,
       native Title (`idx=0`) & Kicker (`idx=10`) placeholders.
     - `Seminar_Divider` (showMasterSp=1): right tint panel, teal accent bar & live slide num
       on Layout, native Section Title (`idx=0`) & Subtitle (`idx=1`) placeholders.
     - `Seminar_Closing` (showMasterSp=0): bookended Thank You spine & centered accent bar on
       Layout, 5 native placeholders (`ctrTitle`, `subTitle`, Badge, Date, Contact).
  2. Native OOXML Placeholders (`hasCustomPrompt="1"`, `<a:buNone/>`, `marL=0 indent=0`):
     - Deleting text in any title/kicker/presenter/date box in PowerPoint or Keynote
       automatically restores the styled placeholder prompt in place.
  3. Human-Editable Flat-Object Components (ZERO Stacked Decorative Layers):
     - Every logical card (`add_note_block`) is **1 single filled shape** with heading + body
       paragraphs inside its own `text_frame` (1 click to move, resize, edit, or delete).
     - Every KPI bar (`add_metric_strip`) is **1 single native 1xN PowerPoint table**.
     - Every workflow (`add_step_flow`) uses **1 self-contained shape per step** (zero layered
       ovals/top-bars/nested textboxes).
     - Every section heading (`add_section_label`) is **1 single textbox**.
     - Every decorative rule/spine lives strictly on the Slide Master or Slide Layout.
  4. Typography & Keynote Safety:
     - Single cross-platform font (`Arial`, also written to `theme1.xml` fontScheme).
     - Strict Okabe-Ito academic colorblind-safe palette.
     - Zero drop-shadows, zero `notes_slide` XML (Keynote hang safe).
"""
from __future__ import annotations

import os
import uuid
from typing import Sequence, Union
from xml.sax.saxutils import escape as xml_escape

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

# ── Strict Okabe-Ito Academic Editorial Palette ──────────────────────────────
COLORS = {
    "navy":     RGBColor(0x13, 0x29, 0x4B),  # Deep Academic Navy (titles, table rules)
    "blue":     RGBColor(0x00, 0x72, 0xB2),  # Science Blue (kickers, primary emphasis)
    "sky":      RGBColor(0x8E, 0xC5, 0xFC),  # Soft Ice Blue (subtle accent)
    "teal":     RGBColor(0x00, 0x9E, 0x73),  # Academic Teal (gains, positive highlights)
    "teal_bg":  RGBColor(0xEE, 0xF8, 0xF5),  # Soft Teal Wash (positive callouts)
    "amber":    RGBColor(0xB4, 0x53, 0x09),  # Academic Amber (caveats, small-sample notes)
    "amber_bg": RGBColor(0xFD, 0xF6, 0xEE),  # Soft Amber Wash (caveat callouts)
    "ink":      RGBColor(0x1B, 0x24, 0x30),  # Primary body charcoal
    "muted":    RGBColor(0x5A, 0x67, 0x76),  # Secondary text, captions, footer
    "rule":     RGBColor(0xD5, 0xDE, 0xE6),  # Hairline dividers & card borders
    "rule_lt":  RGBColor(0xE5, 0xEB, 0xF1),  # Subtle table row rules
    "tint":     RGBColor(0xF5, 0xF8, 0xFC),  # Airy ice-gray card/table wash
    "hl":       RGBColor(0xE6, 0xF1, 0xFA),  # Table winning row highlight
    "white":    RGBColor(0xFF, 0xFF, 0xFF),  # Pure academic white canvas
}

SLIDE_W   = 13.333
SLIDE_H   = 7.500
MARGIN_X  = 0.68
CONTENT_W = SLIDE_W - 2 * MARGIN_X   # 11.973 in
BODY_TOP  = 1.44
FOOT_LINE = 6.92
EMU_PER_IN = 914400
COVER_CX  = 6.825  # Optical horizontal center between 0.50in left spine & 0.18in right edge

RichSegments = Sequence[tuple[str, str]]
CellValue = Union[str, RichSegments]

_STYLES: dict[str, tuple[bool, bool, RGBColor]] = {
    "normal":       (False, False, COLORS["ink"]),
    "bold":         (True,  False, COLORS["navy"]),
    "italic":       (False, True,  COLORS["ink"]),
    "bold_italic":  (True,  True,  COLORS["navy"]),
    "blue":         (True,  False, COLORS["blue"]),
    "teal":         (True,  False, COLORS["teal"]),
    "amber":        (True,  False, COLORS["amber"]),
    "muted":        (False, False, COLORS["muted"]),
    "muted_bold":   (True,  False, COLORS["muted"]),
    "muted_italic": (False, True,  COLORS["muted"]),
}


# ── ECMA-376 Strict OOXML Helpers (Master, Layouts, Native Placeholders) ─────
def _xml_rect(sp_id: int, name: str, x: float, y: float, w: float, h: float, hex_col: str):
    return parse_xml(f"""
    <p:sp {nsdecls("a", "r", "p")}>
      <p:nvSpPr>
        <p:cNvPr id="{sp_id}" name="{xml_escape(name)}"/>
        <p:cNvSpPr/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm>
          <a:off x="{int(round(x * EMU_PER_IN))}" y="{int(round(y * EMU_PER_IN))}"/>
          <a:ext cx="{int(round(w * EMU_PER_IN))}" cy="{int(round(h * EMU_PER_IN))}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill>
        <a:ln><a:noFill/></a:ln>
        <a:effectLst/>
      </p:spPr>
    </p:sp>
    """)


def _xml_textbox(sp_id: int, name: str, x: float, y: float, w: float, h: float,
                 text: str, sz_pt: float, hex_col: str, bold: bool = False,
                 align: str = "l", font: str = "Arial"):
    b_attr = ' b="1"' if bold else ""
    sz = int(round(sz_pt * 100))
    return parse_xml(f"""
    <p:sp {nsdecls("a", "r", "p")}>
      <p:nvSpPr>
        <p:cNvPr id="{sp_id}" name="{xml_escape(name)}"/>
        <p:cNvSpPr txBox="1"/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm>
          <a:off x="{int(round(x * EMU_PER_IN))}" y="{int(round(y * EMU_PER_IN))}"/>
          <a:ext cx="{int(round(w * EMU_PER_IN))}" cy="{int(round(h * EMU_PER_IN))}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:noFill/>
        <a:ln><a:noFill/></a:ln>
        <a:effectLst/>
      </p:spPr>
      <p:txBody>
        <a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/>
        <a:lstStyle/>
        <a:p>
          <a:pPr algn="{align}"/>
          <a:r>
            <a:rPr lang="en-US" sz="{sz}"{b_attr}>
              <a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill>
              <a:latin typeface="{xml_escape(font)}"/>
              <a:ea typeface="{xml_escape(font)}"/>
              <a:cs typeface="{xml_escape(font)}"/>
            </a:rPr>
            <a:t>{xml_escape(text)}</a:t>
          </a:r>
        </a:p>
      </p:txBody>
    </p:sp>
    """)


def _xml_slidenum(sp_id: int, name: str, x: float, y: float, w: float, h: float,
                  sz_pt: float, hex_col: str, bold: bool = True,
                  align: str = "r", font: str = "Arial"):
    """ECMA-376 strict automatic slide number field (<a:fld type='slidenum'>)."""
    b_attr = ' b="1"' if bold else ""
    sz = int(round(sz_pt * 100))
    guid = "{" + str(uuid.uuid4()).upper() + "}"
    return parse_xml(f"""
    <p:sp {nsdecls("a", "r", "p")}>
      <p:nvSpPr>
        <p:cNvPr id="{sp_id}" name="{xml_escape(name)}"/>
        <p:cNvSpPr txBox="1"/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm>
          <a:off x="{int(round(x * EMU_PER_IN))}" y="{int(round(y * EMU_PER_IN))}"/>
          <a:ext cx="{int(round(w * EMU_PER_IN))}" cy="{int(round(h * EMU_PER_IN))}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:noFill/>
        <a:ln><a:noFill/></a:ln>
        <a:effectLst/>
      </p:spPr>
      <p:txBody>
        <a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/>
        <a:lstStyle/>
        <a:p>
          <a:pPr algn="{align}"/>
          <a:fld id="{guid}" type="slidenum">
            <a:rPr lang="en-US" sz="{sz}"{b_attr} smtClean="0">
              <a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill>
              <a:latin typeface="{xml_escape(font)}"/>
              <a:ea typeface="{xml_escape(font)}"/>
              <a:cs typeface="{xml_escape(font)}"/>
            </a:rPr>
            <a:t>‹#›</a:t>
          </a:fld>
        </a:p>
      </p:txBody>
    </p:sp>
    """)


def _xml_placeholder(sp_id: int, name: str, ph_type: str, idx: int | None,
                     x: float, y: float, w: float, h: float,
                     sz_pt: float, hex_col: str, bold: bool = True,
                     align: str = "l", anchor: str = "ctr",
                     prompt: str = "Click to add title", font: str = "Arial"):
    """
    Native OOXML Slide Layout placeholder (<p:ph hasCustomPrompt="1">) with zero
    auto-bullet and zero hanging indent so deleting text on any slide restores
    the exact styled prompt box automatically.
    """
    b_attr = ' b="1"' if bold else ""
    sz = int(round(sz_pt * 100))
    idx_attr = f' idx="{idx}"' if idx is not None else ""
    return parse_xml(f"""
    <p:sp {nsdecls("a", "r", "p")}>
      <p:nvSpPr>
        <p:cNvPr id="{sp_id}" name="{xml_escape(name)}"/>
        <p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>
        <p:nvPr><p:ph type="{ph_type}"{idx_attr} hasCustomPrompt="1"/></p:nvPr>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm>
          <a:off x="{int(round(x * EMU_PER_IN))}" y="{int(round(y * EMU_PER_IN))}"/>
          <a:ext cx="{int(round(w * EMU_PER_IN))}" cy="{int(round(h * EMU_PER_IN))}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:noFill/>
        <a:ln><a:noFill/></a:ln>
        <a:effectLst/>
      </p:spPr>
      <p:txBody>
        <a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"/>
        <a:lstStyle>
          <a:lvl1pPr marL="0" indent="0" algn="{align}">
            <a:buNone/>
            <a:defRPr lang="en-US" sz="{sz}"{b_attr}>
              <a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill>
              <a:latin typeface="{xml_escape(font)}"/>
              <a:ea typeface="{xml_escape(font)}"/>
              <a:cs typeface="{xml_escape(font)}"/>
            </a:defRPr>
          </a:lvl1pPr>
        </a:lstStyle>
        <a:p>
          <a:pPr marL="0" indent="0" algn="{align}"><a:buNone/></a:pPr>
          <a:r>
            <a:rPr lang="en-US" sz="{sz}"{b_attr}>
              <a:solidFill><a:srgbClr val="{hex_col}"/></a:solidFill>
              <a:latin typeface="{xml_escape(font)}"/>
              <a:ea typeface="{xml_escape(font)}"/>
              <a:cs typeface="{xml_escape(font)}"/>
            </a:rPr>
            <a:t>{xml_escape(prompt)}</a:t>
          </a:r>
        </a:p>
      </p:txBody>
    </p:sp>
    """)


def _set_run_font(run, font_name: str = "Arial") -> None:
    run.font.name = font_name
    rPr = run._r.get_or_add_rPr()
    a_ns = rPr.nsmap["a"]
    for tag in ("ea", "cs"):
        for old in rPr.findall(f"{{{a_ns}}}{tag}"):
            rPr.remove(old)
        el = OxmlElement(f"a:{tag}")
        el.set("typeface", font_name)
        rPr.append(el)


def _strip_shadow(shape) -> None:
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


def _set_cell_borders(cell, top=None, bottom=None, left=None, right=None) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    spec = {"lnT": top, "lnB": bottom, "lnL": left, "lnR": right}
    for edge, cfg in spec.items():
        for old in tcPr.findall(f"{{{a_ns}}}{edge}"):
            tcPr.remove(old)
        ln = OxmlElement(f"a:{edge}")
        if cfg is not None:
            hex_col, w_pt = cfg
            ln.set("w", str(int(round(w_pt * 12700))))
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            ln.set("algn", "ctr")
            solid = OxmlElement("a:solidFill")
            rgb = OxmlElement("a:srgbClr")
            rgb.set("val", hex_col)
            solid.append(rgb)
            ln.append(solid)
        else:
            ln.append(OxmlElement("a:noFill"))
        tcPr.append(ln)


def _clear_shapes(container) -> None:
    for sp in list(container.shapes):
        sp._element.getparent().remove(sp._element)


def _set_solid_bg(container, hex_col: str = "FFFFFF") -> None:
    fill = container.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(hex_col)


def _ensure_no_bullet(paragraph) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("marL", "0")
    pPr.set("indent", "0")
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    if pPr.find(f"{{{a_ns}}}buNone") is None:
        pPr.append(OxmlElement("a:buNone"))


class AcademicSeminarDeck:
    """Flat-Object Human-Editable English Academic Seminar Deck Builder (v3.0)."""

    def __init__(self, footer_text: str = "CSBL, Soongsil University", font_name: str = "Arial"):
        self.prs = Presentation()
        self.prs.slide_width = Inches(SLIDE_W)
        self.prs.slide_height = Inches(SLIDE_H)
        self.footer_text = footer_text
        self.font_name = font_name
        self.embedded_figures: list[str] = []
        self._set_theme_font(font_name)
        self._init_slide_master()

    def _set_theme_font(self, font_name: str) -> None:
        """Align theme major/minor Latin, EA & CS fonts to font_name (replaces default Calibri)."""
        a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
        for rel in self.prs.slide_master.part.rels.values():
            if "theme" in rel.reltype:
                part = rel.target_part
                root = etree.fromstring(part.blob)
                fs = root.find(f".//{{{a_ns}}}fontScheme")
                if fs is not None:
                    fs.set("name", "CSBL_Academic")
                    for grp in ("majorFont", "minorFont"):
                        node = fs.find(f"{{{a_ns}}}{grp}")
                        if node is not None:
                            for tag in ("latin", "ea", "cs"):
                                child = node.find(f"{{{a_ns}}}{tag}")
                                if child is not None:
                                    child.set("typeface", font_name)
                part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                break

    def _init_slide_master(self) -> None:
        """
        Configure Slide Master + 4 Named Slide Layouts with ALL decorative chrome
        and Native Placeholders kept off individual slides for effortless editing.
        """
        sm = self.prs.slide_master
        _clear_shapes(sm)
        _set_solid_bg(sm, "FFFFFF")
        m_tree = sm.shapes._spTree
        m_tree.append(_xml_rect(201, "MasterTopNavyBar", 0.0, 0.0, SLIDE_W, 0.042, "13294B"))
        m_tree.append(_xml_rect(202, "MasterTopBlueAccent", 0.0, 0.0, 2.35, 0.042, "0072B2"))
        m_tree.append(_xml_textbox(
            203, "MasterFooterText", MARGIN_X, 6.99, 10.6, 0.28,
            self.footer_text, sz_pt=10.0, hex_col="5A6776", bold=False,
            align="l", font=self.font_name,
        ))
        m_tree.append(_xml_slidenum(
            204, "MasterAutoSlideNumber", 11.75, 6.99, 0.90, 0.28,
            sz_pt=10.5, hex_col="13294B", bold=True, align="r", font=self.font_name,
        ))

        # ── Layout 0: Seminar_Cover (minimalist centered; all chrome on layout) ──
        self.lay_cover = self.prs.slide_layouts[0]
        self.lay_cover._element.cSld.set("name", "Seminar_Cover")
        self.lay_cover._element.set("showMasterSp", "0")
        _clear_shapes(self.lay_cover)
        _set_solid_bg(self.lay_cover, "FFFFFF")
        c_tree = self.lay_cover.shapes._spTree
        c_tree.append(_xml_rect(301, "CoverLeftNavySpine", 0.0, 0.0, 0.44, SLIDE_H, "13294B"))
        c_tree.append(_xml_rect(302, "CoverLeftBlueStripe", 0.44, 0.0, 0.06, 5.45, "0072B2"))
        c_tree.append(_xml_rect(303, "CoverLeftTealStripe", 0.44, 5.45, 0.06, SLIDE_H - 5.45, "009E73"))
        c_tree.append(_xml_rect(304, "CoverRightSubtleEdge", SLIDE_W - 0.18, 0.0, 0.18, SLIDE_H, "F5F8FC"))
        # Short centered dual-tone accent rule kept on Layout (0 loose decorative rects on Cover!)
        c_tree.append(_xml_rect(305, "CoverCenterBlueRule", COVER_CX - 0.60, 3.55, 0.84, 0.042, "0072B2"))
        c_tree.append(_xml_rect(306, "CoverCenterTealRule", COVER_CX + 0.28, 3.55, 0.32, 0.042, "009E73"))
        c_tree.append(_xml_placeholder(
            310, "Cover Title Placeholder", "ctrTitle", None,
            1.08, 1.48, 11.49, 1.85, sz_pt=29.0, hex_col="13294B", bold=True,
            align="ctr", anchor="ctr", prompt="Click to add presentation title", font=self.font_name,
        ))
        c_tree.append(_xml_placeholder(
            311, "Cover Presenter Placeholder", "subTitle", 1,
            2.825, 3.96, 8.00, 2.30, sz_pt=15.0, hex_col="1B2430", bold=False,
            align="ctr", anchor="t", prompt="Click to add presenter and affiliation", font=self.font_name,
        ))
        c_tree.append(_xml_placeholder(
            312, "Cover Venue Placeholder", "body", 11,
            6.20, 0.24, 6.62, 0.26, sz_pt=10.5, hex_col="0072B2", bold=True,
            align="r", anchor="ctr", prompt="RESEARCH SEMINAR  ·  VENUE", font=self.font_name,
        ))
        c_tree.append(_xml_placeholder(
            313, "Cover Date Placeholder", "body", 12,
            8.80, 6.89, 4.02, 0.30, sz_pt=12.5, hex_col="5A6776", bold=True,
            align="r", anchor="ctr", prompt="Month DD, YYYY", font=self.font_name,
        ))

        # ── Layout 1: Seminar_Content (header/footer rules + Title & Kicker ph) ─
        self.lay_content = self.prs.slide_layouts[1]
        self.lay_content._element.cSld.set("name", "Seminar_Content")
        self.lay_content._element.set("showMasterSp", "1")
        _clear_shapes(self.lay_content)
        b_tree = self.lay_content.shapes._spTree
        b_tree.append(_xml_rect(401, "ContentHeaderRule", MARGIN_X, 1.28, CONTENT_W, 0.015, "D5DEE6"))
        b_tree.append(_xml_rect(402, "ContentFooterRule", MARGIN_X, FOOT_LINE, CONTENT_W, 0.012, "D5DEE6"))
        b_tree.append(_xml_placeholder(
            410, "Slide Title Placeholder", "title", None,
            MARGIN_X, 0.50, CONTENT_W, 0.72, sz_pt=19.5, hex_col="13294B", bold=True,
            align="l", anchor="ctr", prompt="Click to add assertion title", font=self.font_name,
        ))
        b_tree.append(_xml_placeholder(
            411, "Section Kicker Placeholder", "body", 10,
            MARGIN_X, 0.22, CONTENT_W, 0.24, sz_pt=10.5, hex_col="0072B2", bold=True,
            align="l", anchor="ctr", prompt="SECTION  |  TOPIC", font=self.font_name,
        ))

        # ── Layout 2: Seminar_Divider (right tint panel + teal bar + auto num) ─
        self.lay_divider = self.prs.slide_layouts[2]
        self.lay_divider._element.cSld.set("name", "Seminar_Divider")
        self.lay_divider._element.set("showMasterSp", "1")
        _clear_shapes(self.lay_divider)
        d_tree = self.lay_divider.shapes._spTree
        d_tree.append(_xml_rect(501, "DividerRightTintBand", 11.78, 0.042, SLIDE_W - 11.78, SLIDE_H - 0.042, "F5F8FC"))
        d_tree.append(_xml_rect(502, "DividerRightBlueLine", 11.74, 0.042, 0.045, SLIDE_H - 0.042, "0072B2"))
        d_tree.append(_xml_rect(504, "DividerTealAccentBar", MARGIN_X, 3.02, 0.72, 0.055, "009E73"))
        d_tree.append(_xml_slidenum(
            503, "DividerAutoSlideNumber", 11.88, 6.99, 0.78, 0.28,
            sz_pt=10.5, hex_col="13294B", bold=True, align="r", font=self.font_name,
        ))
        d_tree.append(_xml_placeholder(
            510, "Divider Title Placeholder", "title", None,
            MARGIN_X, 3.26, 10.50, 0.85, sz_pt=28.0, hex_col="13294B", bold=True,
            align="l", anchor="t", prompt="Click to add section title", font=self.font_name,
        ))
        d_tree.append(_xml_placeholder(
            511, "Divider Subtitle Placeholder", "subTitle", 1,
            MARGIN_X, 4.18, 10.40, 0.90, sz_pt=14.5, hex_col="5A6776", bold=False,
            align="l", anchor="t", prompt="Click to add section overview", font=self.font_name,
        ))
        d_tree.append(_xml_placeholder(
            512, "Divider Number Placeholder", "body", 10,
            MARGIN_X, 2.05, 3.00, 0.85, sz_pt=48.0, hex_col="0072B2", bold=True,
            align="l", anchor="t", prompt="01", font=self.font_name,
        ))

        # ── Layout 3: Seminar_Closing (Bookends Cover; all chrome on layout) ──
        self.lay_closing = self.prs.slide_layouts[3]
        self.lay_closing._element.cSld.set("name", "Seminar_Closing")
        self.lay_closing._element.set("showMasterSp", "0")
        _clear_shapes(self.lay_closing)
        _set_solid_bg(self.lay_closing, "FFFFFF")
        e_tree = self.lay_closing.shapes._spTree
        e_tree.append(_xml_rect(601, "ClosingLeftNavySpine", 0.0, 0.0, 0.44, SLIDE_H, "13294B"))
        e_tree.append(_xml_rect(602, "ClosingLeftBlueStripe", 0.44, 0.0, 0.06, 5.45, "0072B2"))
        e_tree.append(_xml_rect(603, "ClosingLeftTealStripe", 0.44, 5.45, 0.06, SLIDE_H - 5.45, "009E73"))
        e_tree.append(_xml_rect(604, "ClosingRightSubtleEdge", SLIDE_W - 0.18, 0.0, 0.18, SLIDE_H, "F5F8FC"))
        e_tree.append(_xml_rect(605, "ClosingCenterBlueRule", COVER_CX - 0.60, 3.04, 0.84, 0.042, "0072B2"))
        e_tree.append(_xml_rect(606, "ClosingCenterTealRule", COVER_CX + 0.28, 3.04, 0.32, 0.042, "009E73"))
        e_tree.append(_xml_placeholder(
            610, "Closing Title Placeholder", "ctrTitle", None,
            1.08, 1.92, 11.49, 0.96, sz_pt=46.0, hex_col="13294B", bold=True,
            align="ctr", anchor="ctr", prompt="Thank You", font=self.font_name,
        ))
        e_tree.append(_xml_placeholder(
            611, "Closing Subtitle Placeholder", "subTitle", 1,
            2.825, 3.30, 8.00, 0.44, sz_pt=16.5, hex_col="5A6776", bold=False,
            align="ctr", anchor="ctr", prompt="Questions and Discussion", font=self.font_name,
        ))
        e_tree.append(_xml_placeholder(
            612, "Closing Badge Placeholder", "body", 11,
            6.20, 0.24, 6.62, 0.26, sz_pt=10.5, hex_col="0072B2", bold=True,
            align="r", anchor="ctr", prompt="CLOSING  ·  Q&A", font=self.font_name,
        ))
        e_tree.append(_xml_placeholder(
            613, "Closing Date Placeholder", "body", 12,
            8.80, 6.89, 4.02, 0.30, sz_pt=12.5, hex_col="5A6776", bold=True,
            align="r", anchor="ctr", prompt="Month DD, YYYY", font=self.font_name,
        ))
        e_tree.append(_xml_placeholder(
            614, "Closing Contact Placeholder", "body", 13,
            2.825, 4.18, 8.00, 2.05, sz_pt=14.0, hex_col="1B2430", bold=False,
            align="ctr", anchor="t", prompt="Click to add contact information", font=self.font_name,
        ))

    # ── Low-Level Primitives ─────────────────────────────────────────────────
    def add_rect(self, slide, x: float, y: float, w: float, h: float,
                 fill: RGBColor | None = None, border: RGBColor | None = None,
                 border_pt: float = 0.75):
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        _strip_shadow(sh)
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

    def add_arrow_right(self, slide, x: float, y: float, w: float = 0.22, h: float = 0.16,
                        fill: RGBColor = COLORS["blue"]):
        sh = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
        _strip_shadow(sh)
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
        sh.line.fill.background()
        return sh

    def add_text(self, slide, x: float, y: float, w: float, h: float, text: str,
                 size: float = 13.0, bold: bool = False, italic: bool = False,
                 color: RGBColor = COLORS["ink"], align=PP_ALIGN.LEFT,
                 valign=MSO_ANCHOR.TOP, line_spacing: float = 1.25, space_after: float = 3.0):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        for li, line_txt in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if li == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            p.space_after = Pt(space_after)
            r = p.add_run()
            r.text = line_txt
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color
            _set_run_font(r, self.font_name)
        return tb

    def add_rich_lines(self, slide, x: float, y: float, w: float, h: float,
                       lines: Sequence[RichSegments], size: float = 12.5,
                       line_spacing: float = 1.28, space_after: float = 4.5,
                       valign=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        self._populate_rich_tf(tf, lines, size=size, line_spacing=line_spacing,
                               space_after=space_after, align=align)
        return tb

    def _populate_rich_tf(self, tf, lines: Sequence[RichSegments], size: float = 12.5,
                          line_spacing: float = 1.28, space_after: float = 4.5,
                          align=PP_ALIGN.LEFT, append_to_existing: bool = False) -> None:
        for idx, segs in enumerate(lines):
            p = tf.paragraphs[0] if (idx == 0 and not append_to_existing) else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            p.space_after = Pt(space_after)
            _ensure_no_bullet(p)
            for txt, st in segs:
                r = p.add_run()
                r.text = txt
                r.font.size = Pt(size)
                b, it, col = _STYLES.get(st, (False, False, COLORS["ink"]))
                r.font.bold = b
                r.font.italic = it
                r.font.color.rgb = col
                _set_run_font(r, self.font_name)

    def _fill_placeholder_rich(self, ph, paragraphs: Sequence[RichSegments],
                               size: float, align=PP_ALIGN.LEFT,
                               valign=MSO_ANCHOR.MIDDLE, line_spacing: float = 1.18,
                               space_after: float = 0.0) -> None:
        tf = ph.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        self._populate_rich_tf(tf, paragraphs, size=size, line_spacing=line_spacing,
                               space_after=space_after, align=align)

    def _place_logo_left(self, slide, logo_path: str | None, x_left: float, y_center: float,
                         max_w: float = 2.85, max_h: float = 0.38) -> None:
        if not logo_path or not os.path.exists(logo_path):
            return
        iw, ih = Image.open(logo_path).size
        ratio = iw / ih
        if max_w / max_h > ratio:
            ph = max_h
            pw = ph * ratio
        else:
            pw = max_w
            ph = pw / ratio
        py = y_center - ph / 2.0
        slide.shapes.add_picture(logo_path, Inches(x_left), Inches(py), width=Inches(pw), height=Inches(ph))

    # ── Master-Backed Slide Builders (Minimal Slide Objects, Native Placeholders) ─
    def add_cover(self, venue: str, title_lines: Sequence[RichSegments],
                  presenter_paragraphs: Sequence[tuple[str, float, str, float]],
                  date_str: str = "", logo_path: str | None = None,
                  title_size: float = 29.0):
        """
        Minimalist Centered Cover (`Seminar_Cover`):
          - Total slide objects: 4 native placeholders + 1 optional logo (0 decorative shapes!).
          - Spine and centered dual-tone accent rule live on Slide Layout.
        """
        s = self.prs.slides.add_slide(self.lay_cover)

        ph_venue = s.placeholders[11]
        if venue:
            self._fill_placeholder_rich(
                ph_venue, [[(venue.upper(), "blue")]],
                size=10.5, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.0, space_after=0,
            )
        else:
            ph_venue._element.getparent().remove(ph_venue._element)

        self._fill_placeholder_rich(
            s.shapes.title, title_lines, size=title_size,
            align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.22, space_after=2.0,
        )

        ph_sub = s.placeholders[1]
        tf = ph_sub.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        for pi, (txt, sz, st, sa) in enumerate(presenter_paragraphs):
            p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            p.line_spacing = 1.28
            p.space_after = Pt(sa)
            _ensure_no_bullet(p)
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(sz)
            b, it, col = _STYLES.get(st, (False, False, COLORS["ink"]))
            r.font.bold = b
            r.font.italic = it
            r.font.color.rgb = col
            _set_run_font(r, self.font_name)

        self._place_logo_left(s, logo_path, x_left=0.68, y_center=7.04, max_w=2.85, max_h=0.38)
        ph_date = s.placeholders[12]
        if date_str:
            self._fill_placeholder_rich(
                ph_date, [[(date_str, "muted_bold")]],
                size=12.5, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.0, space_after=0,
            )
        else:
            ph_date._element.getparent().remove(ph_date._element)
        return s

    def add_slide(self, kicker: str, assertion: Union[str, RichSegments],
                  assertion_size: float | None = None):
        """Assertion-Evidence content slide (`Seminar_Content`) with native Title & Kicker placeholders."""
        s = self.prs.slides.add_slide(self.lay_content)
        self._fill_placeholder_rich(
            s.placeholders[10], [[(kicker.upper(), "blue")]],
            size=10.5, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.0, space_after=0,
        )
        plain_len = len(assertion) if isinstance(assertion, str) else sum(len(t) for t, _ in assertion)
        if assertion_size is None:
            assertion_size = 18.0 if plain_len > 86 else (19.0 if plain_len > 74 else 20.5)
        segs = [(assertion, "bold")] if isinstance(assertion, str) else assertion
        self._fill_placeholder_rich(
            s.shapes.title, [segs],
            size=assertion_size, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
            line_spacing=1.14, space_after=0,
        )
        return s

    def add_section_divider(self, sec_no: str, title: Union[str, RichSegments], subtitle: str):
        """Section divider (`Seminar_Divider`): ONLY 3 native placeholders on slide (0 decorative shapes!)."""
        s = self.prs.slides.add_slide(self.lay_divider)
        self._fill_placeholder_rich(
            s.placeholders[10], [[(sec_no, "blue")]],
            size=48.0, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.0, space_after=0,
        )
        segs = [(title, "bold")] if isinstance(title, str) else title
        self._fill_placeholder_rich(
            s.shapes.title, [segs],
            size=28.0, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.18, space_after=0,
        )
        self._fill_placeholder_rich(
            s.placeholders[1], [[(subtitle, "muted")]],
            size=14.5, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.40, space_after=0,
        )
        return s

    def add_outline_table(self, slide, x: float, y: float, w: float, h: float,
                          items: Sequence[tuple[str, Union[str, RichSegments], str]]):
        """
        Single native table for Seminar Outline (1 object instead of 11 loose textboxes/lines!).
        Each item: `(num_str, heading_str_or_segments, description_str)`.
        """
        n = len(items)
        tsh = slide.shapes.add_table(n, 3, Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tsh.table
        tbl.first_row = False
        tbl.horz_banding = False
        col_ws = [0.95, 4.05, w - 5.00]
        for j, cw in enumerate(col_ws):
            tbl.columns[j].width = Inches(cw)

        for i, (num, heading, desc) in enumerate(items):
            bot = ("D5DEE6", 1.0) if i < n - 1 else None
            # Col 0: Number
            c0 = tbl.cell(i, 0)
            c0.fill.background()
            c0.vertical_anchor = MSO_ANCHOR.MIDDLE
            c0.margin_left = Inches(0.0)
            c0.margin_right = Inches(0.10)
            c0.margin_top = c0.margin_bottom = Inches(0.08)
            _set_cell_borders(c0, bottom=bot)
            p0 = c0.text_frame.paragraphs[0]
            r0 = p0.add_run()
            r0.text = num
            r0.font.size = Pt(28.0)
            r0.font.bold = True
            r0.font.color.rgb = COLORS["blue"]
            _set_run_font(r0, self.font_name)

            # Col 1: Heading
            c1 = tbl.cell(i, 1)
            c1.fill.background()
            c1.vertical_anchor = MSO_ANCHOR.MIDDLE
            c1.margin_left = Inches(0.04)
            c1.margin_right = Inches(0.18)
            c1.margin_top = c1.margin_bottom = Inches(0.08)
            _set_cell_borders(c1, bottom=bot)
            segs = [(heading, "bold")] if isinstance(heading, str) else heading
            self._populate_rich_tf(c1.text_frame, [segs], size=15.0, line_spacing=1.22, space_after=0)

            # Col 2: Description
            c2 = tbl.cell(i, 2)
            c2.fill.background()
            c2.vertical_anchor = MSO_ANCHOR.MIDDLE
            c2.margin_left = Inches(0.06)
            c2.margin_right = Inches(0.0)
            c2.margin_top = c2.margin_bottom = Inches(0.08)
            _set_cell_borders(c2, bottom=bot)
            p2 = c2.text_frame.paragraphs[0]
            p2.line_spacing = 1.32
            r2 = p2.add_run()
            r2.text = desc
            r2.font.size = Pt(12.0)
            r2.font.color.rgb = COLORS["muted"]
            _set_run_font(r2, self.font_name)
        return tsh

    def add_acknowledgements(self, columns: Sequence[tuple[str, str, Sequence[RichSegments]]],
                             bottom_note: RichSegments | None = None,
                             kicker: str = "ACKNOWLEDGEMENTS  |  COLLABORATORS AND FUNDING",
                             title: str = "Acknowledgements"):
        """3-column Acknowledgements slide using flat single-shape blocks (only 6 objects total!)."""
        s = self.add_slide(kicker, title, assertion_size=22.0)
        n = len(columns)
        gap = 0.28
        cw = (CONTENT_W - (n - 1) * gap) / n
        box_h = 4.12 if bottom_note else 5.00
        for i, (heading, acc, lines) in enumerate(columns):
            cx = MARGIN_X + i * (cw + gap)
            self.add_note_block(s, cx, BODY_TOP + 0.08, cw, box_h, heading, lines,
                                accent=acc, font_size=11.8, line_spacing=1.32, space_after=7.0)
        if bottom_note:
            self.add_note_block(s, MARGIN_X, BODY_TOP + 4.38, CONTENT_W, 0.82, "",
                                [bottom_note], accent="navy", font_size=11.5, line_spacing=1.24, space_after=0)
        return s

    def add_thank_you(self, badge: str = "CLOSING  ·  Q&A",
                      headline: str = "Thank You",
                      subtitle: str = "Questions and Discussion",
                      contact_paragraphs: Sequence[tuple[str, float, str, float]] | None = None,
                      date_str: str = "",
                      logo_path: str | None = None):
        """Bookended Thank You slide (`Seminar_Closing`): 5 native placeholders + 1 logo (0 decorative shapes!)."""
        s = self.prs.slides.add_slide(self.lay_closing)

        ph_badge = s.placeholders[11]
        if badge:
            self._fill_placeholder_rich(
                ph_badge, [[(badge.upper(), "blue")]],
                size=10.5, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.0, space_after=0,
            )
        else:
            ph_badge._element.getparent().remove(ph_badge._element)

        self._fill_placeholder_rich(
            s.shapes.title, [[(headline, "bold")]],
            size=46.0, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.1, space_after=0,
        )
        self._fill_placeholder_rich(
            s.placeholders[1], [[(subtitle, "muted")]],
            size=16.5, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.2, space_after=0,
        )

        ph_contact = s.placeholders[13]
        if contact_paragraphs:
            tf = ph_contact.text_frame
            tf.clear()
            tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.TOP
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
            for pi, (txt, sz, st, sa) in enumerate(contact_paragraphs):
                p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.CENTER
                p.line_spacing = 1.28
                p.space_after = Pt(sa)
                _ensure_no_bullet(p)
                r = p.add_run()
                r.text = txt
                r.font.size = Pt(sz)
                b, it, col = _STYLES.get(st, (False, False, COLORS["ink"]))
                r.font.bold = b
                r.font.italic = it
                r.font.color.rgb = col
                _set_run_font(r, self.font_name)
        else:
            ph_contact._element.getparent().remove(ph_contact._element)

        self._place_logo_left(s, logo_path, x_left=0.68, y_center=7.04, max_w=2.85, max_h=0.38)
        ph_date = s.placeholders[12]
        if date_str:
            self._fill_placeholder_rich(
                ph_date, [[(date_str, "muted_bold")]],
                size=12.5, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.0, space_after=0,
            )
        else:
            ph_date._element.getparent().remove(ph_date._element)
        return s

    # ── Human-Editable Flat Components (ZERO Stacked Layers) ─────────────────
    def add_section_label(self, slide, x: float, y: float, w: float, text: str,
                          accent: str = "blue"):
        """Single-object section heading (1 textbox with colored lead square; 0 loose accent rects)."""
        col = COLORS.get(accent, COLORS["blue"])
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.28))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
        p = tf.paragraphs[0]
        r_sq = p.add_run()
        r_sq.text = "▪  "
        r_sq.font.size = Pt(13.5)
        r_sq.font.bold = True
        r_sq.font.color.rgb = col
        _set_run_font(r_sq, self.font_name)
        r_tx = p.add_run()
        r_tx.text = text
        r_tx.font.size = Pt(13.5)
        r_tx.font.bold = True
        r_tx.font.color.rgb = COLORS["navy"]
        _set_run_font(r_tx, self.font_name)
        return tb

    def add_figure(self, slide, x: float, y: float, w: float, h: float, img_path: str,
                   caption: str = "", caption_align=PP_ALIGN.LEFT) -> None:
        """Frameless aspect-locked scientific figure + optional caption (no backing rect)."""
        if not os.path.exists(img_path):
            raise FileNotFoundError(f"Figure not found: {img_path}")
        self.embedded_figures.append(os.path.abspath(img_path))

        cap_h = 0.28 if caption else 0.0
        avail_h = h - cap_h - (0.06 if caption else 0.0)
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
            self.add_text(slide, x, y + avail_h + 0.05, w, cap_h, caption,
                          size=10.0, color=COLORS["muted"], align=caption_align,
                          valign=MSO_ANCHOR.MIDDLE, line_spacing=1.15, space_after=0)

    def add_metric_strip(self, slide, x: float, y: float, w: float, h: float,
                         items: Sequence[tuple[str, str, str, str]]):
        """
        Single-object 1xN native PowerPoint table KPI strip (1 object instead of 10+ stacked shapes!).
        Click once to move, resize, edit values, or add/remove columns.
        """
        n = len(items)
        tsh = slide.shapes.add_table(1, n, Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tsh.table
        tbl.first_row = False
        tbl.horz_banding = False
        cw = w / n
        for j in range(n):
            tbl.columns[j].width = Inches(cw)

        for i, (lbl, val, sub, acc) in enumerate(items):
            cell = tbl.cell(0, i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = COLORS["tint"]
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.15)
            cell.margin_right = Inches(0.12)
            cell.margin_top = Inches(0.06)
            cell.margin_bottom = Inches(0.06)
            left_b = ("D5DEE6", 0.75) if i > 0 else None
            _set_cell_borders(cell, top=("13294B", 1.5), bottom=("D5DEE6", 0.75), left=left_b, right=None)

            tf = cell.text_frame
            tf.word_wrap = True
            p1 = tf.paragraphs[0]
            p1.line_spacing = 1.12
            p1.space_after = Pt(2)
            r1 = p1.add_run()
            r1.text = lbl.upper()
            r1.font.size = Pt(10.0)
            r1.font.bold = True
            r1.font.color.rgb = COLORS["muted"]
            _set_run_font(r1, self.font_name)

            p2 = tf.add_paragraph()
            p2.line_spacing = 1.14
            r2 = p2.add_run()
            r2.text = val
            r2.font.size = Pt(14.5)
            r2.font.bold = True
            r2.font.color.rgb = COLORS.get(acc, COLORS["blue"])
            _set_run_font(r2, self.font_name)

            if sub:
                r3 = p2.add_run()
                r3.text = "   " + sub
                r3.font.size = Pt(10.5)
                r3.font.bold = False
                r3.font.color.rgb = COLORS["muted"]
                _set_run_font(r3, self.font_name)
        return tsh

    def add_note_block(self, slide, x: float, y: float, w: float, h: float,
                       heading: str, lines: Sequence[RichSegments],
                       accent: str = "blue", font_size: float = 12.0,
                       line_spacing: float = 1.28, space_after: float = 4.5):
        """
        Single-shape self-contained note card (1 object instead of 4 stacked shapes!).
        Heading and rich-text bullets live directly inside the filled shape's text_frame
        so dragging, resizing, or editing text in PowerPoint/Keynote moves everything as one unit.
        """
        bg_map = {"blue": COLORS["tint"], "teal": COLORS["teal_bg"],
                  "amber": COLORS["amber_bg"], "navy": COLORS["tint"]}
        acc_col = COLORS.get(accent, COLORS["blue"])
        bg_col = bg_map.get(accent, COLORS["tint"])

        sh = self.add_rect(slide, x, y, w, h, fill=bg_col, border=COLORS["rule"], border_pt=0.75)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP if heading else MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(0.16)
        tf.margin_right = Inches(0.14)
        tf.margin_top = Inches(0.11 if heading else 0.08)
        tf.margin_bottom = Inches(0.08)

        if heading:
            p0 = tf.paragraphs[0]
            p0.alignment = PP_ALIGN.LEFT
            p0.line_spacing = 1.15
            p0.space_after = Pt(4.5)
            _ensure_no_bullet(p0)
            r_bar = p0.add_run()
            r_bar.text = "▪  "
            r_bar.font.size = Pt(10.5)
            r_bar.font.bold = True
            r_bar.font.color.rgb = acc_col
            _set_run_font(r_bar, self.font_name)
            r_hd = p0.add_run()
            r_hd.text = heading.upper()
            r_hd.font.size = Pt(10.5)
            r_hd.font.bold = True
            r_hd.font.color.rgb = acc_col
            _set_run_font(r_hd, self.font_name)
            self._populate_rich_tf(tf, lines, size=font_size, line_spacing=line_spacing,
                                   space_after=space_after, append_to_existing=True)
        else:
            self._populate_rich_tf(tf, lines, size=font_size, line_spacing=line_spacing,
                                   space_after=space_after, append_to_existing=False)
        return sh

    def add_three_line_table(self, slide, x: float, y: float, w: float, h: float,
                             headers: Sequence[str], rows: Sequence[Sequence[CellValue]],
                             col_ratios: Sequence[float], hl_row: int | None = None,
                             font_size: float = 11.5, aligns=None,
                             bold_first_col: bool = True,
                             cell_pad_x: float = 0.06, cell_pad_v: float = 0.03):
        """Journal-grade three-line native PowerPoint table (1 object)."""
        n_rows = len(rows) + 1
        n_cols = len(headers)
        tsh = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tsh.table
        tbl.first_row = True
        tbl.horz_banding = False
        rsum = sum(col_ratios)
        for j, r in enumerate(col_ratios):
            tbl.columns[j].width = Inches(w * (r / rsum))

        for j, htxt in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = COLORS["tint"]
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(cell_pad_x)
            cell.margin_top = cell.margin_bottom = Inches(cell_pad_v + 0.015)
            _set_cell_borders(cell, top=("13294B", 1.5), bottom=("13294B", 1.0))
            p = cell.text_frame.paragraphs[0]
            p.alignment = aligns[j] if aligns else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
            run = p.add_run()
            run.text = htxt
            run.font.size = Pt(font_size)
            run.font.bold = True
            run.font.color.rgb = COLORS["navy"]
            _set_run_font(run, self.font_name)

        for i, row in enumerate(rows):
            is_hl = (hl_row is not None and i == hl_row)
            is_last = (i == len(rows) - 1)
            bg = COLORS["hl"] if is_hl else (COLORS["white"] if i % 2 == 0 else COLORS["tint"])
            bot_border = ("13294B", 1.5) if is_last else ("E5EBF1", 0.5)
            for j, val in enumerate(row):
                cell = tbl.cell(i + 1, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = bg
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(cell_pad_x)
                cell.margin_top = cell.margin_bottom = Inches(cell_pad_v)
                _set_cell_borders(cell, top=None, bottom=bot_border)
                p = cell.text_frame.paragraphs[0]
                p.alignment = aligns[j] if aligns else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
                if isinstance(val, (list, tuple)):
                    for seg_txt, seg_st in val:
                        run = p.add_run()
                        run.text = str(seg_txt)
                        run.font.size = Pt(font_size)
                        b, it, col = _STYLES.get(seg_st, (False, False, COLORS["ink"]))
                        run.font.bold = b
                        run.font.italic = it
                        run.font.color.rgb = col
                        _set_run_font(run, self.font_name)
                else:
                    run = p.add_run()
                    run.text = str(val)
                    run.font.size = Pt(font_size)
                    is_lead = is_hl or (bold_first_col and j == 0)
                    run.font.bold = is_lead
                    run.font.color.rgb = COLORS["navy"] if is_lead else COLORS["ink"]
                    _set_run_font(run, self.font_name)
        return tsh

    def add_step_flow(self, slide, x: float, y: float, w: float, h: float,
                      steps: Sequence[tuple[str, str, str]]) -> None:
        """
        Flat single-shape workflow cards (1 shape per step + small arrows; 0 layered shapes!).
        Replaces 5-layer stacked cards (23 shapes for 4 steps) with 7 clean editable objects.
        """
        n = len(steps)
        aw, gap = 0.20, 0.10
        bw = (w - (n - 1) * (aw + 2 * gap)) / n
        for i, (num, title, desc) in enumerate(steps):
            bx = x + i * (bw + aw + 2 * gap)
            b_col = COLORS["navy"] if i == 0 else COLORS["rule"]
            sh = self.add_rect(slide, bx, y, bw, h, fill=COLORS["tint"], border=b_col, border_pt=1.0 if i == 0 else 0.75)
            tf = sh.text_frame
            tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.TOP
            tf.margin_left = Inches(0.14)
            tf.margin_right = Inches(0.12)
            tf.margin_top = Inches(0.12)
            tf.margin_bottom = Inches(0.10)

            p1 = tf.paragraphs[0]
            p1.alignment = PP_ALIGN.LEFT
            p1.line_spacing = 1.18
            p1.space_after = Pt(5.0)
            _ensure_no_bullet(p1)
            r_num = p1.add_run()
            r_num.text = f"{num.zfill(2) if num.isdigit() else num}  "
            r_num.font.size = Pt(12.5)
            r_num.font.bold = True
            r_num.font.color.rgb = COLORS["blue"]
            _set_run_font(r_num, self.font_name)
            r_tit = p1.add_run()
            r_tit.text = title
            r_tit.font.size = Pt(12.5)
            r_tit.font.bold = True
            r_tit.font.color.rgb = COLORS["navy"]
            _set_run_font(r_tit, self.font_name)

            p2 = tf.add_paragraph()
            p2.alignment = PP_ALIGN.LEFT
            p2.line_spacing = 1.26
            p2.space_after = Pt(0)
            _ensure_no_bullet(p2)
            r_desc = p2.add_run()
            r_desc.text = desc
            r_desc.font.size = Pt(11.0)
            r_desc.font.color.rgb = COLORS["ink"]
            _set_run_font(r_desc, self.font_name)

            if i < n - 1:
                self.add_arrow_right(slide, bx + bw + gap, y + (h - 0.16) / 2.0,
                                     w=aw, h=0.16, fill=COLORS["blue"])

    def add_footnote(self, slide, text: str, y: float = 6.60,
                     x: float = MARGIN_X, w: float = CONTENT_W):
        return self.add_text(slide, x, y, w, 0.24, text, size=10.0, color=COLORS["muted"],
                             valign=MSO_ANCHOR.MIDDLE, line_spacing=1.15, space_after=0)

    def save(self, out_path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        self.prs.save(out_path)
