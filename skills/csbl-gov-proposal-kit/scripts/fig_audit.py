#!/usr/bin/env python3
"""fig_audit — figkit layout.json + Exact-Fit v3.2 무여백(0 px)·우측 테두리 절삭·반-AI-slop 자동 감사(40점 만점)."""
from __future__ import annotations

import argparse
import json
import re
import statistics as stats
import sys
from pathlib import Path

SLOP_TEXT_RE = re.compile(
    r"(^M[1-5]\b|`[^`]+`|\b[a-z]+_[a-z_]+\b|\.(?:py|json|md|csv|tsv)\b|\^|[\U0001F300-\U0001FAFF\u2600-\u27BF])"
)


def _lum(hexcol: str) -> float:
    h = hexcol.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _inside(inner, outer, padx=0.0, pady=0.0) -> bool:
    return (
        inner[0] >= outer[0] + padx - 1e-6
        and inner[2] <= outer[2] - padx + 1e-6
        and inner[1] >= outer[1] + pady - 1e-6
        and inner[3] <= outer[3] - pady + 1e-6
    )


def _inter(a, b) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _bg_of(t, shapes) -> list[str]:
    if t.get("box") and t["box"] in shapes and shapes[t["box"]]["fills"]:
        return shapes[t["box"]]["fills"]
    cx, cy = (t["bbox"][0] + t["bbox"][2]) / 2, (t["bbox"][1] + t["bbox"][3]) / 2
    under = [
        s for s in shapes.values()
        if s["fills"] and s["kind"] not in ("line", "arrow", "icon", "cue")
        and s["bbox"][0] <= cx <= s["bbox"][2] and s["bbox"][1] <= cy <= s["bbox"][3]
    ]
    return under[-1]["fills"] if under else ["#FFFFFF"]


