#!/usr/bin/env python3
"""judge — 같은 평가 지시문으로 Claude·Codex(OpenAI)·Gemini 를 평가자로 돌리고 JSON 점수를 받는다.

  python3 judge.py --kind figure|writing|deck --images a.png b.png [--text 본문.txt] [--facts facts.md]
                   [--auto 자동결과.json] --judge claude|codex|gemini|prompt --out 결과.json [--model 모델]
  python3 judge.py --kind figure --parse 붙여넣은응답.txt --out 결과.json      # 웹 UI 에서 받은 응답 해석

--judge prompt : 지시문(.prompt.md)만 만들고 끝낸다. ChatGPT·Gemini 웹 화면에 그림과 함께 붙여 넣어 쓰면 된다.
평가자 응답은 ```json 블록 하나여야 하며, 이 스크립트가 점수를 항목 상한으로 자르고 합계를 다시 계산한다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(KIT)), "scripts")
if os.path.isdir(REPO_SCRIPTS):
    sys.path.insert(0, REPO_SCRIPTS)
    try:
        import env_loader  # noqa: E402
        env_loader.load_csbl_env()
    except Exception:
        pass
RUBRICS = os.path.join(KIT, "rubrics", "rubrics.json")
STYLE_BRIEF = os.path.join(KIT, "references", "style_brief.md")
TIMEOUT = 900


def build_prompt(kind: str, images: list[str], text: str | None, facts: str | None, auto: dict | None,
                 image_refs: list[str]) -> str:
    R = json.load(open(RUBRICS, encoding="utf-8"))[kind]
    brief = open(STYLE_BRIEF, encoding="utf-8").read()
    lines = [f"당신은 {R['persona']}입니다. 아래 결과물을 '{R['title']}' 기준으로 엄격하게 채점하십시오.",
             "점수 95점 이상(자동 40 + 판정 60)은 평가위원이 고칠 곳 없이 그대로 받아들일 수준일 때만 줍니다.",
             "후하게 주지 말고, 감점 사유는 구체적인 위치와 고칠 방법을 함께 적으십시오.", "",
             "## 평가 대상 이미지"]
    lines += [f"- {r}" for r in image_refs]
    if text:
        lines += ["", "## 결과물 글자(추출본)", "```", text.strip(), "```"]
    if facts:
        lines += ["", "## 사실표 (수치·제도명 대조 기준)", facts.strip()]
    if auto:
        lines += ["", f"## 자동 검사 결과 ({auto.get('auto_score')}/40) — 이미 코드로 잰 항목이니 중복 감점하지 마십시오"]
        for k, c in auto.get("checks", {}).items():
            lines.append(f"- {k}: {c['score']}/{c['max']}")
        for i in auto.get("issues", [])[:12]:
            lines.append(f"  - [{i['severity']}] {i['msg']}")
    lines += ["", "## 참고 양식 기준", brief.strip(), "", "## 채점표 (판정 60점)"]
    for it in R["items"]:
        lines.append(f"### {it['id']} {it['name']} ({it['max']}점)")
        lines += [f"- [{j + 1}] {c}" for j, c in enumerate(it["checks"])]
    ids = [it["id"] for it in R["items"]]
    example = {"items": {i: {"checks": [True, True, False], "score": 0, "reason": "근거 한 줄"} for i in ids[:1]},
               "issues": [{"severity": "High|Med|Low", "where": "위치", "msg": "문제", "fix": "고칠 방법"}],
               "strengths": ["잘된 점"], "total": 0}
    lines += ["", "## 답변 형식",
              "각 항목의 checks 에 예(true)/아니오(false)로 답하고, 예의 비율을 기준으로 점수(정수 또는 0.5 단위)를 매기십시오.",
              f"items 에는 {', '.join(ids)} 를 모두 넣고, total 은 items 점수의 합(60점 만점)입니다.",
              "High = 이대로 내면 감점·오해를 부르는 결함, Med = 눈에 띄는 품질 문제, Low = 다듬을 점.",
              "다른 말 없이 아래 모양의 ```json 블록 하나만 출력하십시오.", "```json",
              json.dumps(example, ensure_ascii=False, indent=1), "```"]
    return "\n".join(lines)


def run_judge(judge: str, prompt: str, images: list[str], workdir: str, model: str | None) -> str:
    if judge == "codex":
        cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "read-only", "--ephemeral", "-C", workdir]
        if model:
            cmd += ["-m", model]
        for im in images:
            cmd += ["-i", im]
        out_file = os.path.join(workdir, f".codex_last_{os.getpid()}.txt")
        cmd += ["-o", out_file, "-"]
        if os.path.exists(out_file):
            os.remove(out_file)
        r = subprocess.run(cmd, input=prompt, text=True, capture_output=True, timeout=TIMEOUT, check=False)
        return open(out_file, encoding="utf-8").read() if os.path.exists(out_file) else "[stderr]\n" + r.stderr
    if judge == "gemini":
        pref = os.environ.get("CSBL_GEMINI_CLI", "auto").strip().lower()
        cli = shutil.which(pref) if pref in ("agy", "gemini") else (shutil.which("agy") or shutil.which("gemini"))
        if not cli:
            return "[stderr]\nNeither `agy` nor `gemini` CLI found in PATH"
        m = model or os.environ.get("CSBL_GEMINI_JUDGE_MODEL", "gemini-4-neon-medium")
        if os.path.basename(cli) == "agy":
            cmd = [cli, "--model", m, "--output-format", "text",
                   "--dangerously-skip-permissions", "--disable-slash-commands",
                   "--add-dir", workdir, "-p", prompt]
        else:
            cmd = [cli, "--approval-mode", "plan", "-o", "text"]
            if model:
                cmd += ["-m", model]
            cmd += ["-p", prompt]
        r = subprocess.run(cmd, cwd=workdir, text=True, capture_output=True, timeout=TIMEOUT, check=False)
        return r.stdout if r.stdout.strip() else "[stderr]\n" + r.stderr
    if judge == "claude":
        m = model or os.environ.get("CSBL_CLAUDE_MODEL", "sonnet")
        cmd = ["claude", "-p", "--allowedTools", "Read", "--add-dir", workdir, "--output-format", "text", "--model", m]
        r = subprocess.run(cmd, input=prompt, cwd=workdir, text=True, capture_output=True, timeout=TIMEOUT,
                           check=False)
        return r.stdout if r.stdout.strip() else "[stderr]\n" + r.stderr
    raise ValueError(judge)


def parse(kind: str, raw: str) -> dict:
    R = json.load(open(RUBRICS, encoding="utf-8"))[kind]
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", raw, re.S)
    cand = blocks[-1] if blocks else raw[raw.find("{"): raw.rfind("}") + 1]
    data = json.loads(cand)
    items = {}
    for it in R["items"]:
        got = data.get("items", {}).get(it["id"], {})
        sc = float(got.get("score", 0))
        items[it["id"]] = {"name": it["name"], "max": it["max"], "score": max(0.0, min(it["max"], sc)),
                           "checks": got.get("checks", []), "reason": got.get("reason", "")}
    total = round(sum(v["score"] for v in items.values()), 2)
    return {"kind": kind, "items": items, "total": total, "max": sum(it["max"] for it in R["items"]),
            "issues": data.get("issues", []), "strengths": data.get("strengths", [])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True, choices=["figure", "writing", "deck"])
    ap.add_argument("--images", nargs="*", default=[])
    ap.add_argument("--labels", nargs="*", default=[], help="이미지마다 한 줄 설명(같은 순서)")
    ap.add_argument("--text", default=None)
    ap.add_argument("--facts", default=None)
    ap.add_argument("--auto", default=None)
    ap.add_argument("--judge", default="prompt", choices=["claude", "codex", "gemini", "prompt"])
    ap.add_argument("--model", default=None)
    ap.add_argument("--parse", default=None, help="이미 받은 응답 텍스트 파일을 해석만 한다")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    base = os.path.splitext(out)[0]
    if a.parse:
        res = parse(a.kind, open(a.parse, encoding="utf-8").read())
        res["judge"] = "manual"
        json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{a.kind} manual: {res['total']}/{res['max']}")
        return 0
    images = [os.path.abspath(p) for p in a.images]
    workdir = os.path.commonpath([os.path.dirname(p) for p in images]) if images else os.getcwd()
    if a.judge == "gemini":
        pref = os.environ.get("CSBL_GEMINI_CLI", "auto").strip().lower()
        gcli = shutil.which(pref) if pref in ("agy", "gemini") else (shutil.which("agy") or shutil.which("gemini"))
        if gcli and os.path.basename(gcli) == "agy":
            refs = [f"{p}  (read_file 도구로 열어 보십시오)" for p in images]
        else:
            refs = ["@" + os.path.relpath(p, workdir) for p in images]
    elif a.judge == "claude":
        refs = [f"{p}  (Read 도구로 열어 보십시오)" for p in images]
    else:
        refs = [f"첨부 이미지 {i + 1}: {os.path.basename(p)}" for i, p in enumerate(images)]
    refs = [r + (f" — {a.labels[i]}" if i < len(a.labels) else "") for i, r in enumerate(refs)]
    text = open(a.text, encoding="utf-8").read() if a.text else None
    facts = open(a.facts, encoding="utf-8").read() if a.facts else None
    auto = json.load(open(a.auto, encoding="utf-8")) if a.auto else None
    prompt = build_prompt(a.kind, images, text, facts, auto, refs)
    open(base + ".prompt.md", "w", encoding="utf-8").write(prompt)
    if a.judge == "prompt":
        print(base + ".prompt.md")
        return 0
    raw = run_judge(a.judge, prompt, images, workdir, a.model)
    open(base + ".raw.txt", "w", encoding="utf-8").write(raw)
    try:
        res = parse(a.kind, raw)
    except Exception as e:  # noqa: BLE001
        hint = raw.strip().splitlines()[-1][:200] if raw.strip() else "빈 응답"
        print(f"{a.judge}: 응답 해석 실패 ({e}) — {hint} — {base}.raw.txt 확인", file=sys.stderr)
        return 2
    res["judge"] = a.judge + (f":{a.model}" if a.model else "")
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{a.kind} {res['judge']}: {res['total']}/{res['max']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
