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

## Step 3 — Configure `.env` (Gemini Nano Banana 3 Default for Image Gen & Empirically Tuned Effort Defaults)

`bash install.sh` automatically copies `.env.example` → `.env` (git-ignored). Inside Antigravity(`agy`), the built-in `image-generator` subagent uses **Gemini Nano Banana 3** automatically with no API key. For CLI/API image generation (`csbl image`), add **`GEMINI_API_KEY`** (primary default) or **`OPENAI_API_KEY`** (GPT Image 2.6+ fallback):
```dotenv
# Image generation (`scripts/image_asset_gen.py` / `csbl image`) — Gemini Nano Banana 3 Default
# `CSBL_IMAGE_PROVIDER=auto` prefers Gemini Nano Banana 3 first (`GEMINI_IMAGE_MODEL=auto` -> `gemini-nano-banana-3` / `flash`),
# falling back to OpenAI GPT Image 2.6+ (`OPENAI_IMAGE_MODEL=auto` -> `gpt-image-2.6-sunburst` / `flare`).
# (Pure vector SVG schematics, matplotlib plots, HWPX/PPTX, HTML, and paper editing work without API keys!)
CSBL_IMAGE_PROVIDER=auto
GEMINI_API_KEY=AIza...
GEMINI_IMAGE_MODEL=auto
GEMINI_IMAGE_TIER=pro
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

Test Gemini Nano Banana 3 image generation (with automatic flood-fill transparent matting) once `.env` is configured:
```bash
csbl image --list-models
csbl image \
  --prompt "Clean scientific semi-flat 3D microfluidic chip with dual channels, pure white background, no text" \
  --out /tmp/test_chip.png --tier pro --transparent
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
