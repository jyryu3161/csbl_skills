#!/usr/bin/env python3
"""audit_plot — Automated QA check for Nature Genetics style PNG + editable SVG figures."""
from __future__ import annotations

import json
import os
import re
import sys
from PIL import Image


def audit_plot(png_path: str, svg_path: str) -> dict:
    issues = []
    checks = {}

    # 1. PNG resolution & aspect
    im = Image.open(png_path)
    w, h = im.size
    dpi = im.info.get("dpi", (0, 0))
    dpi_min = min(dpi) if isinstance(dpi, tuple) and len(dpi) >= 2 else 0
    ok_res = (w >= 1400 or dpi_min >= 280)
    checks["png_resolution"] = {"score": 10 if ok_res else 4, "max": 10, "size": [w, h], "dpi": dpi}
    if not ok_res:
        issues.append({"severity": "High", "msg": f"Low PNG resolution {w}x{h} (dpi={dpi})"})

    # 2. Pure white margin check (no dark clipping at outer 2px border)
    rgb = im.convert("RGB")
    edge_nonwhite = 0
    total_edge = 0
    for x in range(0, w, max(1, w // 200)):
        for y in (0, 1, h - 2, h - 1):
            r, g, b = rgb.getpixel((x, y))
            total_edge += 1
            if r < 245 or g < 245 or b < 245:
                edge_nonwhite += 1
    edge_ratio = edge_nonwhite / max(1, total_edge)
    ok_margin = edge_ratio < 0.05
    checks["margin_clipping"] = {"score": 10 if ok_margin else 4, "max": 10, "edge_nonwhite_ratio": round(edge_ratio, 4)}
    if not ok_margin:
        issues.append({"severity": "Med", "msg": f"Elements touch figure outer edge (ratio={edge_ratio:.3f})"})

    # 3. SVG exists & contains real editable <text> nodes (svg.fonttype == 'none')
    svg_txt = open(svg_path, encoding="utf-8").read() if os.path.exists(svg_path) else ""
    text_nodes = len(re.findall(r"<text\b", svg_txt))
    ok_svg = text_nodes >= 8
    checks["svg_editable_text"] = {"score": 10 if ok_svg else 0, "max": 10, "text_node_count": text_nodes}
    if not ok_svg:
        issues.append({"severity": "High", "msg": f"SVG lacks editable <text> nodes (count={text_nodes}); set svg.fonttype='none'"})

    # 4. Panel labels & statistical annotations present in SVG text
    plain_texts = re.findall(r"<text[^>]*>(.*?)</text>", svg_txt, re.S)
    joined = " ".join(re.sub(r"<[^>]+>", "", t) for t in plain_texts)
    has_panels = all(re.search(rf"\b{p}\b", joined) for p in ("a", "b"))
    has_stats = bool(re.search(r"(P\s*[=<]|p\s*[=<]|R2|R²|AUROC|n\s*=)", joined, re.I))
    sc4 = (5 if has_panels else 0) + (5 if has_stats else 0)
    checks["panel_and_stats"] = {"score": sc4, "max": 10, "has_panels": has_panels, "has_stats": has_stats}
    if not has_panels:
        issues.append({"severity": "Med", "msg": "Missing lowercase panel labels (a, b, ...)"})
    if not has_stats:
        issues.append({"severity": "Med", "msg": "Missing statistical annotations (P, n, R², AUROC)"})

    auto_score = sum(c["score"] for c in checks.values())
    return {"auto_score": auto_score, "max": 40, "checks": checks, "issues": issues}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: audit_plot.py <fig.png> <fig.svg>", file=sys.stderr)
        sys.exit(2)
    res = audit_plot(sys.argv[1], sys.argv[2])
    print(json.dumps(res, ensure_ascii=False, indent=2))
