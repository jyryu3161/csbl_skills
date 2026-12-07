#!/usr/bin/env python3
"""template_fidelity — Structural + Rendered Visual Template Fidelity Checker for CSBL Skills.

Verifies whether a generated report/proposal/deck (`--output`) faithfully followed a user-supplied
reference form/template (`--template`) across HWPX, DOCX, PPTX, HTML, and PDF:
  1. Structural XML/DOM comparison (page size, margins, fonts, headers/footers, tables/columns, headings)
  2. Leftover template guidance / placeholder detection (`작성요령`, `○○○`, `{{...}}`, `[입력]`, etc.)
  3. Mandatory page rendering of BOTH reference template AND generated output to PNG
  4. Side-by-side comparison PNGs (`LEFT: Template | RIGHT: Output`) + layout/margin/header-band similarity
  5. Writes `fidelity_report.json` and `TEMPLATE_FIDELITY_REPORT.md` for multimodal visual QA

Usage:
  csbl template-check --template ./서식.hwpx --output ./결과보고서.hwpx --render-dir ./_template_qa
"""
from __future__ import annotations

import argparse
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
from PIL import Image, ImageDraw, ImageStat

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import env_loader  # noqa: E402
import render_preview  # noqa: E402

PLACEHOLDER_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("template_guidance_ko", re.compile(r"(작성\s*요령|작성\s*시\s*삭제|예시\s*삭제|기재\s*요령|파란색\s*글씨\s*삭제|본\s*안내문은\s*삭제)")),
    ("blank_circles", re.compile(r"○{2,}|□{2,}|△{2,}")),
    ("mustache_token", re.compile(r"\{\{[^{}]{1,40}\}\}")),
    ("bracket_placeholder", re.compile(r"\[(작성|입력|기입|기관명|과제명|날짜|그림\s*삽입|표\s*삽입|TBD|TODO|INSERT)\]")),
    ("dummy_date_or_xxx", re.compile(r"\b(YYYY[.\-/]MM|XXXX|TBD|Lorem ipsum)\b", re.I)),
]


