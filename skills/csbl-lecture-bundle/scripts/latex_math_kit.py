#!/usr/bin/env python3
"""latex_math_kit — Professional LaTeX equation engine for PPTX, offline HTML, and Colab.

Capabilities:
1. PPTX (`add_latex_equation`):
   - `mode="hybrid"` (default): Embeds a Microsoft PowerPoint native editable OMML equation
     (`<mc:Choice Requires="a14"><p:sp>...<a14:m><m:oMathPara>...</m:oMathPara></a14:m></p:sp></mc:Choice>`)
     generated from LaTeX via `pandoc`, paired with a 600-dpi Computer Modern LaTeX PNG
     (`<mc:Fallback><p:pic descr="LaTeX: ...">`) rendered via Matplotlib `mathtext`.
     * Microsoft PowerPoint (macOS/Windows/365) opens a genuine click-to-edit equation object.
     * LibreOffice Impress / previewers render crisp 600-dpi Computer Modern LaTeX with zero distortion.
   - `mode="latex_png"`: Pure 600-dpi Computer Modern transparent PNG (best for multi-line aligned
     equations or environments outside OMML), preserving the LaTeX source in `cNvPr/@descr`.
   - `mode="omml_direct"`: Bare `<a14:m>` inside `<a:p>` (no `AlternateContent`).
2. Offline HTML (`latex_to_html_mathml`):
   - Compiles LaTeX to standard W3C HTML5 `<math xmlns="http://www.w3.org/1998/Math/MathML">`
     (with `<annotation encoding="application/x-tex">`) via `pandoc --mathml`.
   - Zero external CDN JavaScript; renders natively offline in Chrome, Safari, Firefox, and Edge.
3. Colab / Markdown (`format_colab_latex`):
   - Formats clean inline `$...$` or display `$$...$$` LaTeX strings with balanced-brace validation.
"""
from __future__ import annotations

import html
import os
import shutil
import subprocess
import tempfile
import zipfile
from lxml import etree
from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
A14_NS = "http://schemas.microsoft.com/office/drawing/2010/main"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def _strip_dollars(latex: str) -> str:
    tex = latex.strip()
    if tex.startswith("$$") and tex.endswith("$$") and len(tex) >= 4:
        return tex[2:-2].strip()
    if tex.startswith("$") and tex.endswith("$") and len(tex) >= 2:
        return tex[1:-1].strip()
    return tex


def verify_latex_syntax(latex: str) -> tuple[bool, str]:
    """Quick structural validation for balanced braces and math delimiters."""
    tex = _strip_dollars(latex)
    if not tex:
        return False, "Empty LaTeX expression"
    depth = 0
    escaped = False
    for ch in tex:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False, f"Unmatched '}}' in LaTeX: {tex}"
    if depth != 0:
        return False, f"Unclosed '{{' (depth={depth}) in LaTeX: {tex}"
    return True, ""


def has_pandoc() -> bool:
    return shutil.which("pandoc") is not None


