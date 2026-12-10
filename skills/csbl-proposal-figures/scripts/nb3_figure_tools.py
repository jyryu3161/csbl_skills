#!/usr/bin/env python3
"""nb3_figure_tools — Production QA & asset-processing toolkit for Gemini Nano Banana 3
hybrid SVG+PNG biomedical proposal figures (`csbl-proposal-figures` v3.0).

Subcommands:
  matte       Edge-connected #FFFFFF flood-fill alpha matting + 1px anti-alias feather + tight crop
              (preserves opaque white interiors enclosed inside objects, instruments, or chart cards).
  bbox-audit  Headless Chrome exact `getBBox()` pixel containment audit across all SVG `<g id><text>`
              nodes (optional JSON container map for strict inner sub-card padding verification).
  crops       Generate 4 high-resolution zoomed quadrant/bottom-row PNG crops for visual inspection.
  embed-png   Resize high-res PNG cleanly to DOCX/HWPX print width and compute exact OOXML EMU dims.

Usage:
  python3 nb3_figure_tools.py matte raw.jpg sprite.png [--white-thr 242] [--pad 10]
  python3 nb3_figure_tools.py bbox-audit fig.svg [--min-pad 6] [--containers boxes.json]
  python3 nb3_figure_tools.py crops fig.png out_dir/
  python3 nb3_figure_tools.py embed-png fig.png embed.png --target-width 2400 --width-mm 170
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

DEFAULT_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def find_chrome() -> str:
    env_chrome = os.environ.get("CSBL_CHROME_PATH", "").strip()
    candidates = [
        env_chrome,
        DEFAULT_CHROME,
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    raise FileNotFoundError("Headless Chrome not found. Set CSBL_CHROME_PATH or install Google Chrome/Chromium.")


def _dilate_4(mask: np.ndarray) -> np.ndarray:
    """Zero-dependency 4-neighbor binary dilation in pure NumPy."""
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def flood_matte_rgba(
    src_path: str | Path,
    dst_path: str | Path,
    white_thr: int = 242,
    sat_thr: int = 14,
    feather: int = 14,
    pad: int = 10,
) -> dict[str, Any]:
    """Convert a pure-white-background illustration into a tight-cropped transparent RGBA sprite.

    Uses edge-connected flood fill so white interiors enclosed inside shapes, instruments,
    or chart panels remain 100% opaque while exterior background becomes alpha=0.
    """
    im = Image.open(src_path).convert("RGBA")
    arr = np.array(im)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)

    is_bg = (
        (rgb[:, :, 0] >= white_thr)
        & (rgb[:, :, 1] >= white_thr)
        & (rgb[:, :, 2] >= white_thr)
        & ((np.max(rgb, axis=2) - np.min(rgb, axis=2)) <= sat_thr)
    )

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        if cy > 0 and not visited[cy - 1, cx] and is_bg[cy - 1, cx]:
            visited[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and not visited[cy + 1, cx] and is_bg[cy + 1, cx]:
            visited[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and not visited[cy, cx - 1] and is_bg[cy, cx - 1]:
            visited[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and not visited[cy, cx + 1] and is_bg[cy, cx + 1]:
            visited[cy, cx + 1] = True
            q.append((cy, cx + 1))

    alpha = arr[:, :, 3].copy()
    alpha[visited] = 0

    if feather > 0:
        border = _dilate_4(visited) & (~visited)
        min_ch = np.min(rgb, axis=2)
        sat = np.max(rgb, axis=2) - min_ch
        soft = border & (min_ch >= white_thr - feather) & (sat <= sat_thr + 8)
        alpha[soft] = np.clip((white_thr - min_ch[soft]) * (255 // max(1, feather)), 0, 255).astype(np.uint8)

    arr[:, :, 3] = alpha
    ys, xs = np.where(alpha > 12)
    if len(xs) == 0:
        raise ValueError(f"Empty foreground after matting: {src_path}")

    y0, y1 = max(0, int(ys.min()) - pad), min(h, int(ys.max()) + pad + 1)
    x0, x1 = max(0, int(xs.min()) - pad), min(w, int(xs.max()) + pad + 1)
    cropped = arr[y0:y1, x0:x1]

    # Ensure outer pad pixels are cleanly transparent even when source touched an edge
    out_h, out_w = cropped.shape[:2]
    canvas = np.zeros((out_h + 2, out_w + 2, 4), dtype=np.uint8)
    canvas[1 : 1 + out_h, 1 : 1 + out_w] = cropped

    dst_path = Path(dst_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).save(dst_path, optimize=True)

    oa = canvas[:, :, 3]
    border_clean = bool(
        oa[0, :].max() == 0 and oa[-1, :].max() == 0 and oa[:, 0].max() == 0 and oa[:, -1].max() == 0
    )
    return {
        "src": str(src_path),
        "dst": str(dst_path),
        "size": [int(canvas.shape[1]), int(canvas.shape[0])],
        "transparent_outer_border": border_clean,
        "bg_pixels_removed": int(visited.sum()),
    }


def _parse_svg_viewbox(svg_str: str) -> tuple[int, int]:
    m = re.search(r'viewBox="([^"]+)"', svg_str)
    if m:
        parts = [float(p) for p in m.group(1).replace(",", " ").split()]
        if len(parts) == 4:
            return int(round(parts[2])), int(round(parts[3]))
    return 1800, 1320


def chrome_bbox_audit(
    svg_path: str | Path,
    containers: dict[str, list[float] | tuple[float, float]] | None = None,
    min_pad: float = 6.0,
) -> dict[str, Any]:
    """Measure exact Chrome-rendered `getBBox()` for every SVG `<g id><text>` node."""
    svg_str = Path(svg_path).read_text(encoding="utf-8")
    vw, vh = _parse_svg_viewbox(svg_str)
    chrome = find_chrome()

    with tempfile.TemporaryDirectory(prefix="csbl_bbox_") as td:
        html_path = Path(td) / "audit.html"
        prof_dir = Path(td) / "prof"
        html_path.write_text(
            f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;}} svg{{display:block;width:{vw}px;height:{vh}px;}}
</style></head><body>{svg_str}<pre id="bbox_out"></pre><script>
const res = [];
document.querySelectorAll('svg text').forEach((t, idx) => {{
  const b = t.getBBox();
  const pid = (t.parentNode && t.parentNode.id) ? t.parentNode.id : ('text_' + idx);
  res.push({{
    id: pid,
    fs: t.getAttribute('font-size') || '',
    x: Math.round(b.x * 10) / 10,
    y: Math.round(b.y * 10) / 10,
    w: Math.round(b.width * 10) / 10,
    h: Math.round(b.height * 10) / 10,
    x2: Math.round((b.x + b.width) * 10) / 10,
    y2: Math.round((b.y + b.height) * 10) / 10,
    txt: t.textContent || ''
  }});
}});
document.getElementById('bbox_out').textContent = JSON.stringify(res);
</script></body></html>""",
            encoding="utf-8",
        )
        dump = subprocess.check_output(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--allow-file-access-from-files",
                f"--window-size={vw},{vh}",
                f"--user-data-dir={prof_dir}",
                "--virtual-time-budget=2000",
                "--dump-dom",
                "file://" + str(html_path),
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        )

    raw_json = dump.split('<pre id="bbox_out">')[1].split("</pre>")[0]
    nodes: list[dict[str, Any]] = json.loads(html.unescape(raw_json))

    flags: list[dict[str, Any]] = []
    # 1. Canvas bounds check
    for n in nodes:
        if n["x"] < min_pad or n["x2"] > vw - min_pad or n["y"] < 0 or n["y2"] > vh:
            flags.append({"type": "canvas_overflow", "node": n})

    # 2. Optional strict inner sub-card containment check: {node_id: [x_min, x_max]}
    if containers:
        by_id = {n["id"]: n for n in nodes}
        for nid, bounds in containers.items():
            if nid not in by_id:
                continue
            n = by_id[nid]
            lo, hi = float(bounds[0]), float(bounds[1])
            pl, pr = round(n["x"] - lo, 1), round(hi - n["x2"], 1)
            if pl < min_pad or pr < min_pad:
                flags.append(
                    {
                        "type": "container_tight_or_overflow",
                        "id": nid,
                        "font_size": n["fs"],
                        "pad_left": pl,
                        "pad_right": pr,
                        "txt": n["txt"],
                    }
                )

    return {
        "svg": str(svg_path),
        "viewbox": [vw, vh],
        "text_nodes_audited": len(nodes),
        "min_pad_px": min_pad,
        "flag_count": len(flags),
        "verdict": "PASS" if len(flags) == 0 else "FAIL",
        "flags": flags,
        "nodes": nodes,
    }


