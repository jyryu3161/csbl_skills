---
description: "Iteratively refine an existing CSBL deliverable for 2-3 rounds using 3-LLM blind defect checklists until Peer-2 >= target (default 95.0)"
---

Execute `csbl refine` (`scripts/refine_loop.py`) on the deliverable directory specified in `$ARGUMENTS`:

1. Confirm target `--kind`, `--run-dir`, verified `--facts`, `--generator` (`claude|codex|gemini`), `--max-rounds` (default `3`), and `--target` (default `95.0`).
2. Patch existing build scripts/SVG/HWPX/PPTX/HTML/manuscript **in place** against every `AUTO` and `High`/`Med` judge checklist item without rewriting from scratch.
3. Re-render previews, re-score blindly, and report the Round 1 -> Round N score progression (`Auto`, `Peer-2`, `Self-Bias Δ`).
4. Once `Peer-2 >= target` and `Auto High = 0`, offer `csbl distill` to extract the Golden Template & prompt.
