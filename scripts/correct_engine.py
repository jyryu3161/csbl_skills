#!/usr/bin/env python3
"""correct_engine — pstack `/correct` Structural Mistake-Elimination Engine (`csbl correct`).

Implements Lauren Tan's `pstack /correct` methodology natively inside `csbl_skills`:
  Fix every recurring agent mistake class at the highest practical structural tier:
    Tier 1: Architecture / Single Source of Truth (make the wrong path uncallable)
    Tier 2: Type / Schema / Config Contract (make invalid state unrepresentable)
    Tier 3: Lint / Guard / CI Check whose error message names the exact fix
    Tier 4: Behavioral Proof Test failing on a real reproduction of the past mistake
    Tier 5: Docs / SKILL.md (LAST RESORT — auto-fails CI if Recurrences >= 2!)

Subcommands:
  audit     Verify `docs/RULE_ENFORCEMENT_TABLE.md` (enforcer & proof files exist, zero Tier-5
            rules with Recurrences >= 2, zero expired exceptions across table & source files).
            Hooked directly into `csbl verify --strict`!
  mine      Scan recent git commits (`fix:` / `revert` / `guard`), `LEARNED_RULES.md`, and `_eval/`
            logs to surface recurring mistake classes (seen >= 2 times) not yet enforced.
  record    Register a new rule or increment recurrence count in `docs/RULE_ENFORCEMENT_TABLE.md`
            (blocks Tier 5 at Recurrences >= 2; optionally executes `--verify-proof`).
  scaffold  Generate a starter lint check + failing-then-passing regression proof test snippet
            for a target enforcer (`ko_guard`, `ref_check`, `fig_audit`, `manuscript`, `manifest`).

Usage:
  python3 scripts/correct_engine.py audit [--table docs/RULE_ENFORCEMENT_TABLE.md] [--json]
  python3 scripts/correct_engine.py mine [--repo .] [--limit 60] [--json]
  python3 scripts/correct_engine.py record --mistake "..." --tier 3 --enforcer scripts/ko_report_guard.py \\
      --proof scripts/test_korean_report_guards.py [--id R13] [--recurrences 2] [--verify-proof]
  python3 scripts/correct_engine.py scaffold --rule-id R13 --target ko_guard --mistake "..." --fix "..."
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
DEFAULT_TABLE = REPO_ROOT / "docs" / "RULE_ENFORCEMENT_TABLE.md"

TIER_LABELS = {
    1: "Tier 1 (Architecture)",
    2: "Tier 2 (Schema/Contract)",
    3: "Tier 3 (Lint/CI)",
    4: "Tier 4 (Proof Test)",
    5: "Tier 5 (Docs)",
}

IGNORE_RE = re.compile(
    r"#\s*csbl-ignore:\s*(R\d+)\s+reason=\"([^\"]+)\"\s+expires=(\d{4}-\d{2}-\d{2})\s+approved=([A-Za-z0-9_.-]+)"
)
EXPIRY_DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
TIER_NUM_RE = re.compile(r"Tier\s*(\d)", re.I)

# Recurring mistake cluster taxonomy for git/log mining
MISTAKE_CLUSTERS: list[tuple[str, str, re.Pattern[str], str]] = [
    ("reference_hallucination", "R01", re.compile(r"(ref-check|reference|doi|pmid|bibtex|citation|hallucinat|retract)", re.I), "scripts/verify_references.py"),
    ("template_fidelity", "R02", re.compile(r"(template|서식|placeholder|작성요령|○○○)", re.I), "scripts/template_fidelity.py"),
    ("korean_ai_slop", "R03", re.compile(r"(slop|ko_report|문체|어미|됐다|했다|압축\s*조어|이중\s*피동|em-dash|줄표|humanizer)", re.I), "scripts/ko_report_guard.py"),
    ("english_manuscript_style", "R04", re.compile(r"(manuscript|translationese|inanimate|possessive|versus|stylometric|audit_manuscript)", re.I), "skills/csbl-academic-paper-style-editor/scripts/audit_manuscript_style.py"),
    ("figure_margin_or_clipping", "R05", re.compile(r"(exact-fit|margin|clip|여백|viewbox|svg|fig_audit|contrast|wcag|feDropShadow)", re.I), "skills/csbl-gov-proposal-kit/scripts/fig_audit.py"),
    ("hwpx_layout_gap", "R06", re.compile(r"(hwpx|owpml|hp:pic|lineSpacing|ls=100|kordoc|ghost\s*gap)", re.I), "skills/csbl-research-report/scripts/hwpx_navy_kit.py"),
    ("manifest_or_frontmatter", "R07", re.compile(r"(manifest|version|frontmatter|verify_manifests|symlink|context-load)", re.I), "scripts/verify_manifests.py"),
    ("privacy_or_secret_leak", "R08", re.compile(r"(leak|pii|secret|blocklist|hardcoded\s*path|api\s*key)", re.I), "scripts/sync_skills.py"),
    ("refinement_regression", "R09", re.compile(r"(rollback|regression|over-correction|goldfish|triage)", re.I), "scripts/refine_loop.py"),
    ("effort_or_cli_timeout", "R11", re.compile(r"(timeout|xhigh|effort|opus|sonnet)", re.I), ".env.example"),
]


@dataclass
class RuleRow:
    rule_id: str
    mistake_class: str
    tier_raw: str
    tier_num: int
    enforcer: str
    proof_test: str
    recurrences: int
    status: str
    exception: str
    line_no: int


def _strip_ticks(s: str) -> str:
    return s.strip().strip("`").strip()


def parse_rule_table(table_path: Path) -> list[RuleRow]:
    if not table_path.is_file():
        return []
    rows: list[RuleRow] = []
    for idx, line in enumerate(table_path.read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 8:
            continue
        rid = _strip_ticks(cells[0])
        if not re.fullmatch(r"R\d+", rid):
            continue
        tier_raw = _strip_ticks(cells[2])
        tm = TIER_NUM_RE.search(tier_raw)
        tier_num = int(tm.group(1)) if tm else 5
        try:
            rec = int(re.sub(r"[^0-9]", "", cells[5]) or "1")
        except ValueError:
            rec = 1
        rows.append(RuleRow(
            rule_id=rid,
            mistake_class=cells[1].strip(),
            tier_raw=tier_raw,
            tier_num=tier_num,
            enforcer=_strip_ticks(cells[3]),
            proof_test=_strip_ticks(cells[4]),
            recurrences=rec,
            status=_strip_ticks(cells[6]),
            exception=cells[7].strip(),
            line_no=idx,
        ))
    return rows


def scan_inline_exceptions(repo_root: Path, today: dt.date | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Scan Python/Markdown scripts for `# csbl-ignore: Rxx reason="..." expires=YYYY-MM-DD approved=owner`."""
    now = today or dt.date.today()
    active: list[dict[str, Any]] = []
    expired: list[dict[str, Any]] = []
    skip_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv"}
    for p in sorted(repo_root.rglob("*.py")):
        if any(part in skip_dirs for part in p.parts):
            continue
        if p.name in {"correct_engine.py", "test_correct_engine.py"}:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for lno, line in enumerate(txt.splitlines(), 1):
            if "csbl-ignore:" not in line:
                continue
            m = IGNORE_RE.search(line)
            if not m:
                expired.append({
                    "code": "MALFORMED_EXCEPTION",
                    "severity": "HIGH",
                    "file": str(p.relative_to(repo_root)),
                    "line": lno,
                    "detail": (
                        f"Malformed `# csbl-ignore:` at {p.relative_to(repo_root)}:{lno}. "
                        f'Required format: `# csbl-ignore: Rxx reason="..." expires=YYYY-MM-DD approved=<owner>`.'
                    ),
                })
                continue
            rid, reason, exp_str, approved = m.groups()
            exp_date = dt.date.fromisoformat(exp_str)
            rec = {
                "rule_id": rid,
                "reason": reason,
                "expires": exp_str,
                "approved": approved,
                "file": str(p.relative_to(repo_root)),
                "line": lno,
            }
            if exp_date < now:
                expired.append({
                    "code": "EXPIRED_EXCEPTION",
                    "severity": "HIGH",
                    **rec,
                    "detail": (
                        f"Expired exception for `{rid}` at {rec['file']}:{lno} "
                        f"(expired {exp_str}, approved by {approved}). Remove workaround or fix root cause via `csbl correct`."
                    ),
                })
            else:
                active.append(rec)
    return active, expired


