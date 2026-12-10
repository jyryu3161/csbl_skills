#!/usr/bin/env python3
"""doctor — Commercial-grade environment verifier for csbl_skills (fresh machine & team onboarding)."""
from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env_loader  # noqa: E402


def main() -> int:
    env_loader.load_csbl_env()
    is_mac = platform.system() == "Darwin"
    print("=== CSBL Skills Environment Doctor (v2.2) ===")
    print(f"OS / Arch: {platform.system()} {platform.machine()}")
    print(f"Repo root: {env_loader.repo_root()}")
    print(f"Python   : {sys.version.split()[0]} ({sys.executable})\n")

    missing_core = []
    missing_opt = []

    print("[1] Core Python Packages")
    for mod, pkg in [
        ("matplotlib", "matplotlib"), ("seaborn", "seaborn"), ("scipy", "scipy"),
        ("pandas", "pandas"), ("numpy", "numpy"), ("pptx", "python-pptx"),
        ("PIL", "Pillow"), ("yaml", "PyYAML"), ("lxml", "lxml"),
        ("bs4", "beautifulsoup4"), ("fontTools", "fonttools"),
    ]:
        try:
            __import__(mod)
            print(f"  OK    {pkg}")
        except Exception:
            print(f"  MISS  {pkg:16s} -> pip install {pkg}")
            missing_core.append(pkg)

    print("\n[2] Optional Python Packages (DOCX Track Changes / Direct Image API)")
    for mod, pkg, why in [
        ("docx", "python-docx", "Clean+Tracked DOCX manuscript builds"),
        ("openai", "openai", "Optional OpenAI GPT Image 2.6+ fallback (default: Gemini Nano Banana 3 via stdlib)"),
    ]:
        try:
            __import__(mod)
            print(f"  OK    {pkg:16s} ({why})")
        except Exception:
            print(f"  INFO  {pkg:16s} not installed ({why})")
            missing_opt.append(pkg)

    print("\n[3] Rendering & Visual QA Tools")
    for bin_name, mac_hint, linux_hint in [
        ("soffice", "brew install --cask libreoffice", "sudo apt install libreoffice"),
        ("pdftoppm", "brew install poppler", "sudo apt install poppler-utils"),
        ("pdffonts", "brew install poppler", "sudo apt install poppler-utils"),
        ("kordoc", "npm install -g kordoc", "npm install -g kordoc"),
    ]:
        p = shutil.which(bin_name)
        hint = mac_hint if is_mac else linux_hint
        print(f"  {'OK  ' if p else 'WARN'}  {bin_name:10s} {p or 'not found -> ' + hint}")
    chrome = env_loader.find_chrome()
    print(f"  {'OK  ' if chrome else 'WARN'}  {'chrome':10s} {chrome or 'not found -> install Chrome or set CSBL_CHROME_PATH in .env'}")

    print("\n[4] Korean & Academic Typography")
    try:
        import matplotlib.font_manager as fm
        avail = {f.name for f in fm.fontManager.ttflist}
        for fname in ["NanumSquare", "Pretendard", "NanumGothic", "AppleGothic", "Arial"]:
            hit = any(fname.lower() in a.lower() for a in avail)
            print(f"  {'OK  ' if hit else 'INFO'}  {fname}")
    except Exception:
        print("  WARN  Could not inspect matplotlib fonts")

    print("\n[5] Cross-LLM CLIs, `csbl` CLI & .env Configuration")
    csbl_bin = shutil.which("csbl") or (str(env_loader.repo_root() / "bin" / "csbl") if (env_loader.repo_root() / "bin" / "csbl").is_file() else None)
    print(f"  {'OK  ' if csbl_bin else 'WARN'}  CLI {'csbl':8s} {csbl_bin or 'run bash install.sh'}")
    for cli in ["claude", "codex", "agy", "gemini"]:
        p = shutil.which(cli)
        print(f"  {'OK  ' if p else 'INFO'}  CLI {cli:8s} {p or 'not found in PATH (optional if using other LLM tool)'}")
    for key in [
        "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
        "CSBL_CLAUDE_MODEL", "CSBL_DEFAULT_MODE", "CSBL_DEFAULT_ROUNDS", "CSBL_DEFAULT_TARGET_SCORE",
        "CSBL_PAPER_CORPUS_DIR",
    ]:
        val = os.environ.get(key, "")
        shown = "SET" if ("KEY" in key and val) else (val if val else "default/unset")
        print(f"  {'OK  ' if val else 'INFO'}  ENV {key:26s} ({shown})")

    print("\n[6] Registered csbl-* Skills & Plugin Commands")
    sdir = env_loader.skills_dir()
    skills = sorted(d.name for d in sdir.iterdir() if d.is_dir() and (d / "SKILL.md").is_file())
    bad_names = [s for s in skills if not s.startswith("csbl-")]
    cdir = env_loader.repo_root() / "commands"
    cmds = sorted(p.name for p in cdir.glob("*.md")) if cdir.is_dir() else []
    print(f"  Skills  : {len(skills)} csbl-* skills (non-csbl prefix: {len(bad_names)})")
    print(f"  Commands: {len(cmds)} Claude plugin slash commands ({', '.join(cmds)})")
    if bad_names:
        print(f"  ERROR non-csbl skills: {bad_names}")
        return 2

    if missing_core:
        print(f"\nInstall missing core Python packages:\n  python3 -m pip install -r {env_loader.repo_root() / 'requirements.txt'}")
        return 1
    if missing_opt:
        print(f"\nOptional packages not installed ({', '.join(missing_opt)}): install via `pip install {' '.join(missing_opt)}` if needed.")
    print("\nDoctor complete: Ready for cross-LLM execution across Claude Code, Codex, and Antigravity!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
