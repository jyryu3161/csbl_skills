#!/usr/bin/env python3
"""distill_template — Extract a reusable Golden Template Bundle (golden_prompt.md, learned_rules.md,
winning_checklist.md, provenance.json, and reusable builder/layout assets) from a high-scoring
single or multi-round csbl_skills run.

Usage:
  python3 scripts/distill_template.py --run-dir <winner_dir> --skill <csbl-*> \
      --out-dir <template_dir> [--brief <orig_brief.md>]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
from pathlib import Path

REUSABLE_EXTS = {".py", ".css", ".json", ".svg", ".md", ".html"}
SKIP_PREFIXES = ("_", ".")
SKIP_NAMES = {"compare_summary.json", "refine_history.json", "manuscript_compare_summary.json"}
SECRET_PAT = re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{30,}|ghp_[A-Za-z0-9]{20,}|010-[0-9]{4}-[0-9]{4})")


def collect_round_evals(run_dir: Path) -> list[tuple[str, Path]]:
    rounds = sorted(run_dir.glob("_round*_eval"))
    if rounds:
        return [(p.name.replace("_", " ").strip(), p) for p in rounds]
    ev = run_dir / "_eval"
    if ev.is_dir():
        return [("round1", ev)]
    return []


def extract_lessons(eval_dirs: list[tuple[str, Path]]) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    fixes: list[str] = []
    seen_s, seen_f = set(), set()

    for rlabel, ed in eval_dirs:
        auto_p = ed / "auto.json"
        if auto_p.exists():
            auto = json.loads(auto_p.read_text(encoding="utf-8"))
            for iss in auto.get("issues", []):
                msg = f"[AUTO/{iss.get('severity', 'Med')}] {iss.get('msg', '')}".strip()
                if msg and msg not in seen_f:
                    seen_f.add(msg)
                    fixes.append(msg)
        for j in ("claude", "codex", "gemini"):
            jp = ed / f"judge_{j}.json"
            if not jp.exists():
                continue
            jd = json.loads(jp.read_text(encoding="utf-8"))
            for st in jd.get("strengths", []):
                s_clean = str(st).strip()
                if s_clean and s_clean not in seen_s:
                    seen_s.add(s_clean)
                    strengths.append(s_clean)
            for iss in jd.get("issues", []):
                if iss.get("severity") in ("High", "Med"):
                    fix_txt = f"[{rlabel}/{j.upper()}/{iss.get('severity')}] ({iss.get('where', '')}) {iss.get('msg', '')}"
                    if iss.get("fix"):
                        fix_txt += f" -> {iss['fix']}"
                    if fix_txt not in seen_f:
                        seen_f.add(fix_txt)
                        fixes.append(fix_txt)
    return strengths, fixes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True, help="Winning run directory (containing deliverables & _eval/)")
    ap.add_argument("--skill", required=True, help="csbl-* skill name")
    ap.add_argument("--out-dir", required=True, help="Destination folder for distilled_template/")
    ap.add_argument("--brief", default=None, help="Optional original brief/prompt markdown")
    args = ap.parse_args()

    run_dir = Path(args.run_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    assets_dir = out_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    eval_dirs = collect_round_evals(run_dir)
    strengths, fixes = extract_lessons(eval_dirs)

    summary_p = run_dir / "_eval" / "summary.json"
    summary = json.loads(summary_p.read_text(encoding="utf-8")) if summary_p.exists() else {}
    hist_p = run_dir / "refine_history.json"
    history = json.loads(hist_p.read_text(encoding="utf-8")) if hist_p.exists() else []

    copied_assets = []
    for p in sorted(run_dir.iterdir()):
        if not p.is_file():
            continue
        if p.name.startswith(SKIP_PREFIXES) or p.name in SKIP_NAMES:
            continue
        if p.suffix.lower() not in REUSABLE_EXTS:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if SECRET_PAT.search(txt):
            continue
        shutil.copy2(p, assets_dir / p.name)
        copied_assets.append(p.name)

    provenance = {
        "distilled_at": dt.datetime.now().isoformat(timespec="seconds"),
        "skill": args.skill,
        "generator_agent": summary.get("generator_agent", "unknown"),
        "kind": summary.get("kind", "unknown"),
        "final_auto_score": summary.get("auto_score"),
        "final_peer2_total": summary.get("total_peer"),
        "final_all3_total": summary.get("total_all3"),
        "judge_scores": summary.get("judge_scores", {}),
        "self_bias_delta": summary.get("self_bias_delta"),
        "auto_high_issues": summary.get("auto_high_issues"),
        "rounds_recorded": len(history) if history else len(eval_dirs),
        "refine_history": history,
        "copied_assets": copied_assets,
    }
    (out_dir / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")

    learned_lines = [
        f"# Distilled Learned Rules — `{args.skill}`",
        "",
        f"- Distilled: {provenance['distilled_at']} | Winner: `{provenance['generator_agent']}` | "
        f"Auto: `{provenance['final_auto_score']}/40` | Peer-2: `{provenance['final_peer2_total']}/100` | "
        f"Self-Bias Δ: `{provenance['self_bias_delta']}`",
        "",
        "## Proven Strengths to Preserve",
        *([f"- {s}" for s in strengths[:12]] or ["- Follow bundled programmatic kit and verified `facts.md`."]),
        "",
        "## Defects Caught Across Evaluation Rounds (Prevent Upfront)",
        *([f"- {f}" for f in fixes[:16]] or ["- Zero High/Med defects recorded."]),
    ]
    (out_dir / "learned_rules.md").write_text("\n".join(learned_lines) + "\n", encoding="utf-8")

    checklist_lines = [
        f"# Winning Pre-Exit Checklist — `{args.skill}`",
        "",
        "- [ ] Verify 100% numeric, unit, sample-size (`n`), and regulatory/policy fidelity against `facts.md`.",
        "- [ ] Verify zero em-dashes (`—`) and zero banned AI clichés.",
        "- [ ] Run bundled deterministic code validator (`Auto High = 0`, `auto_score >= 38/40`).",
        "- [ ] Visually inspect rendered PNG previews (desktop + mobile for HTML; every slide/page for PPTX/HWPX/SVG).",
        *[f"- [ ] Guardrail: {f}" for f in fixes[:8]],
    ]
    (out_dir / "winning_checklist.md").write_text("\n".join(checklist_lines) + "\n", encoding="utf-8")

    orig_brief = Path(args.brief).read_text(encoding="utf-8").strip() if (args.brief and Path(args.brief).is_file()) else ""
    golden_prompt = [
        f"# Golden Reusable Prompt Template — `{args.skill}`",
        "",
        "Use this battle-tested prompt template for future runs (replaces `<YOUR_TOPIC>` and `<YOUR_FACTS_PATH>`):",
        "",
        "```markdown",
        f"먼저 `skills/{args.skill}/SKILL.md` 규칙과 `docs/PREFLIGHT_PROTOCOL.md`를 준수하십시오.",
        "기준 사실표: `<YOUR_FACTS_PATH>`",
        "목표 품질 게이트: Auto High = 0, Blind 3-LLM Peer-2 >= 95.0/100.",
        "",
        "## 작업 지시 (Task Brief)",
        orig_brief or "여기에 새 주제 `<YOUR_TOPIC>`의 산출물 목표, 독자, 언어, 필수 섹션을 기입하십시오.",
        "",
        "## 사전 예방 필수 가드레일 (이전 3-LLM 라운드에서 검증된 핵심 강점 & 결함 방지)",
        *[f"- [유지] {s}" for s in strengths[:6]],
        *[f"- [방지] {f}" for f in fixes[:8]],
        "",
        "## 종료 전 필수 자가 검수",
        "- 자동 감사 스크립트(High=0) 및 PNG 시각 미리보기를 직접 확인한 뒤 최종 산출물을 제출하십시오.",
        "```",
    ]
    (out_dir / "golden_prompt.md").write_text("\n".join(golden_prompt) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "distilled",
        "out_dir": str(out_dir),
        "peer2_total": provenance["final_peer2_total"],
        "copied_assets": copied_assets,
        "n_strengths": len(strengths),
        "n_fixes": len(fixes),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