def audit_rule_table(
    table_path: Path = DEFAULT_TABLE,
    repo_root: Path = REPO_ROOT,
    today: dt.date | None = None,
    scan_code_exceptions: bool = True,
) -> dict[str, Any]:
    """Audit RULE_ENFORCEMENT_TABLE.md and inline exceptions (zero tolerance for unescalated Tier-5 repeats)."""
    now = today or dt.date.today()
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if not table_path.is_file():
        return {
            "verdict": "FAIL",
            "exit_code": 1,
            "table": str(table_path),
            "rules_count": 0,
            "errors": [{"code": "MISSING_TABLE", "severity": "HIGH", "detail": f"Rule table not found: {table_path}"}],
            "warnings": [],
            "active_exceptions": [],
        }

    rows = parse_rule_table(table_path)
    if not rows:
        errors.append({
            "code": "EMPTY_TABLE",
            "severity": "HIGH",
            "detail": f"No valid `Rxx` rows parsed from {table_path}.",
        })

    seen_ids: set[str] = set()
    tier_counts: dict[str, int] = {}

    for r in rows:
        if r.rule_id in seen_ids:
            errors.append({
                "code": "DUPLICATE_RULE_ID",
                "severity": "HIGH",
                "rule_id": r.rule_id,
                "detail": f"Duplicate rule ID `{r.rule_id}` in {table_path.name}:{r.line_no}.",
            })
        seen_ids.add(r.rule_id)

        if r.status.lower() == "retired":
            continue

        tkey = f"Tier {r.tier_num}"
        tier_counts[tkey] = tier_counts.get(tkey, 0) + 1

        # 1. pstack /correct core law: Tier 5 (Docs-only) with Recurrences >= 2 MUST be escalated!
        if r.tier_num >= 5 and r.recurrences >= 2:
            errors.append({
                "code": "UNESCALATED_DOCS_RULE",
                "severity": "HIGH",
                "rule_id": r.rule_id,
                "detail": (
                    f"Rule `{r.rule_id}` (`{r.mistake_class[:60]}`) is Tier 5 (Docs-only) with "
                    f"Recurrences={r.recurrences} >= 2. Escalate to Tier 1-4 (Architecture/Schema/Lint/Proof Test) "
                    f"via `csbl correct scaffold` and prove it fails on a real past mistake!"
                ),
            })

        # 2. Tier 1-4 rules MUST point to an existing enforcer file on disk
        if r.tier_num <= 4:
            if not r.enforcer or r.enforcer.lower() in {"none", "n/a", "-"}:
                errors.append({
                    "code": "MISSING_ENFORCER",
                    "severity": "HIGH",
                    "rule_id": r.rule_id,
                    "detail": f"Rule `{r.rule_id}` ({r.tier_raw}) has no enforcing script/file path.",
                })
            elif not (repo_root / r.enforcer).exists():
                errors.append({
                    "code": "BROKEN_ENFORCER_PATH",
                    "severity": "HIGH",
                    "rule_id": r.rule_id,
                    "detail": f"Rule `{r.rule_id}` enforcer path does not exist: `{r.enforcer}`.",
                })

            if not r.proof_test or r.proof_test.lower() in {"none", "n/a", "-"}:
                errors.append({
                    "code": "MISSING_PROOF_TEST",
                    "severity": "HIGH",
                    "rule_id": r.rule_id,
                    "detail": (
                        f"Rule `{r.rule_id}` ({r.tier_raw}) lacks a Proof Test. "
                        f"Add a regression test proving the check fails on a real past mistake."
                    ),
                })
            elif not (repo_root / r.proof_test).exists():
                errors.append({
                    "code": "BROKEN_PROOF_PATH",
                    "severity": "HIGH",
                    "rule_id": r.rule_id,
                    "detail": f"Rule `{r.rule_id}` proof test path does not exist: `{r.proof_test}`.",
                })

        # 3. Check exception expiry date in table cell
        if r.exception and r.exception.lower() not in {"none", "n/a", "-"}:
            dm = EXPIRY_DATE_RE.search(r.exception)
            if not dm:
                warnings.append({
                    "code": "UNBOUNDED_EXCEPTION",
                    "severity": "WARN",
                    "rule_id": r.rule_id,
                    "detail": f"Rule `{r.rule_id}` lists an exception without an explicit YYYY-MM-DD expiry date.",
                })
            else:
                exp_d = dt.date.fromisoformat(dm.group(1))
                if exp_d < now:
                    errors.append({
                        "code": "EXPIRED_TABLE_EXCEPTION",
                        "severity": "HIGH",
                        "rule_id": r.rule_id,
                        "detail": f"Rule `{r.rule_id}` table exception expired on {exp_d.isoformat()}. Resolve root cause or renew with human approval.",
                    })

    active_exc: list[dict[str, Any]] = []
    if scan_code_exceptions:
        active_exc, expired_exc = scan_inline_exceptions(repo_root, today=now)
        errors.extend(expired_exc)

    verdict = "PASS" if not errors else "FAIL"
    return {
        "verdict": verdict,
        "exit_code": 0 if not errors else 1,
        "table": str(table_path),
        "rules_count": len(rows),
        "tier_breakdown": tier_counts,
        "errors": errors,
        "warnings": warnings,
        "active_exceptions": active_exc,
    }


