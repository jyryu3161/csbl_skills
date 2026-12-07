#!/usr/bin/env python3
"""렌더 도우미: SVG→PNG(Chrome headless), PPTX→PNG(Keynote/LibreOffice), HWPX→PNG(kordoc), 삽입 크기 미리보기.

사용:
  python3 render.py svg  그림.svg 그림.png 2100 1540
  python3 render.py pptx 발표.pptx 출력폴더 [dpi]
  python3 render.py hwpx 문서.hwpx 출력폴더
  python3 render.py frame 문서.hwpx 그림틀.png [dpi]   # 1쪽 그림틀만 인쇄 해상도로(그림 판정용)
  python3 render.py insert 그림.png 140 미리보기.png   # 실제 삽입 폭(mm)·96dpi 화면 크기로 축소
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile

SHARP_PATHS = [
    "/opt/homebrew/lib/node_modules/kordoc/node_modules/sharp",
    "/usr/local/lib/node_modules/kordoc/node_modules/sharp",
]

CHROME_CANDIDATES = [
    os.environ.get("GOVKIT_CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chromium-browser") or "",
]


def _sharp_path() -> str | None:
    for p in SHARP_PATHS:
        if os.path.exists(p):
            return p
    return None


def _chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError("Chrome/Chromium not found (set GOVKIT_CHROME)")


def svg_to_png(svg_path: str, png_path: str, width_px: int, height_px: int) -> str:
    svg_abs = os.path.abspath(svg_path)
    png_abs = os.path.abspath(png_path)
    # Fast native sharp/librsvg high-DPI render (zero upscaling blur), with Chrome headless fallback
    sp = _sharp_path()
    if sp and shutil.which("node"):
        txt = open(svg_abs, encoding="utf-8", errors="ignore").read(500)
        m = re.search(r'width="([\d.]+)mm"', txt)
        w_mm = float(m.group(1)) if m else 150.0
        density = max(300, int(round(width_px / (w_mm / 25.4))))
        js = (
            f'const sharp = require({sp!r});'
            f'sharp({svg_abs!r}, {{ density: {density} }})'
            f'.resize({width_px}, {height_px}, {{ fit: "fill" }})'
            f'.flatten({{ background: "#ffffff" }})'
            f'.png({{ compressionLevel: 9 }})'
            f'.toFile({png_abs!r})'
            f'.catch(e => {{ console.error(e); process.exit(1); }});'
        )
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60, check=False)
        if r.returncode == 0 and os.path.exists(png_abs) and os.path.getsize(png_abs) > 500:
            return png_abs

    with tempfile.TemporaryDirectory() as td:
        html = os.path.join(td, "wrap.html")
        with open(html, "w", encoding="utf-8") as f:
            f.write(f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;'
                    f'background:#fff;overflow:hidden}}img{{display:block;width:{width_px}px;height:{height_px}px}}'
                    f'</style></head><body><img src="file://{svg_abs}"></body></html>')
        # headless 창의 실제 viewport 는 요청 높이보다 작아 아래 띠가 반복될 수 있음 → 여유 높이로 찍고 자른다
        cmd = [_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
               f"--window-size={width_px},{height_px + 300}", "--force-device-scale-factor=1",
               "--virtual-time-budget=3000", f"--user-data-dir={os.path.join(td, 'prof')}",
               f"--screenshot={os.path.abspath(png_path)}", f"file://{html}"]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    from PIL import Image
    im = Image.open(png_path)
    im.crop((0, 0, width_px, height_px)).save(png_path)
    return png_path


def _keynote_pdf(pptx_path: str, pdf_path: str) -> bool:
    """macOS: Keynote 로 PDF 내보내기. (Homebrew LibreOffice 는 시스템 글꼴을 못 찾아 한글이 빠지는 경우가 있음)"""
    if sys.platform != "darwin" or not os.path.exists("/Applications/Keynote.app"):
        return False
    src, dst = os.path.abspath(pptx_path), os.path.abspath(pdf_path)
    script = (f'tell application "Keynote"\nset d to open POSIX file "{src}"\ndelay 2\n'
              f'export d to POSIX file "{dst}" as PDF\nclose d saving no\nend tell')
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and os.path.exists(dst)


def pptx_to_png(pptx_path: str, out_dir: str, dpi: int = 110) -> list[str]:
    """PPTX → 장별 PNG. macOS 는 Keynote, 그 밖은 LibreOffice(soffice)로 PDF 를 만든 뒤 pdftoppm."""
    os.makedirs(out_dir, exist_ok=True)
    pdf = os.path.join(out_dir, os.path.splitext(os.path.basename(pptx_path))[0] + ".pdf")
    if not _keynote_pdf(pptx_path, pdf):
        if sys.platform == "darwin":
            print("경고: Keynote 내보내기 실패 → LibreOffice로 대체함. 한글이 빠질 수 있으니 미리보기를 꼭 확인할 것",
                  file=sys.stderr)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", out_dir, pptx_path],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240)
    prefix = os.path.join(out_dir, "slide")
    for f in os.listdir(out_dir):
        if f.startswith("slide") and f.endswith(".png"):
            os.remove(os.path.join(out_dir, f))
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf, prefix], check=True)
    return sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("slide") and f.endswith(".png"))


def hwpx_to_png(hwpx_path: str, out_dir: str) -> list[str]:
    """HWPX → 쪽별 PNG (kordoc 조판 근사 렌더). 한컴 실제 조판과 줄바꿈이 조금 다를 수 있음."""
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.startswith("page_") and f.endswith(".png"):
            os.remove(os.path.join(out_dir, f))
    subprocess.run(["npx", "-y", "kordoc@4.24.1", "render", hwpx_path, "--format", "png", "-d", out_dir],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240)
    return sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("page_") and f.endswith(".png"))


def hwpx_figure_frame_png(hwpx_path: str, out_png: str, dpi: int = 300) -> str | None:
    """HWPX 1쪽의 첫 그림틀(그림·캡션·출처)을 인쇄 해상도로 잘라 PNG로 저장한다.
    kordoc PNG 렌더는 A4를 약 144 dpi로 찍어 삽입 그림의 작은 글자가 실제 인쇄보다 흐리게 보인다.
    그래서 kordoc SVG를 Chrome으로 dpi 배율에 맞춰 래스터화한 뒤 그림틀만 자른다.
    (본문 글꼴은 Chrome 대체 글꼴이라 자간이 kordoc PNG와 다를 수 있으므로 문안 판정에는 쓰지 않는다.)"""
    import re
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["npx", "-y", "kordoc@4.24.1", "render", hwpx_path, "--format", "svg", "--pages", "1",
                        "-d", td, "--silent"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=240)
        svgs = sorted(f for f in os.listdir(td) if f.endswith(".svg"))
        if not svgs:
            return None
        svg = os.path.join(td, svgs[0])
        text = open(svg, encoding="utf-8").read()
        vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', text)
        use = re.search(r'<use href="#bin\d+" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', text)
        if not (vb and use):
            return None
        pw, ph = float(vb.group(1)), float(vb.group(2))
        ix, iy, iw, ih = (float(v) for v in use.groups())
        # 그림을 세로로 감싸는 가장 바깥 사각형(그림틀 왼쪽 세로 칸)을 찾는다. 없으면 그림 위아래로 여유를 둔다.
        top, bot, left = iy - 12, iy + ih + 50, 0.0
        for m in re.finditer(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', text):
            rx, ry, rw, rh = (float(v) for v in m.groups())
            if ry <= iy and ry + rh >= iy + ih and rh < ph * 0.9:
                top, bot, left = ry, ry + rh, rx
                break
        scale = dpi / 72.0
        full = os.path.join(td, "page.png")
        svg_to_png(svg, full, int(round(pw * scale)), int(round(ph * scale)))
        from PIL import Image
        x0 = int(left * scale) if left else int((ix - 20) * scale)
        x1 = int((pw - left) * scale) if left else int((ix + iw + 20) * scale)
        Image.open(full).crop((x0, int(top * scale) - 6, x1, int(bot * scale) + 6)).save(out_png)
    return out_png


def insert_preview(png_path: str, insert_mm: float, out_path: str, screen_dpi: int = 110) -> str:
    """문서에 삽입될 실제 폭을 화면 dpi 로 환산해 축소한 미리보기(평가자가 '실제 크기 가독성'을 판단)."""
    from PIL import Image
    im = Image.open(png_path)
    w = int(round(insert_mm / 25.4 * screen_dpi))
    h = int(round(im.height * w / im.width))
    im.resize((w, h), Image.LANCZOS).save(out_path)
    return out_path


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "svg":
        svg_to_png(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    elif mode == "hwpx":
        print("\n".join(hwpx_to_png(sys.argv[2], sys.argv[3])))
    elif mode == "pptx":
        print("\n".join(pptx_to_png(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 110)))
    elif mode == "frame":
        print(hwpx_figure_frame_png(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 300))
    elif mode == "insert":
        insert_preview(sys.argv[2], float(sys.argv[3]), sys.argv[4])
    else:
        sys.exit(__doc__)
