# Changelog — `csbl_skills`

All notable releases and skill evolutions of the CSBL Cross-LLM Skill Suite are recorded here.

## [2.4.0] — 2026-12-07 — Tier-1 PI & Bio-Pipeline Skills (30 Total) + Cross-Project `csbl sync`
- **Cross-Project / Multi-Session Skill Sync (`scripts/sync_skills.py`, `csbl sync`, `csbl-skill-sync`, `commands/csbl-sync.md`)**: Callable from any project directory to audit 3-tool symlinks & detached local copies, scan for PII/secrets/hardcoded paths/`CSBL_PRIVATE_BLOCKLIST`, append sanitized lessons into `LEARNED_RULES.md` or `docs/NEGATIVE_RULE_LEDGER.md`, run `csbl verify --strict`, and safely `git pull --rebase` + commit + push (`--push`) or pull + relink on other PCs (`--pull`).
- **4 New Tier-1 PI & Bio-Pipeline Skills (30 `csbl-*` skills total: 25 auto + 5 manual)**:
  - `csbl-grant-narrative-writer`: Rubric-mapped Korean national R&D grant proposal narrative writer bridging `csbl-grant-rfp-analyzer` and `csbl-proposal-figures`.
  - `csbl-literature-radar`: PubMed/bioRxiv/PDF weekly radar, Journal Club deep-dive cards, 3 CSBL lab application ideas (2-week pilots), and zero-hallucination BibTeX.
  - `csbl-student-mentoring-review`: Constructive advisor review for student drafts/slides (3 strengths, Top 5 logic/leakage gaps, figure/slide fixes, P0–P2 DoD action plan).
  - `csbl-gem-omics-pipeline`: Organism-agnostic SOP covering GEM curation (HiGHS, dual EGC scan, memote, KO 4 gates), Bulk RNA-seq isoform switches (DTE vs DTU, DRIMSeq+stageR, causal GWAS/eQTL), and TF driver discovery (decoupleR ULM + mandatory expression cross-check).
- **Suite E 3-LLM Benchmark (12 Runs / 36 Blind Judgments, Round 1 `medium` Effort)**: Verified all 4 Tier-1 skills (100% completion, 0 High defects, 0 AI clichés, 0 em-dashes): `csbl-literature-radar` **Codex 96.25**, `csbl-student-mentoring-review` **Codex 92.92**, `csbl-grant-narrative-writer` **Codex 90.50**, `csbl-gem-omics-pipeline` **Claude 87.50** (Codex Judge 51.0/60). Folded auto-audit findings directly back into `SKILL.md`.
- **Installer Upgrade (`install.sh`)**: Automatically symlinks all 5 Claude plugin slash commands (`commands/csbl-*.md`) into `~/.claude/commands/` alongside all 30 skills across Claude Code, Codex, and Antigravity.

## [2.3.1] — 2026-12-07 — 5-Domain Model × Effort Benchmark (60 Cells / 180 Judgments) & README Overhaul
- **New `csbl benchmark-efforts` CLI (`scripts/benchmark_efforts.py`) & `--effort` Support**: Added end-to-end reasoning-effort control (`low`, `medium`, `high`, `xhigh`) across Claude Code (`--effort`), OpenAI Codex (`model_reasoning_effort`), and Antigravity (`gemini-4-neon-<effort>`).
- **60-Cell / 180-Judgment 5-Domain Effort Benchmark**: Tested all 3 models × 4 effort tiers across `csbl-peer-review-referee`, `csbl-academic-paper-style-editor` (KO→EN), `csbl-proposal-figures` (16:9), `csbl-gov-proposal-kit` (`gov_bundle`), and `csbl-research-report` (`report_bundle`). All 3 models peaked at `medium` on 5-domain mean Peer-2 (`Codex 89.96`, `Gemini 88.93`, `Claude 88.70`), raising mean quality `+1.75 pts` while cutting latency `-32.2%` vs `high`. Updated `.env.example` defaults accordingly.
- **First-Class `gov_bundle` Evaluator & `150mm` SVG Unit Fix**: Added dedicated `gov_bundle` rubric/audit to `eval_benchmark.py` and fixed `svg_figure_kit.py` `viewBox`/unit parsing (`150mm`).
- **README & Onboarding Upgrade**: Expanded all 25 `csbl-*` skills with clear Korean/English roles, natural-language usage prompts, and output formats; added explicit `OPENAI_API_KEY` (`gpt-image-1`) setup instructions and Task × Effort cheat sheet.

## [2.3.0] — 2026-12-06 — Empirically Validated Multi-Harness Architecture Release
Adopts quantitatively verified architectural patterns from `google/elephant-goldfish-model`, `deepseek-ai/deepseek-harness`, and `mattpocock/skills` (36 controlled blind 3-LLM A/B judgments; features that regressed in A/B testing were explicitly rejected):
- **Stateless Goldfish Triage + Negative-Rule Ledger (`scripts/refine_loop.py`, `docs/NEGATIVE_RULE_LEDGER.md`, `csbl-goldfish-review`)**: Deduplicates multi-judge critiques in a fresh stateless context and classifies `PROPOSE FIX / CONTEST / DECLINE` before applying edits (verified `+2.25 Peer-2` / `+13.50 pt` swing vs raw dump, `3.4×` faster apply).
- **Deterministic Mechanical Pre-Guard (`scripts/mechanical_guard.py`, `csbl guard`)**: Zero-LLM `<1 ms` pre-judge fixer for safe mechanical defects (`µ→μ`, em-dash, safe AI phrases; verified `+2.0 Auto / +1.75 Peer-2`, reaching `95.50/100`).
- **Append-Only JSONL Event Log, `--resume` & `csbl fork` (`scripts/run_log.py`)**: Single-source-of-truth `events.jsonl` across `run_3llm_compare.py` and `refine_loop.py` enabling `0.055 ms` resume lookup and What-If branching.
- **Native 3-Tool Plugin Manifests + Verifier (`.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `.gemini/styleguide.md`, `scripts/verify_manifests.py`)**: Enables native `agy plugin install`, `claude plugin install`, and `codex plugin add`, verified by `csbl verify --strict`.
- **Context-Load Pruning (`-41.2%` per-turn tokens) & 3 New Manual Utilities (`csbl-goldfish-review`, `csbl-handoff`, `csbl-drift-check`)**: Expanded to 25 `csbl-*` skills while reducing always-loaded per-turn chars from `8,359` → `4,913` via `disable-model-invocation: true`, concise descriptions, and lean `CLAUDE.md`/`AGENTS.md`/`GEMINI.md`.
- **Frontier Design-Tree Grilling & `GLOSSARY.md`**: Upgraded `docs/PREFLIGHT_PROTOCOL.md` and `csbl-workflow-orchestrator` to structured `Q1/Q2 + ➡️` rounds separating agent fact lookup from human decisions.
- **Benchmark Harness Fixes (`scripts/eval_benchmark.py`)**: Raised document extraction budget `8k → 24k chars` and excluded `YYYY.MM` calendar dates from `extract_key_numbers()`.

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