def _render_file_to_pngs(file_path: Path, out_dir: Path, dpi: int = 130) -> dict:
    """Render HWPX, DOCX, PPTX, HTML, or PDF to ordered page PNGs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = file_path.suffix.lower()
    abs_p = str(file_path.resolve())
    info = {"ext": ext, "pages": [], "method": "", "ok": False, "detail": ""}

    if ext == ".hwpx":
        res = render_preview.render_hwpx(abs_p, str(out_dir))
        pages = sorted(res.get("pages", []))
        info.update({
            "pages": pages,
            "method": "kordoc_render",
            "ok": len(pages) > 0,
            "detail": res.get("kordoc_validate", "")[:300],
        })
        return info

    if ext in (".pptx", ".docx", ".doc", ".odt", ".odp"):
        env = os.environ.copy()
        env["FONTCONFIG_FILE"] = render_preview._ensure_fontconfig()
        lo_prof = f"/tmp/lo_tpl_{os.getpid()}_{out_dir.name}"
        r = subprocess.run([
            "soffice", f"-env:UserInstallation=file://{lo_prof}",
            "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), abs_p,
        ], env=env, capture_output=True, text=True, check=False)
        pdf_p = out_dir / (file_path.stem + ".pdf")
        pages = []
        fonts_out = ""
        if pdf_p.is_file():
            prefix = str(out_dir / "page")
            subprocess.run(["pdftoppm", "-png", "-r", str(dpi), str(pdf_p), prefix],
                           capture_output=True, text=True, check=False)
            pages = sorted(glob.glob(prefix + "-*.png"))
            fr = subprocess.run(["pdffonts", str(pdf_p)], capture_output=True, text=True, check=False)
            fonts_out = fr.stdout
        shutil.rmtree(lo_prof, ignore_errors=True)
        info.update({
            "pages": pages,
            "pdf": str(pdf_p) if pdf_p.is_file() else None,
            "pdffonts": fonts_out,
            "method": "soffice+pdftoppm",
            "ok": len(pages) > 0,
            "detail": (r.stderr or r.stdout)[:300],
        })
        return info

    if ext == ".pdf":
        prefix = str(out_dir / "page")
        r = subprocess.run(["pdftoppm", "-png", "-r", str(dpi), abs_p, prefix],
                           capture_output=True, text=True, check=False)
        pages = sorted(glob.glob(prefix + "-*.png"))
        fr = subprocess.run(["pdffonts", abs_p], capture_output=True, text=True, check=False)
        info.update({
            "pages": pages,
            "pdf": abs_p,
            "pdffonts": fr.stdout,
            "method": "pdftoppm",
            "ok": len(pages) > 0,
            "detail": r.stderr[:300],
        })
        return info

    if ext in (".html", ".htm"):
        chrome = env_loader.find_chrome() or render_preview.CHROME
        pdf_p = out_dir / (file_path.stem + ".pdf")
        prof = f"/tmp/chrome_tpl_{os.getpid()}_{out_dir.name}"
        r = subprocess.run([
            chrome, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
            f"--user-data-dir={prof}", "--virtual-time-budget=3000",
            f"--print-to-pdf={pdf_p}", "--no-pdf-header-footer", "file://" + abs_p,
        ], capture_output=True, text=True, check=False)
        pages = []
        if pdf_p.is_file():
            prefix = str(out_dir / "page")
            subprocess.run(["pdftoppm", "-png", "-r", str(dpi), str(pdf_p), prefix],
                           capture_output=True, text=True, check=False)
            pages = sorted(glob.glob(prefix + "-*.png"))
        shutil.rmtree(prof, ignore_errors=True)
        info.update({
            "pages": pages,
            "pdf": str(pdf_p) if pdf_p.is_file() else None,
            "method": "chrome_pdf+pdftoppm",
            "ok": len(pages) > 0,
            "detail": r.stderr[:300],
        })
        return info

    info["detail"] = f"Unsupported render extension: {ext}"
    return info


def _inspect_hwpx(path: Path) -> dict:
    meta: dict = {
        "format": "hwpx", "valid": False, "page_size": None, "margins": None,
        "fonts": [], "has_header": False, "has_footer": False,
        "table_count": 0, "table_cols": [], "image_count": 0,
        "headings": [], "text": "",
    }
    try:
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
            meta["valid"] = bool(names and names[0] == "mimetype")
            meta["image_count"] = sum(1 for n in names if n.startswith("BinData/"))
            if "Contents/header.xml" in names:
                hroot = etree.fromstring(zf.read("Contents/header.xml"))
                fonts = sorted({
                    el.get("face", "").strip()
                    for el in hroot.xpath(".//*[local-name()='font']")
                    if el.get("face")
                })
                meta["fonts"] = fonts
            texts = []
            for sf in sorted(n for n in names if re.match(r"Contents/section\d+\.xml$", n)):
                sroot = etree.fromstring(zf.read(sf))
                if meta["page_size"] is None:
                    ppr = sroot.xpath(".//*[local-name()='pagePr']")
                    if ppr:
                        w = int(ppr[0].get("width", 0) or 0)
                        h = int(ppr[0].get("height", 0) or 0)
                        land = ppr[0].get("landscape", "WIDELY")
                        meta["page_size"] = {"width": w, "height": h, "landscape": land}
                        m_el = ppr[0].xpath("./*[local-name()='margin']")
                        if m_el:
                            meta["margins"] = {
                                k: int(m_el[0].get(k, 0) or 0)
                                for k in ("left", "right", "top", "bottom", "header", "footer")
                            }
                if sroot.xpath(".//*[local-name()='header']"):
                    meta["has_header"] = True
                if sroot.xpath(".//*[local-name()='footer']"):
                    meta["has_footer"] = True
                for tbl in sroot.xpath(".//*[local-name()='tbl']"):
                    meta["table_count"] += 1
                    cc = tbl.get("colCnt")
                    if cc and cc.isdigit():
                        meta["table_cols"].append(int(cc))
                for p in sroot.xpath(".//*[local-name()='p']"):
                    ptxt = "".join(t.text or "" for t in p.xpath(".//*[local-name()='t']")).strip()
                    if ptxt:
                        texts.append(ptxt)
                        if re.match(r"^(?:[ⅠⅡⅢⅣⅤⅥ]|\d+|[가나다라마바사])[.)]\s+\S", ptxt) and len(ptxt) <= 80:
                            meta["headings"].append(ptxt)
            meta["text"] = "\n".join(texts)
    except Exception as e:
        meta["error"] = str(e)
    return meta


def _inspect_docx(path: Path) -> dict:
    meta: dict = {
        "format": "docx", "valid": False, "page_size": None, "margins": None,
        "fonts": [], "has_header": False, "has_footer": False,
        "table_count": 0, "table_cols": [], "image_count": 0,
        "headings": [], "text": "",
    }
    try:
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
            meta["valid"] = "word/document.xml" in names
            meta["image_count"] = sum(1 for n in names if n.startswith("word/media/"))
            meta["has_header"] = any(re.match(r"word/header\d+\.xml$", n) for n in names)
            meta["has_footer"] = any(re.match(r"word/footer\d+\.xml$", n) for n in names)
            fonts = set()
            for xname in ("word/styles.xml", "word/document.xml"):
                if xname in names:
                    xr = etree.fromstring(zf.read(xname))
                    for rf in xr.xpath(".//*[local-name()='rFonts']"):
                        for attr in ("ascii", "hAnsi", "eastAsia"):
                            v = rf.get(f"{{http://schemas.openxmlformats.org/wordprocessingml/2006/main}}{attr}") or rf.get(attr)
                            if v:
                                fonts.add(v.strip())
            meta["fonts"] = sorted(fonts)
            if "word/document.xml" in names:
                droot = etree.fromstring(zf.read("word/document.xml"))
                pgsz = droot.xpath(".//*[local-name()='pgSz']")
                if pgsz:
                    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
                    w = int(pgsz[0].get(w_ns + "w", 0) or 0)
                    h = int(pgsz[0].get(w_ns + "h", 0) or 0)
                    meta["page_size"] = {"width": w, "height": h, "landscape": "LAND" if w > h else "PORT"}
                pgmar = droot.xpath(".//*[local-name()='pgMar']")
                if pgmar:
                    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
                    meta["margins"] = {k: int(pgmar[0].get(w_ns + k, 0) or 0) for k in ("left", "right", "top", "bottom")}
                for tbl in droot.xpath(".//*[local-name()='tbl']"):
                    meta["table_count"] += 1
                    cols = len(tbl.xpath("./*[local-name()='tblGrid']/*[local-name()='gridCol']"))
                    if cols:
                        meta["table_cols"].append(cols)
                texts = []
                for p in droot.xpath(".//*[local-name()='p']"):
                    ptxt = "".join(t.text or "" for t in p.xpath(".//*[local-name()='t']")).strip()
                    if ptxt:
                        texts.append(ptxt)
                        pstyle = p.xpath(".//*[local-name()='pStyle']")
                        is_h = bool(pstyle and any("heading" in (v or "").lower() or "제목" in (v or "") for v in pstyle[0].attrib.values()))
                        if is_h or (re.match(r"^\d+[.)]\s+\S", ptxt) and len(ptxt) <= 80):
                            meta["headings"].append(ptxt)
                meta["text"] = "\n".join(texts)
    except Exception as e:
        meta["error"] = str(e)
    return meta


def _inspect_pptx(path: Path) -> dict:
    from pptx import Presentation
    meta: dict = {
        "format": "pptx", "valid": False, "page_size": None, "margins": None,
        "fonts": [], "has_header": False, "has_footer": False,
        "table_count": 0, "table_cols": [], "image_count": 0,
        "headings": [], "text": "", "slide_count": 0, "layouts": [],
    }
    try:
        prs = Presentation(str(path))
        meta["valid"] = True
        meta["slide_count"] = len(prs.slides)
        meta["page_size"] = {"width": int(prs.slide_width), "height": int(prs.slide_height)}
        fonts, layouts, texts = set(), [], []
        for s in prs.slides:
            layouts.append(s.slide_layout.name)
            for shp in s.shapes:
                if shp.shape_type == 13:  # PICTURE
                    meta["image_count"] += 1
                if shp.has_table:
                    meta["table_count"] += 1
                    meta["table_cols"].append(len(shp.table.columns))
                if shp.has_text_frame:
                    t = shp.text_frame.text.strip()
                    if t:
                        texts.append(t)
                        if shp.top is not None and shp.top < prs.slide_height * 0.16 and len(t) <= 80:
                            meta["headings"].append(t.splitlines()[0])
                            meta["has_header"] = True
                        if shp.top is not None and shp.top > prs.slide_height * 0.88:
                            meta["has_footer"] = True
                    for para in shp.text_frame.paragraphs:
                        for run in para.runs:
                            if run.font.name:
                                fonts.add(run.font.name)
        meta["fonts"] = sorted(fonts)
        meta["layouts"] = layouts
        meta["text"] = "\n".join(texts)
    except Exception as e:
        meta["error"] = str(e)
    return meta


def _inspect_generic(path: Path, render_info: dict) -> dict:
    ext = path.suffix.lower().lstrip(".")
    txt = ""
    if ext in ("html", "htm", "md", "txt"):
        raw = path.read_text(encoding="utf-8", errors="ignore")
        txt = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", raw, flags=re.I | re.S)
        txt = re.sub(r"<[^>]+>", " ", txt)
    elif ext == "pdf":
        r = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=False)
        txt = r.stdout
    fonts = []
    if render_info.get("pdffonts"):
        for ln in render_info["pdffonts"].splitlines()[2:]:
            parts = ln.split()
            if parts:
                fname = parts[0].split("+")[-1]
                fonts.append(fname)
    page_size = None
    if render_info.get("pages"):
        im = Image.open(render_info["pages"][0])
        page_size = {"width": im.width, "height": im.height}
    return {
        "format": ext, "valid": True, "page_size": page_size, "margins": None,
        "fonts": sorted(set(fonts)), "has_header": False, "has_footer": False,
        "table_count": 0, "table_cols": [], "image_count": 0,
        "headings": [], "text": txt,
    }


def inspect_structure(path: Path, render_info: dict) -> dict:
    ext = path.suffix.lower()
    if ext == ".hwpx":
        return _inspect_hwpx(path)
    if ext == ".docx":
        return _inspect_docx(path)
    if ext == ".pptx":
        return _inspect_pptx(path)
    return _inspect_generic(path, render_info)


def find_leftover_placeholders(text: str) -> list[dict]:
    hits = []
    for name, pat in PLACEHOLDER_PATTERNS:
        m = pat.findall(text)
        if m:
            samples = [x if isinstance(x, str) else x[0] for x in m]
            hits.append({"rule": name, "count": len(samples), "samples": list(dict.fromkeys(samples))[:5]})
    return hits


def _ink_margin_box(im: Image.Image) -> tuple[float, float, float, float, float]:
    """Return normalized (left, top, right, bottom) ink bbox + non-white ink ratio."""
    gray = im.convert("L").resize((240, int(240 * im.height / max(im.width, 1))))
    w, h = gray.size
    pix = gray.load()
    xs, ys = [], []
    ink = 0
    for y in range(h):
        for x in range(w):
            if pix[x, y] < 242:
                ink += 1
                xs.append(x)
                ys.append(y)
    if not xs:
        return (0.5, 0.5, 0.5, 0.5, 0.0)
    return (min(xs) / w, min(ys) / h, max(xs) / w, max(ys) / h, ink / (w * h))


def _header_band_color_dist(im_a: Image.Image, im_b: Image.Image) -> float:
    """Normalized L1 RGB distance in top 14% header band (0.0 = identical, 1.0 = max diff)."""
    ha = max(1, int(im_a.height * 0.14))
    hb = max(1, int(im_b.height * 0.14))
    sa = ImageStat.Stat(im_a.crop((0, 0, im_a.width, ha)).convert("RGB")).mean
    sb = ImageStat.Stat(im_b.crop((0, 0, im_b.width, hb)).convert("RGB")).mean
    return sum(abs(a - b) for a, b in zip(sa, sb)) / (3.0 * 255.0)


def _load_banner_font(size: int = 18):
    from PIL import ImageFont
    for fp in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _norm_font(name: str) -> str:
    s = name.lower().replace(" ", "").replace("-", "").replace("_", "")
    aliases = {
        "나눔고딕": "nanumgothic", "나눔스퀘어": "nanumsquare", "나눔명조": "nanummyeongjo",
        "맑은고딕": "malgungothic", "본고딕": "notosanskr", "함초롬바탕": "hcrbatang", "함초롬돋움": "hcrdotum",
    }
    for k, v in aliases.items():
        if k in s:
            return v
    return s


def build_side_by_side(tpl_pages: list[str], out_pages: list[str], sbs_dir: Path) -> tuple[list[str], dict]:
    """Generate labeled side-by-side comparison PNGs (LEFT=Template, RIGHT=Output) & visual metrics."""
    sbs_dir.mkdir(parents=True, exist_ok=True)
    n_pairs = max(len(tpl_pages), len(out_pages))
    sbs_paths = []
    aspect_diffs, margin_diffs, header_diffs = [], [], []
    blank_out_pages = []
    panel_w = 820
    banner_h = 46
    pad = 16
    bfnt = _load_banner_font(18)

    for idx in range(min(n_pairs, 12)):
        tp = tpl_pages[idx] if idx < len(tpl_pages) else None
        op = out_pages[idx] if idx < len(out_pages) else None
        im_t = Image.open(tp).convert("RGB") if tp else None
        im_o = Image.open(op).convert("RGB") if op else None

        if im_t and im_o:
            ar_t = im_t.width / max(im_t.height, 1)
            ar_o = im_o.width / max(im_o.height, 1)
            aspect_diffs.append(abs(ar_t - ar_o))
            mb_t = _ink_margin_box(im_t)
            mb_o = _ink_margin_box(im_o)
            margin_diffs.append(sum(abs(a - b) for a, b in zip(mb_t[:4], mb_o[:4])) / 4.0)
            header_diffs.append(_header_band_color_dist(im_t, im_o))
            if mb_o[4] < 0.004:
                blank_out_pages.append(idx + 1)
        elif im_o:
            if _ink_margin_box(im_o)[4] < 0.004:
                blank_out_pages.append(idx + 1)

        def _fit(im: Image.Image | None, default_h: int) -> Image.Image:
            if im is None:
                blank = Image.new("RGB", (panel_w, default_h), (245, 246, 248))
                d = ImageDraw.Draw(blank)
                d.text((panel_w // 2 - 90, default_h // 2 - 10), "(No matching page)", fill=(130, 138, 150))
                return blank
            h = int(im.height * panel_w / max(im.width, 1))
            return im.resize((panel_w, h), Image.Resampling.LANCZOS)

        ref_h = int((im_t or im_o).height * panel_w / max((im_t or im_o).width, 1))
        left_im = _fit(im_t, ref_h)
        right_im = _fit(im_o, ref_h)
        ch = max(left_im.height, right_im.height)
        canvas = Image.new("RGB", (panel_w * 2 + pad * 3, ch + banner_h + pad * 2), (235, 240, 247))
        draw = ImageDraw.Draw(canvas)

        # Top banners (ASCII-clean, TrueType crisp font)
        draw.rectangle([pad, pad, pad + panel_w, pad + banner_h], fill=(27, 54, 93))
        draw.text((pad + 14, pad + 12), f"REFERENCE TEMPLATE | Page {idx + 1}" + (f" ({im_t.width}x{im_t.height})" if im_t else " (N/A)"), fill=(255, 255, 255), font=bfnt)
        rx = pad * 2 + panel_w
        draw.rectangle([rx, pad, rx + panel_w, pad + banner_h], fill=(0, 114, 178))
        draw.text((rx + 14, pad + 12), f"GENERATED OUTPUT | Page {idx + 1}" + (f" ({im_o.width}x{im_o.height})" if im_o else " (N/A)"), fill=(255, 255, 255), font=bfnt)

        canvas.paste(left_im, (pad, pad + banner_h))
        canvas.paste(right_im, (rx, pad + banner_h))
        out_p = sbs_dir / f"compare_p{idx + 1:02d}.png"
        canvas.save(out_p)
        sbs_paths.append(str(out_p))

    overview = None
    if sbs_paths:
        overview = render_preview.make_contact_sheet(sbs_paths[:6], str(sbs_dir / "overview_sheet.png"), cols=1, thumb_w=1320)

    metrics = {
        "template_page_count": len(tpl_pages),
        "output_page_count": len(out_pages),
        "mean_aspect_diff": round(sum(aspect_diffs) / len(aspect_diffs), 4) if aspect_diffs else None,
        "mean_margin_diff": round(sum(margin_diffs) / len(margin_diffs), 4) if margin_diffs else None,
        "mean_header_color_diff": round(sum(header_diffs) / len(header_diffs), 4) if header_diffs else None,
        "blank_output_pages": blank_out_pages,
        "overview_sheet": overview,
    }
    return sbs_paths, metrics


def compare_template_fidelity(template_path: Path, output_path: Path, render_dir: Path, dpi: int = 130) -> dict:
    render_dir.mkdir(parents=True, exist_ok=True)
    r_tpl = _render_file_to_pngs(template_path, render_dir / "template_pages", dpi=dpi)
    r_out = _render_file_to_pngs(output_path, render_dir / "output_pages", dpi=dpi)

    s_tpl = inspect_structure(template_path, r_tpl)
    s_out = inspect_structure(output_path, r_out)
    sbs_paths, vis_metrics = build_side_by_side(r_tpl["pages"], r_out["pages"], render_dir / "side_by_side")

    high_issues: list[str] = []
    med_issues: list[str] = []
    struct_score = 50.0
    visual_score = 50.0

    # 1. Rendering completeness
    if not r_tpl["ok"]:
        high_issues.append(f"Reference template failed to render ({r_tpl['method']}): {r_tpl['detail']}")
        visual_score -= 25
    if not r_out["ok"]:
        high_issues.append(f"Generated output failed to render ({r_out['method']}): {r_out['detail']}")
        visual_score -= 30

    # 2. Page size & orientation check (same format)
    same_fmt = s_tpl["format"] == s_out["format"]
    if s_tpl["page_size"] and s_out["page_size"]:
        tw, th = s_tpl["page_size"]["width"], s_tpl["page_size"]["height"]
        ow, oh = s_out["page_size"]["width"], s_out["page_size"]["height"]
        if tw > 0 and th > 0 and ow > 0 and oh > 0:
            ar_t, ar_o = tw / th, ow / oh
            if abs(ar_t - ar_o) > 0.04:
                high_issues.append(f"Page aspect/orientation mismatch: template {tw}x{th} vs output {ow}x{oh}")
                struct_score -= 15
            elif same_fmt and (abs(tw - ow) / tw > 0.05 or abs(th - oh) / th > 0.05):
                med_issues.append(f"Page dimensions differ slightly: template {tw}x{th} vs output {ow}x{oh}")
                struct_score -= 6

    # 3. Margins check
    if same_fmt and s_tpl.get("margins") and s_out.get("margins"):
        diffs = []
        for k in ("left", "right", "top", "bottom"):
            tv, ov = s_tpl["margins"].get(k, 0), s_out["margins"].get(k, 0)
            if tv > 0 and abs(tv - ov) / tv > 0.20:
                diffs.append(f"{k}: {tv}->{ov}")
        if diffs:
            med_issues.append(f"Margin deviation >20% from template ({', '.join(diffs)})")
            struct_score -= 8

    # 4. Font family overlap (Korean/English alias-normalized)
    if s_tpl["fonts"] and s_out["fonts"]:
        tset = {_norm_font(f) for f in s_tpl["fonts"]}
        oset = {_norm_font(f) for f in s_out["fonts"]}
        overlap = tset & oset
        if not overlap:
            med_issues.append(f"Zero shared font family with template (template={s_tpl['fonts'][:4]} vs output={s_out['fonts'][:4]})")
            struct_score -= 8

    # 5. Header / Footer preservation
    if same_fmt:
        if s_tpl.get("has_header") and not s_out.get("has_header"):
            med_issues.append("Template contains page header, but generated output is missing header")
            struct_score -= 6
        if s_tpl.get("has_footer") and not s_out.get("has_footer"):
            med_issues.append("Template contains page footer, but generated output is missing footer")
            struct_score -= 6

    # 6. Table structure check
    if same_fmt and s_tpl["table_count"] > 0 and s_out["table_count"] == 0:
        high_issues.append(f"Template defines {s_tpl['table_count']} table(s), but generated output has 0 tables")
        struct_score -= 15
    elif same_fmt and s_tpl["table_cols"] and s_out["table_cols"]:
        if s_tpl["table_cols"][0] != s_out["table_cols"][0]:
            med_issues.append(f"Primary table column count differs (template={s_tpl['table_cols'][0]} vs output={s_out['table_cols'][0]})")
            struct_score -= 5

    # 7. Leftover template placeholders in output
    placeholders = find_leftover_placeholders(s_out.get("text", ""))
    if placeholders:
        high_issues.append(f"Leftover template placeholder/guidance text in output: {placeholders}")
        struct_score -= 15

    # 8. Visual layout checks from rendered PNGs
    if vis_metrics["mean_aspect_diff"] is not None and vis_metrics["mean_aspect_diff"] > 0.04:
        high_issues.append(f"Rendered page aspect ratio differs ({vis_metrics['mean_aspect_diff']:.3f})")
        visual_score -= 15
    if vis_metrics["mean_margin_diff"] is not None and vis_metrics["mean_margin_diff"] > 0.14:
        med_issues.append(f"Rendered ink/margin envelope diverges from template (diff={vis_metrics['mean_margin_diff']:.3f})")
        visual_score -= 10
    if vis_metrics["mean_header_color_diff"] is not None and vis_metrics["mean_header_color_diff"] > 0.22:
        med_issues.append(f"Top header-band visual styling differs noticeably from template (color_diff={vis_metrics['mean_header_color_diff']:.3f})")
        visual_score -= 10
    if vis_metrics["blank_output_pages"]:
        high_issues.append(f"Blank/empty overflow page(s) detected in output render: {vis_metrics['blank_output_pages']}")
        visual_score -= 12

    struct_score = max(0.0, round(struct_score, 1))
    visual_score = max(0.0, round(visual_score, 1))
    total = round(struct_score + visual_score, 1)
    verdict = "FAIL" if high_issues else ("WARN" if med_issues else "PASS")

    report = {
        "verdict": verdict,
        "total_score": total,
        "structural_score": struct_score,
        "visual_layout_score": visual_score,
        "template": str(template_path.resolve()),
        "output": str(output_path.resolve()),
        "high_issues": high_issues,
        "med_issues": med_issues,
        "leftover_placeholders": placeholders,
        "template_structure": {k: v for k, v in s_tpl.items() if k != "text"},
        "output_structure": {k: v for k, v in s_out.items() if k != "text"},
        "visual_metrics": vis_metrics,
        "side_by_side_images": sbs_paths,
        "template_pages": r_tpl["pages"],
        "output_pages": r_out["pages"],
    }
    (render_dir / "fidelity_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        f"# 서식 충실도 렌더링 검증 리포트 (`{verdict}` — {total}/100)",
        "",
        f"- **참고 서식 파일**: `{template_path.resolve()}` ({s_tpl['format'].upper()}, {len(r_tpl['pages'])}쪽)",
        f"- **생성 산출물**: `{output_path.resolve()}` ({s_out['format'].upper()}, {len(r_out['pages'])}쪽)",
        f"- **구조 정합성**: `{struct_score}/50` · **렌더 시각 정합성**: `{visual_score}/50`",
        "",
        "## 1. 핵심 판정 및 결함",
    ]
    if not high_issues and not med_issues:
        md.append("- **PASS**: 페이지 규격·여백·폰트·표 구조·헤더/푸터·잔여 안내문·렌더 레이아웃 결함이 검출되지 않았다.")
    for h in high_issues:
        md.append(f"- **[HIGH]** {h}")
    for m in med_issues:
        md.append(f"- **[MED]** {m}")
    md += [
        "",
        "## 2. 구조 비교표",
        "| 항목 | 참고 서식 | 생성 산출물 |",
        "|---|---|---|",
        f"| 페이지 규격 | `{s_tpl.get('page_size')}` | `{s_out.get('page_size')}` |",
        f"| 여백 | `{s_tpl.get('margins')}` | `{s_out.get('margins')}` |",
        f"| 폰트(상위) | `{s_tpl.get('fonts', [])[:5]}` | `{s_out.get('fonts', [])[:5]}` |",
        f"| 헤더 / 푸터 | `{s_tpl.get('has_header')}` / `{s_tpl.get('has_footer')}` | `{s_out.get('has_header')}` / `{s_out.get('has_footer')}` |",
        f"| 표 개수(열 구성) | `{s_tpl.get('table_count')}` (`{s_tpl.get('table_cols', [])[:6]}`) | `{s_out.get('table_count')}` (`{s_out.get('table_cols', [])[:6]}`) |",
        f"| 잔여 안내문/빈칸 | N/A | `{len(placeholders)}건` |",
        "",
        "## 3. 나란히 비교 렌더 이미지 (시각 검수 필수)",
    ]
    for sp in sbs_paths:
        md.append(f"- `{sp}`")
    if vis_metrics.get("overview_sheet"):
        md.append(f"- 전체 시트: `{vis_metrics['overview_sheet']}`")
    (render_dir / "TEMPLATE_FIDELITY_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify structural + rendered visual fidelity against a reference report template.")
    ap.add_argument("--template", required=True, help="Reference template file (.hwpx/.docx/.pptx/.html/.pdf)")
    ap.add_argument("--output", required=True, help="Generated report/deck file")
    ap.add_argument("--render-dir", required=True, help="Directory to save rendered pages, side-by-side PNGs & report")
    ap.add_argument("--dpi", type=int, default=130)
    ap.add_argument("--strict", action="store_true", help="Return non-zero on WARN as well as FAIL")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rep = compare_template_fidelity(
        Path(args.template), Path(args.output), Path(args.render_dir), dpi=args.dpi
    )
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(f"=== CSBL Template Fidelity Render Audit: {rep['verdict']} ({rep['total_score']}/100) ===")
        print(f"  Structural: {rep['structural_score']}/50 | Visual: {rep['visual_layout_score']}/50")
        print(f"  Pages     : template={rep['visual_metrics']['template_page_count']}, output={rep['visual_metrics']['output_page_count']}")
        for h in rep["high_issues"]:
            print(f"  HIGH  {h}")
        for m in rep["med_issues"]:
            print(f"  MED   {m}")
        print(f"  Report    : {Path(args.render_dir) / 'TEMPLATE_FIDELITY_REPORT.md'}")
        for sp in rep["side_by_side_images"][:3]:
            print(f"  Compare   : {sp}")
    if rep["verdict"] == "FAIL" or (args.strict and rep["verdict"] != "PASS"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
