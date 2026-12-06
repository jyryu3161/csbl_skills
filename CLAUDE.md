# CLAUDE.md — CSBL Skills Operating Manual for Claude Code

This repository (`csbl_skills` v2.2) ships **22 cross-LLM `csbl-*` skills**, **4 Claude Code plugin slash commands**, and the unified **`csbl` CLI** designed for identical publication-grade quality across **Claude Code**, **OpenAI Codex**, and **Antigravity (Gemini)**.

## Setup & Plugin Discovery
- **Plugin Install**: `/plugin marketplace add https://github.com/jyryu3161/csbl_skills` → `/plugin install csbl-skills`
- **Universal Symlink + CLI Install**: `bash install.sh --claude` (or `bash install.sh` for all 3 tools + `~/.local/bin/csbl`)
- **Slash Commands**: `/csbl-skills:csbl-run`, `/csbl-skills:csbl-compare`, `/csbl-skills:csbl-refine`, `/csbl-skills:csbl-evolve`

## Mandatory Execution Standards
1. **Pre-Flight Scoping Gate (`docs/PREFLIGHT_PROTOCOL.md`)**: When a request is underspecified, ask 1 concise clarifying message covering (a) domain/regulatory research (`facts.md`), (b) single-tool vs 3-LLM Arena compare, (c) refinement rounds (`1–3`), and (d) Peer-2 target score (`>= 95`, `Auto High = 0`).
2. **Model selection on biomedical/toxicology topics**: Prefer `sonnet` (`CSBL_CLAUDE_MODEL=sonnet` in `.env`) to avoid Opus false-positive `[bio]` safety interruptions on benign ADME/toxicology/AI-NAMs research.
3. **Programmatic builders & pre-exit visual QA**: Always use the skill's bundled Python builders (`pptx_navy_kit.py`, `hwpx_navy_kit.py`, `svg_figure_kit.py`, `ng_plot_kit.py`, `lecture_deck_kit.py`, `academic_talk_kit.py`, `audit_manuscript_style.py`) and inspect rendered PNG previews with `Read` before finishing.
4. **3-LLM Arena, Refinement & Repo Evolution**: Use `csbl run --mode compare --rounds 3 --target 95.0 --distill` to benchmark alongside Codex & Gemini, then promote winning templates into `csbl_skills` via `csbl evolve`.
