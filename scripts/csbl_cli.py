#!/usr/bin/env python3
"""csbl_cli — Commercial-grade unified CLI (`csbl`) for csbl_skills.

Works identically across macOS/Linux and integrates Claude Code, OpenAI Codex, and Antigravity (Gemini).

Commands:
  csbl doctor      Verify Python packages, rendering tools, Korean fonts, CLIs, and .env
  csbl setup       One-command fresh-machine setup (.env + 3-tool symlinks + doctor)
  csbl list        List all 22 csbl-* skills with descriptions
  csbl research    Compile a verified domain evidence fact-sheet (facts.md) before drafting
  csbl run         End-to-end pipeline: Single or 3-LLM Arena Compare -> 2-3 Round Refine -> Golden Template Distill
  csbl compare     Run a skill identically across Claude, Codex, and Gemini and pick Peer-2 winner
  csbl refine      Run checklist-driven 2-3 round refinement loop on an existing deliverable until Peer-2 >= target
  csbl manuscript  Run 3-LLM KO->EN translation or English manuscript editing + strict stylometric audit
  csbl distill     Extract reusable Golden Template (golden_prompt.md + learned_rules.md + assets)
  csbl evolve      Fold a validated Golden Template back into csbl_skills (+ optional GitHub commit & push)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
import env_loader  # noqa: E402


def _run(cmd: list[str]) -> int:
    return subprocess.run(cmd, check=False).returncode


def cmd_doctor(_args) -> int:
    return _run([sys.executable, str(SCRIPTS_DIR / "doctor.py")])


def cmd_setup(args) -> int:
    env_p = REPO_ROOT / ".env"
    ex_p = REPO_ROOT / ".env.example"
    if not env_p.exists() and ex_p.exists():
        shutil.copy2(ex_p, env_p)
        print(f"Created {env_p} from .env.example")

    if not args.yes and sys.stdin.isatty():
        print("\n=== CSBL Skills Interactive Onboarding Setup ===")
        mode = input("Default execution mode [single/compare] (default: single): ").strip() or "single"
        rounds = input("Default refinement rounds [1/2/3] (default: 2): ").strip() or "2"
        target = input("Default Peer-2 target score [90/93/95] (default: 95.0): ").strip() or "95.0"
        openai_k = input("Optional OPENAI_API_KEY (press Enter to skip): ").strip()
        txt = env_p.read_text(encoding="utf-8")
        txt = re.sub(r"^CSBL_DEFAULT_MODE=.*$", f"CSBL_DEFAULT_MODE={mode}", txt, flags=re.M)
        txt = re.sub(r"^CSBL_DEFAULT_ROUNDS=.*$", f"CSBL_DEFAULT_ROUNDS={rounds}", txt, flags=re.M)
        txt = re.sub(r"^CSBL_DEFAULT_TARGET_SCORE=.*$", f"CSBL_DEFAULT_TARGET_SCORE={target}", txt, flags=re.M)
        if openai_k:
            txt = re.sub(r"^OPENAI_API_KEY=.*$", f"OPENAI_API_KEY={openai_k}", txt, flags=re.M)
        env_p.write_text(txt, encoding="utf-8")
        print(f"Updated {env_p} (git-ignored).")

    install_cmd = ["bash", str(REPO_ROOT / "install.sh")]
    if args.dry_run:
        install_cmd.append("--dry-run")
    if args.pip:
        install_cmd.append("--pip")
    return _run(install_cmd)


def cmd_list(_args) -> int:
    import yaml
    sdir = REPO_ROOT / "skills"
    skills = sorted(d for d in sdir.iterdir() if d.is_dir() and (d / "SKILL.md").is_file())
    print(f"=== CSBL Skills Catalog ({len(skills)} skills in {sdir}) ===\n")
    for d in skills:
        raw = (d / "SKILL.md").read_text(encoding="utf-8")[:2500]
        parts = raw.split("---", 2)
        meta = {}
        if len(parts) >= 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
            except Exception:
                meta = {}
        ver = f"v{meta.get('version', '1.0')}"
        desc = re.sub(r"\s+", " ", str(meta.get("description", ""))).strip()
        print(f"  {d.name:36s} {ver:6s} {desc[:78]}")
    return 0


def cmd_research(args) -> int:
    cmd = [sys.executable, str(SCRIPTS_DIR / "domain_research.py"), "--topic", args.topic, "--out", args.out, "--agent", args.agent]
    if args.context:
        cmd += ["--context", args.context]
    return _run(cmd)


def cmd_compare(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "run_3llm_compare.py"),
        "--skill", args.skill, "--kind", args.kind,
        "--brief", args.brief, "--facts", args.facts,
        "--out-dir", args.out_dir, "--agents", args.agents, "--timeout", str(args.timeout),
    ]
    return _run(cmd)


def cmd_refine(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "refine_loop.py"),
        "--kind", args.kind, "--run-dir", args.run_dir,
        "--facts", args.facts, "--generator", args.generator,
        "--max-rounds", str(args.max_rounds), "--target", str(args.target),
    ]
    return _run(cmd)


def cmd_manuscript(args) -> int:
    script = REPO_ROOT / "skills" / "csbl-academic-paper-style-editor" / "scripts" / "run_3llm_manuscript_loop.py"
    cmd = [
        sys.executable, str(script),
        "--mode", args.mode, "--input", args.input,
        "--track", args.track, "--agents", args.agents,
        "--out-dir", args.out_dir, "--timeout", str(args.timeout),
    ]
    return _run(cmd)


def cmd_distill(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "distill_template.py"),
        "--run-dir", args.run_dir, "--skill", args.skill, "--out-dir", args.out_dir,
    ]
    if args.brief:
        cmd += ["--brief", args.brief]
    return _run(cmd)


def cmd_evolve(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "evolve_skill.py"),
        "--skill", args.skill, "--from-template", args.from_template,
    ]
    if args.name:
        cmd += ["--name", args.name]
    if args.note:
        cmd += ["--note", args.note]
    if args.apply:
        cmd.append("--apply")
    if args.push:
        cmd.append("--push")
    return _run(cmd)


def cmd_run(args) -> int:
    """Flagship end-to-end orchestrator:
    (Optional Domain Research) -> Single OR 3-LLM Arena Compare -> Multi-Round Refine -> Golden Template Distill.
    """
    env_loader.load_csbl_env()
    out_root = Path(args.out_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    facts_path = Path(args.facts).resolve() if args.facts else (out_root / "facts.md")
    if args.research_topic:
        print(f"[STAGE 1/4] Domain Research -> {facts_path}")
        rc = _run([
            sys.executable, str(SCRIPTS_DIR / "domain_research.py"),
            "--topic", args.research_topic, "--out", str(facts_path), "--agent", args.agent,
        ])
        if rc != 0:
            return rc
    elif not facts_path.is_file():
        raise SystemExit(f"Facts file not found: {facts_path}. Provide --facts or --research-topic.")

    agents = "claude,codex,gemini" if args.mode == "compare" else args.agent
    print(f"[STAGE 2/4] Execution Mode={args.mode} (agents={agents}) | skill={args.skill}")
    rc = _run([
        sys.executable, str(SCRIPTS_DIR / "run_3llm_compare.py"),
        "--skill", args.skill, "--kind", args.kind,
        "--brief", str(Path(args.brief).resolve()), "--facts", str(facts_path),
        "--out-dir", str(out_root), "--agents", agents, "--timeout", str(args.timeout),
    ])
    if rc != 0:
        return rc

    comp_p = out_root / "compare_summary.json"
    comp = json.loads(comp_p.read_text(encoding="utf-8")) if comp_p.exists() else {}
    winner = comp.get("winner_by_peer2") or args.agent
    winner_dir = out_root / winner
    print(f"[STAGE 2 DONE] Selected Winner: `{winner}` ({winner_dir})")

    if args.rounds > 1:
        print(f"[STAGE 3/4] Multi-Round Checklist Refinement (up to {args.rounds} rounds, target Peer-2 >= {args.target})")
        _run([
            sys.executable, str(SCRIPTS_DIR / "refine_loop.py"),
            "--kind", args.kind, "--run-dir", str(winner_dir),
            "--facts", str(facts_path), "--generator", winner,
            "--max-rounds", str(args.rounds), "--target", str(args.target),
        ])

    if args.distill or args.rounds >= 2:
        tpl_dir = out_root / "distilled_template"
        print(f"[STAGE 4/4] Distilling Golden Template -> {tpl_dir}")
        _run([
            sys.executable, str(SCRIPTS_DIR / "distill_template.py"),
            "--run-dir", str(winner_dir), "--skill", args.skill,
            "--out-dir", str(tpl_dir), "--brief", str(Path(args.brief).resolve()),
        ])
        print(f"\nNext step (optional): csbl evolve --skill {args.skill} --from-template {tpl_dir} --apply --push")

    return 0


def build_parser() -> argparse.ArgumentParser:
    env_loader.load_csbl_env()
    def_mode = os.environ.get("CSBL_DEFAULT_MODE", "single")
    def_rounds = int(os.environ.get("CSBL_DEFAULT_ROUNDS", "2"))
    def_target = float(os.environ.get("CSBL_DEFAULT_TARGET_SCORE", "95.0"))

    ap = argparse.ArgumentParser(prog="csbl", description="CSBL Cross-LLM Research & Scientific Skill Suite CLI")
    sub = ap.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check environment, fonts, rendering tools, CLIs, and .env")
    p_doc.set_defaults(func=cmd_doctor)

    p_set = sub.add_parser("setup", help="Fresh-machine onboarding setup (.env + symlinks + doctor)")
    p_set.add_argument("--yes", action="store_true", help="Non-interactive mode using defaults")
    p_set.add_argument("--dry-run", action="store_true", help="Preview symlinks without modifying home dirs")
    p_set.add_argument("--pip", action="store_true", help="Install Python requirements.txt")
    p_set.set_defaults(func=cmd_setup)

    p_lst = sub.add_parser("list", help="List all installed csbl-* skills")
    p_lst.set_defaults(func=cmd_list)

    p_res = sub.add_parser("research", help="Build verified domain fact-sheet (facts.md) before drafting")
    p_res.add_argument("--topic", required=True)
    p_res.add_argument("--out", required=True)
    p_res.add_argument("--agent", default="claude", choices=["claude", "codex", "gemini"])
    p_res.add_argument("--context", default=None)
    p_res.set_defaults(func=cmd_research)

    kinds = ["report_bundle", "proposal_figure", "deck", "interactive_html", "manuscript", "pi_document"]

    p_run = sub.add_parser("run", help="Full pipeline: (Research) -> Single/3-LLM Compare -> 2-3 Round Refine -> Distill")
    p_run.add_argument("--skill", required=True)
    p_run.add_argument("--kind", required=True, choices=kinds)
    p_run.add_argument("--brief", required=True)
    p_run.add_argument("--facts", default=None)
    p_run.add_argument("--research-topic", default=None, help="Run domain research first to generate facts.md")
    p_run.add_argument("--out-dir", required=True)
    p_run.add_argument("--mode", default=def_mode, choices=["single", "compare"])
    p_run.add_argument("--agent", default="codex", choices=["claude", "codex", "gemini"])
    p_run.add_argument("--rounds", type=int, default=def_rounds)
    p_run.add_argument("--target", type=float, default=def_target)
    p_run.add_argument("--distill", action="store_true")
    p_run.add_argument("--timeout", type=int, default=480)
    p_run.set_defaults(func=cmd_run)

    p_cmp = sub.add_parser("compare", help="Run a skill across Claude, Codex, and Gemini and compare blindly")
    p_cmp.add_argument("--skill", required=True)
    p_cmp.add_argument("--kind", required=True, choices=kinds)
    p_cmp.add_argument("--brief", required=True)
    p_cmp.add_argument("--facts", required=True)
    p_cmp.add_argument("--out-dir", required=True)
    p_cmp.add_argument("--agents", default="claude,codex,gemini")
    p_cmp.add_argument("--timeout", type=int, default=480)
    p_cmp.set_defaults(func=cmd_compare)

    p_ref = sub.add_parser("refine", help="Run 2-3 round checklist refinement on an existing run directory")
    p_ref.add_argument("--kind", required=True, choices=kinds)
    p_ref.add_argument("--run-dir", required=True)
    p_ref.add_argument("--facts", required=True)
    p_ref.add_argument("--generator", required=True, choices=["claude", "codex", "gemini"])
    p_ref.add_argument("--max-rounds", type=int, default=3)
    p_ref.add_argument("--target", type=float, default=def_target)
    p_ref.set_defaults(func=cmd_refine)

    p_ms = sub.add_parser("manuscript", help="Run 3-LLM manuscript KO->EN translation or style editing")
    p_ms.add_argument("--mode", default="translate", choices=["translate", "revise"])
    p_ms.add_argument("--input", required=True)
    p_ms.add_argument("--track", default="ML_AI", choices=["ML_AI", "Hybrid_ML_GEM", "Metabolic_Modeling", "Metabolic_Engineering", "Review"])
    p_ms.add_argument("--agents", default="claude,codex,gemini")
    p_ms.add_argument("--out-dir", required=True)
    p_ms.add_argument("--timeout", type=int, default=420)
    p_ms.set_defaults(func=cmd_manuscript)

    p_dis = sub.add_parser("distill", help="Extract reusable Golden Template from a winning deliverable")
    p_dis.add_argument("--run-dir", required=True)
    p_dis.add_argument("--skill", required=True)
    p_dis.add_argument("--out-dir", required=True)
    p_dis.add_argument("--brief", default=None)
    p_dis.set_defaults(func=cmd_distill)

    p_evo = sub.add_parser("evolve", help="Promote Golden Template into csbl_skills (+ optional GitHub push)")
    p_evo.add_argument("--skill", required=True)
    p_evo.add_argument("--from-template", required=True)
    p_evo.add_argument("--name", default=None)
    p_evo.add_argument("--note", default="")
    p_evo.add_argument("--apply", action="store_true")
    p_evo.add_argument("--push", action="store_true")
    p_evo.set_defaults(func=cmd_evolve)

    return ap


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
