# New Member & Fresh Computer Onboarding Guide (5-Minute Setup)

This guide enables any **new graduate student, new researcher/staff member, or fresh macOS/Linux workstation** to reproduce the exact same publication-grade quality across **Claude Code**, **OpenAI Codex**, and **Antigravity (Gemini)**.

---

## Step 1 — Clone & Install (One Command)

```bash
git clone https://github.com/jyryu3161/csbl_skills.git
cd csbl_skills

# Recommended: interactive setup (.env + 3-tool symlinks + `csbl` CLI + environment check)
python3 scripts/csbl_cli.py setup --pip
```

Or run non-interactively with defaults:
```bash
bash install.sh --pip
export PATH="$HOME/.local/bin:$PATH"   # add this line to ~/.zshrc or ~/.bashrc
csbl doctor
```

> **Preview before touching home directories:** `bash install.sh --dry-run`

### Optional: Native One-Line Plugin Install (Per Tool)
- **Antigravity CLI**: `agy plugin install https://github.com/jyryu3161/csbl_skills`
- **Claude Code**: `claude plugin marketplace add jyryu3161/csbl_skills && claude plugin install csbl-skills@csbl-skills`
- **Codex CLI**: `codex plugin marketplace add jyryu3161/csbl_skills && codex plugin add csbl-skills@csbl-skills`

These activate all **25 `csbl-*` skills** plus 4 Claude plugin slash commands (`/csbl-skills:csbl-run`, `/csbl-skills:csbl-compare`, `/csbl-skills:csbl-refine`, `/csbl-skills:csbl-evolve`).

---

## Step 2 — System Rendering Tools (for Visual Self-Audit & HWPX/PPTX)

`csbl doctor` reports any missing rendering binaries. Install them once per workstation:

### macOS (Apple Silicon / Intel)
```bash
brew install --cask libreoffice google-chrome
brew install poppler
npm install -g kordoc
```

### Ubuntu / Debian Linux
```bash
sudo apt-get update
sudo apt-get install -y libreoffice poppler-utils chromium-browser fonts-nanum
npm install -g kordoc
```

### Korean Typography (Recommended for crisp PPTX / HWPX / SVG)
- **Pretendard** (`brew install --cask font-pretendard`) and **NanumSquare / NanumGothic** (`brew install --cask font-nanum-square` or `fonts-nanum`).
- If fonts are missing, `csbl doctor` warns you immediately and bundled kits gracefully fall back to AppleGothic / Arial.

---

## Step 3 — Configure `.env` (`OPENAI_API_KEY` for Image Gen & Empirically Tuned Effort Defaults)

`bash install.sh` automatically copies `.env.example` → `.env` (git-ignored). Open `.env` to add your **`OPENAI_API_KEY`** if you want AI-generated biomedical illustrations, or to override model/effort defaults:
```dotenv
# Required ONLY for hybrid 3D biomedical PNG illustrations (`scripts/image_asset_gen.py` / `csbl image`)
# `OPENAI_IMAGE_MODEL=auto` always resolves the latest GPT Image 2.6+ model via `/v1/models`:
#   - `sunburst` -> `gpt-image-2.6-sunburst` (default: high detail, scientific fidelity, edit consistency)
#   - `flare`    -> `gpt-image-2.6-flare` (fast prototyping & bulk generation)
# (Pure vector SVG schematics, matplotlib plots, HWPX/PPTX, HTML, and paper editing work without API keys!)
OPENAI_API_KEY=sk-proj-...
OPENAI_IMAGE_MODEL=auto
OPENAI_IMAGE_TIER=sunburst

# Empirically optimal 5-domain defaults (60-cell / 180-judgment benchmark: `medium` peaks all 3 models!)
CSBL_CLAUDE_MODEL=sonnet                  # Avoids Opus false-positive [bio] blocks on toxicology/ADME
CSBL_CLAUDE_EFFORT=medium                 # Avoid `xhigh` on Claude CLI (timed out 3/5 heavy domains)
CSBL_CODEX_EFFORT=medium                  # Use `--effort high` for flagship KO->EN papers (95.25)
CSBL_GEMINI_GEN_MODEL=gemini-4-neon-medium
CSBL_GEMINI_JUDGE_MODEL=gemini-4-neon-medium
CSBL_GEMINI_EFFORT=medium

# Default workflow gates
CSBL_DEFAULT_MODE=single                  # or `compare` for 3-LLM Arena
CSBL_DEFAULT_ROUNDS=2                     # 1, 2, or 3 refinement rounds
CSBL_DEFAULT_TARGET_SCORE=95.0            # Peer-2 blind score pass gate
```

Test OpenAI image generation once your `OPENAI_API_KEY` is saved in `.env`:
```bash
csbl image --list-models
csbl image \
  --prompt "Clean scientific flat-3D human hepatocyte spheroid cross-section, transparent background, no text" \
  --out /tmp/test_organoid.png --tier sunburst --transparent
```

---

## Step 4 — First 3 Workflows for New Lab Members

### Workflow 1: Everyday Task Inside Your Favorite Tool (Antigravity / Claude Code / Codex)
Simply open Antigravity, Claude Code, or Codex and say:
> *"Use `csbl-workflow-orchestrator` to create a 16:9 research proposal figure and 8-slide project deck from `data/results.csv`."*

The agent will automatically run **Pre-Flight Scoping** (confirming domain research, single vs 3-LLM comparison, round count, and target score) before writing anything.

### Workflow 2: High-Stakes Grant / Paper — 3-LLM Arena + 3-Round Refinement (>= 95)
```bash
# 1. Verify domain facts & regulatory status first
csbl research --topic "AI NAMs hepatotoxicity QIVIVE and OECD QAF" --out ./work/facts.md

# 2. Run Claude, Codex, and Gemini side-by-side -> pick Peer-2 winner -> refine up to 3 rounds -> distill template
csbl run \
  --skill csbl-project-deck --kind deck \
  --brief ./work/prompt.md --facts ./work/facts.md \
  --mode compare --rounds 3 --target 95.0 --distill \
  --out-dir ./work/arena_deck
```

### Workflow 3: Korean → Journal English Paper Translation Across All 3 LLMs
```bash
csbl manuscript --mode translate --input ./work/draft_ko.md --track ML_AI \
  --agents claude,codex,gemini --out-dir ./work/ms_compare
```

---

## Step 5 — Staying Up to Date

As the PI and lab continuously evolve `csbl_skills`, every team member receives the latest templates and learned rules with a single command:
```bash
cd csbl_skills && git pull
```
Because `install.sh` uses symlinks, all 22 skills and the `csbl` CLI update immediately across Claude Code, Codex, and Antigravity with zero reinstallation!
