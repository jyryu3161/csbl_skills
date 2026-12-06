#!/usr/bin/env python3
"""evolve_skill — Continuously personalize and evolve csbl_skills from validated Golden Templates
and safely sync updates back to https://github.com/jyryu3161/csbl_skills.

Defaults to DRY-RUN preview unless `--apply` is passed.

Usage:
  python3 scripts/evolve_skill.py --skill csbl-project-deck \
      --from-template ./runs/run1/distilled_template --name ai_nams_gold_v1 [--apply] [--push]
"""
from __future__ import annotations

import argparse
import datetime as dt
import py_compile
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
HARDCODED_RE = re.compile(r"(/Users/[A-Za-z0-9_.-]+|~/Projects/)")
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{30,}|ghp_[A-Za-z0-9]{20,}|010-[0-9]{4}-[0-9]{4})")


def sanitize_text(text: str) -> str:
    text = HARDCODED_RE.sub("<LOCAL_PATH>", text)
    return text


def hygiene_check(target_dir: Path) -> list[str]:
    errs = []
    for p in target_dir.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix.lower() in {".png", ".jpg", ".pptx", ".hwpx", ".pdf", ".docx", ".zip"}:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if SECRET_RE.search(txt):
            errs.append(f"Potential secret/phone found in {p}")
        if p.suffix == ".py" and not p.name.endswith("adversarial_95_workflow.py"):
            try:
                py_compile.compile(str(p), doraise=True)
            except Exception as e:
                errs.append(f"Python syntax error in {p}: {e}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True, help="Target csbl-* skill directory name")
    ap.add_argument("--from-template", required=True, help="Path to distilled_template directory")
    ap.add_argument("--name", default=None, help="Template name (default: tpl_YYYYMMDD)")
    ap.add_argument("--note", default="", help="Optional summary note for CHANGELOG.md")
    ap.add_argument("--apply", action="store_true", help="Apply changes into repo (otherwise dry-run)")
    ap.add_argument("--push", action="store_true", help="Git commit & push to origin main (requires --apply)")
    args = ap.parse_args()

    skill_dir = REPO_ROOT / "skills" / args.skill
    if not (skill_dir / "SKILL.md").is_file():
        raise SystemExit(f"Skill not found: {skill_dir}")

    src_tpl = Path(args.from_template).resolve()
    if not src_tpl.is_dir():
        raise SystemExit(f"Template dir not found: {src_tpl}")

    tpl_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.name or f"tpl_{dt.date.today().strftime('%Y%m%d')}").strip("_")
    dest_tpl = skill_dir / "templates" / tpl_name
    learned_src = src_tpl / "learned_rules.md"
    learned_dest = skill_dir / "LEARNED_RULES.md"
    changelog = REPO_ROOT / "CHANGELOG.md"

    hygiene_errs = hygiene_check(src_tpl)
    if hygiene_errs:
        print("HYGIENE CHECK FAILED — aborting evolution:", file=sys.stderr)
        for e in hygiene_errs:
            print(f"  - {e}", file=sys.stderr)
        return 2

    print(f"=== CSBL Skill Evolution Plan ({'APPLY' if args.apply else 'DRY-RUN'}) ===")
    print(f"  Skill          : {args.skill}")
    print(f"  Copy template  : {src_tpl} -> {dest_tpl}")
    if learned_src.is_file():
        print(f"  Update rules   : append to {learned_dest}")
    print(f"  Update log     : append entry to {changelog}")
    if args.push:
        print("  Git action     : commit & push to origin main")

    if not args.apply:
        print("\nDry-run complete. Re-run with `--apply` (and optional `--push`) to commit evolution.")
        return 0

    if dest_tpl.exists():
        shutil.rmtree(dest_tpl)
    shutil.copytree(src_tpl, dest_tpl)

    # Scrub any accidental local paths inside copied text files
    for p in dest_tpl.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".md", ".json", ".py", ".css", ".txt", ".html", ".svg"}:
            cleaned = sanitize_text(p.read_text(encoding="utf-8", errors="ignore"))
            p.write_text(cleaned, encoding="utf-8")

    if learned_src.is_file():
        addition = sanitize_text(learned_src.read_text(encoding="utf-8"))
        prev = learned_dest.read_text(encoding="utf-8") if learned_dest.is_file() else f"# Learned Rules — `{args.skill}`\n"
        learned_dest.write_text(prev.rstrip() + "\n\n---\n\n" + addition.strip() + "\n", encoding="utf-8")

    stamp = dt.date.today().isoformat()
    entry = f"- **{stamp}** — Evolved `{args.skill}` with validated template `{tpl_name}`" + (f" ({args.note})" if args.note else "") + "\n"
    if changelog.is_file():
        cur = changelog.read_text(encoding="utf-8")
        changelog.write_text(cur.rstrip() + "\n" + entry, encoding="utf-8")
    else:
        changelog.write_text("# Changelog — `csbl_skills`\n\n" + entry, encoding="utf-8")

    print(f"\nApplied evolution into `{dest_tpl}`.")

    if args.push:
        msg = f"evolve({args.skill}): add validated golden template {tpl_name}"
        subprocess.run(["git", "-C", str(REPO_ROOT), "add", str(dest_tpl), str(learned_dest), str(changelog)], check=True)
        subprocess.run(["git", "-C", str(REPO_ROOT), "commit", "-m", msg], check=True)
        subprocess.run(["git", "-C", str(REPO_ROOT), "push", "origin", "main"], check=True)
        print("Pushed evolution commit to origin main.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
