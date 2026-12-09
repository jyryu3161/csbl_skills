# CSBL style 교정 — Granular ≥95-Score Adversarial Style-Alignment Loop Protocol

Use this protocol when running **CSBL style 교정** (`csbl-style-editor`) against the expanded balanced **377-paper CSBL reference corpus** (158 Core-5-Prof + 219 aligned Tier-1/2 papers; 2,188 balanced exemplars across all 4 tracks × 8 sections, distilled in `references/*.md`, with optional local full-text exemplars via `CSBL_PAPER_CORPUS_DIR` in `.env` loaded with `k = 8` distinct papers/section by `exemplar_loader.py`).

## 0. Mandatory Pre-Loop Baseline Triage (`LIGHT_TOUCH` vs. `FULL_ALIGN`, R17)

Before running a multi-round adversarial rewrite on an already-written English manuscript, ALWAYS run:
```bash
python3 scripts/audit_manuscript_style.py <draft.docx|md> --triage
```
- **If `--triage` recommends `LIGHT_TOUCH`** (`<=4.0` hard defects / 1,000 words and `0` essayistic clichés): the source manuscript is ALREADY well-written English. Do **NOT** launch aggressive multi-round paraphrasing (which drops word retention to ~68–78% and creates 700+ noisy Tracked Changes for co-authors). Apply **surgical light-touch copyediting** (`light_touch: true`, `min_retention: 0.85` in workflow, and `--orig <orig.docx> --min-retention 0.85 --strict` in the auditor), fixing ONLY genuine defects, journal word-limit overages, domain-alien `corpora`, pedantic Intro `"X" denotes` definitions, and formal journal-guideline items.
- **If `--triage` recommends `FULL_ALIGN`** (rough ESL draft, KO→EN translation, or heavy AI/essayistic drift): run the full granular 8-section `≥95` adversarial alignment loop below.

---

## 1. Full 8-Section Granular Coverage

Partition the manuscript into independent prose units covering **all** manuscript components:

1. **Abstract** (1 unit; enforce strict journal word limit, e.g., 100–150 w for *Nature Machine Intelligence*, 180–265 w for *Briefings in Bioinformatics*)
2. **Introduction** (1 unit, 4–6 paragraphs; strict zero-result-leak rule)
3. **Results** (1 unit per subsection / 2–5 paragraphs each)
4. **Discussion** (1 unit per thematic cluster, or combined with Limitations)
5. **Conclusion** (1 unit; 4–5 crisp sentences, zero raw-metric laundry list)
6. **Materials and Methods** (1 unit per 1–2 subsections; strictly impersonal past passive, `we` < 2%)
7. **Figure Legends** (1 unit covering all main Figure legends; verify panel labels, error-bar/sample-size definitions, tense, and zero interpretation overflow)
8. **Table Captions** (1 unit covering all main Table titles/footnotes; crisp nominal title + concise footnote definitions)

---

## 2. Genre-Track Routing (Critical Anti-Mismatch Rule)

Never judge a computational/ML paper solely against wet-lab fermentation exemplars. Route each manuscript to the matching track(s) (bundled in `references/corpus_style_profile.md` & `references/section_patterns_and_moves.md`, or `$CSBL_PAPER_CORPUS_DIR/exemplar_bank/` if configured):

| Manuscript Type | Exemplar Bank Routing |
|---|---|
| **ML / Deep Learning / Bioinformatics / Benchmark** | `ML_AI` (primary) + `Metabolic_Modeling` (secondary for Methods/Discussion depth) |
| **Genome-Scale Metabolic Modeling / Multi-Omics / Systems Biology** | `Metabolic_Modeling` (primary) + `ML_AI` (if ML components exist) |
| **Metabolic Engineering / Strain Design / Synthetic Biology** | `Metabolic_Engineering` (primary) |
| **Review / Perspective** | `Review` (separate track — never mix into Research alignment) |

---

## 3. Clean-English Guard (Anti-L2-Copy Invariant)

