#!/usr/bin/env python3
"""run_3llm_compare — Run ANY csbl-* skill identically across Claude, Codex (OpenAI), and Gemini (Antigravity),
apply the deterministic Mechanical Pre-Guard, evaluate all 3 blindly with Self-Bias Δ, and log everything
to an append-only `events.jsonl` supporting zero-cost `--resume`!

Usage:
  python3 scripts/run_3llm_compare.py --skill csbl-grant-rfp-analyzer \
      --kind pi_document --brief prompt.md --facts source.md --out-dir ./compare_run [--resume]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env_loader  # noqa: E402
import mechanical_guard  # noqa: E402
import run_log  # noqa: E402

REPO = env_loader.repo_root()
EVAL_SCRIPT = REPO / "scripts" / "eval_benchmark.py"


def invoke_agent(agent: str, prompt: str, out_dir: Path, extra_dirs: list[Path] | None = None, effort: str | None = None, timeout: int = 480) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    p = prompt.replace("{out_dir}", str(out_dir))
    dirs = [str(REPO)] + [str(d) for d in (extra_dirs or [])]
    add_dir_flags = []
    for d in dict.fromkeys(dirs):
        add_dir_flags += ["--add-dir", d]
    try:
        if agent == "claude":
            model = os.environ.get("CSBL_CLAUDE_MODEL", "sonnet")
            ef = effort or os.environ.get("CSBL_CLAUDE_EFFORT", "").strip()
            cmd = ["claude", "-p", "--model", model]
            if ef:
                cmd += ["--effort", ef]
            cmd += ["--dangerously-skip-permissions", *add_dir_flags, "--output-format", "text"]
            r = subprocess.run(cmd, input=p, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "codex":
            ef = effort or os.environ.get("CSBL_CODEX_EFFORT", "").strip()
            cmd = ["codex", "exec"]
            if ef:
                cmd += ["-c", f'model_reasoning_effort="{ef}"']
            cmd += ["--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox", "--ephemeral", "-C", str(out_dir), "-o", str(out_dir / "_codex_last.txt"), "-"]
            r = subprocess.run(cmd, input=p, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "gemini":
            cli = env_loader.find_gemini_cli() or "agy"
            ef = effort or os.environ.get("CSBL_GEMINI_EFFORT", "").strip()
            model = os.environ.get("CSBL_GEMINI_GEN_MODEL", f"gemini-4-neon-{ef}" if ef else "gemini-4-neon-high")
            if os.path.basename(cli) == "agy":
                cmd = [cli, "--model", model]
                if ef:
                    cmd += ["--effort", ef]
                cmd += ["--dangerously-skip-permissions", "--disable-slash-commands", "--output-format", "text", *add_dir_flags, "-p", p]
            else:
                cmd = [cli, "-p", p]
            r = subprocess.run(cmd, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        else:
            raise ValueError(agent)
        dt = round(time.time() - t0, 1)
        (out_dir / f"_gen_{agent}.stdout.log").write_text(r.stdout or "", encoding="utf-8")
        (out_dir / f"_gen_{agent}.stderr.log").write_text(r.stderr or "", encoding="utf-8")
        return {"agent": agent, "returncode": r.returncode, "seconds": dt, "status": "ok" if r.returncode == 0 else "error"}
    except subprocess.TimeoutExpired:
        dt = round(time.time() - t0, 1)
        (out_dir / f"_gen_{agent}.stderr.log").write_text(f"Timeout after {timeout}s", encoding="utf-8")
        return {"agent": agent, "returncode": 124, "seconds": dt, "timed_out": True, "status": "timed_out"}


def main():
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True, help="csbl-* skill directory name inside skills/")
    ap.add_argument("--kind", required=True, choices=["report_bundle", "gov_bundle", "proposal_figure", "deck", "interactive_html", "manuscript", "pi_document"])
    ap.add_argument("--brief", required=True, help="Path to user task prompt markdown")
    ap.add_argument("--facts", required=True, help="Path to ground-truth facts/source file")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--agents", default="claude,codex,gemini")
    ap.add_argument("--effort", default=None, choices=["low", "medium", "high", "xhigh"], help="Optional reasoning effort override for all agents")
    ap.add_argument("--resume", action="store_true", help="Resume from events.jsonl skipping already-succeeded steps")
    ap.add_argument("--no-guard", action="store_true", help="Skip deterministic mechanical pre-guard before judging")
    ap.add_argument("--timeout", type=int, default=480)
    args = ap.parse_args()

    skill_md = REPO / "skills" / args.skill / "SKILL.md"
    if not skill_md.is_file():
        raise SystemExit(f"Skill not found: {skill_md}")
    brief_txt = Path(args.brief).read_text(encoding="utf-8")
    full_prompt = (
        f"먼저 `{skill_md}` 스킬 문서를 읽고 규칙을 정확히 준수해 작업하십시오.\n"
        f"기준 원자료/사실표: `{Path(args.facts).resolve()}`\n"
        f"출력 폴더: `{{out_dir}}`\n\n"
        f"## 작업 지시\n{brief_txt}"
    )

    out_root = Path(args.out_dir).resolve()
    elog = run_log.EventLog(out_root / "events.jsonl")
    elog.append("compare/start", {"skill": args.skill, "kind": args.kind, "agents": args.agents, "resume": args.resume})

    agents = [a.strip() for a in args.agents.split(",") if a.strip()]
    blind = {"claude": "BLIND-X", "codex": "BLIND-Y", "gemini": "BLIND-Z"}

    extra_dirs = [Path(args.facts).resolve().parent, Path(args.brief).resolve().parent]
    gen_meta = {}

    def _gen_one(ag: str):
        if args.resume:
            prev = elog.find_completed("gen/done", agent=ag)
            if prev:
                print(f"[RESUME] Skipping already completed generation for `{ag}` ({prev.get('seconds')}s)", flush=True)
                return {**prev, "resumed": True}
        meta = invoke_agent(ag, full_prompt, out_root / ag, extra_dirs, args.effort, args.timeout)
        elog.append("gen/done", meta)
        print(f"[GEN] {args.skill} / {ag}: rc={meta['returncode']} ({meta['seconds']}s)", flush=True)
        return meta

    with cf.ThreadPoolExecutor(max_workers=len(agents)) as ex:
        futs = {ex.submit(_gen_one, ag): ag for ag in agents}
        for f in cf.as_completed(futs):
            ag = futs[f]
            gen_meta[ag] = f.result()

    results = []
    def _eval(ag):
        od = out_root / ag
        if not args.no_guard and args.kind in ("manuscript", "pi_document", "interactive_html"):
            gres = mechanical_guard.guard_path(od, apply_fixes=True)
            if gres["total_fixed"]:
                print(f"  [Pre-Guard/{ag}] Auto-fixed {gres['total_fixed']} mechanical defect(s)", flush=True)
            elog.append("guard/mechanical", {"agent": ag, "fixed": gres["total_fixed"], "residual": gres["total_residual_flags"], "status": "ok"})

        sp = od / "_eval" / "summary.json"
        if args.resume and sp.exists() and elog.find_completed("eval/done", agent=ag):
            print(f"[RESUME] Reusing cached evaluation for `{ag}`", flush=True)
            data = json.loads(sp.read_text(encoding="utf-8"))
        else:
            subprocess.run([
                sys.executable, str(EVAL_SCRIPT),
                "--kind", args.kind, "--run-dir", str(od),
                "--facts", str(Path(args.facts).resolve()),
                "--generator", ag, "--candidate-label", f"{args.skill}_{blind.get(ag, ag.upper())}",
                "--judges", "claude,codex,gemini",
            ], check=False)
            data = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {"error": "eval failed", "generator_agent": ag}
            elog.append("eval/done", {"agent": ag, "auto": data.get("auto_score"), "peer2": data.get("total_peer"), "all3": data.get("total_all3"), "status": "ok" if "error" not in data else "error"})
        data["skill"] = args.skill
        data["gen_meta"] = gen_meta[ag]
        return data

    with cf.ThreadPoolExecutor(max_workers=len(agents)) as ex:
        for res in ex.map(_eval, agents):
            results.append(res)

    results.sort(key=lambda r: r.get("total_peer") or 0, reverse=True)
    winner = results[0].get("generator_agent") if results else None
    report = {"skill": args.skill, "winner_by_peer2": winner, "results": results}
    (out_root / "compare_summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    elog.append("compare/done", {"winner_by_peer2": winner, "status": "ok"})
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
