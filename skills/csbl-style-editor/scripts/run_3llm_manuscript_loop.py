#!/usr/bin/env python3
"""run_3llm_manuscript_loop — Portable 3-LLM (Claude Code · OpenAI Codex · Antigravity/Gemini)
manuscript translation (KO->EN) and English style-alignment runner + stylometric gate + 3-LLM blind scoring.

Works identically across all 3 AI coding agents with zero platform lock-in.

Usage:
  python3 run_3llm_manuscript_loop.py --mode translate|revise \
      --input draft.md --track ML_AI --agents claude,codex,gemini --out-dir ./ms_compare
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

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import env_loader  # noqa: E402

AUDIT_SCRIPT = SKILL_DIR / "scripts" / "audit_manuscript_style.py"
EVAL_SCRIPT = SCRIPTS_DIR / "eval_benchmark.py"


def build_prompt(mode: str, track: str, src_path: Path, out_dir: Path, light_touch: bool = False, min_retention: float = 0.0) -> str:
    mode_desc = (
        "Korean -> Publication-Grade High-Impact Journal English Translation (Mode B: zero translationese, "
        "proposition-first IMRaD drafting, locked bilingual glossary, Translator Verification Table if any "
        "ambiguities exist)"
        if mode == "translate"
        else (
            f"LIGHT-TOUCH Surgical English Copyedit (R17: preserve >={int((min_retention or 0.85) * 100)}% of original author wording; "
            "fix ONLY genuine defects, word-limit overages, inanimate 's, domain-alien 'corpora', and awkward meta-definitions)"
            if light_touch
            else "CSBL style 교정 — High-Impact Journal English Style Revision (Stage 1-5: 377-paper empirical corpus cadence, "
            "zero em-dashes, zero AI diction, strict IMRaD boundaries, parenthetical Fig./Table callouts)"
        )
    )
    out_md = out_dir / "revised_manuscript.md"
    notes_md = out_dir / "editorial_notes.md"
    ret_flag = f" --orig {src_path} --min-retention {min_retention:.2f}" if (light_touch and min_retention > 0) else (f" --orig {src_path}" if mode == "revise" else "")
    light_rule = (
        f"\n8. LIGHT-TOUCH AUTHOR-VOICE PRESERVATION (R17): Preserve >={int(min_retention * 100)}% of the original author prose verbatim. "
        "NEVER paraphrase already-idiomatic sentences; apply pinpoint surgical fixes ONLY where actual defects or word-limit overages exist."
        if light_touch
        else ""
    )
    return f"""You are executing CSBL style 교정 (`csbl-style-editor`, Track Changes author `CSBL Style Editor`) identically across Claude, Codex, and Gemini.

First read these bundled references inside `{SKILL_DIR}`:
- `{SKILL_DIR}/SKILL.md`
- `{SKILL_DIR}/references/corpus_style_profile.md`
- `{SKILL_DIR}/references/title_and_abstract_guide.md`
- `{SKILL_DIR}/references/section_patterns_and_moves.md`
- `{SKILL_DIR}/references/verb_and_syntax_lexicon.md`
{"- `" + str(SKILL_DIR) + "/references/korean_to_english_translation_guide.md`" if mode == "translate" else ""}

Task Mode: {mode_desc}
Target Genre Track: {track}
Input Draft (READ-ONLY): `{src_path}`
Output Files (MUST write inside `{out_dir}`):
1. `{out_md}` — Complete, publication-ready English manuscript matching all sections of the input draft (preserving EVERY exact number, sample size n, P-value, citation, equation, and scientific hedge).
2. `{notes_md}` — Concise bilingual terminology glossary (for KO->EN), **3–5 ranked Title proposals grounded in live similar published papers** (run `python3 {SKILL_DIR}/scripts/benchmark_title_abstract.py --manuscript {src_path} --track {track} --out-dir {out_dir}` first), Title–Abstract alignment check, before/after stylometric metrics, structural fixes made, and any Translator Verification items.

