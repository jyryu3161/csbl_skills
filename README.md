# CSBL Skills (`csbl_skills`)

> **Commercial-Grade Cross-LLM Research, Manuscript, Grant Proposal, Teaching & PI Operating Suite**  
> Identical, publication-grade output quality across **Antigravity (Gemini)**, **Claude Code**, and **OpenAI Codex**.

![Version](https://img.shields.io/badge/version-2.3.0-1B365D)
![Skills](https://img.shields.io/badge/skills-25%20csbl--*-0072B2)
![Compatibility](https://img.shields.io/badge/plugins-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex-009E73)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/license-MIT-4B5563)

[30-Second Install](#30-second-native-install-antigravity--claude-code--codex--fresh-pcs) &ensp;·&ensp;
[Architecture](#architecture-the-empirically-verified-quality-flywheel) &ensp;·&ensp;
[Daily Playbook & CLI](#daily-playbook--csbl-cli-reference) &ensp;·&ensp;
[25 Skills](#complete-catalog--25-csbl--skills) &ensp;·&ensp;
[Benchmarks & A/B Evidence](#empirical-benchmark-evidence-126-blind-3-llm-judgments) &ensp;·&ensp;
[Repository Layout](#repository-layout) &ensp;·&ensp;
[Onboarding](docs/ONBOARDING.md)

---

Developed by the **Computational Systems Biology Lab (CSBL), Soongsil University**, `csbl_skills` standardizes every high-value scientific and academic PI workflow—*Nature*-tier English manuscript editing and KO→EN zero-translationese drafting, national R&D grant proposals (HWPX + PPTX + 16:9 editable SVG figures), *Nature Genetics* Python data plots, interactive HTML lecture notes, RFP strategy, and peer-review refereeing—into one native **Cross-Harness Plugin + 25 Agent Skills + Unified `csbl` CLI**.

Any **new graduate student, new researcher/staff member, or fresh macOS/Linux workstation** can install it in one command and reproduce **90–95.5/100 (Peer-2 verified)** outputs across Antigravity, Claude Code, and OpenAI Codex.

---

## Architecture: The Empirically Verified Quality Flywheel

```mermaid
flowchart LR
  P0["Stage 0: Frontier Grilling\n(Design-tree Q1/Q2 + ➡️ defaults;\nagent looks up facts)"] --> P1["Stage 1: Domain Research\n(`csbl research` -> `facts.md`\n+ canonical `GLOSSARY.md`)"]
  P1 --> P2["Stage 2: Execution + Pre-Guard\nSingle OR 3-LLM Arena (`--resume`)\n-> `csbl guard --apply` (<1 ms)"]
  P2 --> P3["Stage 3: Blind 3-LLM Audit\n40-pt Auto + 60-pt Peer-2\n(`Self-Bias Δ` separated)"]
  P3 --> P4["Stage 4: Goldfish Triage Refine\nStateless PROPOSE FIX / CONTEST\nvs Negative-Rule Ledger + Rollback"]
  P4 --> P5["Stage 5: Distill & Evolve\n`csbl distill` (Golden Template)\n-> `csbl evolve --apply --push`"]
  P5 -. "Compounds baseline quality\nfor every team member" .-> P0
```

### Six Engineering Pillars (Every One Quantitatively Benchmarked)
1. **Programmatic Builders Over Freehand Formatting**: Bundled deterministic Python kits (`pptx_navy_kit.py`, `hwpx_navy_kit.py`, `svg_figure_kit.py`, `ng_plot_kit.py`, `lecture_deck_kit.py`, `academic_talk_kit.py`, `ssu-theme-v2.css`) lifted deliverables **+11 to +20 pts** over starter-template filling.
2. **Frontier Design-Tree Grilling ([docs/PREFLIGHT_PROTOCOL.md](docs/PREFLIGHT_PROTOCOL.md))**: When a request is ambiguous, agents never guess blindly—they resolve scope, domain research, single vs 3-LLM Arena mode, round count (`1–3`), and target `Peer-2` score (`90 / 93 / 95+`) using numbered `Q1/Q2 + ➡️` defaults. Agents look up facts; humans make decisions.
3. **Deterministic Mechanical Pre-Guard (`csbl guard`, `<1 ms`, zero LLM cost)**: Fixes safe mechanical defects (`µ→μ`, em-dashes, safe AI phrases) before spending judge calls (**`+2.0 Auto / +1.75 Peer-2`, crossing `95.50/100`**).
4. **Stateless Goldfish Triage + Negative-Rule Ledger ([docs/NEGATIVE_RULE_LEDGER.md](docs/NEGATIVE_RULE_LEDGER.md))**: A fresh-context Goldfish synthesizer deduplicates 3-judge critiques and classifies `PROPOSE FIX / CONTEST / DECLINE` before patching (**`+2.25 Peer-2` / `+13.50 pt` swing vs raw dump, `3.4×` faster**), backed by **Safe Best-Round Checkpointing & Automatic Rollback**.
5. **Append-Only JSONL Event Log (`events.jsonl`)**: Single-source-of-truth execution log (`scripts/run_log.py`) delivering instant crash recovery (`--resume`, `0.055 ms` lookup) and What-If branching (`csbl fork`).
6. **Lean Always-Loaded Context (`-41.2%` per-turn tokens)**: Manual utility skills use `disable-model-invocation: true`, model-invoked descriptions are tightly pruned (`4,107 chars` across 21 auto skills), and `csbl verify --strict` enforces manifest, version, and frontmatter sync across all 3 harnesses.

---

## 30-Second Native Install (Antigravity · Claude Code · Codex · Fresh PCs)

See [docs/ONBOARDING.md](docs/ONBOARDING.md) for system rendering tools (LibreOffice, Poppler, Chrome, `kordoc`, Korean fonts) and first-day lab walkthroughs.

### Option A — Native Plugin Install (Per AI Tool)

<details open>
<summary><strong>Antigravity CLI (<code>agy</code>)</strong></summary>

```bash
agy plugin install https://github.com/jyryu3161/csbl_skills
```
</details>

<details open>
<summary><strong>Claude Code</strong> (25 skills + 4 slash commands: <code>/csbl-skills:csbl-run</code>, <code>compare</code>, <code>refine</code>, <code>evolve</code>)</summary>

```bash
claude plugin marketplace add jyryu3161/csbl_skills
claude plugin install csbl-skills@csbl-skills
```
</details>

<details open>
<summary><strong>OpenAI Codex CLI</strong> (via <code>.codex-plugin/plugin.json</code> &amp; <code>.agents/plugins/marketplace.json</code>)</summary>

```bash
codex plugin marketplace add jyryu3161/csbl_skills
codex plugin add csbl-skills@csbl-skills
```
</details>

### Option B — Universal All-in-One Setup (All 3 Tools + `csbl` CLI + Python Deps)
```bash
git clone https://github.com/jyryu3161/csbl_skills.git
cd csbl_skills

# Interactive setup: creates .env, symlinks all 25 skills to Claude/Codex/Antigravity, installs `csbl` CLI & deps
python3 scripts/csbl_cli.py setup --pip
```

Non-interactive / dry-run preview:
```bash
bash install.sh --dry-run              # Preview symlinks without modifying home dirs
bash install.sh --pip                  # Apply symlinks + install ~/.local/bin/csbl + pip deps
csbl doctor && csbl verify --strict    # Verify Python, rendering tools, Korean fonts, CLIs & 6 manifests
```

### Optional `.env` Configuration (Zero API Keys Required for Core Workflows)
Core vector SVG figures, matplotlib plots, HWPX/PPTX reports, interactive HTML, manuscript editing, and PI documents run **without external image API keys** using your signed-in local AI CLIs. Copy `.env.example` → `.env` (git-ignored) only to tune defaults or enable optional hybrid 3D biomedical illustrations (`scripts/image_asset_gen.py`):

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | Optional: `scripts/image_asset_gen.py` (transparent biomedical PNGs) | *(unset)* |
| `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` | Optional: direct API overrides (local CLIs work without these) | *(unset)* |
| `CSBL_CLAUDE_MODEL` | Claude model (`sonnet` prevents Opus `[bio]` false-positive blocks on ADME/tox) | `sonnet` |
| `CSBL_GEMINI_GEN_MODEL` / `JUDGE_MODEL` | Antigravity/Gemini generator & judge models | `gemini-4-neon-high` / `medium` |
| `CSBL_DEFAULT_MODE` / `ROUNDS` / `TARGET_SCORE` | Default `csbl run` workflow gates | `single` / `2` / `95.0` |
| `CSBL_PAPER_CORPUS_DIR` | Optional local 111-paper `exemplar_bank/` path (distilled profiles bundled) | *(bundled)* |

---

## Daily Playbook & `csbl` CLI Reference

### How to Use Across Antigravity, Claude Code, and Codex
1. **Stay in one tool (Fast Mode)**: Open Antigravity, Claude Code, or Codex and invoke `csbl-workflow-orchestrator` (or any specific `csbl-*` skill). Answer the 1-round `Q1/Q2 + ➡️` Frontier Grilling prompt to lock domain research, rounds, and target score.
2. **Run all 3 LLMs & pick the Peer-2 winner (Arena Mode)**: From inside any tool or terminal, run `csbl run --mode compare --rounds 3 --target 95.0 --resume --distill`. The harness executes Claude, Codex, and Gemini in parallel, runs `csbl guard --apply`, scores all 3 blindly (removing self-bias), refines the winner with **Goldfish Triage + automatic rollback**, and extracts a reusable `distilled_template/`.
3. **Switch tools mid-project without losing context**: Run `/csbl-handoff` to write a timestamped, PII-redacted handoff brief in `$TMPDIR` referencing `facts.md` and `events.jsonl`, then pick up seamlessly in another tool.
4. **Continuously personalize `csbl_skills` for your lab**: Run `csbl evolve --skill <csbl-*> --from-template <dir> --apply --push` to save validated 95+ templates and learned rules back into GitHub—every team member gets the upgrade on `git pull`.

### Core CLI Examples
```bash
# 1. End-to-end: Domain Research -> 3-LLM Arena (--resume) -> Mechanical Guard -> Goldfish Refine (>=95) -> Distill
csbl run \
  --skill csbl-project-deck --kind deck \
  --research-topic "AI NAMs hepatotoxicity QIVIVE and OECD QAF status" \
  --brief ./work/prompt.md --mode compare --rounds 3 --target 95.0 --resume --distill \
  --out-dir ./work/project_deck_arena

# 2. Manuscript KO->EN translation or English style editing across Claude, Codex, and Gemini
csbl manuscript --mode translate --input ./work/draft_ko.md --track ML_AI \
  --agents claude,codex,gemini --out-dir ./work/ms_arena

# 3. Zero-LLM deterministic mechanical pre-guard (<1 ms)
csbl guard ./work/ms_arena/codex --apply

# 4. What-If branch from an existing run (test another refiner/model without re-generating)
csbl fork --from-dir ./work/ms_arena/codex --out-dir ./work/ms_branch_claude --label try_claude
csbl refine --kind manuscript --run-dir ./work/ms_branch_claude --facts ./work/draft_ko.md --generator claude --max-rounds 3 --target 95.0

# 5. Distill a 95+ winner & evolve `csbl_skills` on GitHub
csbl distill --run-dir ./work/project_deck_arena/codex --skill csbl-project-deck --out-dir ./work/distilled
csbl evolve --skill csbl-project-deck --from-template ./work/distilled --name mfds_gold_v1 --apply --push
```

### Complete `csbl` CLI Reference (13 Commands)
| Command | Purpose |
|---|---|
| `csbl setup [--pip] [--yes] [--dry-run]` | Fresh-machine onboarding (`.env`, 25 skill symlinks across 3 tools, `csbl` CLI, `doctor`) |
| `csbl doctor` | Verifies Python packages, LibreOffice, Poppler, Chrome, `kordoc`, Korean fonts, CLIs, `.env` |
| `csbl verify [--strict]` | Validates all 6 plugin manifests, version sync, 25 `SKILL.md` frontmatters, 45 Python scripts, and context budget |
| `csbl list` | Displays all 25 `csbl-*` skills with version, `[auto]`/`[manual]` mode, and summary |
| `csbl research --topic "..." --out facts.md` | Compiles a citation-anchored domain & regulatory fact-sheet (`facts.md`) before drafting |
| `csbl guard <file_or_dir> [--apply] [--json]` | Zero-LLM `<1 ms` mechanical pre-guard (`µ→μ`, em-dash, safe AI phrase fixes + residual lint) |
| `csbl run --skill ... --mode single\|compare --rounds 1..3 --target 95 [--resume] [--distill]` | Flagship end-to-end orchestrator (Research → Single/3-LLM Arena → Guard → Goldfish Refine → Distill) |
| `csbl compare --skill ... --kind ... [--resume]` | Runs any skill identically across Claude · Codex · Gemini with `events.jsonl` resume & blind Peer-2 scoring |
| `csbl refine --kind ... --run-dir ... [--max-rounds 3] [--target 95] [--no-triage]` | Runs Stateless Goldfish Triage + in-place patching + Safe Best-Round Checkpointing & automatic rollback |
| `csbl fork --from-dir ... --out-dir ... [--label ...]` | Forks any completed run (`events.jsonl` + deliverables) into an isolated What-If branch |
| `csbl manuscript --mode translate\|revise --input ... --track ...` | 3-LLM KO→EN translation or English revision + `audit_manuscript_style.py --strict` |
| `csbl distill --run-dir ... --skill ... --out-dir ...` | Extracts `golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, `provenance.json`, and assets |
| `csbl evolve --skill ... --from-template ... [--apply] [--push]` | Hygiene-checked promotion of Golden Templates into `skills/<skill>/templates/`, `LEARNED_RULES.md`, `CHANGELOG.md` & GitHub |

**Claude Code Plugin Slash Commands (`commands/`):** `/csbl-skills:csbl-run` · `/csbl-skills:csbl-compare` · `/csbl-skills:csbl-refine` · `/csbl-skills:csbl-evolve`

---

## Complete Catalog — 25 `csbl-*` Skills

### 1. Orchestration, Review & Session Utilities (5)
| Skill | Ver | Mode | Deliverable & Purpose |
|---|---:|---|---|
| [`csbl-workflow-orchestrator`](skills/csbl-workflow-orchestrator/SKILL.md) | 2.3 | auto | Frontier Grilling (`Q1/Q2 + ➡️`) → domain research → single/3-LLM Arena → Goldfish refine → distill & evolve |
| [`csbl-goldfish-review`](skills/csbl-goldfish-review/SKILL.md) | 1.0 | manual | Stateless fresh-context Goldfish review + `PROPOSE FIX/CONTEST/DECLINE` triage vs Negative-Rule Ledger |
| [`csbl-handoff`](skills/csbl-handoff/SKILL.md) | 1.0 | manual | Cross-tool (Antigravity ↔ Claude ↔ Codex) timestamped, PII-redacted session handoff brief |
| [`csbl-drift-check`](skills/csbl-drift-check/SKILL.md) | 1.0 | manual | Data-to-document drift detector (`facts.md`/`data/*.csv` ↔ manuscripts, HWPX, PPTX) → dated drift report |
| [`csbl-skill-eval`](skills/csbl-skill-eval/SKILL.md) | 1.0 | manual | 40-pt deterministic audit + 60-pt blind 3-LLM regression harness with `Self-Bias Δ` tracking |

### 2. Manuscripts, Translation & Peer Review (4)
| Skill | Ver | Deliverable & Purpose |
|---|---:|---|
| [`csbl-academic-paper-style-editor`](skills/csbl-academic-paper-style-editor/SKILL.md) | 2.3 | High-impact journal English editor & KO→EN translator (111-paper 4-professor corpus, 8 sections, Clean+Tracked DOCX, 1-page cover letters, `run_3llm_manuscript_loop.py`) |
| [`csbl-peer-review-referee`](skills/csbl-peer-review-referee/SKILL.md) | 1.0 | International journal referee report (Decision, Leakage/Reproducibility Matrix, Major/Minor Comments, Editor Note) |
| [`csbl-rebuttal-letter`](skills/csbl-rebuttal-letter/SKILL.md) | 0.1 | Point-by-point journal revision response (`R1/R2`) mapped to exact page/line/figure changes |
| [`csbl-korean-writing-style`](skills/csbl-korean-writing-style/SKILL.md) | 1.0 | Unified Korean scientific prose spec (평서체 vs 개조식 separation + anti-AI lint) |

### 3. National Grants, 16:9 Proposal Figures & Patents (4)
| Skill | Ver | Deliverable & Purpose |
|---|---:|---|
| [`csbl-gov-proposal-kit`](skills/csbl-gov-proposal-kit/SKILL.md) | 1.1 | National R&D / BK21 / 특성화대학 150 mm figure (SVG+PNG) + A4 1-page HWPX + BK21 PPTX from one `content.json` |
| [`csbl-proposal-figures`](skills/csbl-proposal-figures/SKILL.md) | 2.1 | **16:9 widescreen (`2240×1260 px`, 379 dpi @ 150 mm)** editable SVG + PNG grant schematic (`svg_figure_kit.py`) |
| [`csbl-grant-rfp-analyzer`](skills/csbl-grant-rfp-analyzer/SKILL.md) | 1.0 | RFP Go/No-Go brief, rubric strategy table, KPI traceability matrix, budget/consortium split, Red-Team Top-5 defense |
| [`csbl-patent-disclosure`](skills/csbl-patent-disclosure/SKILL.md) | 1.0 | AI/bio invention disclosure, independent/dependent claims (method/system/medium), prior-art matrix, disclosure risk check |

### 4. Research Reports, Analysis & Scientific Plotting (3)
| Skill | Ver | Deliverable & Purpose |
|---|---:|---|
| [`csbl-research-report`](skills/csbl-research-report/SKILL.md) | 2.0 | 1:1 matched Modern Navy HWPX (평서체) + PPTX (개조식) + Nature Genetics Python plots + 9-col evidence KPI table |
| [`csbl-nature-plots`](skills/csbl-nature-plots/SKILL.md) | 1.0 | Multi-panel (`a–d`) *Nature Genetics* matplotlib figures directly from CSV/JSON (`ng_plot_kit.py`, 300 dpi PNG + SVG) |
| [`csbl-analysis-report`](skills/csbl-analysis-report/SKILL.md) | 2.0 | Unified standalone HTML technical & decision-grade report (Executive Summary + 7-col Decision Row Test + Base64 figures) |

### 5. Presentations & Editable Slide Replication (4)
| Skill | Ver | Deliverable & Purpose |
|---|---:|---|
| [`csbl-project-deck`](skills/csbl-project-deck/SKILL.md) | 2.0 | Grant selection / annual review PPTX built programmatically (`NavyDeck`) with auto-scaled covers & data charts |
| [`csbl-lecture-deck`](skills/csbl-lecture-deck/SKILL.md) | 2.0 | University Korean (SSU palette) & English EMI lecture PPTX (`lecture_deck_kit.py`) |
| [`csbl-research-talk`](skills/csbl-research-talk/SKILL.md) | 2.0 | International conference / seminar oral talk PPTX (`academic_talk_kit.py`, Assertion-Evidence + speaker notes) |
| [`csbl-image-to-pptx`](skills/csbl-image-to-pptx/SKILL.md) | 1.0 | Pixel-measured editable PowerPoint reconstruction of an existing diagram, slide screenshot, or scientific figure |

### 6. Interactive Education, Course Design, Video & Lab Ops (5)
| Skill | Ver | Deliverable & Purpose |
|---|---:|---|
| [`csbl-interactive-html`](skills/csbl-interactive-html/SKILL.md) | 2.0 | Single self-contained interactive lecture HTML (`ssu-theme-v2.css`, ≥4 seeded widgets, KaTeX, mobile 420px safe) |
| [`csbl-course-syllabus-quiz`](skills/csbl-course-syllabus-quiz/SKILL.md) | 1.0 | 15-week CLO-mapped syllabus, Python/Colab lab specs, Python-verified quantitative exam items + rubrics |
| [`csbl-explainer-video`](skills/csbl-explainer-video/SKILL.md) | 2.0 | 1920×1080 60fps deterministic SVG motion-graphics MP4 + offline Korean TTS (`sherpa-onnx`) + SRT + -18 LUFS audio |
| [`csbl-lab-meeting-minutes`](skills/csbl-lab-meeting-minutes/SKILL.md) | 0.1 | Structured lab/project meeting minutes with decisions, experiment owners, deadlines, and blockers |
| [`csbl-ml-reproducibility-audit`](skills/csbl-ml-reproducibility-audit/SKILL.md) | 0.1 | ML/bioinformatics code & data audit (leakage, scaffold/temporal split validity, fixed seeds, statistical rigor) |

---

## Empirical Benchmark Evidence (126 Blind 3-LLM Judgments)

### Suite A — AI NAMs v2.0/v2.1 Core Deliverables (7 Categories × 3 LLMs = 21 Runs, 63 Blind Judgments)
| Generator LLM | Auto (/40) | Avg Peer-2 (/100) | Gain vs v1.0 | Self-Bias Δ (`self - peer`) |
|---|---:|---:|---:|---:|
| **OpenAI Codex** | **40.0** | **93.7** | **+6.74** | `-1.82` (strict on self) |
| **Claude (`sonnet`)** | **40.0** | **91.7** | **+1.46** | `-0.93` (balanced) |
| **Gemini (`agy`)** | **39.7** | **87.0** | **+4.20** | `+6.75` (lenient on self) |

### Suite B — v2.2 Manuscript KO→EN & PI Workflow Skills (9 Runs, 27 Blind Judgments, Round 1)
| Skill Tested (Round 1) | Codex (Auto / Peer-2 / Δ) | Claude `sonnet` (Auto / Peer-2 / Δ) | Gemini `agy` (Auto / Peer-2 / Δ) | Winner |
|---|---:|---:|---:|---|
| **`csbl-academic-paper-style-editor`** *(KO→EN)* | `40.0` / **91.75** / `-3.25` | `40.0` / **91.25** / `+2.75` | `40.0` / **90.25** / `+8.25` | **Codex** *(1.5-pt spread!)* |
| **`csbl-grant-rfp-analyzer`** *(2027 AI NAMs RFP)* | `40.0` / **94.25** / `-2.75` | `40.0` / **89.75** / `+2.75` | `40.0` / **86.25** / `+8.75` | **Codex** |
| **`csbl-peer-review-referee`** *(8-Trap Paper)* | `38.0` / **93.75** / `-3.25` | `40.0` / **90.00** / `+6.50` | `40.0` / **89.00** / `+5.00` | **Codex** |

### Suite C — v2.3 Controlled A/B Validation of External Harness Patterns (36 Blind Judgments)
We evaluated adoptable architectural ideas from [`google/elephant-goldfish-model`](https://github.com/google/elephant-goldfish-model), [`deepseek-ai/deepseek-harness`](https://github.com/deepseek-ai/deepseek-harness), and [`mattpocock/skills`](https://github.com/mattpocock/skills) under controlled A/B testing—**shipping only what produced verified quantitative gains**:

| Candidate Pattern (Source Repo) | Control (Baseline) | Treatment (Candidate) | Measured Impact | Decision |
|---|---|---|---|---|
| **Stateless Goldfish Triage + Negative-Rule Ledger** (`google/elephant-goldfish-model`) | Raw 3-judge dump: `91.75 → 80.50` (`-11.25`, >480s timeout) | Goldfish Triage: `90.25 → 92.50` (`+2.25`, `142s`, Codex judge `+4.0`) | **`+13.50 pt` swing, `3.4×` faster** | **Adopted** (`refine_loop.py` + `csbl-goldfish-review`) |
| **Deterministic Mechanical Pre-Guard** (`deepseek-harness` + `mattpocock/retro`) | `csbl-peer-review-referee`: Auto `38.0`, Peer-2 `93.75` | Pre-Guard (`0.84 ms`, 0 LLM calls): Auto `40.0`, Peer-2 **`95.50`** | **`+2.0 Auto / +1.75 Peer-2` (≥95 pass!)** | **Adopted** (`csbl guard` auto-wired) |
| **Append-Only `events.jsonl` Resume + Monotonic Rollback** (`deepseek-harness`) | No resume; R2 regression unchecked | Monotonic R1→R2: `91.25 → 91.75`; JSONL resume `0.055 ms` | **`0%` regression, instant resume/fork** | **Adopted** (`run_log.py`, `csbl fork`, `--resume`) |
| **Context-Load Pruning + Manual Utility Split** (`mattpocock/writing-for-agents`) | `8,359` always-loaded chars/turn (22 skills) | `4,913` always-loaded chars/turn (25 skills!) | **`-41.2%` permanent context load** | **Adopted** (`csbl verify --strict`) |
| **Native 3-Tool Plugin Manifests** (`google/EGM` + `mattpocock`) | Symlink script + Claude manifest only | `.codex-plugin/` + `.agents/plugins/` + `.claude-plugin/` + `agy` | **1-line install across all 3 tools** | **Adopted** (6 manifests version-synced) |
| **Pure Positive Copyediting (no banned-word list)** (`mattpocock/writing-for-agents`) | Paired `banned → replacement`: Mean Peer-2 **`90.08`** (`312s`) | Positive-only targets: Mean Peer-2 `89.25` (`347s`) | **`-0.83 pts`, `+11%` slower** | **Rejected** (kept paired ban→replacement rules) |
| **Bloated Unverified Inline Spec Injection** (Exp 1 naive prompt) | Concise brief: Mean Peer-2 **`85.42`** (`209s`) | 19.6k-char brief w/ unverified assumptions: `82.84` (`305s`) | **`-2.58 pts`** *(exposed 8k trunc bug)* | **Rejected** inline; adopted as **interactive Frontier Grilling** + 24k eval window |

#### Architectural Provenance
- From **[`google/elephant-goldfish-model`](https://github.com/google/elephant-goldfish-model)**: Stateless Goldfish Triage (`PROPOSE FIX/CONTEST/DECLINE`), Negative-Rule Ledger, Data-to-Document Drift Check (`csbl-drift-check`), and native multi-harness plugin manifests (`.codex-plugin/`, `.agents/plugins/`, `agy plugin install`).
- From **[`deepseek-ai/deepseek-harness`](https://github.com/deepseek-ai/deepseek-harness)**: Append-only JSONL run logs (`events.jsonl`) for resumability & What-If forking, staged monotonic pre-guards (`mechanical_guard.py`), and co-located tool/skill prompt guidance—implemented in lightweight zero-dependency Python rather than adopting the heavyweight TypeScript/Cordis/Electron runtime.
- From **[`mattpocock/skills`](https://github.com/mattpocock/skills)**: Frontier Design-Tree Grilling (`Q1/Q2 + ➡️`), canonical `GLOSSARY.md`, cross-tool session handoff (`csbl-handoff`), mechanical-check-first retrospectives, `disable-model-invocation: true` context pruning, and strict YAML frontmatter/manifest verification (`verify_manifests.py`).

---

## Repository Layout

```text
csbl_skills/
├── .claude-plugin/          # Native Claude Code plugin & marketplace manifests
├── .codex-plugin/           # Native OpenAI Codex plugin manifest
├── .agents/plugins/         # Native Codex marketplace manifest
├── .gemini/                 # Review styleguide & Negative-Rule Ledger hook
├── bin/csbl                 # Unified CLI entrypoint (`~/.local/bin/csbl`)
├── commands/                # 4 Claude Code plugin slash commands (`/csbl-skills:csbl-*`)
├── skills/                  # 25 `csbl-*` skills (21 auto-invoked + 4 zero-context manual utilities)
├── scripts/                 # `csbl_cli.py`, `run_3llm_compare.py`, `refine_loop.py`, `eval_benchmark.py`,
│                            # `mechanical_guard.py`, `run_log.py`, `distill_template.py`, `evolve_skill.py`,
│                            # `domain_research.py`, `verify_manifests.py`, `doctor.py`, `image_asset_gen.py`
├── docs/                    # `PREFLIGHT_PROTOCOL.md`, `NEGATIVE_RULE_LEDGER.md`, `ONBOARDING.md`, `EVOLUTION_GUIDE.md`
├── benchmarks/              # Calibrated AI NAMs benchmark topic pack (`T3_ai_nams`) & 6-kind rubrics
├── GLOSSARY.md              # Canonical CSBL scientific & harness vocabulary
├── CLAUDE.md / AGENTS.md / GEMINI.md   # Lean tool-specific navigation pointers
├── install.sh / pyproject.toml / requirements.txt / .env.example
└── CHANGELOG.md
```

---

## Documentation, Privacy & License

- [GLOSSARY.md](GLOSSARY.md) — Canonical CSBL scientific & harness vocabulary
- [docs/PREFLIGHT_PROTOCOL.md](docs/PREFLIGHT_PROTOCOL.md) — Frontier Grilling, domain research, Goldfish Triage & quality loop
- [docs/NEGATIVE_RULE_LEDGER.md](docs/NEGATIVE_RULE_LEDGER.md) — Explicit "Do Not Flag / Do Not Inject" ledger
- [docs/ONBOARDING.md](docs/ONBOARDING.md) — 5-minute setup guide for new staff, grad students, and fresh workstations
- [docs/EVOLUTION_GUIDE.md](docs/EVOLUTION_GUIDE.md) — Continuous personalization & team governance via `csbl distill` & `csbl evolve`
- [CLAUDE.md](CLAUDE.md) · [AGENTS.md](AGENTS.md) · [GEMINI.md](GEMINI.md) · [CHANGELOG.md](CHANGELOG.md)

**Privacy & Hygiene:** Personal university administrative workflows (e.g., expense forms containing student names) and copyrighted full-text PDFs are excluded from this public repository. `.env` is git-ignored and `csbl verify --strict` + `csbl evolve` block secrets, PII, and hardcoded local paths automatically.

**License:** MIT License — see [LICENSE](LICENSE).
