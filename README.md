# CSBL Skills (`csbl_skills`)

> **Commercial-Grade Cross-LLM Research, Manuscript, Grant Proposal, Teaching & PI Operating Suite**  
> Identical, publication-grade output quality across **Claude Code**, **OpenAI Codex**, and **Antigravity (Gemini)**.

![Version](https://img.shields.io/badge/version-2.2.0-1B365D)
![Skills](https://img.shields.io/badge/skills-22%20csbl--*-0072B2)
![Compatibility](https://img.shields.io/badge/tools-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity-009E73)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/license-MIT-4B5563)

Developed by the **Computational Systems Biology Lab (CSBL), Soongsil University**, `csbl_skills` standardizes every high-value scientific and academic workflow—from *Nature*-tier manuscript editing and Korean-to-English zero-translationese drafting, to national R&D grant proposals (HWPX + PPTX + 16:9 editable SVG figures), Nature Genetics direct data plots, interactive HTML lecture notes, and PI strategic reviews—into one portable **Plugin + 22 Agent Skills + Unified `csbl` CLI** package.

Any **new graduate student, new researcher/staff member, or fresh macOS/Linux workstation** can clone this repository, run one command, and reproduce the exact same **90–95+/100 (Peer-2 verified)** quality inside Claude Code, OpenAI Codex, or Antigravity.

---

## Architecture: The Compounding Quality Flywheel

```mermaid
flowchart LR
  P0["Stage 0: Pre-Flight Scoping\n(Clarify scope, mode, rounds,\ntarget score >= 95)"] --> P1["Stage 1: Domain Research\n(`csbl research` -> verified\ncitation-anchored `facts.md`)"]
  P1 --> P2["Stage 2: Execution Engine\nSingle Tool (Fast) OR\n3-LLM Arena (Claude · Codex · Gemini)"]
  P2 --> P3["Stage 3: Blind 3-LLM Audit\n40-pt Deterministic Code Audit +\n60-pt Peer-2 Score (Self-Bias Δ)"]
  P3 --> P4["Stage 4: Multi-Round Refine\n2-3 Rounds In-Place Patching\n(`csbl refine` -> Peer-2 >= 95, High=0)"]
  P4 --> P5["Stage 5: Distill & Evolve\n`csbl distill` (Golden Prompt/Template)\n-> `csbl evolve --apply --push`"]
  P5 -. "Compounds baseline quality\nfor all future tasks" .-> P0
```

### Why `csbl_skills` Outperforms Generic Prompting
1. **Programmatic Builders Over Freehand Formatting**: Every visual deliverable uses bundled, deterministic Python kits (`pptx_navy_kit.py`, `hwpx_navy_kit.py`, `svg_figure_kit.py`, `ng_plot_kit.py`, `lecture_deck_kit.py`, `academic_talk_kit.py`, `ssu-theme-v2.css`)—eliminating broken fonts, overlapping text, AI clichés, and placeholder collisions (+11 to +20 pts verified gain over template filling).
2. **Pre-Flight Scoping & Domain Research Gate (`docs/PREFLIGHT_PROTOCOL.md`)**: When a request is ambiguous, agents never guess blindly; they confirm execution mode (`single` vs `3-LLM Arena`), refinement rounds (`1–3`), target score (`>= 90 / 93 / 95`), and whether to verify current regulations/literature into `facts.md` first.
3. **Bias-Corrected 3-LLM Blind Evaluation (`Peer-2` + `Self-Bias Δ`)**: Empirical testing across 90+ blind judgments revealed systematic self-judging bias (Gemini averages `+5.0` to `+8.75 pts` generous to itself, whereas Codex averages `-1.8` to `-3.25 pts` stricter on itself). `csbl_skills` separates `All-3`, `Peer-2` (excluding the generator), and `Self-Bias Δ` on every run.
4. **Continuous Personalization (`csbl distill` → `csbl evolve`)**: Any 95+ deliverable can be distilled into a reusable **Golden Template** (`golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, builder scaffolding) and pushed cleanly back to GitHub so the entire lab compounds its capabilities over time.

---

## 5-Minute Quick Start (Fresh Machine & New Lab Members)

See [docs/ONBOARDING.md](docs/ONBOARDING.md) for full macOS / Ubuntu Linux setup, font installation, and first-day walkthroughs.

### Option 1 — Universal One-Command Install (Claude Code + OpenAI Codex + Antigravity + `csbl` CLI)
```bash
git clone https://github.com/jyryu3161/csbl_skills.git
cd csbl_skills

# Interactive onboarding (.env defaults + all 22 csbl-* skills across 3 tools + `csbl` CLI + doctor)
python3 scripts/csbl_cli.py setup --pip
```

Non-interactive installation:
```bash
bash install.sh --pip                  # Symlinks all 22 skills (3 tools) + ~/.local/bin/csbl
export PATH="$HOME/.local/bin:$PATH"   # Add once to ~/.zshrc or ~/.bashrc
csbl doctor                            # Verifies Python, Chrome, LibreOffice, kordoc, fonts, CLIs
```

Preview without touching home directories:
```bash
bash install.sh --dry-run
```

Install for a single tool only:
```bash
bash install.sh --claude               # ~/.claude/skills
bash install.sh --codex                # ~/.agents/skills
bash install.sh --antigravity          # ~/.gemini/config/skills
```

### Option 2 — Native Claude Code Plugin Marketplace
```text
/plugin marketplace add https://github.com/jyryu3161/csbl_skills
/plugin install csbl-skills
```
Installs all **22 `csbl-*` skills** plus **4 slash commands**: `/csbl-skills:csbl-run`, `/csbl-skills:csbl-compare`, `/csbl-skills:csbl-refine`, `/csbl-skills:csbl-evolve`.

### Optional `.env` Configuration (Zero API Keys Required for Core Vector/Code Workflows)
`install.sh` copies `.env.example` → `.env` (git-ignored). Core vector SVG figures, matplotlib plots, HWPX/PPTX reports, interactive HTML, manuscript editing, and PI documents run **without external image API keys** using your local signed-in AI CLIs.

| Environment Variable | Role | Default |
|---|---|---|
| `OPENAI_API_KEY` | Optional: `scripts/image_asset_gen.py` (hybrid 3D biomedical transparent PNGs) | *(unset)* |
| `ANTHROPIC_API_KEY` | Optional: direct Anthropic API usage | *(unset — uses `claude` CLI)* |
| `GEMINI_API_KEY` | Optional: Gemini imagegen / API usage | *(unset — uses `agy`/`gemini` CLI)* |
| `CSBL_CLAUDE_MODEL` | Claude model (`sonnet` prevents Opus `[bio]` false-positive blocks on ADME/tox) | `sonnet` |
| `CSBL_GEMINI_GEN_MODEL` | Antigravity/Gemini generator model | `gemini-4-neon-high` |
| `CSBL_GEMINI_JUDGE_MODEL` | Antigravity/Gemini judge model | `gemini-4-neon-medium` |
| `CSBL_DEFAULT_MODE` | Default `csbl run` mode (`single` or `compare`) | `single` |
| `CSBL_DEFAULT_ROUNDS` | Default refinement rounds (`1`, `2`, or `3`) | `2` |
| `CSBL_DEFAULT_TARGET_SCORE` | Target `Peer-2` pass threshold (`Auto High = 0`) | `95.0` |
| `CSBL_PAPER_CORPUS_DIR` | Optional local full-text `exemplar_bank/` path (111-paper profiles already bundled) | *(bundled)* |

---

## Core Operating Workflows (Antigravity · Claude Code · Codex)

### 1. Full End-to-End Orchestration (`csbl run`)
Run from inside Antigravity, Claude Code, Codex, or any terminal:
```bash
# Domain research -> 3-LLM Arena (Claude + Codex + Gemini) -> 3-Round Refine (>=95) -> Golden Template
csbl run \
  --skill csbl-project-deck --kind deck \
  --research-topic "AI NAMs hepatotoxicity QIVIVE and OECD QAF regulatory status" \
  --brief ./work/prompt.md \
  --mode compare --rounds 3 --target 95.0 --distill \
  --out-dir ./work/project_deck_arena
```

### 2. Manuscript KO→EN Translation or Journal Style Alignment Across All 3 LLMs
```bash
csbl manuscript \
  --mode translate --input ./work/draft_ko.md --track ML_AI \
  --agents claude,codex,gemini --out-dir ./work/ms_arena
```

### 3. Multi-Round Checklist Refinement on an Existing Deliverable (Rounds 2–3)
```bash
csbl refine \
  --kind manuscript --run-dir ./work/ms_arena/codex \
  --facts ./work/draft_ko.md --generator codex \
  --max-rounds 3 --target 95.0
```

### 4. Distill a 95+ Winner & Continuously Evolve `csbl_skills`
```bash
# Extract reusable Golden Prompt + Learned Rules + Checklist + Scaffolding
csbl distill --run-dir ./work/project_deck_arena/codex \
  --skill csbl-project-deck --out-dir ./work/project_deck_arena/distilled_template

# Dry-run hygiene audit (zero PII, secrets, local paths, syntax errors)
csbl evolve --skill csbl-project-deck \
  --from-template ./work/project_deck_arena/distilled_template --name mfds_gold_v1

# Promote & push directly to GitHub
csbl evolve --skill csbl-project-deck \
  --from-template ./work/project_deck_arena/distilled_template --name mfds_gold_v1 --apply --push
```
See [docs/EVOLUTION_GUIDE.md](docs/EVOLUTION_GUIDE.md) for governance and versioned `LEARNED_RULES.md` tracking.

---

## Complete Catalog — 22 `csbl-*` Skills

Every skill folder and `SKILL.md` frontmatter `name:` strictly uses the `csbl-` prefix and embeds the shared Pre-Flight Scoping, Domain Research, and Quality Gate protocol.

### 1. Meta-Orchestration & Regression Evaluation (2)
| Skill | Ver | Deliverable & Purpose | Key Builder / Gate |
|---|---:|---|---|
| [`csbl-workflow-orchestrator`](skills/csbl-workflow-orchestrator/SKILL.md) | 2.2 | Top-level cross-LLM workflow director: Pre-Flight scoping interview → domain research → single or 3-LLM Arena → 2–3 round refine → distill & evolve | `csbl run`, `PREFLIGHT_PROTOCOL.md` |
| [`csbl-skill-eval`](skills/csbl-skill-eval/SKILL.md) | 1.0 | 40-pt deterministic code audit + 60-pt blind 3-LLM benchmark harness with `Self-Bias Δ` separation & multi-round regression tracking | `eval_benchmark.py`, `rubrics.json` |

### 2. Manuscripts, Translation & Peer Review (4)
| Skill | Ver | Deliverable & Purpose | Key Builder / Gate |
|---|---:|---|---|
| [`csbl-academic-paper-style-editor`](skills/csbl-academic-paper-style-editor/SKILL.md) | 2.2 | High-impact journal English revision & **KO→EN zero-translationese** grounded in a 111-paper 4-professor corpus (8 sections), Clean+Tracked DOCX, 1-page cover letters | `audit_manuscript_style.py --strict`, `run_3llm_manuscript_loop.py` |
| [`csbl-peer-review-referee`](skills/csbl-peer-review-referee/SKILL.md) | 1.0 | International journal referee report (Decision, Leakage/Reproducibility Audit Matrix, Major/Minor Comments, Confidential Editor Note) | 6-section referee rubric, zero AI diction |
| [`csbl-rebuttal-letter`](skills/csbl-rebuttal-letter/SKILL.md) | 0.1 | Point-by-point journal revision response (`R1/R2`) mapping every reviewer critique to exact manuscript page/line/figure changes | Full traceability checklist |
| [`csbl-korean-writing-style`](skills/csbl-korean-writing-style/SKILL.md) | 1.0 | Unified Korean scientific prose standard separating narrative reports (`~이다`) from proposal/deck bullet style (`~임/~함`) with anti-AI linting | Shared Korean style spec |

### 3. National Grants, 16:9 Proposal Figures & IP/Patents (4)
| Skill | Ver | Deliverable & Purpose | Key Builder / Gate |
|---|---:|---|---|
| [`csbl-gov-proposal-kit`](skills/csbl-gov-proposal-kit/SKILL.md) | 1.0 | National R&D / BK21 / 특성화대학 **150 mm figure (SVG+PNG) + A4 1-page HWPX + BK21 PPTX** from a single `content.json` with 95-pt 3-LLM loop | `fig_audit.py`, `write_lint.py`, `judge.py` (`.env` 3-LLM) |
| [`csbl-proposal-figures`](skills/csbl-proposal-figures/SKILL.md) | 2.1 | **16:9 widescreen (`2240×1260 px`, 379 dpi @ 150 mm)** editable vector SVG + PNG grant schematic (+ optional hybrid PNG via `image_asset_gen.py`) | `svg_figure_kit.py`, `audit_svg_figure` (40/40) |
| [`csbl-grant-rfp-analyzer`](skills/csbl-grant-rfp-analyzer/SKILL.md) | 1.0 | RFP Go/No-Go brief, rubric-mapped strategy table, mandatory KPI traceability matrix, consortium/budget split, Red-Team Top-5 defense, checklist | Zero-hallucination `[RFP §X]` tracking |
| [`csbl-patent-disclosure`](skills/csbl-patent-disclosure/SKILL.md) | 1.0 | AI/bio invention disclosure & draft independent/dependent claims (method, system, medium), prior-art matrix, figure legend list, public-disclosure risk check | Patent-eligibility technical framing |

### 4. Research Reports, Decision Analysis & Scientific Plots (3)
| Skill | Ver | Deliverable & Purpose | Key Builder / Gate |
|---|---:|---|---|
| [`csbl-research-report`](skills/csbl-research-report/SKILL.md) | 2.0 | 1:1 matched **Modern Navy HWPX (평서체) + PPTX (개조식) + Nature Genetics Python plots (PNG+SVG) + 9-column evidence KPI table** | `pptx_navy_kit.py`, `hwpx_navy_kit.py`, `validate_hwpx.py` |
| [`csbl-nature-plots`](skills/csbl-nature-plots/SKILL.md) | 1.0 | Multi-panel (`a–d`) *Nature Genetics* matplotlib figures directly from CSV/JSON (Okabe-Ito palette, TeX units, 300 dpi PNG + editable SVG) | `ng_plot_kit.py`, `audit_plot.py` (40/40) |
| [`csbl-analysis-report`](skills/csbl-analysis-report/SKILL.md) | 2.0 | Unified standalone HTML technical & decision-grade report (Executive Summary + 7-column Decision Row Test + Assumption Register + Base64 figures) | Offline-safe single HTML, zero broken embeds |

### 5. Presentations & Editable Slide Replication (4)
| Skill | Ver | Deliverable & Purpose | Key Builder / Gate |
|---|---:|---|---|
| [`csbl-project-deck`](skills/csbl-project-deck/SKILL.md) | 2.0 | National grant selection / annual review PPTX built programmatically with auto-scaled cover typography, native tables, and data charts | `NavyDeck` + LibreOffice→PNG visual check |
| [`csbl-lecture-deck`](skills/csbl-lecture-deck/SKILL.md) | 2.0 | University Korean (SSU palette) & English EMI lecture PPTX with equations, worked examples, summary & check questions | `lecture_deck_kit.py` |
| [`csbl-research-talk`](skills/csbl-research-talk/SKILL.md) | 2.0 | International conference / seminar oral talk PPTX with Assertion-Evidence headlines, citation footers, and speaker notes | `academic_talk_kit.py` |
| [`csbl-image-to-pptx`](skills/csbl-image-to-pptx/SKILL.md) | 1.0 | Pixel-measured editable PowerPoint reconstruction of an existing diagram, slide screenshot, or scientific figure | Coordinate-calibrated PPTX build |

### 6. Interactive Education, Course Design & Video (3)
| Skill | Ver | Deliverable & Purpose | Key Builder / Gate |
|---|---:|---|---|
| [`csbl-interactive-html`](skills/csbl-interactive-html/SKILL.md) | 2.0 | Single self-contained interactive lecture HTML (`ssu-theme-v2.css`, ≥4 seeded real-time widgets, KaTeX, mobile 420px safe, print CSS) | `check_note_v2.py` + desktop/mobile Chrome QA |
| [`csbl-course-syllabus-quiz`](skills/csbl-course-syllabus-quiz/SKILL.md) | 1.0 | 15-week CLO-mapped syllabus, Python/Colab lab specs, Python-verified quantitative exam items + partial-credit rubrics | Verified calculation answer keys |
| [`csbl-explainer-video`](skills/csbl-explainer-video/SKILL.md) | 2.0 | 1920×1080 60fps deterministic SVG motion-graphics MP4 + offline Korean TTS (`sherpa-onnx`) + SRT + synthesized BGM/SFX (-18 LUFS) | Keyframe grid visual audit + `ffprobe` |

### 7. Lab Operations & Reproducibility (2)
| Skill | Ver | Deliverable & Purpose | Key Builder / Gate |
|---|---:|---|---|
| [`csbl-lab-meeting-minutes`](skills/csbl-lab-meeting-minutes/SKILL.md) | 0.1 | Structured lab/project meeting minutes with decisions, experiment owners, deadlines, and blocker tracking | Standardized action-item table |
| [`csbl-ml-reproducibility-audit`](skills/csbl-ml-reproducibility-audit/SKILL.md) | 0.1 | ML/bioinformatics code & data audit (leakage, scaffold/temporal split validity, fixed seeds, environment lock, statistical rigor) | Pre-submission reproducibility checklist |

---

## Empirical Cross-LLM Benchmark Evidence

### Benchmark Suite A — AI NAMs v2.0/v2.1 Core Deliverables (7 Categories × 3 LLMs = 21 Runs, 63 Blind Judgments)
Evaluated on the bundled [`benchmarks/topics/T3_ai_nams/`](benchmarks/topics/T3_ai_nams/) pack across `M1` Research Report Bundle, `M2` 16:9 Proposal Figure, `M3` Project Deck, `M4` Korean Lecture Deck, `M5` English EMI Deck, `M6` Research Talk, and `M7` Interactive HTML:

| Generator LLM | Auto Audit (/40) | Avg Peer-2 Total (/100) | Gain vs v1.0 | Self-Bias Δ (`self - peer`) |
|---|---:|---:|---:|---:|
| **OpenAI Codex** | **40.0** | **93.7** | **+6.74** | `-1.82` (strict on self) |
| **Claude (`sonnet`)** | **40.0** | **91.7** | **+1.46** | `-0.93` (balanced) |
| **Gemini (`agy`)** | **39.7** | **87.0** | **+4.20** | `+6.75` (lenient on self) |

### Benchmark Suite B — v2.2 Manuscript KO→EN & New PI Skills (3 Skills × 3 LLMs = 9 Runs, 27 Blind Judgments, Round 1 Baseline)
Every run executed identically via `csbl manuscript` and `csbl compare` with **0 `Auto High` issues across all 9 deliverables**:

| Skill Tested (Round 1 Baseline) | Codex (Auto / Peer-2 / Δ) | Claude `sonnet` (Auto / Peer-2 / Δ) | Gemini `agy` (Auto / Peer-2 / Δ) | Peer-2 Winner |
|---|---:|---:|---:|---|
| **`csbl-academic-paper-style-editor`** *(KO→EN)* | `40.0` / **91.75** / `-3.25` | `40.0` / **91.25** / `+2.75` | `40.0` / **90.25** / `+8.25` | **Codex** *(spread 1.5 pts!)* |
| **`csbl-grant-rfp-analyzer`** *(2027 AI NAMs RFP)* | `40.0` / **94.25** / `-2.75` | `40.0` / **89.75** / `+2.75` | `40.0` / **86.25** / `+8.75` | **Codex** |
| **`csbl-peer-review-referee`** *(8-Trap Mock Paper)* | `38.0` / **93.75** / `-3.25` | `40.0` / **90.00** / `+6.50` | `40.0` / **89.00** / `+5.00` | **Codex** |

> **Key Insights:**  
> 1. All 3 LLMs passed `audit_manuscript_style.py --strict` (`40/40`, 0 em-dashes, 0 banned AI words, 100% numeric fidelity, intro result leak eliminated) on Round 1 of `csbl-academic-paper-style-editor` with only a `1.5-point` Peer-2 spread across Claude, Codex, and Gemini.  
> 2. Running `csbl refine --max-rounds 2..3` patches every remaining Round 1 judge critique in place toward `>= 95.0` with **Safe Best-Round Checkpointing & Automatic Rollback** (guaranteed monotonic non-regression against over-correction).

---

## `csbl` CLI Quick Reference

| Command | Description |
|---|---|
| `csbl setup [--pip] [--yes]` | Fresh-machine interactive onboarding (`.env`, 22 skill symlinks across 3 tools, `csbl` CLI, `doctor`) |
| `csbl doctor` | Verifies Python packages, LibreOffice, Poppler, Chrome, kordoc, Korean fonts, CLIs, `.env`, and 22 skills |
| `csbl list` | Lists all 22 `csbl-*` skills with version and description |
| `csbl research --topic "..." --out facts.md` | Builds a citation-anchored domain & regulatory fact-sheet (`facts.md`) prior to drafting |
| `csbl run --skill ... --mode single\|compare --rounds 1..3 --target 95 --distill` | Full flagship pipeline: optional research → single or 3-LLM Arena → multi-round refine → template distill |
| `csbl compare --skill ... --kind ...` | Dispatches a skill identically across Claude · Codex · Gemini and picks the blind Peer-2 winner |
| `csbl refine --kind ... --run-dir ... --max-rounds 3 --target 95` | In-place checklist-driven multi-round refinement until `Peer-2 >= target` and `Auto High = 0` |
| `csbl manuscript --mode translate\|revise --input ...` | 3-LLM manuscript KO→EN translation or English revision + `audit_manuscript_style.py --strict` |
| `csbl distill --run-dir ... --skill ... --out-dir ...` | Extracts `golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, `provenance.json`, and reusable assets |
| `csbl evolve --skill ... --from-template ... [--apply] [--push]` | Safely promotes validated Golden Templates back into `csbl_skills` (+ GitHub commit & push) |

---

## Documentation & Governance

- [docs/PREFLIGHT_PROTOCOL.md](docs/PREFLIGHT_PROTOCOL.md) — Pre-Flight scoping interview, domain research gate, and quality loop rules
- [docs/ONBOARDING.md](docs/ONBOARDING.md) — 5-minute setup guide for new staff, new graduate students, and fresh workstations
- [docs/EVOLUTION_GUIDE.md](docs/EVOLUTION_GUIDE.md) — Continuous personalization & team governance via `csbl distill` + `csbl evolve`
- [CLAUDE.md](CLAUDE.md) · [AGENTS.md](AGENTS.md) · [GEMINI.md](GEMINI.md) — Tool-specific manuals for Claude Code, OpenAI Codex, and Antigravity
- [CHANGELOG.md](CHANGELOG.md) — Release history

### Privacy & Repository Hygiene
- Personal university administrative workflows (e.g., expense forms containing student names) and copyrighted full-text PDFs are **intentionally excluded** from this public repository.
- `.env` is git-ignored; automated hygiene checks in `csbl evolve` block API keys, phone numbers, and hardcoded local user paths before commits.

## License

MIT License — see [LICENSE](LICENSE).
