#!/usr/bin/env python3
"""write_lint — 국가사업 사업계획서 개조식 문안을 '코드로 판정 가능한' 항목으로 40점 만점 채점한다.

입력: content.json 의 document 절(lead·bullets·conclusion·source·references, 강조 표기 **굵게** __밑줄__)
     + 선택: 만든 HWPX(--hwpx) → kordoc lint(--munche --slop) 결과를 함께 반영
  python3 write_lint.py content.json [--hwpx out/문서.hwpx] [--json 결과.json]

항목(배점): W1 개조식 종결 8 · W2 항목 길이 6 · W3 위계·머리말 4 · W4 수치 근거·그림 정합 6 ·
            W5 AI 상투어·윤문 6 · W6 표기 5 · W7 강조 절제 3 · W8 kordoc 공문 검수 2
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys

KORDOC = ["npx", "-y", "kordoc@4.24.1"]

# 개조식 종결: 명사형(-음/-ㅁ) 또는 명사로 끝남. 아래는 '서술형·연결형'으로 끝나는 금지 꼴.
BAD_END = [(r"(습니다|합니다|입니다|됩니다|니다)\.?$", "경어체 서술형 종결"),
           (r"(다|요)\.?$", "서술형 종결(~다/~요)"),
           (r"(하며|하고|하여|되며|되고|이며|으며|고|며|서|,)$", "연결형으로 끝남"),
           (r"\.$", "개조식 항목 끝 마침표")]
SLOP = ["혁신적", "획기적", "극대화", "급변하는", "시너지", "선도적", "최적의", "결론적으로", "무엇보다",
        "나아가", "적극적으로", "지속가능한", "핵심적인", "필수적인", "다각적", "전방위", "중추적",
        "패러다임", "게임 체인저", "새로운 지평", "한 단계 도약", "주목할 만한"]
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?\s?(?:%|만|억|조|명|마리|건|개|배|원)")


def plain(s: str) -> str:
    s = re.sub(r"\*\*|__", "", s)
    return re.sub(r"(?<!\S)\*(?=\S)|(?<=\S)\*(?!\S)|(?<=\()\*|\*(?=\))", "", s)  # *기울임* 표기 제거


def items(D: dict) -> list[dict]:
    out = [{"kind": "box", "level": 0, "text": D["lead"]}]
    for b in D.get("bullets", []):
        if isinstance(b, dict):
            out.append({"kind": "bullet", "level": b.get("level", 1), "text": b["text"]})
        else:
            out.append({"kind": "bullet", "level": 1, "text": b})
    if D.get("conclusion"):
        out.append({"kind": "box", "level": 0, "text": D["conclusion"]})
    return out


def kordoc_lint(hwpx: str) -> dict | None:
    if not shutil.which("npx"):
        return None
    r = subprocess.run(KORDOC + ["lint", hwpx, "--json", "--munche", "--slop"], capture_output=True, text=True,
                       timeout=180)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def lint(C: dict, hwpx: str | None = None) -> dict:
    D = C["document"]
    fig = C.get("figure", {})
    its = items(D)
    issues = []
    res = {}

    def add(code, sev, msg):
        issues.append({"check": code, "severity": sev, "msg": msg})

    # W1 종결
    pen = 0
    for it in its:
        t = plain(it["text"]).strip()
        core = re.sub(r"\s*\([^()]*\)$", "", t)  # 끝 괄호 보충은 떼고 본다
        for pat, why in BAD_END:
            if re.search(pat, core):
                pen += 2 if "경어" in why or "서술형" in why else 1
                add("W1", "High" if "서술형" in why or "경어" in why else "Med", f"{why}: '…{t[-18:]}'")
                break
    res["W1_ending"] = (max(0, 8 - pen), 8, pen)

    # W2 길이 (11.5pt·본문 170mm ≈ 한 줄 42자 → 1단 ≤ 64자, 2단 ≤ 60자 권장, 90자 초과는 3줄)
    pen = 0
    for it in its:
        n = len(plain(it["text"]))
        lim = 64 if it["level"] <= 1 else 60
        if n > 90:
            pen += 2
            add("W2", "Med", f"항목 {n}자(3줄 이상) — 세부는 '-' 아래로: '{plain(it['text'])[:24]}…'")
        elif n > lim:
            pen += 0.5
            add("W2", "Low", f"항목 {n}자 > 권장 {lim}자: '{plain(it['text'])[:24]}…'")
    res["W2_length"] = (max(0, 6 - pen), 6, max(len(plain(i["text"])) for i in its))

    # W3 위계·머리말: 1단 항목은 모두 (키워드)로 시작하거나 모두 아님, 2단은 1단 뒤에만, 상자 ≤ 3
    pen = 0
    l1 = [i for i in its if i["kind"] == "bullet" and i["level"] == 1]
    heads = [bool(re.match(r"^\([^)]{2,14}\)\s", plain(i["text"]))) for i in l1]
    if heads and 0 < sum(heads) < len(heads):
        pen += 2
        add("W3", "Med", f"(키워드) 머리말 불일치: {sum(heads)}/{len(heads)}개 항목만 사용")
    prev = None
    for i in its:
        if i["level"] == 2 and (prev is None or prev["level"] == 0):
            pen += 1
            add("W3", "Med", f"'-' 항목이 '•' 없이 나옴: '{plain(i['text'])[:20]}…'")
        prev = i
    if sum(1 for i in its if i["kind"] == "box") > 3:
        pen += 1
        add("W3", "Low", "❑ 상자 제목이 한 쪽에 3개 초과")
    res["W3_hierarchy"] = (max(0, 4 - pen), 4, sum(heads))

    # W4 수치 근거·그림 정합
    pen = 0
    body = " ".join(plain(i["text"]) for i in its)
    nums = NUM.findall(body)
    src = D.get("source", "")
    src = " ".join(src) if isinstance(src, list) else src
    has_src = bool(src.strip() or D.get("references", "").strip())
    if nums and not has_src:
        pen += 3
        add("W4", "High", f"수치 {len(nums)}개가 있으나 출처(그림 출처·※ 참고) 없음")
    fig_nums = set()
    for card in fig.get("limits", []):
        fig_nums.add(card["number"].replace(" ", ""))
    for n in sorted(fig_nums):
        if n and n not in body.replace(" ", ""):
            pen += 1
            add("W4", "Med", f"그림 핵심 수치 '{n}'가 본문 설명에 없음(그림-본문 불일치)")
    if re.search(r"○○|20○○|\?\?", body):
        pen += 2
        add("W4", "High", "확인되지 않은 자리표시(○○)가 남음")
    res["W4_evidence"] = (max(0, 6 - pen), 6, len(nums))

    # W5 AI 상투어·윤문
    pen = 0
    alltext = body + " " + src + " " + D.get("references", "")
    for w in SLOP:
        if w in alltext:
            pen += 1
            add("W5", "Med", f"상투어 '{w}'")
    if body.count("를 통해") + body.count("을 통해") > 1:
        pen += 1
        add("W5", "Low", "'~을 통해' 반복(번역투)")
    if re.search(r"[—–―]", alltext):
        pen += 1
        add("W5", "Med", "줄표(— –) 사용 — 공문 관행에 맞지 않음")
    res["W5_slop"] = (max(0, 6 - pen), 6, pen)

    # W6 표기
    pen = 0
    checks = [(r"\d\s+%", "숫자와 % 사이 띄어 씀"), (r"ㆍ", "가운뎃점은 '·'(U+00B7)로 통일"),
              (r"  ", "공백 두 칸"), (r"\(\s|\s\)", "괄호 안쪽 공백"), (r"[（）]", "전각 괄호"),
              (r"『|』", "법령명은 「 」 사용")]
    for pat, why in checks:
        if re.search(pat, alltext):
            pen += 1
            add("W6", "Low", why)
    for law in re.findall(r"([가-힣]{2,}(?:에 관한 )?법률)", body):
        if f"「{law}" not in body and "법률은" not in law:
            pass  # 일반명사 '법률'은 허용
    res["W6_notation"] = (max(0, 5 - pen), 5, pen)

    # W7 강조 절제
    pen = 0
    total = 0
    for it in its:
        spans = re.findall(r"\*\*__(.+?)__\*\*|\*\*(.+?)\*\*|__(.+?)__", it["text"])
        k = len(spans)
        total += k
        if it["kind"] == "bullet" and k > 1:
            pen += 1
            add("W7", "Low", f"한 항목 강조 {k}곳: '{plain(it['text'])[:20]}…'")
        for sp in spans:
            s = next(x for x in sp if x)
            if len(s) > 22:
                pen += 0.5
                add("W7", "Low", f"강조 구절이 김({len(s)}자): '{s[:16]}…'")
    if total > 7:
        pen += 1
        add("W7", "Low", f"쪽 전체 강조 {total}곳 > 7")
    res["W7_emphasis"] = (max(0, 3 - pen), 3, total)

    # W8 kordoc
    kd = kordoc_lint(hwpx) if hwpx else None
    if kd is None:
        res["W8_kordoc"] = (2 if not hwpx else 1, 2, "skipped")
        if hwpx:
            add("W8", "Low", "kordoc 실행 불가 — 1점만 인정")
    else:
        errs = kd["summary"]["errors"]
        warns = [x for k in ("findings", "munche", "slop") for x in kd.get(k, []) if x.get("severity") != "error"]
        for x in [x for k in ("findings", "munche", "slop") for x in kd.get(k, [])]:
            add("W8", "High" if x.get("severity") == "error" else "Low",
                f"kordoc {x['rule']}: {x.get('message', '')[:50]} | {x.get('match', '')[:30]}")
        res["W8_kordoc"] = (0 if errs else max(0, 2 - 0.5 * len(warns)), 2, f"{errs} err / {len(warns)} warn")

    total_score = round(sum(v[0] for v in res.values()), 2)
    return {"auto_score": total_score, "auto_max": 40,
            "checks": {k: {"score": s, "max": m, "metric": x} for k, (s, m, x) in res.items()},
            "issues": issues}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("content")
    ap.add_argument("--hwpx", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    C = json.load(open(a.content, encoding="utf-8"))
    r = lint(C, a.hwpx)
    if a.json:
        json.dump(r, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"AUTO: {r['auto_score']}/40")
    for k, c in r["checks"].items():
        print(f"  {k:20s} {c['score']:>4}/{c['max']}  ({c['metric']})")
    for i in r["issues"]:
        print(f"  [{i['severity']}] {i['check']} {i['msg']}")
    return 0 if r["auto_score"] >= 38 else 1


if __name__ == "__main__":
    sys.exit(main())