def latex_to_omml_element(
    latex: str,
    font_size_pt: float = 18.0,
    color_hex: str = "1B365D",
    display: bool = True,
) -> etree._Element:
    """Convert LaTeX math string to an `<a14:m>` OOXML element via Pandoc."""
    ok, err = verify_latex_syntax(latex)
    if not ok:
        raise ValueError(err)
    if not has_pandoc():
        raise RuntimeError("pandoc is required to generate native PowerPoint OMML equations")

    tex = _strip_dollars(latex)
    md = f"$${tex}$$" if display else f"${tex}$"
    with tempfile.TemporaryDirectory() as td:
        docx_p = os.path.join(td, "eq.docx")
        res = subprocess.run(
            ["pandoc", "-f", "markdown+tex_math_dollars", "-t", "docx", "-o", docx_p],
            input=md.encode("utf-8"),
            capture_output=True,
            check=False,
        )
        if res.returncode != 0:
            raise RuntimeError(f"pandoc OMML conversion failed: {res.stderr.decode('utf-8', 'ignore')}")
        with zipfile.ZipFile(docx_p) as z:
            root = etree.fromstring(z.read("word/document.xml"))

    omath = root.find(f".//{{{M_NS}}}oMath")
    if omath is None:
        raise RuntimeError(f"No <m:oMath> element produced for LaTeX: {tex}")

    omath_clean = etree.fromstring(etree.tostring(omath))
    sz = str(int(round(font_size_pt * 100)))
    color_clean = color_hex.lstrip("#").upper()

    for mr in omath_clean.findall(f".//{{{M_NS}}}r"):
        for wr in list(mr.findall(f"{{{W_NS}}}rPr")):
            mr.remove(wr)
        arpr = etree.Element(f"{{{A_NS}}}rPr", lang="en-US", sz=sz)
        sfill = etree.SubElement(arpr, f"{{{A_NS}}}solidFill")
        etree.SubElement(sfill, f"{{{A_NS}}}srgbClr", val=color_clean)
        etree.SubElement(arpr, f"{{{A_NS}}}latin", typeface="Cambria Math")
        insert_idx = 1 if (len(mr) > 0 and mr[0].tag == f"{{{M_NS}}}rPr") else 0
        mr.insert(insert_idx, arpr)

    a14m = etree.Element(f"{{{A14_NS}}}m", nsmap={"a14": A14_NS, "m": M_NS})
    if display:
        para = etree.SubElement(a14m, f"{{{M_NS}}}oMathPara")
        pr = etree.SubElement(para, f"{{{M_NS}}}oMathParaPr")
        etree.SubElement(pr, f"{{{M_NS}}}jc", {f"{{{M_NS}}}val": "center"})
        para.append(omath_clean)
    else:
        a14m.append(omath_clean)
    return a14m


def render_latex_png(
    latex: str,
    out_png: str,
    font_size_pt: float = 20.0,
    color_hex: str = "1B365D",
    dpi: int = 600,
    fontset: str = "cm",
) -> tuple[int, int]:
    """Render LaTeX math to a crisp transparent PNG using Matplotlib Computer Modern / STIX."""
    ok, err = verify_latex_syntax(latex)
    if not ok:
        raise ValueError(err)
    os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "mplcache"))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tex = _strip_dollars(latex)
    # Matplotlib mathtext does not accept \text{...}; normalize \text{...} -> \mathrm{...}
    mpl_tex = tex.replace(r"\text{", r"\mathrm{")
    color_clean = "#" + color_hex.lstrip("#")

    with plt.rc_context({"mathtext.fontset": fontset, "text.usetex": False}):
        fig = plt.figure(figsize=(0.01, 0.01), dpi=dpi)
        fig.patch.set_alpha(0.0)
        fig.text(0.0, 0.0, f"${mpl_tex}$", fontsize=font_size_pt, color=color_clean)
        fig.savefig(out_png, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.06)
        plt.close(fig)
    return Image.open(out_png).size


