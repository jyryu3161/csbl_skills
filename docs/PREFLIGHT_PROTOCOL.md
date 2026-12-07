# CSBL Pre-Flight Frontier Grilling, Research & Quality Loop Protocol (v2.7)

Every `csbl-*` skill follows this empirically verified 5-stage operating protocol integrating the strongest proven primitives from `mattpocock/skills`, `deepseek-ai/deepseek-harness`, and `google/elephant-goldfish-model`.

---

## Stage 0 — Frontier Design-Tree Grilling (Ask Only Unsettled Human Decisions)

Before drafting on an underspecified request, map ambiguity as a **design tree** and grill in **rounds** asking only the current **frontier** (decisions whose prerequisites are settled):

- **Golden Split**: *Finding facts is the agent's job, never the user's.* Look up local files, CSVs, `GLOSSARY.md`, or primary web/literature sources yourself. Only bring genuine **human decisions** to the user.
- **Format every frontier round cleanly** so replying `"yes"` accepts all recommendations:
  ```text
  ❓ Q1 - [Decision Title]: <concise options>
  ➡️ Recommended: <default choice>
  ```
- **Standard Frontier Branches** (skip any already specified by the user):
  1. **Scope, Audience & Format**: audience (grant panel / Nature editor / students / patent attorney), language (`KO`/`EN`), format (`16:9 SVG`, `HWPX+PPTX`, `Clean+Tracked DOCX`, `HTML`).
  2. **Domain Research Gate (`facts.md`)**: verify current literature, benchmarks, and regulatory status (FDA/OECD/MFDS/pending bills) into a citation-anchored `facts.md` first, or strictly restrict to provided files?
  3. **Execution Engine**: `Single` (fast in active tool) vs `3-LLM Arena Compare` (`csbl run --mode compare` across Claude · Codex · Gemini → pick blind `Peer-2` winner).
  4. **Refinement Rounds & Quality Gate**: `1` (draft) / `2` (standard) / `3` (flagship) + target `Peer-2` score (`>= 90` / `>= 93` / **`>= 95`, `Auto High = 0`**).
  5. **Template Distillation & Repo Evolution**: extract `distilled_template/` (`csbl distill`) and optionally promote into `csbl_skills` (`csbl evolve --apply --push`)?

> **Fast-Pass Rule**: If the user specifies all parameters or says `"기본값으로 진행"`, apply `.env` defaults (`single`, `2 rounds`, `Peer-2 >= 95.0`) immediately. Never inject bloated unverified assumptions into generator prompts (empirically confirmed in Exp 1: `-2.58 pts` when unverified assumptions bloat the brief).

---

## Stage 1 — Domain Research & Canonical Glossary Locking (`facts.md` + `GLOSSARY.md`)

1. Run `csbl research --topic "..." --out facts.md` (or inspect local CSVs/docs) separating **Verified Metrics**, **Enacted vs. Pending Regulations**, and **`[확인 필요]`** items. Every cited paper, DOI, PMID, arXiv ID, or regulatory URL entered into `facts.md` MUST be verified via live lookup (`csbl ref-check facts.md`).
2. Consult `GLOSSARY.md` (pure canonical terminology, zero implementation clutter) so terms stay 100% consistent across prose, tables, figures, and slides.

---

## Stage 2 — Execution + Mechanical Pre-Guard (`events.jsonl` Resumable)

1. Execute single-tool OR 3-LLM Arena via `csbl run` / `csbl compare --resume` / `csbl manuscript`. All steps append to an immutable **`events.jsonl`** (`scripts/run_log.py`) supporting zero-cost crash resume and What-If branching (`csbl fork`).
2. Run **Deterministic Mechanical Pre-Guard** (`csbl guard <dir> --apply`, `<4 ms`, zero LLM cost) before blind judging to clear safe EN+KO mechanical defects (`µ→μ`, em-dash, safe AI phrases, Korean contractions `됐다→되었다`/`했다→하였다`, redundant Korean phrases, and structural reference/register lint).
3. **Mandatory Reference-Template Fidelity Render Gate**: Whenever the user supplies a reference form/template file (`.hwpx`, `.docx`, `.pptx`, `.html`, `.pdf`), NEVER rebuild a divergent layout from scratch. Preserve the template's page size, margins, fonts, headers/footers, and tables, remove 100% of leftover template placeholders (`작성요령`, `○○○`, `[입력]`), run `csbl template-check --template <ref> --output <gen> --render-dir ./_template_qa`, and visually inspect the rendered side-by-side PNG pages (`LEFT: Template | RIGHT: Output`) before reporting completion (`verdict == PASS`, `HIGH = 0`).
4. **Mandatory Reference Existence & Citation Integrity Gate (`csbl ref-check`)**: Whenever ANY skill produces, edits, reviews, or cites references, BibTeX entries, DOIs, PMIDs, arXiv IDs, prior-art literature, or reading lists, NEVER rely on model memory. Run `csbl ref-check <file_or_dir> [--bib refs.bib] [--check-urls] --report-md ref_audit.md` against live authoritative databases (Crossref, NCBI PubMed, OpenAlex, DataCite, arXiv) to confirm every reference actually exists, matches its cited author/year/title (blocking DOI hijacking), and is not retracted (`verdict == PASS`, `HIGH = 0`). If `csbl ref-check` returns `INCOMPLETE` (exit code `2`, offline/sandbox), NEVER claim references are verified: re-run with network access or live web lookup, or flag `[참고문헌 실존 미검증]` explicitly.

---

## Stage 3 — Stateless Goldfish Triage + Monotonic Refinement (Rounds 2–3)

1. Run blind 3-LLM evaluation (`eval_benchmark.py`: 40-pt Auto + 60-pt Peer-2 + `Self-Bias Δ`).
2. Run **Stateless Goldfish Synthesizer & Triage** (`refine_loop.py`, default ON) against `docs/NEGATIVE_RULE_LEDGER.md`: deduplicates 3-judge findings and classifies each into `PROPOSE FIX (Primary)`, `PROPOSE FIX (Notes Only)`, or `CONTEST / DECLINE` (verified `+2.25 Peer-2 / +13.50 swing vs raw dump, 3.4x faster` in Exp 4).
3. Patch in-place with **Safe Best-Round Checkpointing & Automatic Rollback** (monotonic non-regression guaranteed).

---

## Stage 4 — Golden Template Distillation & Continuous Evolution

Once `Peer-2 >= target` and `Auto High = 0`:
1. `csbl distill` extracts `golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, `provenance.json`, and reusable builder assets.
2. `csbl evolve --skill <csbl-*> --from-template <dir> [--apply] [--push]` runs automated secret/PII/path/syntax hygiene checks and commits validated improvements back to `https://github.com/jyryu3161/csbl_skills`.
3. **Structural Mistake Elimination (`csbl-correct` / `pstack /correct`)**: Whenever the user corrects a recurring mistake (`>= 2` occurrences), NEVER stop at a passive doc line. Run `csbl correct` (`mine` → `scaffold` → implement Tier 1–4 Architecture/Schema/Lint/Proof Test → prove it fails on a real past mistake → `record --verify-proof`) so `docs/RULE_ENFORCEMENT_TABLE.md` and `csbl verify --strict` make the mistake permanently impossible.
