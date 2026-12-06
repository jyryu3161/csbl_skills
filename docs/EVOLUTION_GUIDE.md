# Continuous Personalization & Skill Evolution Guide (`csbl evolve`)

`csbl_skills` is designed as a **living laboratory operating system**: every time a high-stakes grant proposal, manuscript, lecture deck, or interactive note reaches **95+/100 (Peer-2)** after 2–3 refinement rounds, you can capture its winning structure, prompt, and defect-prevention rules back into `https://github.com/jyryu3161/csbl_skills` so every future run starts at that elevated baseline.

---

## The 4-Step Compounding Quality Flywheel

```mermaid
flowchart LR
  A["1. Pre-Flight + Domain Research\n(facts.md)"] --> B["2. Single or 3-LLM Arena\n(Claude · Codex · Gemini)"]
  B --> C["3. 2-3 Round Checklist Refine\n(Auto High=0, Peer-2 >= 95)"]
  C --> D["4. Distill Golden Template\n(`csbl distill`)"]
  D --> E["5. Evolve Repo & Share\n(`csbl evolve --apply --push`)"]
  E --> A
```

---

## Step 1 — Distill a Winning Deliverable (`csbl distill`)

After `csbl run` or `csbl refine` finishes with `Peer-2 >= 95.0` and `Auto High = 0`:
```bash
csbl distill \
  --run-dir ./work/arena_deck/codex \
  --skill csbl-project-deck \
  --brief ./work/prompt.md \
  --out-dir ./work/arena_deck/distilled_template
```

This creates a self-contained `distilled_template/` folder containing:
- `golden_prompt.md` — Reusable master prompt embedding the exact strengths to preserve and defects to prevent upfront
- `learned_rules.md` — Structured rules mined from all 3-LLM blind judge critiques across Rounds 1–3
- `winning_checklist.md` — Concrete pre-exit checklist tailored to that deliverable family
- `provenance.json` — Score trajectory (`Auto`, `Peer-2`, `All-3`, `Self-Bias Δ`, rounds)
- `assets/` — Reusable Python build scripts, CSS, JSON schemas, or SVG layout scaffolding (secrets automatically skipped)

---

## Step 2 — Preview & Promote Into `csbl_skills` (`csbl evolve`)

Always preview first (safe dry-run with automatic secret/PII/hardcoded-path/Python-syntax hygiene audit):
```bash
csbl evolve \
  --skill csbl-project-deck \
  --from-template ./work/arena_deck/distilled_template \
  --name mfds_selection_gold_2027 \
  --note "Validated 95.4 Peer-2 deck layout with 16:9 KPI strip"
```

When the preview looks clean, apply and push directly to GitHub:
```bash
csbl evolve \
  --skill csbl-project-deck \
  --from-template ./work/arena_deck/distilled_template \
  --name mfds_selection_gold_2027 \
  --note "Validated 95.4 Peer-2 deck layout with 16:9 KPI strip" \
  --apply --push
```

What `--apply` updates inside `csbl_skills`:
1. Copies sanitized template assets into `skills/<skill>/templates/<name>/` (replacing any accidental local `/Users/...` path with `<LOCAL_PATH>`).
2. Appends distilled guardrails to `skills/<skill>/LEARNED_RULES.md`.
3. Appends a dated release note to `CHANGELOG.md`.
4. With `--push`, creates a clean conventional commit (`evolve(<skill>): add validated golden template <name>`) and pushes to `origin main`.

---

## Governance & Privacy Rules for Team Contributions

- **Never commit confidential or personal data**: Keep student roster/expense admin spreadsheets, unpublished raw clinical/patient identifiers, API keys (`.env`), and copyrighted full-text PDFs outside this public repository.
- **Verify regressions before modifying core builders**: Whenever changing shared Python kits (`pptx_navy_kit.py`, `hwpx_navy_kit.py`, `svg_figure_kit.py`, `ng_plot_kit.py`), re-run `csbl compare` on the bundled `benchmarks/topics/T3_ai_nams/` pack and verify `Auto High = 0` and non-decreasing `Peer-2` scores.
- **Naming invariant**: Every skill directory and `SKILL.md` frontmatter `name:` MUST begin with `csbl-` and match identically. Verify anytime with `csbl doctor`.
