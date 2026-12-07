#!/usr/bin/env python3
"""svg_figure_kit v2.0 — MFDS-style editable SVG + headless Chrome PNG builder with print-legibility & data-visual helpers."""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from PIL import Image

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

PALETTE = {
    "bg": "#FFFFFF",
    "panel_tint": "#F4F8FC",
    "panel_soft": "#E3EDF6",
    "border": "#C3D5E8",
    "header_dark": "#1C5488",
    "header_grad_a": "#2682BC",
    "header_grad_b": "#4687B7",
    "accent": "#205F99",
    "accent_soft": "#D9EAF7",
    "teal": "#157A6E",
    "teal_soft": "#E3F4F1",
    "slate": "#5A6B7D",
    "slate_soft": "#EDF2F7",
    "ink": "#23384D",
    "muted": "#52657A",
    "arrow": "#3C73A8",
    "white": "#FFFFFF",
}

# v2.1 print-safe 16:9 defaults for 2240x1260 canvas (at 150mm width, 1px = 0.1898pt -> 30px = 5.69pt, 32px = 6.07pt)
ROLE_STYLE = {
    "title": (46, 700, PALETTE["ink"]),
    "subtitle": (30, 500, PALETTE["muted"]),
    "panel_header": (32, 700, PALETTE["white"]),
    "card_title": (31, 700, PALETTE["header_dark"]),
    "step": (30, 600, PALETTE["ink"]),
    "stat": (44, 700, PALETTE["accent"]),
    "detail": (30, 400, PALETTE["ink"]),
    "caption": (30, 500, PALETTE["muted"]),
    "badge": (30, 700, PALETTE["white"]),
}


