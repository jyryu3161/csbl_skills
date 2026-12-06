#!/usr/bin/env python3
"""evaluate — 예시 폴더의 eval.json 을 읽어 한 라운드 평가(빌드 → 미리보기 → 자동 → 평가자 → 합산)를 돌린다.

  python3 evaluate.py <예시폴더> --round 1 [--judges claude,codex,gemini] [--kinds figure,writing,deck]
                      [--no-build] [--judge-prompt-only]

결과: <예시폴더>/평가/round<N>/ 에 auto_*.json, <kind>_<judge>.json(.prompt.md, .raw.txt), report.md, summary.json
종료 코드: 모든 종류가 통과하면 0, 아니면 1 (반복 루프에서 '다시 고치기' 신호로 씀)
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_audit  # noqa: E402
import fig_audit  # noqa: E402
import render  # noqa: E402
import score  # noqa: E402
import write_lint  # noqa: E402


def sh(cmd: list[str], cwd: str):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} 실패\n{r.stderr[-2000:]}")
    return r.stdout


def doc_text(C: dict) -> str:
    D = C["document"]
    out = [D["section"], "❑ " + write_lint.plain(D["lead"]),
           f"[그림틀: {D.get('frame_label', '')}] {D.get('caption', '')}", " ".join(D["source"]) if isinstance(D.get("source"), list) else D.get("source", "")]
    for b in D["bullets"]:
        if isinstance(b, dict):
            out.append("  - " + write_lint.plain(b["text"]))
        else:
            out.append("• " + write_lint.plain(b))
    out.append("❑ " + write_lint.plain(D["conclusion"]))
    if D.get("references"):
        out.append(D["references"])
    return "\n".join(out)


def deck_text(pptx: str) -> str:
    from pptx import Presentation
    lines = []
    for i, s in enumerate(Presentation(pptx).slides, 1):
        lines.append(f"[슬라이드 {i}]")
        for shp in s.shapes:
            if shp.has_text_frame and shp.text_frame.text.strip():
                lines.append(shp.text_frame.text.strip())
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("example")
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--judges", default="claude,codex,gemini")
    ap.add_argument("--kinds", default="figure,writing,deck")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--judge-prompt-only", action="store_true")
    a = ap.parse_args()
    ex = os.path.abspath(a.example)
    M = json.load(open(os.path.join(ex, "eval.json"), encoding="utf-8"))
    P = lambda p: os.path.join(ex, p)  # noqa: E731
    rd = P(f"평가/round{a.round}")
    os.makedirs(rd, exist_ok=True)
    kinds = a.kinds.split(",")
    judges = [] if a.judge_prompt_only else [j for j in a.judges.split(",") if j]

    # 1) 빌드
    if not a.no_build:
        for cmd in M.get("build", []):
            sh(cmd.split(), ex)
    # 2) 미리보기
    if "writing" in kinds or "figure" in kinds:
        render.hwpx_to_png(P(M["writing"]["hwpx"]), P(M["writing"]["preview_dir"]))
        if M.get("figure", {}).get("frame_png"):   # 그림 판정용: 그림틀을 인쇄 해상도(300 dpi)로
            render.hwpx_figure_frame_png(P(M["writing"]["hwpx"]), P(M["figure"]["frame_png"]))
    if "deck" in kinds or "figure" in kinds:
        render.pptx_to_png(P(M["deck"]["pptx"]), P(M["deck"]["preview_dir"]), dpi=150)

    C = json.load(open(P(M["writing"]["content"]), encoding="utf-8"))
    facts = P(M["facts"]) if M.get("facts") else None
    jobs = {}  # kind -> dict(auto=[paths], images=[], text=path)

    # 3) 자동 검사
    if "figure" in kinds:
        autos = []
        for k, f in enumerate(M["figure"]["audits"]):
            lay = json.load(open(P(f["layout"]), encoding="utf-8"))
            from PIL import Image
            r = fig_audit.audit(lay, f.get("insert_mm"), Image.open(P(f["png"])).size)
            r["variant"] = f["layout"]
            ap_ = os.path.join(rd, f"auto_figure_{k + 1}.json")
            json.dump(r, open(ap_, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            autos.append(ap_)
        jobs["figure"] = {"auto": autos, "images": [P(x) for x in M["figure"]["judge_images"]], "labels": M["figure"].get("judge_labels", []), "text": None}
    if "writing" in kinds:
        r = write_lint.lint(C, P(M["writing"]["hwpx"]))
        ap_ = os.path.join(rd, "auto_writing.json")
        json.dump(r, open(ap_, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        tp = os.path.join(rd, "writing_text.txt")
        open(tp, "w", encoding="utf-8").write(doc_text(C))
        jobs["writing"] = {"auto": [ap_], "images": [P(x) for x in M["writing"]["judge_images"]], "labels": M["writing"].get("judge_labels", []), "text": tp}
    if "deck" in kinds:
        r = deck_audit.audit(P(M["deck"]["pptx"]), [P(x) for x in M["deck"]["layouts"]])
        ap_ = os.path.join(rd, "auto_deck.json")
        json.dump(r, open(ap_, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        tp = os.path.join(rd, "deck_text.txt")
        open(tp, "w", encoding="utf-8").write(deck_text(P(M["deck"]["pptx"])))
        jobs["deck"] = {"auto": [ap_], "images": [P(x) for x in M["deck"]["judge_images"]], "labels": M["deck"].get("judge_labels", []), "text": tp}

    # 4) 평가자 (병렬)
    def run(kind, judge):
        j = jobs[kind]
        cmd = [sys.executable, os.path.join(HERE, "judge.py"), "--kind", kind, "--judge", judge,
               "--out", os.path.join(rd, f"{kind}_{judge}.json"), "--auto", j["auto"][0], "--images", *j["images"]]
        if j.get("labels"):
            cmd += ["--labels", *j["labels"]]
        if j["text"]:
            cmd += ["--text", j["text"]]
        if facts:
            cmd += ["--facts", facts]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return kind, judge, r.returncode, (r.stdout + r.stderr).strip()

    if a.judge_prompt_only:
        for kind in jobs:
            run(kind, "prompt")
    else:
        with cf.ThreadPoolExecutor(max_workers=6) as pool:
            for kind, judge, rc, msg in pool.map(lambda kj: run(*kj), [(k, j) for k in jobs for j in judges]):
                print(f"  {kind:8s} {judge:7s} rc={rc} {msg.splitlines()[-1] if msg else ''}")

    # 5) 합산
    summary, md = {}, [f"# 평가 라운드 {a.round} — {M.get('name', os.path.basename(ex))}", ""]
    for kind, j in jobs.items():
        jfiles = [os.path.join(rd, f"{kind}_{g}.json") for g in judges
                  if os.path.exists(os.path.join(rd, f"{kind}_{g}.json"))]
        s = score.combine(kind, [json.load(open(p, encoding="utf-8")) for p in j["auto"]],
                          [json.load(open(p, encoding="utf-8")) for p in jfiles])
        summary[kind] = s
        md.append(score.to_md(s))
    json.dump(summary, open(os.path.join(rd, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(rd, "report.md"), "w", encoding="utf-8").write("\n".join(md))
    for kind, s in summary.items():
        print(f"{kind:8s} {s['total']:6.2f}/100  {'PASS' if s['pass'] else 'FAIL'}  {'; '.join(s['fail_reasons'])}")
    return 0 if all(s["pass"] for s in summary.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
