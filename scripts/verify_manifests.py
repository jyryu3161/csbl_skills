#!/usr/bin/env python3
"""verify_manifests — Cross-harness plugin manifest, SKILL.md frontmatter, version sync,
context-load budget, and hygiene verifier (inspired by Matt Pocock & Google EGM packaging checks).

Usage:
  python3 scripts/verify_manifests.py [--strict]
"""
from __future__ import annotations

import argparse
import json
import py_compile
import re
import subprocess
import sys
from pathlib import Path
import yaml

REPO = Path(__file__).resolve().parent.parent
MANIFEST_PATHS = [
    REPO / ".claude-plugin" / "plugin.json",
    REPO / ".claude-plugin" / "marketplace.json",
    REPO / ".codex-plugin" / "plugin.json",
    REPO / ".agents" / "plugins" / "marketplace.json",
    REPO / "plugin.json",
]
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{30,}|ghp_[A-Za-z0-9]{20,}|010-[0-9]{4}-[0-9]{4})")
LEGACY_OPENAI_IMAGE_RE = re.compile(
    r"""(?:OPENAI_IMAGE_MODEL\s*=\s*|["'])(?:gpt-image-1(?:\.\d+)?(?:-mini)?|chatgpt-image-latest|dall-e-[23])(?:["']|\b)""",
    re.I,
)
LEGACY_GEMINI_IMAGE_RE = re.compile(
    r"""(?:GEMINI_IMAGE_MODEL\s*=\s*|["'])(?:imagen-[23](?:\.\d+)?(?:-generate-\d+|-fast-generate-\d+)?|gemini-2(?:\.\d+)?-flash(?:-exp)?-image(?:-generation)?)(?:["']|\b)""",
    re.I,
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    # 1. Verify all cross-harness plugin manifests exist, parse cleanly, and share one version
    versions = {}
    for mp in MANIFEST_PATHS:
        if not mp.is_file():
            errors.append(f"Missing manifest: {mp.relative_to(REPO)}")
            continue
        try:
            data = json.loads(mp.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"Invalid JSON in {mp.relative_to(REPO)}: {e}")
            continue
        ver = data.get("version") or data.get("metadata", {}).get("version")
        if ver:
            versions[str(mp.relative_to(REPO))] = ver
    pyp = REPO / "pyproject.toml"
    if pyp.is_file():
        m = re.search(r'^version\s*=\s*"([^"]+)"', pyp.read_text(encoding="utf-8"), re.M)
        if m:
            versions["pyproject.toml"] = m.group(1)
    if len(set(versions.values())) > 1:
        errors.append(f"Version mismatch across manifests: {versions}")

    # 2. Verify all SKILL.md YAML frontmatters + `csbl-` prefix + measure always-loaded context load
    sdir = REPO / "skills"
    skill_dirs = sorted(d for d in sdir.iterdir() if d.is_dir())
    always_loaded_chars = 0
    manual_only_count = 0
    for d in skill_dirs:
        if not d.name.startswith("csbl-"):
            errors.append(f"Skill folder missing `csbl-` prefix: {d.name}")
        sm = d / "SKILL.md"
        if not sm.is_file():
            errors.append(f"Missing SKILL.md in {d.name}")
            continue
        raw = sm.read_text(encoding="utf-8")
        m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", raw)
        if not m:
            errors.append(f"{d.name}/SKILL.md: missing YAML frontmatter block")
            continue
        try:
            meta = yaml.safe_load(m.group(1)) or {}
        except Exception as e:
            errors.append(f"{d.name}/SKILL.md: YAML parse error: {e}")
            continue
        if meta.get("name") != d.name:
            errors.append(f"{d.name}/SKILL.md: name `{meta.get('name')}` != folder `{d.name}`")
        desc = str(meta.get("description", "")).strip()
        if not desc:
            errors.append(f"{d.name}/SKILL.md: empty description")
        if meta.get("disable-model-invocation") is True:
            manual_only_count += 1
        else:
            always_loaded_chars += len(desc)
            if len(desc) > 360:
                warnings.append(f"{d.name}: verbose always-loaded description ({len(desc)} chars > 360)")

    # 3. Verify Python syntax & scan for secrets
    py_files = [
        p for p in sorted(REPO.rglob("*.py"))
        if ".git" not in p.parts and p.name != "adversarial_95_workflow.py"
    ]
    if (REPO / "bin" / "csbl").is_file():
        py_files.append(REPO / "bin" / "csbl")
    for pf in py_files:
        try:
            py_compile.compile(str(pf), doraise=True)
        except Exception as e:
            errors.append(f"Python syntax error in {pf.relative_to(REPO)}: {e}")

    for p in REPO.rglob("*"):
        if not p.is_file() or ".git" in p.parts:
            continue
        if p.name in ("verify_manifests.py", "distill_template.py", "evolve_skill.py", "sync_skills.py"):
            continue
        if p.suffix.lower() not in {".md", ".py", ".json", ".yaml", ".yml", ".sh", ".toml", ".txt", ".css", ".html"}:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if SECRET_RE.search(txt):
            errors.append(f"Potential secret/phone detected in {p.relative_to(REPO)}")
        if (
            p.name not in ("CHANGELOG.md", "image_asset_gen.py", "test_correct_engine.py", "RULE_ENFORCEMENT_TABLE.md")
            and p.suffix.lower() in {".py", ".example", ".md"}
            and p.name != ".env"
            and LEGACY_OPENAI_IMAGE_RE.search(txt)
        ):
            errors.append(
                f"Deprecated OpenAI image model ID in {p.relative_to(REPO)} -> "
                "Fix: set `OPENAI_IMAGE_MODEL=auto` (`gpt-image-2.6-sunburst` / `gpt-image-2.6-flare`) via `scripts/image_asset_gen.py` (`csbl image`)."
            )
        if (
            p.name not in ("CHANGELOG.md", "image_asset_gen.py", "test_correct_engine.py", "RULE_ENFORCEMENT_TABLE.md")
            and p.suffix.lower() in {".py", ".example", ".md"}
            and p.name != ".env"
            and LEGACY_GEMINI_IMAGE_RE.search(txt)
        ):
            errors.append(
                f"Deprecated Gemini image model ID in {p.relative_to(REPO)} -> "
                "Fix: set `GEMINI_IMAGE_MODEL=auto` (`gemini-nano-banana-3` / Nano Banana 3) via `scripts/image_asset_gen.py` (`csbl image`)."
            )

    # 4. Run bundled behavioral guard tests (EN manuscript + KO report + reference existence + pstack /correct)
    proof_tests = [
        REPO / "skills" / "csbl-style-editor" / "scripts" / "test_style_guards.py",
        REPO / "skills" / "csbl-english-seminar-deck" / "scripts" / "test_editability_guards.py",
        REPO / "scripts" / "test_korean_report_guards.py",
        REPO / "scripts" / "test_verify_references.py",
        REPO / "scripts" / "test_correct_engine.py",
    ]
    passed_suites = 0
    failed_suites = 0
    for gt in proof_tests:
        if gt.is_file():
            tr = subprocess.run([sys.executable, str(gt)], capture_output=True, text=True, check=False)
            if tr.returncode != 0:
                errors.append(f"Guard proof tests failed ({gt.relative_to(REPO)}):\n{tr.stderr[-400:]}")
                failed_suites += 1
            else:
                passed_suites += 1
    guard_tests_ok = "FAILED" if failed_suites else (f"PASS ({passed_suites} suites)" if passed_suites else "skipped")

    # 5. Enforce pstack `/correct` structural rule table & expired exception audit
    ce_script = REPO / "scripts" / "correct_engine.py"
    if ce_script.is_file():
        cr = subprocess.run([sys.executable, str(ce_script), "audit", "--json"], capture_output=True, text=True, check=False)
        if cr.returncode != 0:
            errors.append(f"pstack /correct rule audit failed:\n{cr.stdout[-400:]}{cr.stderr[-200:]}")

    global_chars = sum(len((REPO / f).read_text(encoding="utf-8")) for f in ("CLAUDE.md", "AGENTS.md", "GEMINI.md") if (REPO / f).is_file())
    print("=== CSBL Manifest, Frontmatter & Context-Load Verifier ===")
    print(f"  Synced version     : {next(iter(versions.values()), 'unknown')} ({len(versions)} files)")
    print(f"  Registered skills  : {len(skill_dirs)} total ({len(skill_dirs) - manual_only_count} model-invoked, {manual_only_count} manual-only)")
    print(f"  Always-loaded desc : {always_loaded_chars:,} chars (~{always_loaded_chars // 3:,} tokens est.)")
    print(f"  Global steering    : {global_chars:,} chars total ({global_chars // 3:,} chars/tool avg)")
    print(f"  Python scripts OK  : {len(py_files)}")
    print(f"  Style guard tests  : {guard_tests_ok}")
    print(f"  Errors / Warnings  : {len(errors)} / {len(warnings)}")
    for w in warnings:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  ERROR {e}")

    if errors or (args.strict and warnings):
        return 1
    print("\nPASS: All manifests, frontmatters, versions, and Python scripts verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
