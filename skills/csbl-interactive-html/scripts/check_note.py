#!/usr/bin/env python3
"""SSU Interactive Lecture Note 산출물 검증.

usage: python check_note.py note.html [--budget-chars 7200] [--level 학부전공]

기계적으로 확인 가능한 항목만 점검함. 난이도 적합성·설명의 정확성은
사람이 확인해야 하며, 이 스크립트가 통과했다고 강의에 바로 쓸 수 있는 것은 아님.
"""
import argparse, re, sys
from collections import Counter

PALETTE = {"#00587c", "#008eaa", "#64ccc9", "#06283a", "#35414a", "#6e7c85",
           "#9da9b0", "#d3dbdf", "#f1f5f6", "#ffffff", "#fff", "#999"}
ALLOWED_EXTERNAL = ("cdn.jsdelivr.net/npm/katex",)

def strip_tags(html: str) -> str:
    html = re.sub(r"<script\b.*?</script>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--budget-chars", type=int, default=0,
                    help="Step 1에서 산출한 본문 글자 수 예산")
    args = ap.parse_args()
    html = open(args.path, encoding="utf-8").read()
    errs, warns, info = [], [], []

    # 1. 단일 파일 — 외부 참조
    for url in re.findall(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', html):
        if url.startswith("#") or url.startswith("data:") or url.startswith("mailto:"):
            continue
        if any(a in url for a in ALLOWED_EXTERNAL):
            continue
        if url.startswith(("http://", "https://")):
            warns.append(f"외부 링크: {url}  (본문 인용이면 허용, 자원 로드면 인라인할 것)")
        else:
            errs.append(f"외부 파일 참조: {url}  — 단일 HTML 원칙 위반, 인라인할 것")

    # 2. 금지 API / 라이브러리
    for pat, msg in [(r"\blocalStorage\b", "localStorage"), (r"\bsessionStorage\b", "sessionStorage"),
                     (r"\bMath\.random\s*\(", "Math.random (시드 고정 rng 사용할 것)"),
                     (r"\bd3\.", "d3"), (r"\bPlotly\b", "Plotly"), (r"\bReact\b", "React")]:
        if re.search(pat, html):
            errs.append(f"금지 요소 사용: {msg}")

    # 3. 위젯 구조
    widgets = re.findall(r'<figure[^>]*class="[^"]*widget[^"]*"(.*?)</figure>', html, flags=re.S)
    sections = re.findall(r'<section[^>]*id="(?!goals|summary|glossary|quiz|sources)', html)
    info.append(f"section {len(sections)}개, 위젯 {len(widgets)}개")
    if not widgets:
        errs.append("위젯이 없음 — 이 skill의 산출물 요건을 만족하지 않음")
    if sections and len(widgets) < round(len(sections) * 0.6):
        warns.append(f"위젯이 적음 (section {len(sections)} 대비 {len(widgets)}) — 개념당 1개를 목표로 할 것")
    for i, w in enumerate(widgets, 1):
        if 'class="observe"' not in w:
            errs.append(f"위젯 {i}: .observe 관찰 지시문 없음 — 조작·관찰 대상을 명시할 것")
        if "<figcaption" not in w:
            errs.append(f"위젯 {i}: figcaption 없음")
        if "widget-controls" not in w:
            errs.append(f"위젯 {i}: widget-controls 없음 — 조작 불가능한 위젯임")

    # 4. 접근성
    n_range = len(re.findall(r'type\s*=\s*["\']range["\']', html))
    n_aria_input = len(re.findall(r'type\s*=\s*["\']range["\'][^>]*aria-label', html)) + \
                   html.count("'aria-label': o.label")
    if n_range and not n_aria_input:
        warns.append("range 입력에 aria-label 이 보이지 않음")
    for m in re.finditer(r"<svg\b([^>]*)>", html):
        if "aria-label" not in m.group(1) and "aria-hidden" not in m.group(1):
            warns.append("aria-label 없는 <svg> 가 있음")
            break
    if "<canvas" in html and "role=" not in html:
        warns.append("canvas 에 role/aria 설명이 없음")

    # 5. 팔레트
    bad = Counter(c.lower() for c in re.findall(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b", html))
    off = {c: n for c, n in bad.items() if c not in PALETTE}
    if off:
        warns.append("팔레트 외 색상: " + ", ".join(f"{c}({n})" for c, n in sorted(off.items())[:8]))

    # 6. 축 고정 / 반응형 / 인쇄
    if "xlim" not in html and "ylim" not in html:
        warns.append("축 범위 고정(xlim/ylim) 흔적이 없음 — 자동 스케일은 변화를 감춤")
    if "@media print" not in html:
        warns.append("@media print 규칙 없음")
    if "max-width:900px" not in html.replace(" ", "") and "max-width: 900px" not in html:
        warns.append("900px 반응형 분기 없음")

    # 7. 필수 절
    for sec, name in [("goals", "학습목표"), ("summary", "요약"),
                      ("glossary", "용어"), ("quiz", "확인문제"), ("sources", "데이터 출처")]:
        if f'id="{sec}"' not in html:
            warns.append(f"필수 절 누락: {name} (#{sec})")

    # 8. 분량
    text = re.sub(r"\s+", " ", strip_tags(html)).strip()
    n = len(text)
    info.append(f"본문 약 {n:,}자")
    if args.budget_chars:
        lo, hi = args.budget_chars * 0.8, args.budget_chars * 1.3
        if n < lo:
            errs.append(f"분량 미달: {n:,}자 < 예산 {args.budget_chars:,}자의 0.8배 — 내용 누락 가능")
        elif n > hi:
            warns.append(f"분량 초과: {n:,}자 > 예산의 1.3배")

    # 9. 템플릿 잔여물
    left = set(re.findall(r"\{\{([A-Z_0-9]+)\}\}", html))
    if left:
        errs.append("치환되지 않은 템플릿 자리표시자: " + ", ".join(sorted(left)))

    for line in info:  print("info  ", line)
    for w in warns:    print("warn  ", w)
    for e in errs:     print("ERROR ", e)
    print(f"\n{'통과' if not errs else '실패'} — error {len(errs)}, warn {len(warns)}")
    print("브라우저 렌더 확인, 수치 재검증, 난이도 전수 확인은 별도로 수행할 것.")
    return 1 if errs else 0

if __name__ == "__main__":
    sys.exit(main())
