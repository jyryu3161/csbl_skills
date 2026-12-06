#!/usr/bin/env python3
"""env_loader — Portable .env loader & cross-platform tool/path resolver for csbl_skills."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_csbl_env(extra_dirs: list[str] | None = None) -> dict[str, str]:
    """Load .env files (cwd -> extra_dirs -> REPO_ROOT) without overwriting already-exported env vars."""
    candidates = [Path.cwd() / ".env"]
    for d in (extra_dirs or []):
        candidates.append(Path(d) / ".env")
    candidates.append(REPO_ROOT / ".env")
    loaded = {}
    for p in candidates:
        if not p.is_file():
            continue
        for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ and v != "":
                os.environ[k] = v
                loaded[k] = v
    return loaded


def find_chrome() -> str | None:
    env_p = os.environ.get("CSBL_CHROME_PATH", "").strip()
    cands = [
        env_p,
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
    ]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def find_gemini_cli() -> str | None:
    pref = os.environ.get("CSBL_GEMINI_CLI", "auto").strip().lower()
    if pref in ("agy", "gemini"):
        return shutil.which(pref)
    return shutil.which("agy") or shutil.which("gemini")


def repo_root() -> Path:
    return REPO_ROOT


def skills_dir() -> Path:
    return REPO_ROOT / "skills"