Published papers in any corpus occasionally contain minor non-native (L2) phrasing slips (dropped articles such as `"using [SYSTEM] instrument"`, redundant prepositions, or minor typos). **Both the Blind Judge and Targeted Reviser must explicitly obey this rule:**
- **SCORE ON:** discourse progression, paragraph role moves, sentence rhythm/length, active/passive voice ratio, verb repertoire, transition architecture, parenthetical figure anchoring, and elimination of AI-styled phrasing.
- **NEVER REWARD OR IMITATE:** grammatical errors, missing articles, subject–verb disagreements, or non-idiomatic typos. Target **clean, publication-grade native English in the reference group's exact rhetorical and structural voice**.

---

## 4. 3-Axis Paragraph-Aware Iterative Loop (`composite = min(3 axes) >= 95`)

Never evaluate or edit a single sentence in isolation. Run all manuscript units in parallel via `run_workflow` using `scripts/adversarial_95_workflow.py` (v2.2), which enforces **three independent 0–100 scores at BOTH the unit level AND every individual paragraph (`P1..Pk`)** inside EVERY round:

| Scoring Axis | What It Evaluates | Target |
|---|---|---:|
| **`sentence_style_score`** | Sentence-level cadence, voice, verb repertoire, punctuation, anti-AI diction, parenthetical figure anchoring, legend panel/stat conventions (with Clean-English Guard) | **≥ 95** |
| **`paragraph_cohesion_score`** | **Intra-paragraph sentence-to-sentence flow & contextual integrity** — topic→evidence→contrast→takeaway arc, smooth inter-sentence transitions after edits, unambiguous pronoun/antecedent resolution (e.g., ensuring `"the classifier"` does not collide with `"classifier guidance"` in an adjacent sentence) | **≥ 95** |
| **`meaning_preservation_score`** | **In-loop sentence & full-paragraph semantic fidelity** comparing `CURRENT` directly against the immutable **`ORIGINAL` anchor** (and `SOURCE_KOREAN` for KO→EN) — catching scope shifts, dropped qualifiers (`frozen`, `Without distance control`, `point estimates`), altered hedging, or misattached citations/figures *before* a revision is accepted | **≥ 95** |
| **`composite_score`** | **`min(sentence_style, paragraph_cohesion, meaning_preservation)`** (weakest-link gate — a high style score can NEVER mask a drop in paragraph flow or meaning!) | **≥ 95** |

For each unit `u` (max `R = 5–6` rounds):
1. **Fresh 3-Axis Blind Judge** (zero memory of prior rounds; receives section-matched genre-routed exemplars + side-by-side **`ORIGINAL` anchor vs `CURRENT`** paragraphs + optional `SOURCE_KOREAN`):
   - Emits unit-level 3-axis scores, **per-paragraph `paragraph_scores[]`** (`sentence_style`, `paragraph_cohesion`, `meaning_preservation`, `notes` for every `P1..Pk`), plus `flagged_sentences`, `paragraph_cohesion_issues`, and `meaning_drift_issues`.
   - **PASS Gate:** `composite_score >= 95` (`sentence_style >= 95` AND `paragraph_cohesion >= 95` AND `meaning_preservation >= 95`) **AND** `0` flagged sentences **AND** `0` paragraph cohesion issues **AND** `0` HIGH/MEDIUM meaning drift issues.
