# CSBL Pre-Flight Scoping, Domain Research & Quality Loop Protocol

Every `csbl-*` skill in `csbl_skills` follows this unified 5-stage operating standard so that **Claude Code**, **OpenAI Codex**, and **Antigravity (Gemini)** never rush blindly into low-precision drafts.

---

## Stage 0 — Pre-Flight Scoping Gate (Ask When Underspecified)

Before writing code, prose, slides, or figures, inspect the user's prompt. If **any** of the 4 critical dimensions below is unclear, ask concise, structured clarifying questions (maximum 1 short message, with sensible recommended defaults):

1. **Deliverable Scope & Audience**
   - Target audience (grant panel / Nature-tier journal editor / undergraduate students / patent attorney / PI decision meeting)
   - Language (`KO` / `EN` / Bilingual) and target length/format (e.g., 16:9 figure, matched HWPX+PPTX, Clean+Tracked DOCX, standalone HTML)
2. **Domain Knowledge & Evidence Research Gate (`facts.md`)**
   - *Option A (Recommended for grants, papers, policy/regulatory topics)*: Perform targeted domain & literature/policy verification first (regulations such as FDA Modernization Act 2.0, OECD TG 497/QAF, pending national legislation status, recent 2024–2026 benchmarks, RFP scoring rules) and lock a verified `facts.md` with citations and explicit `[확인 필요]` markers before drafting.
   - *Option B*: Strictly restrict to user-provided data/files only (zero external additions).
3. **Execution Engine Mode**
   - `Mode A — Single Tool (Fast)`: Execute directly inside the active tool (Antigravity / Claude Code / Codex) with mandatory deterministic audit + visual self-check.
   - `Mode B — 3-LLM Arena Compare (Best-of-3)`: Dispatch the identical task to **Claude · OpenAI Codex · Antigravity (Gemini)** simultaneously (`csbl compare` / `scripts/run_3llm_compare.py`), run blind 3-LLM judging (`Peer-2` excluding self-bias), and select the highest-scoring deliverable as the base template.
4. **Iterative Refinement Rounds & Target Score Gate**
   - Number of refinement rounds: `1` (draft) / `2` (recommended production) / `3` (flagship submission / commercialization grade)
   - Target `Peer-2` score threshold: `>= 90` (internal review) / `>= 93` (lectures & reports) / **`>= 95` + `Auto High = 0`** (national grants, journal submissions, external release)

> **Fast-Pass Rule**: If the user already specified all parameters (or explicitly requested `"바로 진행"` / `"defaults"`), apply the recommended defaults (`Domain Research = on when external facts needed`, `Mode = Single`, `Rounds = 2`, `Target = 95`, `Auto High = 0`) and start immediately without stalling.

---

## Stage 1 — Domain Knowledge & Evidence Locking (`facts.md`)

When domain research is enabled or references are incomplete:
1. Gather authoritative primary sources (peer-reviewed papers, OECD/FDA/MFDS guidelines, official RFP text, verified datasets/CSVs).
2. Write or verify `facts.md` separating:
   - **Verified Quantitative Facts** (exact numbers, `n`, units, statistical tests, source citation + date)
   - **Regulatory & Policy Status** (explicitly distinguish enacted laws vs. pending bills — never claim a pending bill is in force)
   - **Unverified / Open Items** (`[확인 필요]` — never fabricated)
3. Lock a consistent terminology glossary (especially for KO↔EN manuscripts and Korean government proposals).

---

## Stage 2 — Execution (Single Tool OR 3-LLM Arena Compare)

- **Single Tool**: Load the target `skills/csbl-*/SKILL.md`, execute its programmatic builders (`pptx_navy_kit.py`, `hwpx_navy_kit.py`, `svg_figure_kit.py`, `ng_plot_kit.py`, `lecture_deck_kit.py`, `academic_talk_kit.py`, `audit_manuscript_style.py`), and pass its mandatory pre-exit visual & code audit.
- **3-LLM Arena Compare**:
  ```bash
  csbl run --skill <csbl-*> --kind <kind> --brief prompt.md --facts facts.md \
      --mode compare --rounds 3 --target 95.0 --distill --out-dir ./runs/my_task
  ```

---

## Stage 3 — Checklist-Driven Multi-Round Refinement (Rounds 2–3)

1. Run `scripts/eval_benchmark.py` (40-pt deterministic audit + 60-pt blind 3-LLM judging tracking `All-3`, `Peer-2`, and `Self-Bias Δ`).
2. Extract all `AUTO` + `High`/`Med` judge defects into a concrete fix checklist.
3. Patch the **existing** source code/SVG/HWPX/PPTX/HTML/manuscript in place via `scripts/refine_loop.py` (never rewrite from scratch and lose good layout/facts), re-render previews, and re-judge until `total_peer >= target` and `auto_high_issues == 0`.

---

## Stage 4 — Golden Template Distillation & Repository Evolution

Once a deliverable achieves the target score (`>= 95`):
1. Run `csbl distill` (`scripts/distill_template.py`) to extract a reusable `distilled_template/` containing:
   - `golden_prompt.md` (refined prompt incorporating every defect-prevention rule discovered during rounds 1–3)
   - `learned_rules.md` (reusable domain/layout/style guardrails)
   - `winning_checklist.md` (pre-exit verification checklist)
   - Reusable builder code / JSON schemas / CSS / SVG layout scaffolding (stripped of private data)
   - `provenance.json` (Round 1 → Round N score trajectory, Auto/Peer-2/Self-Bias metrics)
2. Optionally run `csbl evolve --skill <csbl-*> --from-template <dir> --apply [--push]` to fold those validated improvements back into `https://github.com/jyryu3161/csbl_skills`, continuously tailoring the suite to the lab's evolving standards.
