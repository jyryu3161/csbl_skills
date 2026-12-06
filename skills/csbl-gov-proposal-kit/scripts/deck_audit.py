#!/usr/bin/env python3
"""deck_audit — BK21 NavyDeck형 슬라이드를 '코드로 판정 가능한' 항목으로 40점 만점 채점한다.

  python3 deck_audit.py 발표.pptx [--fig-layout 그림.layout.json ...] [--json 결과.json]

항목(배점): D1 글자 크기 6 · D2 슬라이드 경계 6 · D3 글상자 넘침(실제 글꼴 폭 측정) 8 · D4 삽입 그림 가독성 6 ·
            D5 헤드메시지 4 · D6 바닥글·출처·쪽번호 4 · D7 색 팔레트 3 · D8 글꼴 일관 3
슬라이드가 여러 장이면 장마다 재고 평균한다.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys

from pptx import Presentation
from pptx.util import Emu

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import FontSet, load_tokens  # noqa: E402

EMU_PER_IN = 914400
MM_PER_IN = 25.4
NAVY_DECK = {"0B2A5B", "0F3168", "143B7A", "1E4FA3", "1A5FD0", "4A86D8", "E9EFF8", "F5F8FC", "DCE8FA", "EEF1F5",
             "C9D3E3", "A8B3C2", "FBFCFE", "FFFFFF", "1F2937", "5B6676", "F7F9FC", "C9D6EC", "7FA8E8", "3C5A94"}
BODY_MIN, SMALL_MIN = 12.0, 10.5
FIG_MIN_PT = 11.0


def _runs(shape):
    if not shape.has_text_frame:
        return []
    out = []
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            out.append((p, r))
    return out


def audit_slide(slide, sw, sh, fs: FontSet, fig_layouts: dict, page_idx: int):
    issues, res = [], {}

    def add(code, sev, msg):
        issues.append({"check": code, "severity": sev, "msg": f"[{page_idx}] {msg}"})

    texts = []
    for shp in slide.shapes:
        for p, r in _runs(shp):
            if r.text.strip():
                texts.append((shp, p, r))

    # D1 글자 크기
    pen = 0
    for shp, p, r in texts:
        pt = r.font.size.pt if r.font.size else 18.0
        if pt < SMALL_MIN - 1e-6:
            pen += 2
            add("D1", "High", f"{pt}pt < {SMALL_MIN}pt: '{r.text[:20]}'")
    res["D1_font_size"] = (max(0, 6 - pen), 6, min((r.font.size.pt for _, _, r in texts if r.font.size), default=0))

    # D2 경계
    pen = 0
    for shp in slide.shapes:
        x0, y0 = shp.left or 0, shp.top or 0
        x1, y1 = x0 + (shp.width or 0), y0 + (shp.height or 0)
        if x0 < -1 or y0 < -1 or x1 > sw + 1 or y1 > sh + 1:
            pen += 3
            add("D2", "High", f"슬라이드 밖 도형 '{shp.name}'")
    res["D2_bounds"] = (max(0, 6 - pen), 6, len(slide.shapes))

    # D3 넘침: 실제 글꼴 폭으로 줄 수를 세고 상자 높이와 비교
    pen = 0
    for shp in slide.shapes:
        if not shp.has_text_frame or not shp.text_frame.text.strip():
            continue
        tf = shp.text_frame
        box_w = (shp.width - (tf.margin_left or 0) - (tf.margin_right or 0)) / EMU_PER_IN * MM_PER_IN
        box_h = (shp.height - (tf.margin_top or 0) - (tf.margin_bottom or 0)) / EMU_PER_IN * MM_PER_IN
        need_h = 0.0
        for p in tf.paragraphs:
            rs = [r for r in p.runs]
            if not rs:
                continue
            pt = max((r.font.size.pt if r.font.size else 18.0) for r in rs)
            width = sum(fs.width(r.text, "bold" if r.font.bold else "regular",
                                 r.font.size.pt if r.font.size else 18.0) for r in rs)
            lines = max(1, math.ceil(width / max(box_w, 1e-3) - 1e-6)) if tf.word_wrap is not False else 1
            if tf.word_wrap is False and width > box_w + 0.5:
                pen += 2
                add("D3", "High", f"한 줄 상자 넘침 {width:.0f}>{box_w:.0f}mm: '{p.runs[0].text[:20]}'")
            ls = p.line_spacing if isinstance(p.line_spacing, float) else 1.2
            need_h += lines * pt * 0.3528 * ls
        if need_h > box_h + 1.2 and box_h > 0:
            pen += 2
            add("D3", "High", f"글상자 높이 부족 {need_h:.1f}>{box_h:.1f}mm: '{tf.text[:20]}'")
        # 제목·헤드메시지처럼 큰 글자 한 줄 상자는 줄바꿈 자체를 결함으로 본다
        big = [r for p in tf.paragraphs for r in p.runs if r.font.size and r.font.size.pt >= 14]
        if big and len(tf.paragraphs) == 1:
            width = sum(fs.width(r.text, "bold" if r.font.bold else "regular", r.font.size.pt) for r in big)
            if width > box_w + 0.5:
                pen += 2
                add("D3", "High", f"제목/헤드메시지 2줄로 넘어감 {width:.0f}>{box_w:.0f}mm: '{tf.text[:20]}'")
    res["D3_overflow"] = (max(0, 8 - pen), 8, pen)

    # D4 삽입 그림 가독성: layout.json 의 최소 글자 × 삽입 배율
    pen, worst = 0, None
    for shp in slide.shapes:
        if shp.shape_type != 13:  # PICTURE
            continue
        stem = os.path.splitext(os.path.basename(getattr(shp.image, "filename", "") or ""))[0]
        lay = fig_layouts.get(stem) or (list(fig_layouts.values())[0] if len(fig_layouts) == 1 else None)
        if not lay:
            add("D4", "Low", f"그림 '{shp.name}'의 layout.json 없음 — 가독성 미확인")
            pen += 1
            continue
        w_mm = shp.width / EMU_PER_IN * MM_PER_IN
        scale = w_mm / lay["canvas_mm"][0]
        mn = min(t["pt"] for t in lay["texts"]) * scale
        worst = mn if worst is None else min(worst, mn)
        if mn < FIG_MIN_PT - 1e-6:
            pen += 3
            add("D4", "High", f"그림 최소 글자 {mn:.1f}pt < {FIG_MIN_PT}pt (발표 투영 기준)")
    res["D4_figure_legibility"] = (max(0, 6 - pen), 6, round(worst, 1) if worst else None)

    # D5 헤드메시지: 연한 띠 위 굵은 14pt 한 줄, 개조식 종결
    pen = 0
    heads = [r for shp, p, r in texts if r.font.bold and r.font.size and abs(r.font.size.pt - 14) < 0.1
             and (shp.top or 0) / EMU_PER_IN < 1.6]
    if not heads:
        pen += 4
        add("D5", "High", "헤드메시지 없음")
    else:
        hm = "".join(r.text for r in heads).strip()
        if not re.search(r"(임|함|음|됨|중|필요|시급)$", hm):
            pen += 2
            add("D5", "Med", f"헤드메시지 종결이 개조식 아님: '…{hm[-12:]}'")
        if len(hm) > 62:
            pen += 1
            add("D5", "Low", f"헤드메시지 {len(hm)}자 > 62자")
    res["D5_head_message"] = (max(0, 4 - pen), 4, len(heads))

    # D6 바닥글·출처·쪽번호
    pen = 0
    alltxt = [(r.text.strip(), (shp.top or 0) / EMU_PER_IN) for shp, p, r in texts]
    if not any(t.startswith("출처") for t, _ in alltxt):
        pen += 2
        add("D6", "Med", "출처 줄 없음")
    if not any(re.fullmatch(r"\d{1,3}", t) and y > 6.5 for t, y in alltxt):
        pen += 1
        add("D6", "Low", "쪽번호 없음")
    if not any(y > 6.6 and len(t) > 6 for t, y in alltxt):
        pen += 1
        add("D6", "Low", "바닥글 없음")
    res["D6_footer_source"] = (max(0, 4 - pen), 4, None)

    # D7 색
    off = set()
    for shp in slide.shapes:
        try:
            if shp.fill.type == 1:
                c = str(shp.fill.fore_color.rgb)
                if c not in NAVY_DECK:
                    off.add(c)
        except Exception:
            pass
    for shp, p, r in texts:
        try:
            c = str(r.font.color.rgb)
            if c not in NAVY_DECK:
                off.add(c)
        except Exception:
            pass
    for c in sorted(off):
        add("D7", "Low", f"팔레트 밖 색 #{c}")
    res["D7_palette"] = (max(0, 3 - len(off)), 3, len(off))

    # D8 글꼴 일관
    fams = set()
    for shp, p, r in texts:
        rpr = r._r.find("{http://schemas.openxmlformats.org/drawingml/2006/main}rPr")
        if r.font.name:
            fams.add(r.font.name)
        if rpr is not None:
            ea = rpr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}ea")
            if ea is not None:
                fams.add(ea.get("typeface"))
    if len(fams) > 1:
        add("D8", "Low", f"글꼴 {len(fams)}종: {sorted(fams)}")
    res["D8_font_family"] = (max(0, 3 - 1.5 * (len(fams) - 1)), 3, sorted(fams))
    return res, issues


def audit(pptx_path: str, layouts: list[str]) -> dict:
    prs = Presentation(pptx_path)
    T = load_tokens()
    fs = FontSet(T)
    fig_layouts = {}
    for lp in layouts:
        lay = json.load(open(lp, encoding="utf-8"))
        fig_layouts[os.path.basename(lp).replace(".layout.json", "")] = lay
    per, issues = [], []
    for i, s in enumerate(prs.slides, 1):
        r, iss = audit_slide(s, prs.slide_width, prs.slide_height, fs, fig_layouts, i)
        per.append(r)
        issues += iss
    keys = per[0].keys()
    checks = {k: {"score": round(sum(p[k][0] for p in per) / len(per), 2), "max": per[0][k][1],
                  "metric": per[0][k][2]} for k in keys}
    return {"auto_score": round(sum(c["score"] for c in checks.values()), 2), "auto_max": 40,
            "slides": len(per), "checks": checks, "issues": issues}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--fig-layout", action="append", default=[])
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    r = audit(a.pptx, a.fig_layout)
    if a.json:
        json.dump(r, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"AUTO: {r['auto_score']}/40  ({r['slides']} slide)")
    for k, c in r["checks"].items():
        print(f"  {k:22s} {c['score']:>4}/{c['max']}  ({c['metric']})")
    for i in r["issues"]:
        print(f"  [{i['severity']}] {i['check']} {i['msg']}")
    return 0 if r["auto_score"] >= 38 else 1


if __name__ == "__main__":
    sys.exit(main())
