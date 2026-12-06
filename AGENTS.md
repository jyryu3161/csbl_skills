# AGENTS.md — CSBL Skills Operating Manual for OpenAI Codex

This repository (`csbl_skills` v2.2) provides **22 cross-LLM `csbl-*` skills** and the unified **`csbl` CLI** engineered to run identically across **OpenAI Codex**, **Claude Code**, and **Antigravity (Gemini)**.

## Setup & Discovery
- Run `bash install.sh --codex` (or `bash install.sh` for all 3 tools) to symlink all 22 `csbl-*` skills into `~/.agents/skills/` and install `~/.local/bin/csbl`.
- Invoke explicitly (`$csbl-workflow-orchestrator`, `$csbl-academic-paper-style-editor`, `$csbl-gov-proposal-kit`, `$csbl-proposal-figures`, `$csbl-research-report`, `$csbl-grant-rfp-analyzer`, `$csbl-peer-review-referee`, etc.) or let Codex match by description.

## Mandatory Execution Standards
1. **Pre-Flight Scoping Gate (`docs/PREFLIGHT_PROTOCOL.md`)**: Before drafting underspecified tasks, ask 1 short clarifying turn to lock domain research (`facts.md`), execution mode (`single` vs `compare` across Claude·Codex·Gemini), refinement rounds (`1–3`), and target Peer-2 score (`>= 95`).
2. **Zero platform lock-in**: Every skill bundles its own Python kits, style references, and deterministic validators. For KO→EN paper translation or English editing, run `csbl manuscript` (`audit_manuscript_style.py --strict`).
3. **Environment variables**: `scripts/env_loader.py` automatically loads `.env` (`OPENAI_API_KEY`, `CSBL_DEFAULT_ROUNDS`, `CSBL_DEFAULT_TARGET_SCORE`, etc.).
4. **Pre-exit visual audit & evolution**: Inspect rendered PNGs (LibreOffice / Chrome / kordoc) before finishing. For 95+ winning deliverables, extract reusable templates via `csbl distill` and evolve the repo via `csbl evolve --apply --push`.
