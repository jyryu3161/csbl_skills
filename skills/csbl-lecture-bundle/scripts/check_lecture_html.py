#!/usr/bin/env python3
"""check_lecture_html.py — Purposeful Interactive Lecture HTML v0.2 validator (anti-gimmick + anti-slop)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def check(path: str, allow_week_labels: bool = False) -> int:
    p = Path(path)
    html = p.read_text(encoding="utf-8")
    errs, warns = [], []

    # 1. Offline self-contained & banned APIs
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

    # 2. Purposeful interactive walkthroughs / calculators (quality > quantity; >= 2)
    widgets = re.findall(r'<figure[^>]*class="[^"]*widget[^"]*"(.*?)</figure>', html, re.S)
    n_controls = len(re.findall(r'<(button|input|select)\b', html, re.I))
    n_aria = len(re.findall(r'aria-label=', html, re.I))
    if len(widgets) < 2:
        errs.append(f"핵심 인터랙티브 시뮬레이션/추적기 부족 ({len(widgets)}개, 최소 2개 권장)")
    if len(widgets) > 5:
        warns.append(f"인터랙티브 위젯이 과도함 ({len(widgets)}개) — 실제 계산·동작 이해에 꼭 필요한 2~4개로 압축 권장")
    if n_controls < 4:
        errs.append(f"인터랙티브 컨트롤 부족 ({n_controls}개)")
    if n_aria < 4:
        errs.append(f"접근성 aria-label 부족 ({n_aria}개)")
    for idx, w in enumerate(widgets, 1):
        if "<figcaption" not in w:
            errs.append(f"위젯 {idx}: <figcaption> 안내 누락")

    # 3. Topic-only hygiene (no week/course leakage unless explicitly allowed)
    if not allow_week_labels:
        body_no_script = re.sub(r"<script.*?</script>", "", html, flags=re.S | re.I)
        body_text = re.sub(r"<[^>]+>", " ", body_no_script)
        for pat, desc in [
            (r"\bWEEK\s*0?\d+\b", "WEEK N 주차 표기"),
            (r"\d+\s*주차", "N주차 표기"),
            (r"중간고사\s*비중|성적\s*반영\s*비율|과제\s*제출\s*마감", "학사 평가 메타데이터"),
        ]:
            if re.search(pat, body_text, re.I):
                errs.append(f"주제 독립성 위반({desc}) 검출")

    # 3b. Professional LaTeX/MathML equation check
    mathml_blocks = re.findall(r"<math\b[^>]*>.*?</math>", html, re.S | re.I)
    eq_divs = re.findall(r'<div[^>]*class="[^"]*\beq\b[^"]*"[^>]*>(.*?)</div>', html, re.S | re.I)
    raw_ascii_eqs = [d for d in eq_divs if "<math" not in d.lower() and re.search(r"[\^_]|\\frac|\\sum", d)]
    if raw_ascii_eqs:
        warns.append(f".eq 수식 블록 {len(raw_ascii_eqs)}건이 LaTeX MathML(<math>) 대신 일반 텍스트로 작성됨 — latex_math_kit.latex_to_html_mathml() 사용 권장")

    # 4. Mobile & print CSS
    if "@media print" not in html:
        errs.append("@media print 누락")
    if "max-width" not in html:
        errs.append("반응형 @media 누락")
    if "min-width: 0" not in html and "min-width:0" not in html:
        warns.append("모바일 넘침 방지를 위해 main { min-width: 0; } 권장")

    # 5. Required sections (quiz optional)
    for sid in ("goals", "summary", "glossary", "sources"):
        if f'id="{sid}"' not in html:
            errs.append(f"필수 절 #{sid} 누락")

    # 6. Anti-AI-slop check via bundled slop_scan.py + JS rendered-string em-dash guard
    for m in re.finditer(r"<script\b[^>]*>(.*?)</script>", html, re.S | re.I):
        js_strings = re.findall(r"""(['"`])(?:\\.|(?!\1).)*\1""", m.group(1))
        # Check quoted Korean UI strings inside <script> for em-dash
        for full_m in re.finditer(r"""(['"`])((?:\\.|(?!\1).)*)\1""", m.group(1)):
            sval = full_m.group(2)
            if "—" in sval and re.search(r"[가-힣]", sval):
                errs.append(f"<script> 내부 한국어 문자열에 금지된 엠대시('—') 검출: {sval[:60]}")
                break
        void_js = js_strings
        del void_js

    slop_script = SCRIPT_DIR / "slop_scan.py"
    if slop_script.exists():
        res = subprocess.run([sys.executable, str(slop_script), str(p), "--prose"], capture_output=True, text=True)
        if res.returncode != 0:
            errs.append(f"stop-slop-ko WARN 검출:\n{res.stdout.strip()}")

    print(f"widgets={len(widgets)} controls={n_controls} aria={n_aria} mathml={len(mathml_blocks)}")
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
    allow_wk = "--allow-week" in sys.argv[2:]
    sys.exit(check(sys.argv[1], allow_week_labels=allow_wk))
