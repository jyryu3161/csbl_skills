# GEMINI.md — CSBL Skills Operating Manual for Antigravity (Gemini)

This repository (`csbl_skills` v2.2) provides **22 cross-LLM `csbl-*` skills** and the unified **`csbl` CLI** engineered to run identically across **Antigravity (Gemini)**, **Claude Code**, and **OpenAI Codex**.

## Setup & Discovery
- Run `bash install.sh --antigravity` (or `bash install.sh` for all 3 tools) to symlink all 22 `csbl-*` skills into `~/.gemini/config/skills/` and install `~/.local/bin/csbl`.
- Invoke `/csbl-workflow-orchestrator` (or any `/csbl-...` skill) directly inside Antigravity.

## Mandatory Execution Standards
1. **Pre-Flight Scoping Gate (`docs/PREFLIGHT_PROTOCOL.md`)**: Before writing on an underspecified request, clarify (a) whether domain/regulatory research into `facts.md` should run first, (b) single-tool execution vs calling all 3 LLMs (`csbl run --mode compare`) to pick the Peer-2 winner, (c) refinement rounds (`1–3`), and (d) target score (`>= 95`, `Auto High = 0`).
2. **Cross-Tool Orchestration from Inside Antigravity**: You can stay in Antigravity to execute directly OR invoke `csbl run --mode compare --rounds 3 --target 95.0 --distill` to dispatch Claude, Codex, and Gemini in parallel, pick the blind Peer-2 winner, refine up to 3 rounds, and distill a Golden Template!
3. **Self-Bias Guard**: Benchmarks measured Gemini self-judging averaging `+6.75 pts` above Peer-2 (`claude` + `codex`). Never pass a deliverable on Gemini self-judging alone—validate with `scripts/eval_benchmark.py --judges claude,codex,gemini` and track `total_peer` + `auto_high_issues == 0`.
4. **CLI & Model Defaults**: `scripts/env_loader.py` auto-detects `agy` or `gemini` (`CSBL_GEMINI_GEN_MODEL=gemini-4-neon-high`, `CSBL_GEMINI_JUDGE_MODEL=gemini-4-neon-medium`).
