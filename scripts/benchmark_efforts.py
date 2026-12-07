#!/usr/bin/env python3
"""benchmark_efforts — Controlled Model x Reasoning-Effort Benchmark across Claude, Codex, and Gemini.

Measures Auto (/40), Blind 3-LLM Peer-2 (/100), All-3 (/100), Self-Bias Δ, and Latency (s) across
effort tiers (`low`, `medium`, `high`, `xhigh`) on any csbl-* skill so users can pick the optimal
speed-vs-quality tier per task.

Usage:
  python3 scripts/benchmark_efforts.py --skill csbl-peer-review-referee --kind pi_document \
      --brief brief.md --facts facts.md --out-dir ./effort_bench \
      [--agents claude,codex,gemini] [--efforts low,medium,high,xhigh]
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

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
import env_loader  # noqa: E402
import mechanical_guard  # noqa: E402

EVAL_SCRIPT = SCRIPTS_DIR / "eval_benchmark.py"

GEMINI_EFFORT_MODELS = {
    "low": "gemini-4-neon-low",
    "medium": "gemini-4-neon-medium",
    "high": "gemini-4-neon-high",
    "xhigh": "gemini-4-neon-xhigh",
}


def run_cell(agent: str, effort: str, prompt: str, out_dir: Path, extra_dirs: list[Path], timeout: int) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = prompt.replace("{out_dir}", str(out_dir))
    add_flags = []
    for d in dict.fromkeys([str(REPO)] + [str(x) for x in extra_dirs]):
        add_flags += ["--add-dir", d]
    t0 = time.time()
    try:
        if agent == "claude":
            model = os.environ.get("CSBL_CLAUDE_MODEL", "sonnet")
            cmd = [
                "claude", "-p", "--model", model, "--effort", effort,
                "--dangerously-skip-permissions", *add_flags, "--output-format", "text",
            ]
            r = subprocess.run(cmd, input=p, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "codex":
            cmd = [
                "codex", "exec", "-c", f'model_reasoning_effort="{effort}"',
                "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox",
                "--ephemeral", "-C", str(out_dir), "-o", str(out_dir / "_codex_last.txt"), "-",
            ]
            r = subprocess.run(cmd, input=p, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "gemini":
            cli = env_loader.find_gemini_cli() or "agy"
            gmodel = GEMINI_EFFORT_MODELS.get(effort, "gemini-4-neon-high")
            if os.path.basename(cli) == "agy":
                cmd = [
                    cli, "--model", gmodel, "--effort", effort,
                    "--dangerously-skip-permissions", "--disable-slash-commands",
                    "--output-format", "text", *add_flags, "-p", p,
                ]
            else:
                cmd = [cli, "-p", p]
            r = subprocess.run(cmd, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        else:
            raise ValueError(agent)
        dt_s = round(time.time() - t0, 1)
        (out_dir / f"_gen_{agent}_{effort}.stdout.log").write_text(r.stdout or "", encoding="utf-8")
        (out_dir / f"_gen_{agent}_{effort}.stderr.log").write_text(r.stderr or "", encoding="utf-8")
        return {"agent": agent, "effort": effort, "rc": r.returncode, "seconds": dt_s, "status": "ok" if r.returncode == 0 else "error"}
    except subprocess.TimeoutExpired:
        dt_s = round(time.time() - t0, 1)
        return {"agent": agent, "effort": effort, "rc": 124, "seconds": dt_s, "status": "timed_out"}


def main() -> int:
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    ap.add_argument("--kind", required=True, choices=["report_bundle", "gov_bundle", "proposal_figure", "deck", "interactive_html", "manuscript", "pi_document"])
    ap.add_argument("--brief", required=True)
    ap.add_argument("--facts", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--agents", default="claude,codex,gemini")
    ap.add_argument("--efforts", default="low,medium,high,xhigh")
    ap.add_argument("--apply-guard", action="store_true", help="Run mechanical_guard --apply before judging")
    ap.add_argument("--eval-only", action="store_true", help="Skip generation and re-evaluate existing cell directories")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=420)
    args = ap.parse_args()

    skill_md = REPO / "skills" / args.skill / "SKILL.md"
    if not skill_md.is_file():
        raise SystemExit(f"Skill not found: {skill_md}")
    facts_p = Path(args.facts).resolve()
    brief_p = Path(args.brief).resolve()
    out_root = Path(args.out_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    full_prompt = (
        f"먼저 `{skill_md}` 스킬 문서를 읽고 규칙을 정확히 준수해 작업하십시오.\n"
        f"기준 원자료/사실표: `{facts_p}`\n"
        f"출력 폴더: `{{out_dir}}`\n\n"
        f"## 작업 지시\n{brief_p.read_text(encoding='utf-8')}"
    )

    agents = [a.strip() for a in args.agents.split(",") if a.strip()]
    efforts = [e.strip() for e in args.efforts.split(",") if e.strip()]
    extra_dirs = [facts_p.parent, brief_p.parent]

    cells = [(ag, ef) for ag in agents for ef in efforts]
    gen_meta = {}

    def _run_gen(cell):
        ag, ef = cell
        od = out_root / f"{ag}_{ef}"
        m = run_cell(ag, ef, full_prompt, od, extra_dirs, args.timeout)
        print(f"[GEN] {ag:6s} | {ef:6s} -> rc={m['rc']} ({m['seconds']}s)", flush=True)
        return cell, m

    if args.eval_only:
        prev_p = out_root / "effort_benchmark_summary.json"
        prev_map = {}
        if prev_p.is_file():
            for pr in json.loads(prev_p.read_text(encoding="utf-8")).get("rows", []):
                prev_map[(pr["agent"], pr["effort"])] = pr
        for cell in cells:
            pr = prev_map.get(cell, {})
            gen_meta[cell] = {"agent": cell[0], "effort": cell[1], "rc": pr.get("rc", 0), "seconds": pr.get("seconds", 0.0), "status": "ok"}
    else:
        with cf.ThreadPoolExecutor(max_workers=min(args.workers, len(cells))) as ex:
            for cell, m in ex.map(_run_gen, cells):
                gen_meta[cell] = m

    rows = []

    def _run_eval(idx_cell):
        idx, (ag, ef) = idx_cell
        od = out_root / f"{ag}_{ef}"
        m = gen_meta[(ag, ef)]
        if args.apply_guard and args.kind in ("manuscript", "pi_document", "interactive_html"):
            mechanical_guard.guard_path(od, apply_fixes=True)
        lbl = f"EFF-BLIND-{idx + 1:02d}"
        subprocess.run([
            sys.executable, str(EVAL_SCRIPT),
            "--kind", args.kind, "--run-dir", str(od),
            "--facts", str(facts_p), "--generator", ag,
            "--candidate-label", lbl, "--judges", "claude,codex,gemini",
        ], check=False)
        sp = od / "_eval" / "summary.json"
        ev = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
        return {
            "agent": ag,
            "effort": ef,
            "rc": m["rc"],
            "seconds": m["seconds"],
            "auto": ev.get("auto_score"),
            "peer2": ev.get("total_peer"),
            "all3": ev.get("total_all3"),
            "judges": ev.get("judge_scores", {}),
            "bias": ev.get("self_bias_delta"),
            "high_issues": ev.get("auto_high_issues"),
        }

    with cf.ThreadPoolExecutor(max_workers=min(args.workers, len(cells))) as ex:
        for row in ex.map(_run_eval, list(enumerate(cells))):
            rows.append(row)
            print(f"[EVAL] {row['agent']:6s} | {row['effort']:6s} | {row['seconds']:5.1f}s | auto={row['auto']} | peer2={row['peer2']} | bias={row['bias']}", flush=True)

    summary = {"skill": args.skill, "kind": args.kind, "rows": rows}
    (out_root / "effort_benchmark_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # Emit concise markdown report
    md = [
        f"# Model x Effort Benchmark — `{args.skill}`",
        "",
        "| Model | Effort | Time (s) | Auto (/40) | Peer-2 (/100) | All-3 (/100) | Self-Bias Δ | Judges (C / O / G) |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        j = r["judges"]
        jstr = f"{j.get('claude','-')} / {j.get('codex','-')} / {j.get('gemini','-')}"
        md.append(f"| `{r['agent']}` | `{r['effort']}` | {r['seconds']} | {r['auto']} | **{r['peer2']}** | {r['all3']} | {r['bias']} | {jstr} |")
    (out_root / "EFFORT_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