class ProposalSvgCanvas:
    """Declarative builder for v2.1 16:9 editable MFDS-style proposal diagrams with embedded visual metrics."""

    def __init__(self, width: int = 2240, height: int = 1260,
                 font_family: str = "Pretendard, NanumGothic, AppleGothic, sans-serif"):
        self.w = width
        self.h = height
        self.font = font_family
        self.defs: list[str] = [
            f"""<linearGradient id="hdrGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="{PALETTE['header_dark']}"/>
              <stop offset="55%" stop-color="{PALETTE['header_grad_a']}"/>
              <stop offset="100%" stop-color="{PALETTE['header_grad_b']}"/>
            </linearGradient>""",
            f"""<linearGradient id="tealGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="#136860"/>
              <stop offset="100%" stop-color="#1F8A7E"/>
            </linearGradient>""",
            f"""<marker id="arrowHead" markerWidth="10" markerHeight="8" refX="8" refY="4" orient="auto">
              <polygon points="0 0, 10 4, 0 8" fill="{PALETTE['arrow']}"/>
            </marker>""",
            f"""<filter id="softShadow" x="-3%" y="-3%" width="106%" height="108%">
              <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#1C5488" flood-opacity="0.07"/>
            </filter>""",
        ]
        self.shapes: list[str] = []
        self.texts: list[str] = []
        self._text_idx = 0

    def add_rect(self, x: float, y: float, w: float, h: float, fill: str = PALETTE["panel_tint"],
                 stroke: str = PALETTE["border"], stroke_width: float = 2.0, rx: float = 12,
                 shadow: bool = False) -> None:
        flt = ' filter="url(#softShadow)"' if shadow else ""
        self.shapes.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" ry="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"{flt}/>'
        )

    def add_panel(self, x: float, y: float, w: float, h: float, header: str,
                  header_h: float = 56, grad: str = "url(#hdrGrad)", body_fill: str = PALETTE["panel_tint"]) -> None:
        self.add_rect(x, y, w, h, fill=body_fill, stroke=PALETTE["border"], stroke_width=2.0, rx=14, shadow=True)
        r = 14
        path = (
            f"M {x+r},{y} H {x+w-r} Q {x+w},{y} {x+w},{y+r} V {y+header_h} "
            f"H {x} V {y+r} Q {x},{y} {x+r},{y} Z"
        )
        self.shapes.append(f'<path d="{path}" fill="{grad}"/>')
        self.add_text(header, x + 22, y + header_h * 0.67, role="panel_header", anchor="start", max_width=w - 44)

    def add_badge(self, x: float, y: float, w: float, h: float, label: str, fill: str = PALETTE["accent"],
                  size: float = 30) -> None:
        self.add_rect(x, y, w, h, fill=fill, stroke="none", stroke_width=0, rx=h / 2)
        self.add_text(label, x + w / 2, y + h * 0.67, role="badge", anchor="middle", size=size, max_width=w - 14)

    def add_kpi_pill(self, x: float, y: float, label: str, kind: str = "achieved", w: float = 152, h: float = 44) -> None:
        cols = {
            "exceeded": PALETTE["teal"],
            "achieved": PALETTE["accent"],
            "partial": PALETTE["slate"],
        }
        self.add_badge(x, y, w, h, label, fill=cols.get(kind, PALETTE["accent"]), size=30)

    def add_hbar_row(self, x: float, y: float, bar_w: float, label: str, value: float, max_val: float = 1.0,
                     val_text: str | None = None, highlight: bool = False) -> None:
        """Draw a clean inline quantitative horizontal bar inside a panel."""
        self.add_text(label, x, y, role="step" if highlight else "detail", size=30,
                      weight=700 if highlight else 500, color=PALETTE["header_dark"] if highlight else PALETTE["ink"])
        by = y + 10
        bh = 22
        self.add_rect(x, by, bar_w, bh, fill="#E7EFF7", stroke="none", stroke_width=0, rx=6)
        fw = max(8.0, min(bar_w, bar_w * (value / max_val)))
        fill = PALETTE["header_dark"] if highlight else "#8CB6DC"
        self.add_rect(x, by, fw, bh, fill=fill, stroke="none", stroke_width=0, rx=6)
        vt = val_text if val_text is not None else f"{value:.3f}"
        self.add_text(vt, x + bar_w + 14, by + 20, role="step", size=30,
                      weight=700 if highlight else 600, color=PALETTE["header_dark"] if highlight else PALETTE["ink"])

    def add_metric_card(self, x: float, y: float, w: float, h: float, label: str, value: str, sub: str = "",
                        accent_color: str = PALETTE["accent"]) -> None:
        self.add_rect(x, y, w, h, fill="#FFFFFF", stroke=PALETTE["border"], stroke_width=1.8, rx=10)
        self.add_text(label, x + w / 2, y + 36, role="caption", anchor="middle", size=30)
        self.add_text(value, x + w / 2, y + 86, role="stat", anchor="middle", size=42, color=accent_color)
        if sub:
            self.add_text(sub, x + w / 2, y + h - 16, role="caption", anchor="middle", size=30)

    def add_limitation_strip(self, x: float, y: float, w: float, h: float, text: str, tag: str = "적용 한계") -> None:
        self.add_rect(x, y, w, h, fill="#F3F7FB", stroke=PALETTE["border"], stroke_width=1.8, rx=10)
        self.add_badge(x + 14, y + (h - 42) / 2, 150, 42, tag, fill=PALETTE["slate"], size=30)
        self.add_text(text, x + 182, y + h * 0.65, role="detail", size=30, color=PALETTE["ink"])

    def add_arrow(self, x1: float, y1: float, x2: float, y2: float, width: float = 3.5) -> None:
        self.shapes.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{PALETTE["arrow"]}" '
            f'stroke-width="{width}" marker-end="url(#arrowHead)"/>'
        )

    def add_icon_chip(self, cx: float, cy: float, r: float = 22, kind: str = "cell") -> None:
        self.shapes.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PALETTE["white"]}" fill-opacity="0.92"/>')
        if kind == "cell":
            self.shapes.append(f'<circle cx="{cx}" cy="{cy}" r="{r*0.52}" fill="#7FB5E1" stroke="{PALETTE["header_dark"]}" stroke-width="1.6"/>')
            self.shapes.append(f'<circle cx="{cx-2}" cy="{cy-2}" r="{r*0.2}" fill="{PALETTE["header_dark"]}"/>')
        elif kind == "network":
            pts = [(cx - 8, cy - 6), (cx + 8, cy - 6), (cx, cy + 8), (cx - 10, cy + 5), (cx + 10, cy + 5)]
            for a, b in [(0, 1), (0, 2), (1, 2), (3, 2), (4, 2)]:
                self.shapes.append(f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}" stroke="{PALETTE["header_dark"]}" stroke-width="1.5"/>')
            for px, py in pts:
                self.shapes.append(f'<circle cx="{px}" cy="{py}" r="3.0" fill="{PALETTE["accent"]}"/>')
        elif kind == "chart":
            self.shapes.append(f'<rect x="{cx-10}" y="{cy+1}" width="5" height="9" fill="{PALETTE["accent"]}"/>')
            self.shapes.append(f'<rect x="{cx-2.5}" y="{cy-5}" width="5" height="15" fill="{PALETTE["header_dark"]}"/>')
            self.shapes.append(f'<rect x="{cx+5}" y="{cy-10}" width="5" height="20" fill="{PALETTE["teal"]}"/>')
        elif kind == "flask":
            self.shapes.append(f'<polygon points="{cx-3},{cy-10} {cx+3},{cy-10} {cx+10},{cy+9} {cx-10},{cy+9}" fill="#9BC8EC" stroke="{PALETTE["header_dark"]}" stroke-width="1.6"/>')

    def add_text(self, text: str, x: float, y: float, role: str = "detail", anchor: str = "start",
                 size: float | None = None, weight: int | None = None, color: str | None = None,
                 max_width: float | None = None, label_id: str | None = None) -> None:
        self._text_idx += 1
        d_sz, d_wt, d_col = ROLE_STYLE.get(role, (26, 400, PALETTE["ink"]))
        sz = size or d_sz
        wt = weight or d_wt
        col = color or d_col
        tid = label_id or f"txt_{self._text_idx:03d}"
        esc = html.escape(text, quote=True)
        mw_attr = f' data-max-width="{max_width:.1f}"' if max_width else ""
        self.texts.append(
            f'<g id="{tid}" aria-label="{esc}" data-role="{role}"{mw_attr}>'
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{self.font}" font-size="{sz}" '
            f'font-weight="{wt}" fill="{col}" text-anchor="{anchor}">{esc}</text></g>'
        )

    def to_svg(self) -> str:
        return "\n".join([
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">',
            "  <defs>",
            *[f"    {d}" for d in self.defs],
            "  </defs>",
            f'  <rect x="0" y="0" width="{self.w}" height="{self.h}" fill="{PALETTE["bg"]}"/>',
            '  <g id="layer-graphics">',
            *[f"    {s}" for s in self.shapes],
            "  </g>",
            '  <g id="layer-editable-text">',
            *[f"    {t}" for t in self.texts],
            "  </g>",
            "</svg>",
        ])

    def save_and_render(self, svg_path: str, png_path: str) -> bool:
        os.makedirs(os.path.dirname(os.path.abspath(svg_path)), exist_ok=True)
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(self.to_svg())
        return render_svg_to_png(svg_path, png_path, self.w, self.h)


