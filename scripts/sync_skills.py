#!/usr/bin/env python3
"""sync_skills — Cross-project, multi-session skill synchronization, symlink audit,
PII/leak guard, lesson patcher, and conflict-safe GitHub sync for csbl_skills.

Callable from ANY project directory via `csbl sync ...` because `csbl` always resolves
its canonical repository root via symlink target.

Examples:
  csbl sync                                        # Inspect drift, symlinks, leaks & run verify --strict
  csbl sync --relink                               # Repair/create symlinks across Claude, Codex, Antigravity
  csbl sync --skill csbl-proposal-figures \\
            --lesson "Strip physical SVG units (mm/pt) before float cast" \\
            --fix "Parse viewBox first in svg_figure_kit.py"
  csbl sync --push                                 # Verify, leak-check, pull --rebase, commit & push origin main
  csbl sync --pull                                 # Pull latest from GitHub on another PC & refresh symlinks
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
import env_loader  # noqa: E402

SKILLS_DIR = REPO_ROOT / "skills"
TOOL_SKILL_DIRS = [
    ("Claude Code", Path.home() / ".claude" / "skills"),
    ("Codex", Path.home() / ".agents" / "skills"),
    ("Antigravity", Path.home() / ".gemini" / "config" / "skills"),
]

LOCAL_PATH_RE = re.compile(
    r"(?:/Users/|/home/|C:\\\\Users\\\\)(?!\.\.\.|<|yourname\b|username\b|user\b)[A-Za-z][A-Za-z0-9_.-]*"
)
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{20,}|sk-ant-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}"
    r"|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|010-[0-9]{4}-[0-9]{4})"
)
TEXT_EXTS = {
    ".md", ".py", ".json", ".yaml", ".yml", ".sh", ".toml", ".txt", ".css", ".html", ".svg", ".csv"
}
SKIP_SCAN_NAMES = {
    "verify_manifests.py", "distill_template.py", "evolve_skill.py", "sync_skills.py", ".env"
}


def run_git(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(REPO_ROOT), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def get_repo_skills() -> list[Path]:
    return sorted(d for d in SKILLS_DIR.glob("csbl-*") if d.is_dir() and (d / "SKILL.md").is_file())


def audit_symlinks(relink: bool = False, cwd: Path | None = None) -> tuple[list[str], list[str], int]:
    """Check 3-tool symlinks and optional local project detached copies."""
    issues: list[str] = []
    warnings: list[str] = []
    fixed = 0
    repo_skills = {d.name: d.resolve() for d in get_repo_skills()}

    for label, tdir in TOOL_SKILL_DIRS:
        try:
            exists = tdir.exists()
        except PermissionError:
            warnings.append(f"[{label}] Skipped symlink check (sandbox denied reading {tdir})")
            continue
        if not exists:
            if relink:
                tdir.mkdir(parents=True, exist_ok=True)
            else:
                warnings.append(f"[{label}] Target dir does not exist yet: {tdir}")
                continue
        for name, target in repo_skills.items():
            dest = tdir / name
            if dest.is_symlink():
                try:
                    resolved = dest.resolve()
                except Exception:
                    resolved = None
                if resolved != target:
                    msg = f"[{label}] Wrong/broken symlink: {dest} -> {resolved} (expected {target})"
                    if relink:
                        dest.unlink(missing_ok=True)
                        dest.symlink_to(target)
                        fixed += 1
                    else:
                        issues.append(msg)
            elif dest.exists():
                msg = (
                    f"[{label}] Detached non-symlink directory detected: {dest} "
                    f"(edits here will NOT sync to csbl_skills!)"
                )
                issues.append(msg)
            else:
                msg = f"[{label}] Missing symlink for skill `{name}` in {tdir}"
                if relink:
                    dest.symlink_to(target)
                    fixed += 1
                else:
                    issues.append(msg)

        # Check stale csbl-* symlinks pointing to deleted/renamed skills
        if tdir.exists():
            for child in sorted(tdir.glob("csbl-*")):
                if child.name not in repo_skills and child.is_symlink():
                    raw_target = os.readlink(child)
                    is_repo_broken = (not child.exists()) and (
                        str(SKILLS_DIR.resolve()) in str(Path(raw_target))
                        or "/csbl_skills/skills/" in raw_target
                    )
                    if relink and is_repo_broken:
                        child.unlink(missing_ok=True)
                        fixed += 1
                    else:
                        warnings.append(f"[{label}] Stale symlink: {child} -> {raw_target}")

    # Keep Claude slash commands (`commands/csbl-*.md`) linked into `~/.claude/commands`
    cmd_src_dir = REPO_ROOT / "commands"
    cmd_dest_dir = Path.home() / ".claude" / "commands"
    if cmd_src_dir.is_dir():
        try:
            _ = cmd_dest_dir.exists()
            for cf in sorted(cmd_src_dir.glob("csbl-*.md")):
                cdest = cmd_dest_dir / cf.name
                if cdest.is_symlink():
                    if cdest.resolve() != cf.resolve():
                        if relink:
                            cdest.unlink(missing_ok=True)
                            cdest.symlink_to(cf.resolve())
                            fixed += 1
                        else:
                            issues.append(f"[Claude Commands] Wrong symlink: {cdest}")
                elif not cdest.exists():
                    if relink:
                        cmd_dest_dir.mkdir(parents=True, exist_ok=True)
                        cdest.symlink_to(cf.resolve())
                        fixed += 1
                    else:
                        warnings.append(f"[Claude Commands] Missing command link: {cdest} (run `csbl sync --relink`)")
        except PermissionError:
            warnings.append(f"[Claude Commands] Skipped command-link check (sandbox denied reading {cmd_dest_dir})")

    # Also detect detached project-local copies of csbl-* inside current working directory
    if cwd and cwd.resolve() != REPO_ROOT.resolve():
        for rel in (".claude/skills", ".agents/skills", ".gemini/skills", ".gemini/config/skills"):
            local_dir = cwd / rel
            if local_dir.is_dir():
                for child in sorted(local_dir.glob("csbl-*")):
                    if child.name in repo_skills and not child.is_symlink():
                        warnings.append(
                            f"[Local Project Drift] Detached copy found at {child}. "
                            f"Merge improvements into {REPO_ROOT / 'skills' / child.name} and delete the local copy."
                        )

    return issues, warnings, fixed


def parse_changed_files() -> list[tuple[str, str]]:
    res = run_git("status", "--porcelain", "-uall")
    changed: list[tuple[str, str]] = []
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        status = line[:2]
        path_str = line[3:].strip()
        if " -> " in path_str:
            path_str = path_str.split(" -> ", 1)[1].strip()
        changed.append((status, path_str))
    return changed


def scan_leaks(rel_paths: list[str]) -> list[str]:
    """Scan modified/untracked files for secrets, hardcoded user paths, and CSBL_PRIVATE_BLOCKLIST."""
    blocklist_raw = os.environ.get("CSBL_PRIVATE_BLOCKLIST", "").strip()
    block_terms = [t.strip() for t in blocklist_raw.split(",") if t.strip()]
    leaks: list[str] = []

    for rel in rel_paths:
        p = REPO_ROOT / rel
        if not p.is_file() or p.name in SKIP_SCAN_NAMES:
            continue
        if p.suffix.lower() not in TEXT_EXTS and p.name != "csbl":
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if SECRET_RE.search(txt):
            leaks.append(f"Potential API key/secret/phone in `{rel}`")
        if LOCAL_PATH_RE.search(txt):
            leaks.append(f"Hardcoded local user path in `{rel}` (replace with `<LOCAL_PATH>` or env var)")
        for term in block_terms:
            if re.search(rf"\b{re.escape(term)}\b", txt, re.IGNORECASE):
                leaks.append(f"Private blocklist term `{term}` matched in `{rel}` (CSBL_PRIVATE_BLOCKLIST)")
    return leaks


def sanitize_snippet(text: str) -> str:
    return LOCAL_PATH_RE.sub("<LOCAL_PATH>", text.strip())


def apply_lesson(skill_name: str, lesson: str, fix: str, scope: str, project_tag: str) -> Path:
    """Append a concise, structured cross-session lesson to LEARNED_RULES.md or NEGATIVE_RULE_LEDGER.md."""
    clean_lesson = sanitize_snippet(lesson)
    clean_fix = sanitize_snippet(fix) if fix else ""
    stamp = dt.date.today().isoformat()

    blocklist_raw = os.environ.get("CSBL_PRIVATE_BLOCKLIST", "").strip()
    for term in [t.strip() for t in blocklist_raw.split(",") if t.strip()]:
        if re.search(rf"\b{re.escape(term)}\b", clean_lesson + " " + clean_fix, re.IGNORECASE):
            raise SystemExit(
                f"BLOCKED: Private blocklist term `{term}` found in lesson/fix text. "
                "Generalize the rule before adding it to public csbl_skills."
            )
    if SECRET_RE.search(clean_lesson + " " + clean_fix):
        raise SystemExit("BLOCKED: Potential secret/phone number detected in lesson/fix text.")

    if scope == "ledger":
        target = REPO_ROOT / "docs" / "NEGATIVE_RULE_LEDGER.md"
        tag = f"`{skill_name}`" if skill_name else "Global"
        entry = f"\n- **[{stamp}] ({tag})** {clean_lesson}"
        if clean_fix:
            entry += f" -> **Action**: {clean_fix}"
        if project_tag:
            entry += f" *(source: {sanitize_snippet(project_tag)})*"
        prev = target.read_text(encoding="utf-8") if target.is_file() else "# CSBL Negative-Rule Ledger\n"
        target.write_text(prev.rstrip() + entry + "\n", encoding="utf-8")
        return target

    if not skill_name:
        raise SystemExit("--skill is required when --scope=skill")
    sdir = SKILLS_DIR / skill_name
    if not (sdir / "SKILL.md").is_file():
        raise SystemExit(f"Skill not found in repo: {sdir}")
    target = sdir / "LEARNED_RULES.md"
    if not target.is_file():
        header = f"# Learned Rules & Cross-Session Fixes — `{skill_name}`\n\n"
        header += "Auto-synced lessons captured during real project sessions (`csbl sync --lesson`).\n"
    else:
        header = target.read_text(encoding="utf-8").rstrip() + "\n"
    entry = f"\n- **[{stamp}] Issue / Pitfall**: {clean_lesson}"
    if clean_fix:
        entry += f"\n  - **Prevention / Fix**: {clean_fix}"
    if project_tag:
        entry += f"\n  - **Context**: {sanitize_snippet(project_tag)}"
    target.write_text(header + entry + "\n", encoding="utf-8")
    existing_count = header.count("Issue / Pitfall")
    if existing_count >= 1:
        print(
            f"  TIP (pstack /correct): `{skill_name}` now has {existing_count + 1} logged lessons. "
            "For any mistake repeating >= 2x, escalate from docs (Tier 5) into a structural check via "
            "`csbl correct scaffold` + `csbl correct record`."
        )
    return target


def infer_commit_message(changed: list[tuple[str, str]]) -> str:
    skills_touched = sorted({
        Path(p).parts[1]
        for _, p in changed
        if len(Path(p).parts) >= 2 and Path(p).parts[0] == "skills" and Path(p).parts[1].startswith("csbl-")
    })
    if len(skills_touched) == 1:
        return f"fix({skills_touched[0]}): sync cross-session skill improvements"
    if 1 < len(skills_touched) <= 3:
        return f"fix({','.join(skills_touched)}): sync cross-session skill improvements"
    if len(skills_touched) > 3:
        return f"feat(skills): sync improvements across {len(skills_touched)} csbl skills"
    return "chore(csbl_skills): sync cross-session updates"


def run_verify_strict() -> int:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_manifests.py"), "--strict"],
        check=False,
    ).returncode


def main() -> int:
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser(
        prog="csbl sync",
        description="Inspect, patch, verify, and sync csbl_skills across projects, tools, and GitHub.",
    )
    ap.add_argument("--pull", action="store_true", help="Pull latest origin/main (ff-only) and refresh 3-tool symlinks")
    ap.add_argument("--relink", action="store_true", help="Create/repair symlinks across Claude, Codex, and Antigravity")
    ap.add_argument("--skill", default="", help="Target csbl-* skill for --lesson patch")
    ap.add_argument("--lesson", default="", help="Concise generalized problem/pitfall learned in another session")
    ap.add_argument("--fix", default="", help="Concrete prevention/fix rule paired with --lesson")
    ap.add_argument("--scope", default="skill", choices=["skill", "ledger"], help="Append --lesson to skill LEARNED_RULES.md or docs/NEGATIVE_RULE_LEDGER.md")
    ap.add_argument("--context", default="", help="Optional sanitized domain tag (never pass confidential names)")
    ap.add_argument("--push", action="store_true", help="Verify, leak-check, commit, pull --rebase, and push to origin main")
    ap.add_argument("-m", "--message", default="", help="Custom git commit message (used with --push)")
    ap.add_argument("--no-rebase", action="store_true", help="Skip git pull --rebase before pushing")
    args = ap.parse_args()

    cwd = Path.cwd()
    print(f"=== CSBL Cross-Project Skill Sync (repo={REPO_ROOT}) ===")
    print(f"  Current project cwd : {cwd}")

    # 1. Optional --pull mode (great for other Macs / new lab members)
    if args.pull:
        print("\n[1/3] Pulling latest commits from origin/main...")
        p = run_git("pull", "--ff-only", "origin", "main")
        sys.stdout.write(p.stdout)
        if p.returncode != 0:
            sys.stderr.write(p.stderr)
            print("ERROR: git pull --ff-only failed. Resolve local commits or run `git pull --rebase`.", file=sys.stderr)
            return p.returncode
        print("[2/3] Refreshing 3-tool symlinks...")
        issues, warns, fixed = audit_symlinks(relink=True, cwd=cwd)
        print(f"  Symlinks created/repaired: {fixed}")
        for w in warns:
            print(f"  WARN  {w}")
        for i in issues:
            print(f"  ISSUE {i}")
        print("[3/3] Verifying manifests & skills...")
        return run_verify_strict()

    # 2. Optional quick cross-session lesson patch
    if args.lesson:
        written = apply_lesson(args.skill, args.lesson, args.fix, args.scope, args.context)
        print(f"  Appended generalized rule -> {written.relative_to(REPO_ROOT)}")

    # 3. Symlink & cross-project drift audit
    issues, warns, fixed = audit_symlinks(relink=args.relink, cwd=cwd)
    print(f"\n[Symlink & Drift Audit] repaired={fixed}, issues={len(issues)}, warnings={len(warns)}")
    for w in warns:
        print(f"  WARN  {w}")
    for i in issues:
        print(f"  ISSUE {i}")

    # 4. Git working tree status in central repo
    changed = parse_changed_files()
    print(f"\n[Central Repo Changes] {len(changed)} modified/untracked file(s)")
    for st, rel in changed:
        print(f"  {st} {rel}")

    # 5. Public-repo leak & PII guard
    leaks = scan_leaks([rel for _, rel in changed])
    if leaks:
        print("\n[PUBLIC-REPO LEAK GUARD — BLOCKED]")
        for lk in leaks:
            print(f"  LEAK  {lk}")
        return 2
    print("\n[Public-Repo Leak Guard] PASS (0 secrets, 0 hardcoded user paths, 0 blocklist hits)")

    # 6. Strict manifest, frontmatter, context-load & Python syntax verification
    print("")
    vrc = run_verify_strict()
    if vrc != 0:
        print("\nERROR: `csbl verify --strict` failed. Fix errors/warnings before pushing.", file=sys.stderr)
        return vrc

    if not args.push:
        if changed:
            print("\nDry-run clean. Run `csbl sync --push` (or `-m \"fix(...): ...\"`) to commit & push to GitHub.")
        elif issues:
            print("\nRun `csbl sync --relink` to repair missing/broken symlinks across all 3 tools.")
        else:
            print("\nEverything is clean, linked across all 3 tools, and in sync.")
        return 0

    if issues:
        print("\nERROR: Resolve symlink/detached-copy issues above (run `csbl sync --relink`) before pushing.", file=sys.stderr)
        return 3

    if not changed:
        print("\nNo local modifications in csbl_skills to commit. Checking unpushed commits...")
        ahead = run_git("rev-list", "--count", "@{u}..HEAD")
        if ahead.returncode == 0 and ahead.stdout.strip() not in ("", "0"):
            print(f"  Found {ahead.stdout.strip()} unpushed commit(s). Pushing...")
            pr = run_git("push", "origin", "main")
            sys.stdout.write(pr.stdout)
            if pr.returncode != 0:
                sys.stderr.write(pr.stderr)
                return pr.returncode
            print("PUSHED existing local commits to origin/main.")
        else:
            print("Already up to date with origin/main.")
        return 0

    msg = args.message.strip() or infer_commit_message(changed)
    print(f"\n[Git Sync] Staging & committing: {msg}")
    run_git("add", "-A", check=True)
    c = run_git("commit", "-m", msg)
    sys.stdout.write(c.stdout)
    if c.returncode != 0:
        sys.stderr.write(c.stderr)
        return c.returncode

    if not args.no_rebase:
        print("[Git Sync] Pulling remote updates (`git pull --rebase --autostash origin main`)...")
        rb = run_git("pull", "--rebase", "--autostash", "origin", "main")
        sys.stdout.write(rb.stdout)
        if rb.returncode != 0:
            sys.stderr.write(rb.stderr)
            print("ERROR: Rebase conflict. Resolve in csbl_skills and run `git rebase --continue`.", file=sys.stderr)
            return rb.returncode

    print("[Git Sync] Pushing to origin/main...")
    ps = run_git("push", "origin", "main")
    sys.stdout.write(ps.stdout)
    if ps.returncode != 0:
        sys.stderr.write(ps.stderr)
        return ps.returncode

    print("\nDONE: Updates verified, leak-checked, and pushed to https://github.com/jyryu3161/csbl_skills")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
