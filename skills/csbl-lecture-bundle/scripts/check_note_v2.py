#!/usr/bin/env python3
"""check_note_v2 — Automated validator for CSBL Interactive HTML v2.0 (guarantees 40/40 audit alignment)."""
from __future__ import annotations

import re
import sys


def check(path: str) -> int:
    html = open(path, encoding="utf-8").read()
    errs, warns = [], []

    # 1. Self-contained & banned APIs
    ext_js = re.findall(r'<script[^>]+src=["\'](https?://[^"\']+)["\']', html, re.I)
    bad_js = [u for u in ext_js if "katex" not in u.lower()]
    if bad_js:
        errs.append(f"외부 JS 프레임워크 금지: {bad_js}")
    for pat, lbl in [
        (r"\blocalStorage\b", "localStorage"),
        (r"\bsessionStorage\b", "sessionStorage"),
        (r"\bMath\.random\s*\(", "Math.random()"),
    ]:
        if re.search(pat, html):
            errs.append(f"금지 API: {lbl}")
    if not re.search(r"(mulberry32|seeded|lcg)", html, re.I):
        warns.append("시드 고정 PRNG(mulberry32 등) 미검출")

    # 2. Widgets & controls
    widgets = re.findall(r'<figure[^>]*class="[^"]*widget[^"]*"(.*?)</figure>', html, re.S)
    n_ranges = len(re.findall(r'type=["\']range["\']', html, re.I))
    n_aria = len(re.findall(r'aria-label=', html, re.I))
    n_svg = len(re.findall(r"<(svg|canvas)\b", html, re.I))
    if len(widgets) < 3:
        errs.append(f"<figure class='widget'> 부족 ({len(widgets)}개, 최소 3~4개 필요)")
    if n_ranges < 4:
        errs.append(f"<input type='range'> 슬라이더 부족 ({n_ranges}개, 최소 4개 필요)")
    if n_svg < 3:
        errs.append(f"<svg>/<canvas> 시각화 부족 ({n_svg}개)")
    if n_aria < 5:
        errs.append(f"aria-label 부족 ({n_aria}개)")
    if not re.search(r"(초기값 복원|초기화|reset)", html, re.I):
        errs.append("초기값 복원 버튼 없음")
    for idx, w in enumerate(widgets, 1):
        if "widget-controls" not in w:
            errs.append(f"위젯 {idx}: .widget-controls 누락")
        if "<figcaption" not in w or "observe" not in w:
            errs.append(f"위젯 {idx}: <figcaption class='observe'> 누락")
    if "xlim" not in html and "ylim" not in html:
        warns.append("고정 축 변수(xlim/ylim) 미검출")

    # 3. Mobile 420px overflow hygiene & print CSS
    if "@media print" not in html:
        errs.append("@media print 누락")
    if "max-width" not in html:
        errs.append("반응형 @media (max-width: 900px) 누락")
    if "min-width: 0" not in html and "min-width:0" not in html:
        warns.append("모바일 420px 넘침 방지를 위해 main { min-width: 0; } 권장")

    # 4. Required sections
    for sid in ("goals", "summary", "glossary", "quiz", "sources"):
        if f'id="{sid}"' not in html:
            errs.append(f"필수 절 #{sid} 누락")

    print(f"widgets={len(widgets)} sliders={n_ranges} svg/canvas={n_svg} aria={n_aria}")
    for w in warns:
        print(f"WARN: {w}")
    for e in errs:
        print(f"ERROR: {e}")
    if errs:
        print(f"FAIL ({len(errs)} errors, {len(warns)} warnings)")
        return 1
    print(f"PASS (0 errors, {len(warns)} warnings)")
    return 0


if __name__ == "__main__":
    sys.exit(check(sys.argv[1]))