NON-NEGOTIABLE GATES (self-audit BEFORE finishing):
1. ZERO em-dashes (`—`). Use en-dashes (`–`) ONLY for numeric ranges and compound modifiers.
2. ZERO inanimate possessives (`'s` / `’s` such as `compound's`, `model's`, `endpoint's` -> always write `the X of Y`; keep `'s` solely for named eponyms such as `Student's t-test` and `manufacturer's`).
3. ZERO telegraphic/clipped compression slips (`~15%` -> `approximately 15%`, prose `>3,000` -> `more than 3,000`, `(0.37 rat; 0.39 mouse)` -> `(0.37 in rats and 0.39 in mice)`, `[ACR]` inside parens, dropped articles before singular `from-scratch ...`, casual `, so ` splices).
4. ZERO banned AI or informal diction (`attained`, `surpassed`, `lowered`, `benchmarked`, `conferred`, `underscored`, `precluded`, `amortizing`, `indispensable`, `albeit`, `Critically,`, `Nevertheless,`, `delve`, `tapestry`, `paramount`, `holistic`, `leveraging`, `trailed`, `trailing`, `pinpoint`, `roughly`, prose `versus`), ZERO domain-alien NLP jargon (`auxiliary corpora` -> `auxiliary datasets`), and ZERO pedantic Introduction meta-definitions (`Throughout this study, "X" denotes ...`).
5. Parenthetical callouts (`(Fig. 1)`, `(Table 1)`) — NEVER `Fig. 1 shows...` or `Table 1 demonstrates...`.
6. Strict ALL-8-SECTION IMRaD role separation & ZERO copy-paste (`R19`): NEVER copy or near-copy sentences across ANY section pair (`Abstract <-> Body`, `Conclusion <-> Intro/Results/Discussion`, `Discussion <-> Intro/Results`, `Methods <-> Results`, `Figure Legends/Table Captions <-> Results/Discussion`). Follow the exact standardized blueprints in `references/section_patterns_and_moves.md` for ALL 8 sections: Abstract (S1–S8 executive synthesis; 0 citations, 0 Fig/Table callouts, 0 Methods minutiae), Introduction (P1–P(N-1) funnel + strictly ONE final `Here, we...` design paragraph; 0 leaked results), Materials & Methods (M1–M5 impersonal past passive; 0% `we/our/us`, 0 result/ablation leaks, 0 Discussion speculation), Results (4-move quantitative evidence; parenthetical callouts only, 0 Methods dumps, 0 Discussion overflow), Discussion (D1–D5 causal interpretation + literature + limitations/remedies; 0 raw `±` table dumps, 0 pre-Conclusion mini-summaries), Conclusion (C1–C5 conceptual synthesis ~95–150w; 0 Fig/Table callouts, 0 decimal metric laundry lists), Figure Legends (F1–F4 self-contained key; 0% `we/our/us`, 0 Discussion overflow), and Table Captions (T1–T3 terse title + compact footnotes; 0% `we/our/us`, 0 Discussion overflow).
7. Run `python3 {AUDIT_SCRIPT} {out_md}{ret_flag} --strict` and fix EVERY single hard error and warning before exiting! Never edit prose manually after the final audit without re-running `--strict`.{light_rule}
"""


def run_agent(agent: str, prompt: str, out_dir: Path, src_dir: Path, timeout: int) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    add_dirs = ["--add-dir", str(REPO_ROOT), "--add-dir", str(out_dir.parent), "--add-dir", str(src_dir)]
    try:
        if agent == "claude":
            model = os.environ.get("CSBL_CLAUDE_MODEL", "sonnet")
            cmd = ["claude", "-p", "--model", model, "--dangerously-skip-permissions", *add_dirs, "--output-format", "text"]
            r = subprocess.run(cmd, input=prompt, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "codex":
            cmd = ["codex", "exec", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox",
                   "--ephemeral", "-C", str(out_dir), "-o", str(out_dir / "_codex_last.txt"), "-"]
            r = subprocess.run(cmd, input=prompt, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        elif agent == "gemini":
            cli = env_loader.find_gemini_cli() or "agy"
            model = os.environ.get("CSBL_GEMINI_GEN_MODEL", "gemini-4-neon-high")
            if os.path.basename(cli) == "agy":
                cmd = [cli, "--model", model, "--dangerously-skip-permissions", "--disable-slash-commands",
                       "--output-format", "text", *add_dirs, "-p", prompt]
            else:
                cmd = [cli, "-p", prompt]
            r = subprocess.run(cmd, cwd=str(out_dir), text=True, capture_output=True, timeout=timeout, check=False)
        else:
            raise ValueError(agent)
        dt = round(time.time() - t0, 1)
        (out_dir / f"_gen_{agent}.stdout.log").write_text(r.stdout or "", encoding="utf-8")
        (out_dir / f"_gen_{agent}.stderr.log").write_text(r.stderr or "", encoding="utf-8")
        return {"agent": agent, "returncode": r.returncode, "seconds": dt}
    except subprocess.TimeoutExpired:
        dt = round(time.time() - t0, 1)
        (out_dir / f"_gen_{agent}.stderr.log").write_text(f"Timeout after {timeout}s", encoding="utf-8")
        return {"agent": agent, "returncode": 124, "seconds": dt, "timed_out": True}


def main():
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["translate", "revise"], default="translate")
    ap.add_argument("--input", required=True, help="Source Korean or English manuscript (.md/.txt/.docx)")
    ap.add_argument("--track", default="ML_AI", choices=["ML_AI", "Hybrid_ML_GEM", "Metabolic_Modeling", "Metabolic_Engineering", "Review"])
    ap.add_argument("--agents", default="claude,codex,gemini")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--light-touch", action="store_true", help="Enable surgical minimal-edit mode for already-clean English drafts (R17)")
    ap.add_argument("--min-retention", type=float, default=None, help="Hard word-retention floor (defaults to 0.85 when --light-touch is set)")
    ap.add_argument("--timeout", type=int, default=420)
    args = ap.parse_args()

    min_ret = args.min_retention if args.min_retention is not None else (0.85 if args.light_touch else 0.0)

    src = Path(args.input).resolve()
    out_root = Path(args.out_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    agents = [a.strip() for a in args.agents.split(",") if a.strip()]
    blind = {"claude": "MS-BLIND-A", "codex": "MS-BLIND-B", "gemini": "MS-BLIND-C"}

    gen_meta = {}
    with cf.ThreadPoolExecutor(max_workers=len(agents)) as ex:
        futs = {}
        for ag in agents:
            od = out_root / ag
            p = build_prompt(args.mode, args.track, src, od, light_touch=args.light_touch, min_retention=min_ret)
            futs[ex.submit(run_agent, ag, p, od, src.parent, args.timeout)] = ag
        for f in cf.as_completed(futs):
            ag = futs[f]
            gen_meta[ag] = f.result()
            print(f"[MS-GEN] {ag}: rc={gen_meta[ag]['returncode']} ({gen_meta[ag]['seconds']}s)", flush=True)

    results = []
    def _eval(ag):
        od = out_root / ag
        subprocess.run([
            sys.executable, str(EVAL_SCRIPT),
            "--kind", "manuscript", "--run-dir", str(od),
            "--facts", str(src), "--generator", ag,
            "--candidate-label", blind.get(ag, ag.upper()),
            "--judges", "claude,codex,gemini",
        ], check=False)
        sp = od / "_eval" / "summary.json"
        data = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {"error": "eval failed", "generator_agent": ag}
        data["gen_meta"] = gen_meta[ag]
        return data

    with cf.ThreadPoolExecutor(max_workers=len(agents)) as ex:
        for res in ex.map(_eval, agents):
            results.append(res)

    results.sort(key=lambda r: r.get("total_peer") or 0, reverse=True)
    report = {
        "mode": args.mode,
        "track": args.track,
        "input": str(src),
        "winner_by_peer2": results[0].get("generator_agent") if results else None,
        "results": results,
    }
    (out_root / "manuscript_compare_summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