def make_audit_crops(png_path: str | Path, out_dir: str | Path) -> list[str]:
    """Export 4 zoomed visual-QA crops (top-left, top-mid, mid-right, bottom-band)."""
    im = Image.open(png_path)
    w, h = im.size
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    specs = [
        ("crop_top_left.png", (0, 0, int(w * 0.36), int(h * 0.42))),
        ("crop_top_mid.png", (int(w * 0.32), 0, int(w * 0.68), int(h * 0.42))),
        ("crop_top_right.png", (int(w * 0.64), 0, w, int(h * 0.42))),
        ("crop_bottom_band.png", (0, int(h * 0.72), w, h)),
    ]
    saved: list[str] = []
    for name, box in specs:
        p = out_p / name
        im.crop(box).save(p, optimize=True)
        saved.append(str(p))
    return saved


def prepare_embed_png(
    src_png: str | Path,
    dst_png: str | Path,
    target_width: int = 2400,
    width_mm: float = 170.0,
) -> dict[str, Any]:
    """Resize PNG with exact aspect ratio and compute matching OOXML EMU dimensions."""
    im = Image.open(src_png)
    w, h = im.size
    new_h = int(round(h * target_width / w))
    resized = im.resize((target_width, new_h), Image.Resampling.LANCZOS)
    dst = Path(dst_png)
    dst.parent.mkdir(parents=True, exist_ok=True)
    resized.save(dst, optimize=True)

    height_mm = width_mm * (new_h / target_width)
    # 1 mm = 36000 EMU
    cx_emu = int(round(width_mm * 36000))
    cy_emu = int(round(height_mm * 36000))
    dpi = round(target_width / (width_mm / 25.4), 1)
    return {
        "src": str(src_png),
        "dst": str(dst),
        "size": [target_width, new_h],
        "width_mm": round(width_mm, 2),
        "height_mm": round(height_mm, 2),
        "ooxml_cx_emu": cx_emu,
        "ooxml_cy_emu": cy_emu,
        "effective_dpi": dpi,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="CSBL Nano Banana 3 Hybrid Proposal Figure QA Toolkit")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_m = sub.add_parser("matte", help="Flood-fill transparent RGBA matting preserving white interiors")
    p_m.add_argument("src")
    p_m.add_argument("dst")
    p_m.add_argument("--white-thr", type=int, default=242)
    p_m.add_argument("--sat-thr", type=int, default=14)
    p_m.add_argument("--feather", type=int, default=14)
    p_m.add_argument("--pad", type=int, default=10)

    p_b = sub.add_parser("bbox-audit", help="Chrome headless getBBox() pixel containment audit")
    p_b.add_argument("svg")
    p_b.add_argument("--containers", default="", help="Optional JSON file mapping node_id -> [x_min, x_max]")
    p_b.add_argument("--min-pad", type=float, default=6.0)
    p_b.add_argument("--summary-only", action="store_true")

    p_c = sub.add_parser("crops", help="Export 4 zoomed PNG crops for visual inspection")
    p_c.add_argument("png")
    p_c.add_argument("out_dir")

    p_e = sub.add_parser("embed-png", help="Resize PNG for DOCX/HWPX and report exact OOXML EMU dimensions")
    p_e.add_argument("src")
    p_e.add_argument("dst")
    p_e.add_argument("--target-width", type=int, default=2400)
    p_e.add_argument("--width-mm", type=float, default=170.0)

    args = ap.parse_args()
    if args.cmd == "matte":
        res = flood_matte_rgba(
            args.src, args.dst, white_thr=args.white_thr, sat_thr=args.sat_thr, feather=args.feather, pad=args.pad
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["transparent_outer_border"] else 1
    if args.cmd == "bbox-audit":
        cont = json.loads(Path(args.containers).read_text(encoding="utf-8")) if args.containers else None
        res = chrome_bbox_audit(args.svg, containers=cont, min_pad=args.min_pad)
        if args.summary_only:
            res = {k: v for k, v in res.items() if k != "nodes"}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["verdict"] == "PASS" else 1
    if args.cmd == "crops":
        saved = make_audit_crops(args.png, args.out_dir)
        print(json.dumps({"crops": saved}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "embed-png":
        res = prepare_embed_png(args.src, args.dst, target_width=args.target_width, width_mm=args.width_mm)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
