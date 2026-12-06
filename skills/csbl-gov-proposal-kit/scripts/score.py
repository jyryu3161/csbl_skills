#!/usr/bin/env python3
"""score — 자동 점수(40)와 평가자 판정(60, 여러 평가자 평균)을 합쳐 통과 여부를 정한다.

  python3 score.py --kind figure --auto a.json [b.json] --judges j1.json j2.json [--md 보고.md] [--json 요약.json]

통과 조건(rubrics.json pass_rule): 합계 ≥ 95, 판정 항목마다 평균 ≥ 상한의 80 %, 자동 High 결함 0,
2명 이상 평가자가 같은 High 를 지적하지 않음(1명만 지적한 High 는 '확인 필요'로 남김), 평가자 2명 이상.
자동 결과가 여러 개면(예: 보고서용·발표용 그림) 가장 낮은 점수를 쓴다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def combine(kind: str, autos: list[dict], judges: list[dict]) -> dict:
    R = json.load(open(os.path.join(KIT, "rubrics", "rubrics.json"), encoding="utf-8"))
    rule, items = R["pass_rule"], R[kind]["items"]
    auto = min(autos, key=lambda a: a["auto_score"]) if autos else {"auto_score": 0, "issues": []}
    per_item = {}
    for it in items:
        vals = [j["items"][it["id"]]["score"] for j in judges if it["id"] in j["items"]]
        mean = sum(vals) / len(vals) if vals else 0.0
        per_item[it["id"]] = {"name": it["name"], "max": it["max"], "mean": round(mean, 2),
                              "by_judge": {j["judge"]: j["items"][it["id"]]["score"] for j in judges},
                              "ok": mean >= rule["item_min_ratio"] * it["max"] - 1e-9}
    judge_mean = round(sum(v["mean"] for v in per_item.values()), 2)
    total = round(auto["auto_score"] + judge_mean, 2)
    auto_high = [i for a in autos for i in a.get("issues", []) if i["severity"] == "High"]
    judge_high = [dict(i, judge=j["judge"]) for j in judges for i in j.get("issues", [])
                  if str(i.get("severity", "")).startswith("High")]
    reasons = []
    if total < rule["total_min"]:
        reasons.append(f"합계 {total} < {rule['total_min']}")
    for k, v in per_item.items():
        if not v["ok"]:
            reasons.append(f"{k} {v['name']} 평균 {v['mean']}/{v['max']} < 80 %")
    if auto_high:
        reasons.append(f"자동 High {len(auto_high)}건")
    if len(judges) < rule.get("min_judges", 1):
        reasons.append(f"평가자 {len(judges)}명 < {rule['min_judges']}명")
    high_judges = {h["judge"] for h in judge_high}
    if len(high_judges) >= 2:
        reasons.append(f"평가자 {len(high_judges)}명이 High 지적")
    return {"kind": kind, "auto": auto["auto_score"], "judge_mean": judge_mean, "total": total,
            "judges": [{"judge": j["judge"], "total": j["total"]} for j in judges],
            "items": per_item, "pass": not reasons, "fail_reasons": reasons,
            "auto_high": auto_high, "judge_high": judge_high,
            "issues": [dict(i, judge=j["judge"]) for j in judges for i in j.get("issues", [])]}


def to_md(s: dict) -> str:
    L = [f"### {s['kind']} — {'통과' if s['pass'] else '미통과'} {s['total']}/100 "
         f"(자동 {s['auto']}/40 + 판정 평균 {s['judge_mean']}/60)", ""]
    L.append("| 항목 | 평균 | " + " | ".join(j["judge"] for j in s["judges"]) + " |")
    L.append("|---|---|" + "---|" * len(s["judges"]))
    for k, v in s["items"].items():
        L.append(f"| {k} {v['name']} | {v['mean']}/{v['max']}{'' if v['ok'] else ' ⚠'} | "
                 + " | ".join(str(v["by_judge"].get(j["judge"], "-")) for j in s["judges"]) + " |")
    if s["fail_reasons"]:
        L += ["", "미통과 사유: " + "; ".join(s["fail_reasons"])]
    if s["issues"]:
        L += ["", "평가자 지적:"]
        order = {"High": 0, "Med": 1, "Low": 2}
        for i in sorted(s["issues"], key=lambda x: order.get(str(x.get("severity", "Low"))[:4].strip("|"), 3)):
            L.append(f"- [{i.get('severity')}] ({i['judge']}) {i.get('where', '')}: {i.get('msg', '')}"
                     + (f" → {i['fix']}" if i.get("fix") else ""))
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True)
    ap.add_argument("--auto", nargs="*", default=[])
    ap.add_argument("--judges", nargs="*", default=[])
    ap.add_argument("--md", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    autos = [json.load(open(p, encoding="utf-8")) for p in a.auto]
    judges = [json.load(open(p, encoding="utf-8")) for p in a.judges]
    s = combine(a.kind, autos, judges)
    md = to_md(s)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(md)
    if a.json:
        json.dump(s, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(md)
    return 0 if s["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
