#!/usr/bin/env python3
"""colab_nb_kit.py — Programmatic Google Colab (.ipynb nbformat 4.5) builder & headless cell validator."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def _to_source_lines(text: str) -> list[str]:
    clean = text.strip("\n")
    if not clean:
        return []
    lines = clean.splitlines(keepends=True)
    return lines


class ColabNotebookBuilder:
    """Build clean, Colab-compatible nbformat 4.5 Jupyter notebooks with cell tagging."""

    def __init__(self, title: str, colab_name: str = ""):
        self.title = title
        self.colab_name = colab_name or f"{title}.ipynb"
        self.cells: list[dict[str, Any]] = []
        self._cid = 0

    def _next_id(self) -> str:
        self._cid += 1
        return f"cell-{self._cid:03d}"

    def add_markdown(self, md: str, tags: list[str] | None = None):
        meta: dict[str, Any] = {}
        if tags:
            meta["tags"] = tags
        self.cells.append({
            "cell_type": "markdown",
            "id": self._next_id(),
            "metadata": meta,
            "source": _to_source_lines(md),
        })

    def add_code(self, code: str, tags: list[str] | None = None):
        meta: dict[str, Any] = {}
        if tags:
            meta["tags"] = tags
        self.cells.append({
            "cell_type": "code",
            "id": self._next_id(),
            "execution_count": None,
            "metadata": meta,
            "outputs": [],
            "source": _to_source_lines(code),
        })

    def to_dict(self) -> dict[str, Any]:
        return {
            "nbformat": 4,
            "nbformat_minor": 5,
            "metadata": {
                "colab": {
                    "name": self.colab_name,
                    "provenance": [],
                    "toc_visible": True,
                },
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3",
                },
                "language_info": {
                    "name": "python",
                    "version": "3.12",
                },
            },
            "cells": self.cells,
        }

    def save(self, path: str | Path):
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9_-]{20,}", "Possible OpenAI/OpenRouter secret key"),
    (r"AIza[0-9A-Za-z_-]{30,}", "Possible Google API key"),
    (r"ghp_[A-Za-z0-9]{20,}", "Possible GitHub PAT"),
]


def validate_notebook(ipynb_path: str | Path, execute: bool = False) -> tuple[bool, dict[str, Any]]:
    p = Path(ipynb_path)
    nb = json.loads(p.read_text(encoding="utf-8"))
    errs: list[str] = []
    warns: list[str] = []

    if nb.get("nbformat") != 4:
        errs.append(f"nbformat must be 4, got {nb.get('nbformat')}")
    if "colab" not in nb.get("metadata", {}):
        warns.append("metadata.colab missing")

    cells = nb.get("cells", [])
    md_cells = [c for c in cells if c.get("cell_type") == "markdown"]
    code_cells = [c for c in cells if c.get("cell_type") == "code"]
    if len(md_cells) < 3:
        errs.append(f"Too few markdown cells ({len(md_cells)})")
    if len(code_cells) < 3:
        errs.append(f"Too few code cells ({len(code_cells)})")

    # Secret scan
    full_src = "\n".join("".join(c.get("source", [])) for c in cells)
    for pat, label in SECRET_PATTERNS:
        if re.search(pat, full_src):
            errs.append(f"Hardcoded secret detected: {label}")

    exec_summary = {"executed": False, "cells_run": 0, "cells_skipped": 0, "stdout_tail": ""}

    if execute and not errs:
        script_parts = [
            "import sys, os",
            "os.environ.setdefault('MPLBACKEND', 'Agg')",
        ]
        cells_run = 0
        cells_skipped = 0
        for idx, c in enumerate(code_cells, 1):
            tags = c.get("metadata", {}).get("tags", [])
            src = "".join(c.get("source", []))
            if "skip-local-test" in tags or "student-todo" in tags:
                cells_skipped += 1
                continue
            # Filter Colab shell magics (!pip / %...) safely during local script execution
            cleaned_lines = []
            for line in src.splitlines():
                stripped = line.lstrip()
                if stripped.startswith("!") or stripped.startswith("%"):
                    cleaned_lines.append(f"# [magic skipped locally] {line}")
                else:
                    cleaned_lines.append(line)
            script_parts.append(f"\n# === CODE CELL {idx} ({c.get('id', '')}) ===")
            script_parts.append(f"print('>>> [CELL {idx}] START')")
            script_parts.append("\n".join(cleaned_lines))
            script_parts.append(f"print('>>> [CELL {idx}] OK')")
            cells_run += 1

        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
            tf.write("\n".join(script_parts) + "\n")
            tmp_py = tf.name

        try:
            res = subprocess.run(
                [sys.executable, tmp_py],
                capture_output=True,
                text=True,
                timeout=60,
            )
            exec_summary["executed"] = True
            exec_summary["cells_run"] = cells_run
            exec_summary["cells_skipped"] = cells_skipped
            exec_summary["returncode"] = res.returncode
            exec_summary["stdout_tail"] = "\n".join(res.stdout.splitlines()[-25:])
            if res.returncode != 0:
                errs.append(f"Notebook execution failed (exit {res.returncode}):\n{res.stderr.strip()}")
        finally:
            os.unlink(tmp_py)

    report = {
        "path": str(p),
        "total_cells": len(cells),
        "markdown_cells": len(md_cells),
        "code_cells": len(code_cells),
        "errors": errs,
        "warnings": warns,
        "execution": exec_summary,
        "pass": len(errs) == 0,
    }
    return len(errs) == 0, report


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: colab_nb_kit.py <notebook.ipynb> [--execute]")
        sys.exit(2)
    ok, rep = validate_notebook(sys.argv[1], execute=("--execute" in sys.argv[2:]))
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    sys.exit(0 if ok else 1)