def audit(
    layout: dict,
    insert_mm: float | None = None,
    png_px: tuple[int, int] | None = None,
    png_path: str | None = None,
    svg_path: str | None = None,
    check_exact_fit: bool = False,
) -> dict:
    shapes = {s["id"]: s for s in layout["shapes"]}
    texts = layout["texts"]
    W, H = layout["canvas_mm"]
    pal = {v.upper() for v in layout["palette"].values()}
    pal |= {c.upper() for g in layout.get("gradients", {}).values() for c in g}
    issues: list[dict] = []
    res = {}

    def add(code, sev, msg):
        issues.append({"check": code, "severity": sev, "msg": msg})

    # A1 넘침·잘림
    v = 0
    for t in texts:
        if not _inside(t["bbox"], (0, 0, W, H)):
            v += 1
            add("A1", "High", f"캔버스 밖 글자: '{t['text']}'")
            continue
        b = shapes.get(t.get("box"))
        if b and not _inside(t["bbox"], b["bbox"], padx=0.8, pady=0.3):
            v += 1
            add("A1", "High", f"상자 '{b['id']}' 여백(가로 0.8·세로 0.3 mm) 침범: '{t['text']}'")
    res["A1_overflow"] = (max(0.0, 8 - 2 * v), 8, v)

    # A2 겹침 (글자↔글자, 글자↔아이콘·화살표)
    v = 0
    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            if _inter(a["bbox"], b["bbox"]) > 0.05:
                v += 1
                add("A2", "High", f"글자 겹침: '{a['text']}' ↔ '{b['text']}'")
    for t in texts:
        for s in shapes.values():
            if s["kind"] in ("icon", "arrow", "cue") and _inter(t["bbox"], s["bbox"]) > 0.3:
                v += 1
                add("A2", "Med", f"글자가 {s['kind']} '{s['id']}'와 겹침: '{t['text']}'")
    res["A2_overlap"] = (max(0.0, 6 - 2 * v), 6, v)

    # A3 삽입 크기 최소 글자
    scale = (insert_mm / W) if insert_mm else 1.0
    min_req = layout.get("min_pt_at_insert", 6.8)
    small = [t for t in texts if t["pt"] * scale < min_req - 1e-6]
    min_pt = min(t["pt"] for t in texts) * scale if texts else 0
    for t in small[:5]:
        add("A3", "Med", f"삽입 크기 {t['pt'] * scale:.1f}pt < {min_req}pt: '{t['text']}'")
    res["A3_min_size"] = (max(0.0, 6 - 1.5 * len({t["role"] for t in small})), 6, round(min_pt, 2))

    # A4 팔레트
    used = set()
    for s in shapes.values():
        used.update(c.upper() for c in s["fills"] if c)
        if s.get("stroke"):
            used.add(s["stroke"].upper())
    used.update(t["color"].upper() for t in texts)
    off = sorted(c for c in used if c not in pal | {"#FFFFFF", "NONE"})
    for c in off:
        add("A4", "Low", f"팔레트 밖 색 {c}")
    res["A4_palette"] = (max(0.0, 5 - len(off)), 5, len(used))

    # A5 명도 대비
    fails = {}
    for t in texts:
        bg = _bg_of(t, shapes)
        worst = min(contrast(t["color"], b) for b in bg)
        large = (t["pt"] >= 14 and t["weight"] != "regular") or t["pt"] >= 18
        need = 3.0 if large else 4.5
        if worst < need:
            key = (t["role"], t["color"], tuple(bg))
            fails.setdefault(key, (worst, need, t["text"]))
    for (role, col, bg), (w, need, s) in fails.items():
        add("A5", "Med", f"대비 {w:.2f} < {need} (역할 {role}, 글자 {col}, 배경 {bg[0]}): '{s}'")
    res["A5_contrast"] = (max(0.0, 5 - 1.5 * len(fails)), 5, len(fails))

    # A6 역할별 서식 일관
    v = 0
    by_role = {}
    for t in texts:
        by_role.setdefault(t["role"], set()).add((t["pt"], t["weight"]))
    for role, combos in by_role.items():
        if len(combos) > 1:
            v += 1
            add("A6", "Med", f"역할 '{role}' 크기·굵기 불일치 {sorted(combos)}")
    sizes = sorted({t["pt"] for t in texts})
    if len(sizes) > layout.get("max_distinct_sizes", 6):
        v += 1
        add("A6", "Low", f"글자 크기 종류 {len(sizes)}개 > {layout.get('max_distinct_sizes', 6)} ({sizes})")
    res["A6_role_consistency"] = (max(0.0, 4 - v), 4, len(sizes))

    # A7 정렬·간격
    v = 0
    boxes = [s for s in shapes.values() if s["kind"] == "box"]
    groups = {}
    for s in boxes:
        x0, y0, x1, y1 = s["bbox"]
        key = (s.get("parent"), round(y0, 1), round(y1 - y0, 1))
        groups.setdefault(key, []).append(s)
    checked = 0
    for key, g in groups.items():
        if len(g) < 3:
            continue
        g.sort(key=lambda s: s["bbox"][0])
        widths = [s["bbox"][2] - s["bbox"][0] for s in g]
        gaps = [g[i + 1]["bbox"][0] - g[i]["bbox"][2] for i in range(len(g) - 1)]
        checked += 1
        if stats.pstdev(widths) > 0.25:
            v += 1
            add("A7", "Low", f"형제 상자 폭 불균일 {[round(w, 1) for w in widths]}")
        if gaps and stats.pstdev(gaps) > 0.25:
            v += 1
            add("A7", "Low", f"형제 상자 간격 불균일 {[round(x, 1) for x in gaps]}")
    res["A7_alignment"] = (max(0.0, 4 - v), 4, checked)

    # A8 기술 무결성 + 반-AI-slop + Exact-Fit 0px 검증
    v = 0
    if layout.get("missing_glyphs"):
        v += 1
        add("A8", "High", f"폰트에 없는 글자: {''.join(layout['missing_glyphs'])}")
    ids = [s["id"] for s in layout["shapes"]] + [t["id"] for t in texts]
    if len(ids) != len(set(ids)):
        v += 1
        add("A8", "Low", "중복 id")
    if png_px and insert_mm:
        dpi = png_px[0] / (insert_mm / 25.4)
        if dpi < 300:
            v += 1
            add("A8", "Med", f"PNG 해상도 {dpi:.0f}dpi < 300dpi (삽입 {insert_mm}mm 기준)")
    for t in texts:
        if SLOP_TEXT_RE.search(t["text"]):
            add("A8", "Med", f"반-AI-slop 위반 표현(코드/이모지/M코드): '{t['text']}'")
            v += 1

    exact_fit_info = None
    if check_exact_fit and png_path:
        from components import check_exact_fit as _check_ef
        ef = _check_ef(png_path, svg_path or Path(png_path).with_suffix(".svg"), master_w=W)
        ef_issues = []
        mp = ef["margins_px"]
        if max(mp.values()) > 2:
            ef_issues.append(f"Outer white margin > 2 px: L/T/R/B={mp['L']}/{mp['T']}/{mp['R']}/{mp['B']}px")
        if ef["bbox_fill_pct"] < 99.5:
            ef_issues.append(f"BBoxFill {ef['bbox_fill_pct']:.2f}% < 99.5%")
        if ef["max_card_stroke_x2_mm"] > W + 1e-3:
            ef_issues.append(f"Right card stroke clips canvas edge: max_x2={ef['max_card_stroke_x2_mm']:.3f}mm > {W:.1f}mm")
        sp_cand = Path(svg_path) if svg_path else Path(png_path).with_suffix(".svg")
        if sp_cand.is_file():
            svg_raw = sp_cand.read_text(encoding="utf-8", errors="ignore")
            if "feDropShadow" in svg_raw:
                ef_issues.append("Forbidden feDropShadow filter detected in SVG")
                ef["passed"] = False
        ef["issues"] = ef_issues
        exact_fit_info = ef
        for msg in ef_issues:
            v += 1
            add("A8", "High", f"Exact-Fit 위반: {msg}")
    res["A8_technical"] = (max(0.0, 2 - v), 2, v)

    total = round(sum(x[0] for x in res.values()), 2)
    high_cnt = sum(1 for i in issues if i["severity"] == "High")
    out = {
        "auto_score": total,
        "auto_max": 40,
        "high_issues": high_cnt,
        "checks": {k: {"score": s, "max": m, "metric": x} for k, (s, m, x) in res.items()},
        "issues": issues,
        "stats": {
            "texts": len(texts),
            "shapes": len(shapes),
            "font_sizes": sizes,
            "min_pt_at_insert": round(min_pt, 2),
            "colors_used": len(used),
        },
    }
    if exact_fit_info is not None:
        out["exact_fit"] = exact_fit_info
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("layout")
    ap.add_argument("--insert-mm", type=float, default=144.0)
    ap.add_argument("--png", default=None)
    ap.add_argument("--svg", default=None)
    ap.add_argument("--exact-fit", "--check-exact-fit", dest="check_exact_fit", action="store_true",
                    help="Verify PIL 0 px outer margins, BBoxFill >= 99.5%% & right stroke x2 <= W")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    layout = json.load(open(a.layout, encoding="utf-8"))
    png_px = None
    if a.png:
        from PIL import Image
        png_px = Image.open(a.png).size
    r = audit(layout, a.insert_mm, png_px, png_path=a.png, svg_path=a.svg, check_exact_fit=a.check_exact_fit)
    if a.json:
        json.dump(r, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"AUTO: {r['auto_score']}/40 (High={r['high_issues']})")
    for k, c in r["checks"].items():
        print(f"  {k:22s} {c['score']:>4}/{c['max']}  ({c['metric']})")
    if "exact_fit" in r:
        ef = r["exact_fit"]
        mp = ef["margins_px"]
        print(f"  EXACT_FIT: passed={ef['passed']} L/T/R/B={mp['L']}/{mp['T']}/{mp['R']}/{mp['B']}px fill={ef['bbox_fill_pct']:.2f}% max_x2={ef['max_card_stroke_x2_mm']:.3f}mm")
    for i in r["issues"]:
        print(f"  [{i['severity']}] {i['check']} {i['msg']}")
    return 0 if (r["auto_score"] >= 38 and r["high_issues"] == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