def render_svg_to_png(svg_path: str, png_path: str, width: int | None = None, height: int | None = None) -> bool:
    svg_abs = os.path.abspath(svg_path)
    png_abs = os.path.abspath(png_path)
    if width is None or height is None:
        root = ET.parse(svg_abs).getroot()
        width = int(float(root.attrib.get("width", "2000").replace("px", "")))
        height = int(float(root.attrib.get("height", "1250").replace("px", "")))
    html_tmp = os.path.join("/tmp", f"csbl_svg_render_{os.getpid()}.html")
    svg_body = open(svg_abs, encoding="utf-8").read()
    svg_body = re.sub(r"<\?xml[^>]*\?>", "", svg_body)
    with open(html_tmp, "w", encoding="utf-8") as f:
        f.write(f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;background:#fff;overflow:hidden;}}</style></head><body>{svg_body}</body></html>')
    prof_dir = f"/tmp/csbl_chrome_prof_{os.getpid()}"
    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
        "--force-device-scale-factor=1", f"--window-size={width},{height + 300}",
        f"--user-data-dir={prof_dir}", "--virtual-time-budget=3000",
        f"--screenshot={png_abs}", "file://" + html_tmp,
    ], capture_output=True, check=False)
    if os.path.exists(png_abs) and os.path.getsize(png_abs) > 1000:
        im = Image.open(png_abs)
        if im.size != (width, height):
            im.crop((0, 0, min(width, im.width), min(height, im.height))).save(png_abs)
    try:
        os.remove(html_tmp)
    except OSError:
        pass
    return os.path.exists(png_abs) and os.path.getsize(png_abs) > 1000


def edit_svg_labels(src_svg: str, dst_svg: str, dst_png: str | None, replacements: dict[str, str]) -> dict:
    txt = open(src_svg, encoding="utf-8").read()
    replaced, missing = [], []
    for old, new in replacements.items():
        old_esc = html.escape(old, quote=True)
        new_esc = html.escape(new, quote=True)
        pat = re.compile(
            rf'(<g\b[^>]*aria-label="){re.escape(old_esc)}("[^>]*><text\b[^>]*>){re.escape(old_esc)}(</text></g>)'
        )
        txt, n = pat.subn(rf"\g<1>{new_esc}\g<2>{new_esc}\g<3>", txt)
        if n > 0:
            replaced.append({"old": old, "new": new, "count": n})
        else:
            missing.append(old)
    with open(dst_svg, "w", encoding="utf-8") as f:
        f.write(txt)
    rendered = render_svg_to_png(dst_svg, dst_png) if dst_png else False
    return {"replaced": replaced, "missing": missing, "rendered_png": rendered}


