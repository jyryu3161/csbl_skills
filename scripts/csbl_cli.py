#!/usr/bin/env python3
"""csbl_cli — Commercial-grade unified CLI (`csbl` v2.8) for csbl_skills.

Commands:
  csbl doctor            Verify Python packages, rendering tools, Korean fonts, CLIs, manifests, and .env
  csbl setup             One-command fresh-machine setup (.env + 3-tool symlinks + doctor)
  csbl verify            Verify all plugin manifests (Claude/Codex/Antigravity), frontmatters, versions & proof tests
  csbl sync              Cross-project skill sync: symlink audit, PII/leak guard, --lesson patcher, --pull & --push
  csbl correct           pstack /correct engine: mine recurring mistakes, audit RULE_ENFORCEMENT_TABLE, record & scaffold rules
  csbl list              List all installed csbl-* skills with invocation mode & description
  csbl research          Compile a verified domain evidence fact-sheet (facts.md) before drafting
  csbl guard             Run zero-LLM deterministic EN+KO mechanical pre-guard (verbs, redundancy, structure, --parity)
  csbl ref-check         Verify real existence & metadata fidelity of references (Crossref, PubMed, OpenAlex, DataCite, arXiv)
  csbl image             Generate scientific illustrations via Gemini Nano Banana 3+ (default: pro/flash) or OpenAI GPT Image 2.6+
  csbl template-check    Render & audit structural + side-by-side visual fidelity against a reference report template
  csbl run               End-to-end pipeline: (Research) -> Single/3-LLM Compare (--resume) -> Goldfish Refine -> Distill
  csbl compare           Run a skill identically across Claude, Codex, and Gemini and pick Peer-2 winner
  csbl benchmark-efforts Benchmark Model x Reasoning Effort (low/medium/high/xhigh) speed vs Peer-2 quality
  csbl refine            Run EGM Goldfish Triage + monotonic rollback refinement loop until Peer-2 >= target
  csbl fork              Fork an existing run (`events.jsonl` + deliverables) into a "What-If" branch
  csbl manuscript|style  Run CSBL style 교정 (3-LLM KO->EN translation or English manuscript editing + strict audit)
  csbl title-bench       Survey live similar published papers (OpenAlex+EuropePMC) & audit Title/Abstract alignment
  csbl distill           Extract reusable Golden Template (golden_prompt.md + learned_rules.md + assets)
  csbl evolve            Fold a validated Golden Template back into csbl_skills (+ optional GitHub commit & push)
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
import run_log  # noqa: E402


def _run(cmd: list[str]) -> int:
    return subprocess.run(cmd, check=False).returncode


def cmd_doctor(_args) -> int:
    return _run([sys.executable, str(SCRIPTS_DIR / "doctor.py")])


def cmd_verify(args) -> int:
    cmd = [sys.executable, str(SCRIPTS_DIR / "verify_manifests.py")]
    if args.strict:
        cmd.append("--strict")
    return _run(cmd)


def cmd_guard(args) -> int:
    if args.parity:
        cmd = [sys.executable, str(SCRIPTS_DIR / "ko_report_guard.py"), args.target, "--parity", args.parity]
        if args.apply:
            cmd.append("--apply")
        if args.json:
            cmd.append("--json")
        return _run(cmd)
    cmd = [sys.executable, str(SCRIPTS_DIR / "mechanical_guard.py"), args.target]
    if args.apply:
        cmd.append("--apply")
    if args.json:
        cmd.append("--json")
    return _run(cmd)


def cmd_correct(args) -> int:
    cmd = [sys.executable, str(SCRIPTS_DIR / "correct_engine.py"), args.subcmd]
    if args.subcmd == "audit":
        if args.table:
            cmd += ["--table", args.table]
        if args.json:
            cmd.append("--json")
    elif args.subcmd == "mine":
        cmd += ["--repo", args.repo, "--limit", str(args.limit)]
        if args.json:
            cmd.append("--json")
    elif args.subcmd == "record":
        cmd += ["--mistake", args.mistake, "--tier", str(args.tier), "--enforcer", args.enforcer, "--proof", args.proof, "--recurrences", str(args.recurrences), "--exception", args.exception]
        if args.rule_id:
            cmd += ["--id", args.rule_id]
        if args.verify_proof:
            cmd.append("--verify-proof")
    elif args.subcmd == "scaffold":
        cmd += ["--rule-id", args.rule_id, "--target", args.target, "--mistake", args.mistake, "--fix", args.fix]
    return _run(cmd)


def cmd_ref_check(args) -> int:
    cmd = [sys.executable, str(SCRIPTS_DIR / "verify_references.py"), args.target, "--workers", str(args.workers), "--timeout", str(args.timeout)]
    if args.bib:
        cmd += ["--bib", args.bib]
    if args.check_urls:
        cmd.append("--check-urls")
    if args.offline:
        cmd.append("--offline")
    if args.strict:
        cmd.append("--strict")
    if args.cache:
        cmd += ["--cache", args.cache]
    if args.report_md:
        cmd += ["--report-md", args.report_md]
    if args.json:
        cmd.append("--json")
    return _run(cmd)


def cmd_image(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "image_asset_gen.py"),
        "--provider", args.provider,
        "--aspect-ratio", args.aspect_ratio,
        "--image-size", args.image_size,
        "--size", args.size,
        "--output-format", args.output_format,
    ]
    if args.list_models:
        cmd.append("--list-models")
    if args.prompt:
        cmd += ["--prompt", args.prompt]
    if args.out:
        cmd += ["--out", args.out]
    if args.model:
        cmd += ["--model", args.model]
    if args.tier:
        cmd += ["--tier", args.tier]
    if args.quality:
        cmd += ["--quality", args.quality]
    if args.complexity:
        cmd += ["--complexity", args.complexity]
    if args.raw_prompt:
        cmd.append("--raw-prompt")
    if args.transparent:
        cmd.append("--transparent")
    if args.opaque:
        cmd.append("--opaque")
    if args.allow_legacy:
        cmd.append("--allow-legacy")
    return _run(cmd)


def cmd_template_check(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "template_fidelity.py"),
        "--template", args.template,
        "--output", args.output,
        "--render-dir", args.render_dir,
        "--dpi", str(args.dpi),
    ]
    if args.strict:
        cmd.append("--strict")
    if args.json:
        cmd.append("--json")
    return _run(cmd)


def cmd_fork(args) -> int:
    res = run_log.fork_run(args.from_dir, args.out_dir, label=args.label)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_setup(args) -> int:
    env_p = REPO_ROOT / ".env"
    ex_p = REPO_ROOT / ".env.example"
    if not env_p.exists() and ex_p.exists():
        shutil.copy2(ex_p, env_p)
        print(f"Created {env_p} from .env.example")

    if not args.yes and sys.stdin.isatty():
        print("\n=== CSBL Skills Interactive Onboarding Setup (v2.3) ===")
        mode = input("Default execution mode [single/compare] (default: single): ").strip() or "single"
        rounds = input("Default refinement rounds [1/2/3] (default: 2): ").strip() or "2"
        target = input("Default Peer-2 target score [90/93/95] (default: 95.0): ").strip() or "95.0"
        gemini_k = input("Optional GEMINI_API_KEY for Nano Banana 3 CLI (press Enter to skip): ").strip()
        openai_k = input("Optional OPENAI_API_KEY fallback (press Enter to skip): ").strip()
        txt = env_p.read_text(encoding="utf-8")
        txt = re.sub(r"^CSBL_DEFAULT_MODE=.*$", f"CSBL_DEFAULT_MODE={mode}", txt, flags=re.M)
        txt = re.sub(r"^CSBL_DEFAULT_ROUNDS=.*$", f"CSBL_DEFAULT_ROUNDS={rounds}", txt, flags=re.M)
        txt = re.sub(r"^CSBL_DEFAULT_TARGET_SCORE=.*$", f"CSBL_DEFAULT_TARGET_SCORE={target}", txt, flags=re.M)
        if gemini_k:
            txt = re.sub(r"^GEMINI_API_KEY=.*$", f"GEMINI_API_KEY={gemini_k}", txt, flags=re.M)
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
        mode = "[manual]" if meta.get("disable-model-invocation") else "[auto]  "
        desc = re.sub(r"\s+", " ", str(meta.get("description", ""))).strip()
        print(f"  {d.name:34s} {ver:5s} {mode} {desc[:70]}")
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
    if args.effort:
        cmd += ["--effort", args.effort]
    if args.resume:
        cmd.append("--resume")
    return _run(cmd)


def cmd_refine(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "refine_loop.py"),
        "--kind", args.kind, "--run-dir", args.run_dir,
        "--facts", args.facts, "--generator", args.generator,
        "--max-rounds", str(args.max_rounds), "--target", str(args.target),
    ]
    if args.no_triage:
        cmd.append("--no-triage")
    return _run(cmd)


def cmd_manuscript(args) -> int:
    script = REPO_ROOT / "skills" / "csbl-style-editor" / "scripts" / "run_3llm_manuscript_loop.py"
    cmd = [
        sys.executable, str(script),
        "--mode", args.mode, "--input", args.input,
        "--track", args.track, "--agents", args.agents,
        "--out-dir", args.out_dir, "--timeout", str(args.timeout),
    ]
    return _run(cmd)


def cmd_title_bench(args) -> int:
    script = REPO_ROOT / "skills" / "csbl-style-editor" / "scripts" / "benchmark_title_abstract.py"
    cmd = [sys.executable, str(script), "--track", args.track, "--years", str(args.years), "--limit", str(args.limit)]
    if args.manuscript:
        cmd += ["--manuscript", args.manuscript]
    if args.title:
        cmd += ["--title", args.title]
    if args.abstract:
        cmd += ["--abstract", args.abstract]
    if args.query:
        cmd += ["--query", args.query]
    if args.journal:
        cmd += ["--journal", args.journal]
    if args.out_dir:
        cmd += ["--out-dir", args.out_dir]
    if args.offline:
        cmd.append("--offline")
    if args.strict:
        cmd.append("--strict")
    return _run(cmd)


def cmd_distill(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "distill_template.py"),
        "--run-dir", args.run_dir, "--skill", args.skill, "--out-dir", args.out_dir,
    ]
    if args.brief:
        cmd += ["--brief", args.brief]
    return _run(cmd)


def cmd_benchmark_efforts(args) -> int:
    cmd = [
        sys.executable, str(SCRIPTS_DIR / "benchmark_efforts.py"),
        "--skill", args.skill, "--kind", args.kind,
        "--brief", args.brief, "--facts", args.facts,
        "--out-dir", args.out_dir, "--agents", args.agents,
        "--efforts", args.efforts, "--workers", str(args.workers), "--timeout", str(args.timeout),
    ]
    if args.apply_guard:
        cmd.append("--apply-guard")
    if args.eval_only:
        cmd.append("--eval-only")
    return _run(cmd)


def cmd_sync(args) -> int:
    cmd = [sys.executable, str(SCRIPTS_DIR / "sync_skills.py")]
    if args.pull:
        cmd.append("--pull")
    if args.relink:
        cmd.append("--relink")
    if args.skill:
        cmd += ["--skill", args.skill]
    if args.lesson:
        cmd += ["--lesson", args.lesson]
    if args.fix:
        cmd += ["--fix", args.fix]
    if args.scope != "skill":
        cmd += ["--scope", args.scope]
    if args.context:
        cmd += ["--context", args.context]
    if args.push:
        cmd.append("--push")
    if args.message:
        cmd += ["-m", args.message]
    if args.no_rebase:
        cmd.append("--no-rebase")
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
    print(f"[STAGE 2/4] Execution Mode={args.mode} (agents={agents}, resume={args.resume}) | skill={args.skill}")
    cmp_cmd = [
        sys.executable, str(SCRIPTS_DIR / "run_3llm_compare.py"),
        "--skill", args.skill, "--kind", args.kind,
        "--brief", str(Path(args.brief).resolve()), "--facts", str(facts_path),
        "--out-dir", str(out_root), "--agents", agents, "--timeout", str(args.timeout),
    ]
    if args.resume:
        cmp_cmd.append("--resume")
    rc = _run(cmp_cmd)
    if rc != 0:
        return rc

    comp_p = out_root / "compare_summary.json"
    comp = json.loads(comp_p.read_text(encoding="utf-8")) if comp_p.exists() else {}
    winner = comp.get("winner_by_peer2") or args.agent
    winner_dir = out_root / winner
    print(f"[STAGE 2 DONE] Selected Winner: `{winner}` ({winner_dir})")

    if args.rounds > 1:
        print(f"[STAGE 3/4] EGM Goldfish Triage + Monotonic Refinement (up to {args.rounds} rounds, target Peer-2 >= {args.target})")
        ref_cmd = [
            sys.executable, str(SCRIPTS_DIR / "refine_loop.py"),
            "--kind", args.kind, "--run-dir", str(winner_dir),
            "--facts", str(facts_path), "--generator", winner,
            "--max-rounds", str(args.rounds), "--target", str(args.target),
        ]
        if args.no_triage:
            ref_cmd.append("--no-triage")
        _run(ref_cmd)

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

    ap = argparse.ArgumentParser(prog="csbl", description="CSBL Cross-LLM Research & Scientific Skill Suite CLI (v2.8)")
    sub = ap.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check environment, fonts, rendering tools, CLIs, and .env").set_defaults(func=cmd_doctor)

    p_ver = sub.add_parser("verify", help="Verify plugin manifests, SKILL.md frontmatters, versions & context load")
    p_ver.add_argument("--strict", action="store_true")
    p_ver.set_defaults(func=cmd_verify)

    p_syn = sub.add_parser("sync", help="Cross-project skill sync: symlink audit, leak guard, --lesson patcher, --pull & --push")
    p_syn.add_argument("--pull", action="store_true", help="Pull latest from GitHub & refresh 3-tool symlinks")
    p_syn.add_argument("--relink", action="store_true", help="Repair/create symlinks across Claude, Codex, Antigravity")
    p_syn.add_argument("--skill", default="", help="Target csbl-* skill for --lesson")
    p_syn.add_argument("--lesson", default="", help="Generalized pitfall/issue learned in another project session")
    p_syn.add_argument("--fix", default="", help="Concrete prevention/fix paired with --lesson")
    p_syn.add_argument("--scope", default="skill", choices=["skill", "ledger"])
    p_syn.add_argument("--context", default="", help="Optional sanitized domain tag")
    p_syn.add_argument("--push", action="store_true", help="Verify, leak-check, rebase, commit & push to GitHub")
    p_syn.add_argument("-m", "--message", default="", help="Custom git commit message")
    p_syn.add_argument("--no-rebase", action="store_true")
    p_syn.set_defaults(func=cmd_sync)

    p_cor = sub.add_parser("correct", help="pstack /correct engine: mine recurring mistakes, audit rules, record & scaffold checks")
    c_sub = p_cor.add_subparsers(dest="subcmd", required=True)
    pc_aud = c_sub.add_parser("audit", help="Verify RULE_ENFORCEMENT_TABLE.md & expired exceptions")
    pc_aud.add_argument("--table", default="")
    pc_aud.add_argument("--json", action="store_true")
    pc_aud.set_defaults(func=cmd_correct)

    pc_min = c_sub.add_parser("mine", help="Mine git history & LEARNED_RULES.md for repeated mistake classes")
    pc_min.add_argument("--repo", default=str(REPO_ROOT))
    pc_min.add_argument("--limit", type=int, default=60)
    pc_min.add_argument("--json", action="store_true")
    pc_min.set_defaults(func=cmd_correct)

    pc_rec = c_sub.add_parser("record", help="Record or update a rule in RULE_ENFORCEMENT_TABLE.md")
    pc_rec.add_argument("--id", dest="rule_id", default="")
    pc_rec.add_argument("--mistake", required=True)
    pc_rec.add_argument("--tier", type=int, required=True, choices=[1, 2, 3, 4, 5])
    pc_rec.add_argument("--enforcer", default="None")
    pc_rec.add_argument("--proof", default="None")
    pc_rec.add_argument("--recurrences", type=int, default=1)
    pc_rec.add_argument("--exception", default="None")
    pc_rec.add_argument("--verify-proof", action="store_true")
    pc_rec.set_defaults(func=cmd_correct)

    pc_scf = c_sub.add_parser("scaffold", help="Generate lint + regression proof test scaffold")
    pc_scf.add_argument("--rule-id", required=True)
    pc_scf.add_argument("--target", default="ko_guard", choices=["ko_guard", "ref_check", "fig_audit", "manuscript", "manifest"])
    pc_scf.add_argument("--mistake", required=True)
    pc_scf.add_argument("--fix", required=True)
    pc_scf.set_defaults(func=cmd_correct)

    p_grd = sub.add_parser("guard", help="Run zero-LLM deterministic EN+KO mechanical pre-guard on text/HTML/SVG files")
    p_grd.add_argument("target", help="File or run directory")
    p_grd.add_argument("--apply", action="store_true", help="Apply safe deterministic fixes in-place")
    p_grd.add_argument("--parity", default="", help="Optional paired KO/EN file to verify number & structure parity")
    p_grd.add_argument("--json", action="store_true")
    p_grd.set_defaults(func=cmd_guard)

    p_refc = sub.add_parser("ref-check", help="Verify real existence & metadata fidelity of references (Crossref, PubMed, OpenAlex, DataCite, arXiv)")
    p_refc.add_argument("target", help="Document (.md/.bib/.tex/.html/.docx/.hwpx/.pptx) or directory")
    p_refc.add_argument("--bib", default="", help="Optional companion .bib file")
    p_refc.add_argument("--check-urls", action="store_true", help="Also verify HTTP reachability of non-DOI URLs")
    p_refc.add_argument("--offline", action="store_true", help="Run static/format/placeholder/citation-orphan checks only")
    p_refc.add_argument("--strict", action="store_true", help="Fail on unresolved reference placeholders & unlinked regulatory refs")
    p_refc.add_argument("--cache", default="", help="Optional JSON cache path for API responses")
    p_refc.add_argument("--report-md", default="", help="Write Markdown verification report to this path")
    p_refc.add_argument("--workers", type=int, default=4)
    p_refc.add_argument("--timeout", type=float, default=12.0)
    p_refc.add_argument("--json", action="store_true")
    p_refc.set_defaults(func=cmd_ref_check)

    p_img = sub.add_parser("image", help="Generate biomedical illustrations via Gemini Nano Banana 3+ (default) or OpenAI GPT Image 2.6+")
    p_img.add_argument("--provider", choices=["auto", "gemini", "openai"], default="auto")
    p_img.add_argument("--model", default=None, help="Override image model (default: GEMINI_IMAGE_MODEL=auto -> Nano Banana 3+)")
    p_img.add_argument("--tier", choices=["pro", "flash", "sunburst", "flare"], default=None, help="Gemini: `pro` (gemini-nano-banana-3, default) / `flash`; OpenAI: `sunburst` / `flare`")
    p_img.add_argument("--aspect-ratio", default="4:3", help="Gemini aspect ratio (default: 4:3)")
    p_img.add_argument("--image-size", choices=["1K", "2K", "4K", "8K"], default="2K", help="Gemini Nano Banana 3 resolution (default: 2K)")
    p_img.add_argument("--quality", choices=["", "auto", "low", "medium", "high"], default="")
    p_img.add_argument("--complexity", choices=["", "low", "medium", "high"], default="")
    p_img.add_argument("--output-format", choices=["png", "svg", "webp", "jpeg", "gif"], default="png")
    p_img.add_argument("--prompt", default="")
    p_img.add_argument("--raw-prompt", action="store_true")
    p_img.add_argument("--out", default="")
    p_img.add_argument("--size", default="1024x1024")
    p_img.add_argument("--transparent", action="store_true")
    p_img.add_argument("--opaque", action="store_true")
    p_img.add_argument("--allow-legacy", action="store_true")
    p_img.add_argument("--list-models", action="store_true", help="Print resolved latest Gemini Nano Banana 3+ and OpenAI GPT Image models")
    p_img.set_defaults(func=cmd_image)

    p_tpl = sub.add_parser("template-check", help="Render & audit structural + side-by-side visual fidelity against a reference template")
    p_tpl.add_argument("--template", required=True, help="Reference template file (.hwpx/.docx/.pptx/.html/.pdf)")
    p_tpl.add_argument("--output", required=True, help="Generated report/deck file")
    p_tpl.add_argument("--render-dir", default="./_template_qa", help="Output folder for rendered pages & side-by-side comparison PNGs")
    p_tpl.add_argument("--dpi", type=int, default=130)
    p_tpl.add_argument("--strict", action="store_true")
    p_tpl.add_argument("--json", action="store_true")
    p_tpl.set_defaults(func=cmd_template_check)

    p_frk = sub.add_parser("fork", help="Fork an existing run into an isolated What-If branch")
    p_frk.add_argument("--from-dir", required=True)
    p_frk.add_argument("--out-dir", required=True)
    p_frk.add_argument("--label", default="what_if")
    p_frk.set_defaults(func=cmd_fork)

    p_set = sub.add_parser("setup", help="Fresh-machine onboarding setup (.env + symlinks + doctor)")
    p_set.add_argument("--yes", action="store_true")
    p_set.add_argument("--dry-run", action="store_true")
    p_set.add_argument("--pip", action="store_true")
    p_set.set_defaults(func=cmd_setup)

    sub.add_parser("list", help="List all installed csbl-* skills").set_defaults(func=cmd_list)

    p_res = sub.add_parser("research", help="Build verified domain fact-sheet (facts.md) before drafting")
    p_res.add_argument("--topic", required=True)
    p_res.add_argument("--out", required=True)
    p_res.add_argument("--agent", default="claude", choices=["claude", "codex", "gemini"])
    p_res.add_argument("--context", default=None)
    p_res.set_defaults(func=cmd_research)

    kinds = ["report_bundle", "gov_bundle", "proposal_figure", "deck", "interactive_html", "manuscript", "pi_document"]

    p_run = sub.add_parser("run", help="Full pipeline: (Research) -> Single/3-LLM Compare -> Goldfish Refine -> Distill")
    p_run.add_argument("--skill", required=True)
    p_run.add_argument("--kind", required=True, choices=kinds)
    p_run.add_argument("--brief", required=True)
    p_run.add_argument("--facts", default=None)
    p_run.add_argument("--research-topic", default=None)
    p_run.add_argument("--out-dir", required=True)
    p_run.add_argument("--mode", default=def_mode, choices=["single", "compare"])
    p_run.add_argument("--agent", default="codex", choices=["claude", "codex", "gemini"])
    p_run.add_argument("--rounds", type=int, default=def_rounds)
    p_run.add_argument("--target", type=float, default=def_target)
    p_run.add_argument("--resume", action="store_true")
    p_run.add_argument("--no-triage", action="store_true")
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
    p_cmp.add_argument("--effort", default=None, choices=["low", "medium", "high", "xhigh"])
    p_cmp.add_argument("--resume", action="store_true")
    p_cmp.add_argument("--timeout", type=int, default=480)
    p_cmp.set_defaults(func=cmd_compare)

    p_be = sub.add_parser("benchmark-efforts", help="Benchmark Model x Reasoning Effort (low/medium/high/xhigh) speed vs Peer-2 quality")
    p_be.add_argument("--skill", required=True)
    p_be.add_argument("--kind", required=True, choices=kinds)
    p_be.add_argument("--brief", required=True)
    p_be.add_argument("--facts", required=True)
    p_be.add_argument("--out-dir", required=True)
    p_be.add_argument("--agents", default="claude,codex,gemini")
    p_be.add_argument("--efforts", default="low,medium,high,xhigh")
    p_be.add_argument("--apply-guard", action="store_true")
    p_be.add_argument("--eval-only", action="store_true")
    p_be.add_argument("--workers", type=int, default=6)
    p_be.add_argument("--timeout", type=int, default=420)
    p_be.set_defaults(func=cmd_benchmark_efforts)

    p_ref = sub.add_parser("refine", help="Run Goldfish Triage + monotonic rollback refinement on an existing run")
    p_ref.add_argument("--kind", required=True, choices=kinds)
    p_ref.add_argument("--run-dir", required=True)
    p_ref.add_argument("--facts", required=True)
    p_ref.add_argument("--generator", required=True, choices=["claude", "codex", "gemini"])
    p_ref.add_argument("--max-rounds", type=int, default=3)
    p_ref.add_argument("--target", type=float, default=def_target)
    p_ref.add_argument("--no-triage", action="store_true")
    p_ref.set_defaults(func=cmd_refine)

    p_ms = sub.add_parser("manuscript", aliases=["style"], help="Run CSBL style 교정 (3-LLM KO->EN translation or English manuscript editing)")
    p_ms.add_argument("--mode", default="translate", choices=["translate", "revise"])
    p_ms.add_argument("--input", required=True)
    p_ms.add_argument("--track", default="ML_AI", choices=["ML_AI", "Hybrid_ML_GEM", "Metabolic_Modeling", "Metabolic_Engineering", "Review"])
    p_ms.add_argument("--agents", default="claude,codex,gemini")
    p_ms.add_argument("--out-dir", required=True)
    p_ms.add_argument("--timeout", type=int, default=420)
    p_ms.set_defaults(func=cmd_manuscript)

    p_tb = sub.add_parser("title-bench", help="Survey similar published papers (OpenAlex/Europe PMC) & audit Title/Abstract")
    p_tb.add_argument("--manuscript", default="", help="Draft manuscript path (.docx, .md, .txt)")
    p_tb.add_argument("--title", default="", help="Draft title (overrides extracted title)")
    p_tb.add_argument("--abstract", default="", help="Draft abstract text or file path")
    p_tb.add_argument("--query", default="", help="Custom search query (auto-derived if omitted)")
    p_tb.add_argument("--journal", default="", help="Target journal name (e.g. 'Briefings in Bioinformatics')")
    p_tb.add_argument("--track", default="ML_AI", choices=["ML_AI", "Hybrid_ML_GEM", "Metabolic_Modeling", "Metabolic_Engineering", "Review"])
    p_tb.add_argument("--years", type=int, default=7)
    p_tb.add_argument("--limit", type=int, default=15)
    p_tb.add_argument("--out-dir", default="")
    p_tb.add_argument("--offline", action="store_true")
    p_tb.add_argument("--strict", action="store_true")
    p_tb.set_defaults(func=cmd_title_bench)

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