def mine_mistakes(repo_root: Path = REPO_ROOT, limit: int = 60, table_path: Path = DEFAULT_TABLE) -> dict[str, Any]:
    """Mine git commit history and LEARNED_RULES.md to detect recurring mistake classes."""
    existing_ids = {r.rule_id: r for r in parse_rule_table(table_path)}
    commits: list[str] = []
    try:
        r = subprocess.run(
            ["git", "-C", str(repo_root), "log", f"-n{limit}", "--pretty=format:%h %s"],
            capture_output=True, text=True, check=False,
        )
        if r.returncode == 0:
            commits = [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    except Exception:
        pass

    # Also gather LEARNED_RULES.md entries across skills
    learned_lines: list[tuple[str, str]] = []
    for lp in sorted(repo_root.glob("skills/csbl-*/LEARNED_RULES.md")):
        skill = lp.parent.name
        for ln in lp.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = ln.strip()
            if s.startswith(("-", "*")) and len(s) > 15:
                learned_lines.append((skill, s))

    clusters: dict[str, dict[str, Any]] = {}
    unclustered_fixes: list[str] = []

    for line in commits:
        matched = False
        for cname, mapped_id, pat, suggested_enforcer in MISTAKE_CLUSTERS:
            if pat.search(line):
                c = clusters.setdefault(cname, {
                    "cluster": cname,
                    "mapped_rule_id": mapped_id,
                    "enforced": mapped_id in existing_ids and existing_ids[mapped_id].tier_num <= 4,
                    "suggested_enforcer": suggested_enforcer,
                    "commit_hits": [],
                    "learned_rule_hits": [],
                })
                c["commit_hits"].append(line)
                matched = True
        if not matched and re.search(r"\b(fix|bug|revert|hotfix|guard|prevent)\b", line, re.I):
            unclustered_fixes.append(line)

    for skill, lline in learned_lines:
        for cname, mapped_id, pat, suggested_enforcer in MISTAKE_CLUSTERS:
            if pat.search(lline):
                c = clusters.setdefault(cname, {
                    "cluster": cname,
                    "mapped_rule_id": mapped_id,
                    "enforced": mapped_id in existing_ids and existing_ids[mapped_id].tier_num <= 4,
                    "suggested_enforcer": suggested_enforcer,
                    "commit_hits": [],
                    "learned_rule_hits": [],
                })
                c["learned_rule_hits"].append(f"{skill}: {lline[:100]}")

    ranked = sorted(
        clusters.values(),
        key=lambda x: len(x["commit_hits"]) + len(x["learned_rule_hits"]),
        reverse=True,
    )
    return {
        "repo": str(repo_root),
        "commits_scanned": len(commits),
        "learned_rules_scanned": len(learned_lines),
        "clusters": ranked,
        "unclustered_fix_commits": unclustered_fixes[:15],
    }


def record_rule(
    mistake: str,
    tier: int,
    enforcer: str,
    proof: str,
    table_path: Path = DEFAULT_TABLE,
    repo_root: Path = REPO_ROOT,
    rule_id: str = "",
    recurrences: int = 1,
    exception: str = "None",
    verify_proof: bool = False,
) -> dict[str, Any]:
    """Append a new rule or increment an existing rule in RULE_ENFORCEMENT_TABLE.md."""
    if tier < 1 or tier > 5:
        return {"ok": False, "error": f"Invalid tier `{tier}` (must be 1..5)."}
    if tier == 5 and recurrences >= 2:
        return {
            "ok": False,
            "error": (
                f"Refused: Tier 5 (Docs-only) is forbidden when Recurrences={recurrences} >= 2 (`pstack /correct` law). "
                "Escalate to Tier 1-4 (Architecture / Schema / Lint / Proof Test) and supply --enforcer + --proof."
            ),
        }
    if tier <= 4:
        if not enforcer or not (repo_root / enforcer).exists():
            return {"ok": False, "error": f"Enforcer path does not exist: `{enforcer}`."}
        if not proof or not (repo_root / proof).exists():
            return {"ok": False, "error": f"Proof test path does not exist: `{proof}`."}

    if verify_proof and proof:
        proof_abs = repo_root / proof
        if proof_abs.suffix == ".py":
            tr = subprocess.run([sys.executable, str(proof_abs)], capture_output=True, text=True, check=False)
            if tr.returncode != 0:
                return {"ok": False, "error": f"Proof test `{proof}` failed (rc={tr.returncode}): {tr.stderr[-300:]}"}

    rows = parse_rule_table(table_path)
    if not rule_id:
        max_num = max((int(r.rule_id[1:]) for r in rows), default=0)
        rule_id = f"R{max_num + 1:02d}"

    tier_label = TIER_LABELS[tier]
    status = "Enforced" if tier <= 4 else "Docs-Only (Watch)"
    new_line = (
        f"| `{rule_id}` | {mistake.replace('|', '/')} | `{tier_label}` | "
        f"`{enforcer}` | `{proof}` | {recurrences} | `{status}` | {exception} |"
    )

    text = table_path.read_text(encoding="utf-8") if table_path.is_file() else ""
    existing_pat = re.compile(rf"^\| `{re.escape(rule_id)}` \|.*$", re.M)
    if existing_pat.search(text):
        text = existing_pat.sub(new_line, text, count=1)
        action = "updated"
    else:
        text = text.rstrip() + "\n" + new_line + "\n"
        action = "added"

    table_path.parent.mkdir(parents=True, exist_ok=True)
    table_path.write_text(text, encoding="utf-8")
    return {"ok": True, "action": action, "rule_id": rule_id, "line": new_line}


def scaffold_rule(rule_id: str, target: str, mistake: str, fix: str) -> str:
    """Return a ready-to-paste lint check + failing-then-passing regression proof test template."""
    target_map = {
        "ko_guard": ("scripts/ko_report_guard.py", "scripts/test_korean_report_guards.py"),
        "ref_check": ("scripts/verify_references.py", "scripts/test_verify_references.py"),
        "fig_audit": ("skills/csbl-gov-proposal-kit/scripts/fig_audit.py", "scripts/test_correct_engine.py"),
        "manuscript": ("skills/csbl-academic-paper-style-editor/scripts/style_rules.py", "skills/csbl-academic-paper-style-editor/scripts/test_style_guards.py"),
        "manifest": ("scripts/verify_manifests.py", "scripts/test_correct_engine.py"),
    }
    enforcer, proof = target_map.get(target, ("scripts/mechanical_guard.py", "scripts/test_correct_engine.py"))
    slug = re.sub(r"[^a-z0-9]+", "_", rule_id.lower()).strip("_") or "r_new"
    return f"""# pstack /correct Scaffold for {rule_id}
# Mistake class : {mistake}
# Exact fix     : {fix}
# Enforcer file : {enforcer}
# Proof test    : {proof}

## 1) Enforcer Lint Check (Error message MUST name the exact fix)
```python
# Add inside {enforcer}:
RULE_{rule_id}_RE = re.compile(r"<PATTERN_MATCHING_REAL_PAST_MISTAKE>")

if RULE_{rule_id}_RE.search(text):
    issues.append({{
        "code": "{rule_id}",
        "severity": "HIGH",
        "detail": "{mistake} -> Fix: {fix}",
    }})
```

## 2) Proof Test (Proves check FAILS on real past mistake & PASSES on valid output)
```python
# Add inside {proof}:
def test_{slug}_catches_real_past_mistake(self) -> None:
    bad_sample = "<MINIMAL_REPRODUCTION_OF_REAL_PAST_MISTAKE>"
    good_sample = "<FIXED_VALID_SAMPLE>"
    self.assertTrue(check_fn(bad_sample), "Must FAIL on real past mistake!")
    self.assertFalse(check_fn(good_sample), "Must PASS on valid output!")
```

## 3) Register & Verify
```bash
csbl correct record --id {rule_id} --mistake "{mistake}" --tier 3 \\
  --enforcer {enforcer} --proof {proof} --recurrences 2 --verify-proof
csbl verify --strict
```
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="CSBL pstack `/correct` Structural Mistake-Elimination Engine")
    sub = ap.add_subparsers(dest="subcmd", required=True)

    p_aud = sub.add_parser("audit", help="Verify RULE_ENFORCEMENT_TABLE.md & expired exceptions")
    p_aud.add_argument("--table", default=str(DEFAULT_TABLE))
    p_aud.add_argument("--json", action="store_true")

    p_min = sub.add_parser("mine", help="Mine git history & LEARNED_RULES.md for repeated mistake classes")
    p_min.add_argument("--repo", default=str(REPO_ROOT))
    p_min.add_argument("--limit", type=int, default=60)
    p_min.add_argument("--json", action="store_true")

    p_rec = sub.add_parser("record", help="Record or update a rule in RULE_ENFORCEMENT_TABLE.md")
    p_rec.add_argument("--id", dest="rule_id", default="")
    p_rec.add_argument("--mistake", required=True)
    p_rec.add_argument("--tier", type=int, required=True, choices=[1, 2, 3, 4, 5])
    p_rec.add_argument("--enforcer", default="None")
    p_rec.add_argument("--proof", default="None")
    p_rec.add_argument("--recurrences", type=int, default=1)
    p_rec.add_argument("--exception", default="None")
    p_rec.add_argument("--verify-proof", action="store_true")
    p_rec.add_argument("--table", default=str(DEFAULT_TABLE))

    p_scf = sub.add_parser("scaffold", help="Generate lint + regression proof test scaffold for a recurring mistake")
    p_scf.add_argument("--rule-id", required=True)
    p_scf.add_argument("--target", default="ko_guard", choices=["ko_guard", "ref_check", "fig_audit", "manuscript", "manifest"])
    p_scf.add_argument("--mistake", required=True)
    p_scf.add_argument("--fix", required=True)

    args = ap.parse_args()

    if args.subcmd == "audit":
        res = audit_rule_table(Path(args.table), repo_root=REPO_ROOT)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"=== CSBL pstack /correct Structural Rule Audit ===")
            print(f"  Rule Table   : {res['table']} ({res['rules_count']} rules)")
            print(f"  Tiers        : {res.get('tier_breakdown', {})}")
            print(f"  Exceptions   : {len(res['active_exceptions'])} active")
            print(f"  Errors/Warns : {len(res['errors'])} / {len(res['warnings'])}")
            for e in res["errors"]:
                print(f"  [HIGH] {e['code']}: {e['detail']}")
            for w in res["warnings"]:
                print(f"  [WARN] {w['code']}: {w['detail']}")
            print(f"  Verdict      : {res['verdict']}")
        return int(res["exit_code"])

    if args.subcmd == "mine":
        res = mine_mistakes(Path(args.repo), limit=args.limit)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"=== CSBL pstack /correct Mistake-Class Miner ({res['commits_scanned']} commits, {res['learned_rules_scanned']} learned rules) ===")
            for c in res["clusters"]:
                tot = len(c["commit_hits"]) + len(c["learned_rule_hits"])
                st = "ENFORCED" if c["enforced"] else "NEEDS_ENFORCEMENT"
                print(f"  [{st:17s}] {c['cluster']:26s} ({c['mapped_rule_id']}, hits={tot}) -> {c['suggested_enforcer']}")
            if res["unclustered_fix_commits"]:
                print("\n  Unclustered fix/guard commits (check if any repeated >= 2x):")
                for u in res["unclustered_fix_commits"][:8]:
                    print(f"    - {u}")
        return 0

    if args.subcmd == "record":
        res = record_rule(
            mistake=args.mistake,
            tier=args.tier,
            enforcer=args.enforcer,
            proof=args.proof,
            table_path=Path(args.table),
            repo_root=REPO_ROOT,
            rule_id=args.rule_id,
            recurrences=args.recurrences,
            exception=args.exception,
            verify_proof=args.verify_proof,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1

    if args.subcmd == "scaffold":
        print(scaffold_rule(args.rule_id, args.target, args.mistake, args.fix))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