2. **In-Loop Original Anchor Pinning & Safe Best-Round Checkpointing**:
   - Both Judge and Reviser ALWAYS inspect the immutable `ORIGINAL` anchor (never only the previous round's text), eliminating multi-round "telephone-game" semantic drift.
   - Checkpointing ranks candidates strictly by `composite_score` and **refuses any candidate with `meaning_preservation_score < 92`** from replacing a faithful checkpoint.
3. **Holistic Paragraph-Aware Reviser (with Paragraph-Scope Lock)**:
   - Priority order enforced explicitly: **Meaning Preservation > Intra-Paragraph Cohesion & Logical Flow > Sentence Style**.
   - **Paragraph-Scope Lock**: Never shuffle propositions across paragraph boundaries—each paragraph `P_i` must preserve the exact thematic scope and role of `ORIGINAL P_i`, preventing fragmented stub paragraphs or orphaned antecedents.
   - Fixes all `meaning_drift_issues` and `paragraph_cohesion_issues` alongside flagged sentences while reading the entire paragraph before and after every edit.
   - Enforces a **per-unit word-expansion ceiling** (e.g., `+6%` max over baseline for Main Text units; exact `[min_w, max_w]` for Abstract).
4. **Deterministic Fidelity Gate** (Python, zero-LLM, instant):
   - Exact preservation of all numerical tokens, citations (`^{1}` / `[1]`), Figure/Table/Supplementary callouts.
   - 0 em-dashes (`—`), 0 inanimate possessives (`'s`/`’s` except named eponyms), 0 telegraphic/clipped compression slips (`~N`, prose `>N`, `(0.xx rat; ...)`, `[ACR]` in parens, casual `, so `), 0 prose `versus`, 0 clause-splicing semicolons, 0 domain-alien NLP jargon (`auxiliary corpora` → `auxiliary datasets`), 0 pedantic Introduction meta-definitions (`Throughout this study, "X" denotes ...`), 0 banned AI or informal tokens (`attained`, `surpassed`, `lowered`, `benchmarked`, `conferred`, `underscored`, `albeit`, `Critically,`, `Nevertheless,`, `leveraging`, `delve`, `paramount`, `holistic`, `trailed`, `trailing`, `pinpoint`, `roughly`, `outpaced`, `bolstered`, `showcased`) — all enforced from the Single Source of Truth `scripts/style_rules.py`.
   - In `light_touch` mode (`min_retention >= 0.85`), deterministic word-retention gate rejects any rewrite that unnecessarily paraphrases clean original sentences.
   - Methods, Figure Legends, and Table Captions: `we/our` = `0%`.
   - Abstract within exact journal limits; unit word count within per-unit ceiling.
   - Any violation rejects the edit and retries automatically (up to 2 retries per round).
5. **Fast Read-Only 3-Axis Audit Mode (`audit_only: true`)**:
   - Supports running a single-pass 3-axis evaluation (`sentence_style` × `paragraph_cohesion` × `meaning_preservation`) across all units and paragraphs of an already-revised manuscript to verify zero residual meaning drift or cohesion breaks without altering text.

---

## 5. Mandatory Post-Convergence Verification (Non-Negotiable)

Automated multi-round style loops can pass deterministic number/citation gates while still introducing subtle **semantic drift** (e.g., grouping a conditioned model with unconditioned baselines, conflating an internal guidance classifier with a post-hoc evaluator, or inflating `"overlap not guaranteed"` into `"overlap was quantified"`).

Therefore, **immediately after the ≥95 loop completes**, ALWAYS execute:
1. **Cross-Unit Journal Word-Budget Check**: verify exact Abstract words and total Main Text words (`Introduction + Results + Discussion + Conclusion`) against the target journal ceiling.
2. **Sequential Reference & Callout Check**: verify `1..N` citations, `Fig. 1..K`, `Table 1..M`, `Supplementary Fig./Table/Methods 1..P` remain strictly sequential after any sentence reordering.
3. **Fresh Semantic-Drift Auditor Subagent**: compare `BEFORE` vs `AFTER` paragraph-by-paragraph across all units strictly for factual accuracy, methodological caveats, model attribution, and logical claims—routing any required correction back through the workflow rather than hand-editing prose post-loop.
4. **Zero Post-Loop Manual Edits (`--require-converged` Lock)**: Emit final DOCX deliverables directly from the converged `output.json` and run `audit_manuscript_style.py <clean.docx> --require-converged <output.json> --strict`, which deterministically fails if any unit did not pass `>=95` or if any emitted paragraph was manually edited after convergence.
