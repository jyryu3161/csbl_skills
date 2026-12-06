#!/usr/bin/env python3
"""render_preview — Render PPTX, HWPX, SVG, HTML deliverables to PNG previews & extract text."""
from __future__ import annotations

import glob
import os
import re
import subprocess
import sys
from PIL import Image

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def _ensure_fontconfig() -> str:
    fc = "/tmp/csbl_mac_fonts.conf"
    if not os.path.exists(fc):
        home_fonts = os.path.expanduser("~/Library/Fonts")
        with open(fc, "w", encoding="utf-8") as f:
            f.write(
                '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
                '  <dir>/System/Library/Fonts</dir>\n  <dir>/Library/Fonts</dir>\n'
                f'  <dir>{home_fonts}</dir>\n'
                '  <dir>/System/Library/AssetsV2/com_apple_MobileAsset_Font7</dir>\n'
                '  <cachedir>/tmp/fc-cache-csbl</cachedir>\n</fontconfig>\n'
            )
    return fc


def render_pptx(pptx_path: str, out_dir: str, dpi: int = 120) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    pptx_abs = os.path.abspath(pptx_path)
    stem = os.path.splitext(os.path.basename(pptx_abs))[0]
    env = os.environ.copy()
    env["FONTCONFIG_FILE"] = _ensure_fontconfig()
    subprocess.run([
        "soffice", f"-env:UserInstallation=file:///tmp/lo_profile_csbl_{os.getpid()}",
        "--headless", "--convert-to", "pdf", "--outdir", out_dir, pptx_abs
    ], env=env, capture_output=True, text=True, check=False)
    pdf_path = os.path.join(out_dir, stem + ".pdf")
    pngs = []
    fonts_out = ""
    if os.path.exists(pdf_path):
        prefix = os.path.join(out_dir, "slide")
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), pdf_path, prefix],
                       capture_output=True, text=True, check=False)
        pngs = sorted(glob.glob(prefix + "-*.png"))
        r = subprocess.run(["pdffonts", pdf_path], capture_output=True, text=True, check=False)
        fonts_out = r.stdout
    sheet = None
    if pngs:
        sheet = make_contact_sheet(pngs, os.path.join(out_dir, "contact_sheet.png"), cols=2)
    return {"pdf": pdf_path if os.path.exists(pdf_path) else None, "slides": pngs, "contact_sheet": sheet, "pdffonts": fonts_out}


def render_hwpx(hwpx_path: str, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    hwpx_abs = os.path.abspath(hwpx_path)
    pngs = []
    kordoc_val = ""
    # Try kordoc render + validate
    rv = subprocess.run(["kordoc", "validate", hwpx_abs], capture_output=True, text=True, check=False)
    kordoc_val = (rv.stdout + "\n" + rv.stderr).strip()
    rr = subprocess.run(["kordoc", "render", hwpx_abs, "--format", "png", "-d", out_dir], capture_output=True, text=True, check=False)
    pngs = sorted(glob.glob(os.path.join(out_dir, "*.png")))
    return {"pages": pngs, "kordoc_validate": kordoc_val, "render_rc": rr.returncode}


def render_html(html_path: str, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    html_abs = os.path.abspath(html_path)
    desk_png = os.path.join(out_dir, "desktop_top.png")
    desk_mid = os.path.join(out_dir, "desktop_full.png")
    mob_png = os.path.join(out_dir, "mobile_420.png")
    prof = f"/tmp/chrome_prof_html_{os.getpid()}"
    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
        "--force-device-scale-factor=1", "--window-size=1440,1200", f"--user-data-dir={prof}_1",
        "--virtual-time-budget=3000", f"--screenshot={desk_png}", "file://" + html_abs
    ], capture_output=True, check=False)
    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
        "--force-device-scale-factor=1", "--window-size=1440,2600", f"--user-data-dir={prof}_2",
        "--virtual-time-budget=3000", f"--screenshot={desk_mid}", "file://" + html_abs
    ], capture_output=True, check=False)
    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
        "--force-device-scale-factor=1", "--window-size=420,1000", f"--user-data-dir={prof}_3",
        "--virtual-time-budget=3000", f"--screenshot={mob_png}", "file://" + html_abs
    ], capture_output=True, check=False)
    out = [p for p in [desk_png, desk_mid, mob_png] if os.path.exists(p) and os.path.getsize(p) > 500]
    return {"screenshots": out}


def make_contact_sheet(pngs: list[str], out_path: str, cols: int = 2, thumb_w: int = 760) -> str:
    imgs = []
    for p in pngs:
        im = Image.open(p).convert("RGB")
        ratio = thumb_w / im.width
        imgs.append(im.resize((thumb_w, int(im.height * ratio)), Image.Resampling.LANCZOS))
    rows = (len(imgs) + cols - 1) // cols
    cell_h = max(im.height for im in imgs)
    pad = 16
    sheet = Image.new("RGB", (cols * thumb_w + (cols + 1) * pad, rows * cell_h + (rows + 1) * pad), (242, 245, 250))
    for idx, im in enumerate(imgs):
        r, c = divmod(idx, cols)
        sheet.paste(im, (pad + c * (thumb_w + pad), pad + r * (cell_h + pad)))
    sheet.save(out_path)
    return out_path