def audit_svg_figure(svg_path: str, png_path: str, exact_fit: bool = False) -> dict:
    issues = []
    checks = {}
    svg_txt = open(svg_path, encoding="utf-8").read()
    labels = re.findall(r'aria-label="([^"]+)"', svg_txt)
    text_tags = re.findall(r"<text\b[^>]*>([^<]+)</text>", svg_txt)
    roles = re.findall(r'data-role="([^"]+)"', svg_txt)

    checks["editable_text_layer"] = {"score": 12 if (len(labels) >= 8 and len(text_tags) >= 8) else 4, "max": 12,
                                     "aria_labels": len(labels), "text_nodes": len(text_tags), "roles": len(roles)}
    if len(labels) < 8 or len(text_tags) < 8:
        issues.append({"severity": "High", "msg": "Insufficient editable <text>/aria-label nodes in SVG"})

    root = ET.fromstring(svg_txt)
    vb = root.attrib.get("viewBox", "").replace(",", " ").split()
    if len(vb) == 4:
        vw = float(vb[2])
    else:
        raw_w = re.sub(r"(?:px|mm|cm|pt|in)$", "", root.attrib.get("width", "2000").strip(), flags=re.I)
        vw = float(raw_w or "2000")
    sizes = [float(s) for s in re.findall(r'font-size="([\d.]+)(?:px|pt)?"', svg_txt)]
    min_pt_real = (min(sizes) * (425.2 / vw)) if sizes else 0.0
    checks["min_print_font_pt"] = {"score": 10 if min_pt_real >= 5.5 else 5, "max": 10,
                                   "min_px": min(sizes) if sizes else 0, "min_pt_at_150mm": round(min_pt_real, 2)}
    if min_pt_real < 5.5:
        issues.append({"severity": "Med", "msg": f"Minimum text size at 150mm width is {min_pt_real:.1f}pt (<5.5pt)"})

    bad_reds = re.findall(r"#(?:ff0000|e60000|ff3333|dc2626)", svg_txt, re.I)
    has_shadow = "feDropShadow" in svg_txt
    has_emoji = bool(re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", " ".join(text_tags)))
    pal_pen = (5 if bad_reds else 0) + (2 if has_shadow else 0) + (2 if has_emoji else 0)
    checks["palette_discipline"] = {
        "score": max(0, 8 - pal_pen), "max": 8,
        "disallowed_reds": len(bad_reds), "has_drop_shadow": has_shadow, "has_emoji": has_emoji,
    }
    if has_shadow:
        issues.append({"severity": "Med", "msg": "Anti-AI-slop: forbidden feDropShadow filter detected in SVG"})
    if has_emoji:
        issues.append({"severity": "Med", "msg": "Anti-AI-slop: decorative emoji detected in SVG text"})

    import numpy as np
    im = Image.open(png_path).convert("RGB")
    w, h = im.size
    arr = np.array(im)
    ys, xs = np.where((arr < 252).any(axis=2))
    if len(xs):
        L, T, R, B = int(xs.min()), int(ys.min()), int(w - 1 - xs.max()), int(h - 1 - ys.max())
        fill_pct = round((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1) / (w * h) * 100.0, 2)
    else:
        L, T, R, B, fill_pct = w, h, w, h, 0.0
    ratio = round(w / max(1, h), 3)
    ok_png = w >= 1600 and h >= 900
    ok_wide = 1.65 <= ratio <= 1.88  # 16:9 widescreen target (1.778)
    ef_pen = 0
    if exact_fit and (max(L, T, R, B) > 2 or fill_pct < 99.5):
        ef_pen = 3
        issues.append({"severity": "High", "msg": f"Exact-Fit outer margin/fill violation: L/T/R/B={L}/{T}/{R}/{B}px, fill={fill_pct}%"})
    checks["png_quality"] = {
        "score": max(0, (7 if ok_png else 2) + (3 if ok_wide else 1) - ef_pen), "max": 10,
        "size": [w, h], "aspect_ratio": ratio, "outer_margins_px": [L, T, R, B], "bbox_fill_pct": fill_pct,
    }
    if not ok_png:
        issues.append({"severity": "High", "msg": f"PNG resolution too small: {w}x{h}"})
    if not ok_wide:
        issues.append({"severity": "Med", "msg": f"Aspect ratio {ratio} deviates from 16:9 widescreen (1.778)"})

    return {"auto_score": sum(c["score"] for c in checks.values()), "max": 40, "checks": checks, "issues": issues}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    ep = sub.add_parser("edit")
    ep.add_argument("src_svg")
    ep.add_argument("dst_svg")
    ep.add_argument("dst_png")
    ep.add_argument("--replace", action="append", default=[])
    ap_aud = sub.add_parser("audit")
    ap_aud.add_argument("svg")
    ap_aud.add_argument("png")
    ap_aud.add_argument("--exact-fit", action="store_true", help="Enforce 0-2 px outer margins and BBoxFill >= 99.5%")
    args = ap.parse_args()
    if args.cmd == "edit":
        repl = dict(item.split("=", 1) for item in args.replace)
        print(json.dumps(edit_svg_labels(args.src_svg, args.dst_svg, args.dst_png, repl), ensure_ascii=False, indent=2))
    elif args.cmd == "audit":
        print(json.dumps(audit_svg_figure(args.svg, args.png, exact_fit=args.exact_fit), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