def add_latex_equation(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    latex: str,
    font_size_pt: float = 17.5,
    color_hex: str = "1B365D",
    mode: str = "hybrid",
    panel_fill: RGBColor | None = None,
    panel_border: RGBColor | None = None,
    dpi: int = 600,
):
    """Insert a LaTeX equation onto a PPTX slide.

    - `mode="hybrid"` (default): `<mc:AlternateContent>` pairing native editable PowerPoint OMML
      (`<mc:Choice Requires="a14">`) with a 600-dpi Computer Modern PNG (`<mc:Fallback>`).
      Falls back automatically to `latex_png` if `pandoc` is unavailable.
    - `mode="latex_png"`: Crisp 600-dpi Computer Modern PNG with raw LaTeX saved in `descr`.
    - `mode="omml_direct"`: Direct `<a14:m>` inside textbox `<a:p>`.
    """
    tex = _strip_dollars(latex)
    effective_mode = mode
    if effective_mode in ("hybrid", "omml_direct") and not has_pandoc():
        effective_mode = "latex_png"

    # Optional subtle academic backing card (kept flat, no shadow)
    if panel_fill is not None:
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        bg.fill.solid()
        bg.fill.fore_color.rgb = panel_fill
        if panel_border is not None:
            bg.line.color.rgb = panel_border
            bg.line.width = Pt(0.75)
        else:
            bg.line.fill.background()
        bg.shadow.inherit = False
        spPr = bg._element.spPr
        old_eff = spPr.find(f"{{{A_NS}}}effectLst")
        if old_eff is not None:
            spPr.remove(old_eff)
        spPr.append(etree.Element(f"{{{A_NS}}}effectLst"))
        style = bg._element.find(f"{{{P_NS}}}style")
        if style is not None:
            eff_ref = style.find(f"{{{A_NS}}}effectRef")
            if eff_ref is not None:
                eff_ref.set("idx", "0")

    pad_x = 0.14 if panel_fill is not None else 0.0
    pad_y = 0.08 if panel_fill is not None else 0.0
    ix, iy, iw_box, ih_box = x + pad_x, y + pad_y, max(0.4, w - 2 * pad_x), max(0.3, h - 2 * pad_y)

    if effective_mode == "omml_direct":
        tb = slide.shapes.add_textbox(Inches(ix), Inches(iy), Inches(iw_box), Inches(ih_box))
        tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tb.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p._p.append(latex_to_omml_element(tex, font_size_pt=font_size_pt, color_hex=color_hex, display=True))
        return tb

    with tempfile.TemporaryDirectory() as td:
        png_p = os.path.join(td, "eq.png")
        px_w, px_h = render_latex_png(tex, png_p, font_size_pt=font_size_pt + 1.5, color_hex=color_hex, dpi=dpi)
        nat_w, nat_h = px_w / float(dpi), px_h / float(dpi)
        scale = min(iw_box / nat_w, ih_box / nat_h, 1.35)
        pw, ph = nat_w * scale, nat_h * scale
        px = ix + (iw_box - pw) / 2.0
        py = iy + (ih_box - ph) / 2.0

        pic = slide.shapes.add_picture(png_p, Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))
        cNvPr = pic._element.find(f".//{{{P_NS}}}cNvPr")
        if cNvPr is not None:
            cNvPr.set("descr", f"LaTeX: {tex}")

        if effective_mode == "latex_png":
            return pic

        # Hybrid: wrap OMML <p:sp> (Choice Requires="a14") + Computer Modern <p:pic> (Fallback)
        tb = slide.shapes.add_textbox(Inches(ix), Inches(iy), Inches(iw_box), Inches(ih_box))
        tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tb.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p._p.append(latex_to_omml_element(tex, font_size_pt=font_size_pt, color_hex=color_hex, display=True))
        sp_cNvPr = tb._element.find(f".//{{{P_NS}}}cNvPr")
        if sp_cNvPr is not None:
            sp_cNvPr.set("descr", f"LaTeX: {tex}")

        sp_el = tb._element
        pic_el = pic._element
        sp_tree = sp_el.getparent()
        sp_tree.remove(sp_el)
        sp_tree.remove(pic_el)

        ac = etree.Element(f"{{{MC_NS}}}AlternateContent", nsmap={"mc": MC_NS})
        choice = etree.SubElement(ac, f"{{{MC_NS}}}Choice", nsmap={"a14": A14_NS}, Requires="a14")
        choice.append(sp_el)
        fallback = etree.SubElement(ac, f"{{{MC_NS}}}Fallback")
        fallback.append(pic_el)
        sp_tree.append(ac)
        return ac


def latex_to_html_mathml(latex: str, display: bool = True) -> str:
    """Convert LaTeX equation to offline-native HTML5 MathML (`<math>...</math>`) via Pandoc."""
    ok, err = verify_latex_syntax(latex)
    if not ok:
        raise ValueError(err)
    tex = _strip_dollars(latex)
    if not has_pandoc():
        cls = "math-display" if display else "math-inline"
        tag = "div" if display else "span"
        return f'<{tag} class="{cls}" data-latex="{html.escape(tex)}"><code>{html.escape(tex)}</code></{tag}>'

    md = f"$${tex}$$" if display else f"${tex}$"
    res = subprocess.run(
        ["pandoc", "-f", "markdown+tex_math_dollars", "-t", "html5", "--mathml"],
        input=md.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"pandoc MathML conversion failed: {res.stderr.decode('utf-8', 'ignore')}")
    out = res.stdout.decode("utf-8").strip()
    # Unwrap outer <p>...</p> for clean inline or <div class="eq"> embedding
    if out.startswith("<p>") and out.endswith("</p>"):
        out = out[3:-4].strip()
    return out


def format_colab_latex(latex: str, display: bool = True) -> str:
    """Validate and wrap LaTeX for Jupyter/Colab Markdown cells."""
    ok, err = verify_latex_syntax(latex)
    if not ok:
        raise ValueError(err)
    tex = _strip_dollars(latex)
    return f"$$\n{tex}\n$$" if display else f"${tex}$"
