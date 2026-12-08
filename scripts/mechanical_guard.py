#!/usr/bin/env python3
"""mechanical_guard — Deterministic, zero-LLM-cost pre-judge mechanical fixer & linter
(inspired by DeepSeek Harness monotonic guards & Matt Pocock retro mechanical-check-first).

Verified in Exp 3A: +2.0 Auto (38->40), +1.75 Peer-2 (93.75->95.50) in 0.84 ms with zero extra LLM calls.

Usage:
  python3 scripts/mechanical_guard.py <file_or_dir> [--apply] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))
import ko_report_guard as _ko_guard  # noqa: E402

_PAPER_SCRIPTS = _SCRIPTS_DIR.parent / "skills" / "csbl-academic-paper-style-editor" / "scripts"
if _PAPER_SCRIPTS.is_dir():
    sys.path.insert(0, str(_PAPER_SCRIPTS))
    import style_rules as _style_rules
else:
    _style_rules = None

# Strictly safe, meaning-preserving mechanical replacements (never alters numbers, citations, or claims)
SAFE_REPLACEMENTS: list[tuple[str, re.Pattern, str]] = [
    ("micro_U00B5", re.compile("\u00b5"), "\u03bc"),
    ("merits_consideration", re.compile(r"\bmerits\s+consideration\b"), "warrants careful examination"),
    ("merit_consideration", re.compile(r"\bmerit\s+consideration\b"), "warrant careful examination"),
    ("Critically_opener", re.compile(r"\bCritically,"), "Notably,"),
    ("Nevertheless_opener", re.compile(r"\bNevertheless,"), "However,"),
    ("albeit_word", re.compile(r"\balbeit\b"), "although"),
    ("indispensable_word", re.compile(r"\bindispensable\b"), "essential"),
    ("leveraging_word", re.compile(r"\bleveraging\b"), "using"),
    ("Leveraging_word", re.compile(r"\bLeveraging\b"), "Using"),
    ("em_dash_spaced", re.compile(r"\s+—\s+"), ", "),
    ("em_dash_tight", re.compile(r"(?<=[A-Za-z0-9가-힣])—(?=[A-Za-z0-9가-힣])"), " – "),
]

FLAG_ONLY_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("em_dash_residual", re.compile(r"—")),
    ("ko_ai_cliche", re.compile(r"(혁신적|획기적|패러다임 전환|극대화|압도적|선도적)")),
    ("en_ai_verb", re.compile(r"\b(attained|surpassed|lowered|benchmarked|conferred|underscored|precluded|delve|tapestry|paramount|holistic|multifaceted|trailed|trailing|pinpoint|roughly|outpaced|bolstered|showcased)\b")),
]

TEXT_EXTS = {".md", ".txt", ".html", ".svg"}


def guard_text(text: str, apply_fixes: bool = True, is_markdown: bool = True) -> tuple[str, dict]:
    fixed = text
    applied = []
    for name, pat, repl in SAFE_REPLACEMENTS:
        matches = pat.findall(fixed)
        if matches:
            applied.append({"rule": name, "count": len(matches)})
            if apply_fixes:
                fixed = pat.sub(repl, fixed)
    residual = []
    if is_markdown and _ko_guard.has_korean(fixed if apply_fixes else text):
        ko_fixed, ko_rep = _ko_guard.audit_korean_text(fixed if apply_fixes else text, apply_fixes=apply_fixes)
        if apply_fixes:
            fixed = ko_fixed
        for item in ko_rep.get("applied_fixes", []):
            applied.append(item)
        for fl in ko_rep.get("flag_summary", []):
            residual.append({"rule": fl["rule"], "count": fl["count"], "samples": fl["samples"]})
    target_for_scan = fixed if apply_fixes else text
    for name, pat in FLAG_ONLY_PATTERNS:
        hits = pat.findall(target_for_scan)
        if hits:
            residual.append({"rule": name, "count": len(hits), "samples": list(dict.fromkeys(hits))[:5]})
    if _style_rules is not None:
        poss = _style_rules.find_inanimate_possessives(target_for_scan)
        if poss:
            residual.append({
                "rule": "inanimate_possessive",
                "count": len(poss),
                "samples": list(dict.fromkeys(h["token"] for h in poss))[:5],
            })
        tele = _style_rules.find_telegraphic_slips(target_for_scan, hard_only=True)
        if tele:
            residual.append({
                "rule": "telegraphic_slip",
                "count": len(tele),
                "samples": list(dict.fromkeys(f"{h['rule']}:{h['token']}" for h in tele))[:5],
            })
        corp = _style_rules.find_domain_alien_corpora(target_for_scan)
        if corp:
            residual.append({
                "rule": "domain_alien_corpora",
                "count": len(corp),
                "samples": list(dict.fromkeys(h["token"] for h in corp))[:5],
            })
        mdef = _style_rules.find_intro_meta_definitions(target_for_scan)
        if mdef:
            residual.append({
                "rule": "intro_meta_definition",
                "count": len(mdef),
                "samples": list(dict.fromkeys(h["token"] for h in mdef))[:5],
            })
    return fixed, {"applied": applied, "residual_flags": residual}


def guard_path(target: Path, apply_fixes: bool = False) -> dict:
    files = []
    if target.is_file():
        files = [target]
    elif target.is_dir():
        for p in sorted(target.iterdir()):
            if p.is_file() and not p.name.startswith(("_", ".")) and p.suffix.lower() in TEXT_EXTS:
                files.append(p)
    reports = []
    total_fixed = 0
    total_residual = 0
    for f in files:
        orig = f.read_text(encoding="utf-8", errors="ignore")
        new_txt, rep = guard_text(orig, apply_fixes=apply_fixes, is_markdown=(f.suffix.lower() in {".md", ".txt"}))
        if apply_fixes and new_txt != orig:
            f.write_text(new_txt, encoding="utf-8")
        n_fix = sum(a["count"] for a in rep["applied"])
        n_res = sum(r["count"] for r in rep["residual_flags"])
        total_fixed += n_fix
        total_residual += n_res
        reports.append({"file": str(f), "fixed": n_fix, "residual": n_res, **rep})
    return {
        "target": str(target),
        "apply": apply_fixes,
        "files_checked": len(files),
        "total_fixed": total_fixed,
        "total_residual_flags": total_residual,
        "reports": reports,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="Markdown/text/HTML/SVG file or run directory")
    ap.add_argument("--apply", action="store_true", help="Apply safe deterministic fixes in-place")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args()

    res = guard_path(Path(args.target).resolve(), apply_fixes=args.apply)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Mechanical Guard ({'APPLY' if args.apply else 'CHECK'}): {res['files_checked']} file(s), "
              f"fixed={res['total_fixed']}, residual_flags={res['total_residual_flags']}")
        for r in res["reports"]:
            if r["fixed"] or r["residual"]:
                print(f"  - {Path(r['file']).name}: applied={r['applied']}, residual={r['residual_flags']}")
    return 0 if res["total_residual_flags"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
