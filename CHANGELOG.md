# Changelog — `csbl_skills`

All notable releases and skill evolutions of the CSBL Cross-LLM Skill Suite are recorded here.

## [2.2.0] — 2026-12-06 — Commercial-Grade Cross-LLM Plugin, CLI & Evolution Release
- **Unified `csbl` CLI (`bin/csbl`, `scripts/csbl_cli.py`, `pyproject.toml`)**: Added `csbl doctor`, `csbl setup`, `csbl list`, `csbl research`, `csbl run`, `csbl compare`, `csbl refine`, `csbl manuscript`, `csbl distill`, and `csbl evolve` for zero-friction onboarding on fresh computers and across new lab members.
- **Pre-Flight Scoping & Domain Research Gate (`docs/PREFLIGHT_PROTOCOL.md`, `csbl-workflow-orchestrator`)**: Added 22nd flagship skill `csbl-workflow-orchestrator` and propagated Pre-Flight ambiguity checks (single vs 3-LLM Arena, 1–3 refinement rounds, target Peer-2 score, optional domain/regulatory research into `facts.md`) across all 22 `csbl-*` skills.
- **Golden Template Distillation & Continuous GitHub Evolution (`scripts/distill_template.py`, `scripts/evolve_skill.py`)**: Extract reusable prompts, checklists, and build scaffolding from 95+ winning runs and promote them cleanly back into `csbl_skills` with automated hygiene checks.
- **Monotonic Multi-Round Refinement Guard (`scripts/refine_loop.py`)**: Added Safe Best-Round Checkpointing with automatic rollback (prevents multi-round over-correction regressions), explicit manuscript anti-audit-injection guard, and graceful timeout handling.
- **Claude Code Plugin Slash Commands (`commands/`)**: Added `/csbl-skills:csbl-run`, `/csbl-skills:csbl-compare`, `/csbl-skills:csbl-refine`, and `/csbl-skills:csbl-evolve`.
- **Full 3-LLM Portability for Paper Editing & National Gov Proposals**: Added `skills/csbl-academic-paper-style-editor/scripts/run_3llm_manuscript_loop.py`, `.env`-aware `agy`/`gemini` + Claude `sonnet` defaults in `csbl-gov-proposal-kit/scripts/judge.py`, and Python 3.10/3.11 syntax fix in `hwpx_navy_kit.py`.
- **Expanded Catalog (22 `csbl-*` skills)**: Added unified `csbl-analysis-report` (4→1), `csbl-explainer-video` (2→1), and 4 new PI workflow skills (`csbl-grant-rfp-analyzer`, `csbl-peer-review-referee`, `csbl-course-syllabus-quiz`, `csbl-patent-disclosure`).
- **Onboarding & Governance Docs**: Added `docs/ONBOARDING.md`, `docs/EVOLUTION_GUIDE.md`, `.env.example`, and upgraded `install.sh`.

## [2.1.0] — 2026-12-06 — 16:9 Widescreen Research Proposal Figures
- Upgraded `csbl-proposal-figures` (`svg_figure_kit.py`) default canvas to **16:9 widescreen (`2240 × 1260 px`, 379 dpi @ 150 mm)** for seamless reuse across grant narratives and 16:9 selection decks.

## [2.0.0] — 2026-12-06 — Programmatic Kits & AI NAMs 21-Run Cross-LLM Upgrade
- Replaced starter-template placeholder filling with programmatic Python builders (`pptx_navy_kit.py`, `hwpx_navy_kit.py`, `lecture_deck_kit.py`, `academic_talk_kit.py`, `ng_plot_kit.py`, `ssu-theme-v2.css`, `check_note_v2.py`) and mandatory visual self-audit loops.
- Verified across 7 categories × 3 LLMs (21 deliverables, 63 blind judgments): Codex avg Peer-2 **93.7 (+6.74)**, Claude **91.7 (+1.46)**, Gemini **87.0 (+4.20)**.
