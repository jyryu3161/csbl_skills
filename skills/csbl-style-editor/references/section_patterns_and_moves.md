# Section-by-Section Discourse Moves & Structural Patterns

This guide codifies **what each section and paragraph should accomplish**, **what must be excluded**, and the **exact syntactic templates** observed across the 377-paper CSBL reference corpus. Substitute `[DOMAIN]`, `[METHOD]`, `[METRIC]`, and `[FINDING]` for any scientific field.

---

## 0. Title (Evidence-Based Benchmarking; 10–15 Words / ≤ 120 Chars)

Full domestic (KCSE, KAMJE, Wordvice/Editage Korea), international (*Nature*, *Science*, *Cell*, *PNAS*, *NAR*, *BiB*, Letchford 2015), and 377-paper empirical rules live in [title_and_abstract_guide.md](./title_and_abstract_guide.md).
- **Survey similar published papers first** (`scripts/benchmark_title_abstract.py` / `csbl title-bench`) to verify comparable title structures, target-journal capitalization (`Sentence case` vs `Title Case`), and missing domain SEO terms.
- **Core templates by track**:
  - `ToolName: Subtitle` (`ML_AI` 32% / *NAR* / *BiB*): `[ToolName]: a [method] for [task] in [scope]`
  - Crisp Descriptive Nominal (Core 5-Prof 79% / *Nat. Commun.* / *Metab. Eng.*): `[Core task/outcome] of [target] using/via [specific method]`
  - Declarative Finding-First (*Science* / *Metabolic Modeling*): `[Method/System] enables/reveals [specific advance] in [domain]`
- **Zero Tolerance in Titles**: no deadwood openers (`A study on...`), no hype (`Novel`, `Revolutionizing`, `Cutting-edge`), no long Korean-style noun stacks, no trailing period (`.`), no em-dash (`—`), no inanimate `'s`, and 100% Promise–Delivery alignment with the Abstract.
- Always present **3–5 ranked Title proposals** in `editorial_notes.md` with real comparable peer titles.

---

## 0.5. Cross-Section Role Separation & Zero Copy-Paste Invariant (`R19` — All 8 Sections)

Every IMRaD section — including **Figure Legends** and **Table Captions** — serves a **distinct communicative altitude and reader task**. Across **287 published Research papers** (`122 Core 5-Prof` + `165 Tier-1/Aligned`) in the CSBL 377-paper corpus, cross-section near-verbatim sentence duplication (`sim >= 0.80`) is strictly rare:
- **Abstract ↔ Body**: `Abstract↔Methods` **0.0%**, `Abstract↔Results` **0.8%**, `Abstract↔Discussion` **1.9%**, `Abstract↔Conclusion` **2.7%**, `Abstract↔Introduction` **5.2%**.
- **Body ↔ Body & Legends**: `Discussion↔Conclusion` (true separate Conclusions) **3.6%**, `Results↔Conclusion` **4.5%**, `Figure Legends↔Discussion` **1.9%**, `Table Captions` first-person `we/our` **0.0%** (`0/159`), `Core 5-Prof Methods` median `we/our` **0.0%** (`0/111` result/ablation leaks).

**Hard Rule (`R19`, enforced deterministically across ALL 8 sections by `audit_manuscript_style.py --strict` and `adversarial_95_workflow.py`)**:
- **NEVER copy-paste sentences verbatim (or near-verbatim) across ANY section pair** (`Abstract ↔ {Intro, Methods, Results, Discussion, Conclusion}` at `sim >= 0.78`; `Conclusion ↔ {Intro, Results, Discussion}` at `sim >= 0.82`; `Discussion ↔ {Intro, Results}` and `Methods ↔ Results` at `sim >= 0.85`; `Figure Legends ↔ Discussion` at `sim >= 0.80`; `Table Captions ↔ {Results, Discussion}` at `sim >= 0.82`).
- Even when two sections discuss the **same core fact, dataset, or number**, each section MUST express it at its own functional altitude:

| Section | Core Reader Question | Altitude, Voice & Granularity | Strictly Belongs Here | Strictly Forbidden Here (`R19` Guards) |
|---|---|---|---|---|
| **1. Abstract** | *"Should I read this paper, and what is the headline story?"* | **Executive synthesis** (median 8 sents, ~180–265 w; self-contained) | Broad stakes (1s) → bottleneck (1s) → `Here, we...` pivot (1s) → conceptual design (1s) → synthesized headline metrics & key validation (2–3s) → field takeaway (1s) | Pasted body sentences; `[1]` citations; `(Fig. 1)`/`(Table 1)` callouts; optimizer/learning-rate/seed minutiae |
| **2. Introduction** | *"Why is this unsolved, where did prior work stop, and what did we design?"* | **Cited literature funnel → study blueprint** (4–6 paras; P_final = 5 sents) | Cited background, core bottleneck, technical lineage, exact unresolved gap, **strictly ONE** final `Here, we...` design walkthrough + `(Fig. 1)` | Any current-study outcomes, ablation winners, external-set drops, Methods parameter specs, >1 overview para, pasted Abstract prose |
| **3. Materials & Methods** | *"How can I reproduce every step exactly?"* | **Procedural protocol** (impersonal past passive, `Core we median = 0.0%`, target `<2%`; present tense for equations only) | Datasets & exclusions, splits, equations, model architecture/hyperparameters, software versions, statistical tests & significance cutoffs | First-person bloat (`we/our > 15%`), benchmark/ablation winners, interpretive Discussion prose (`One possible explanation`, `Taken together`, `future work`), pasted Results sentences |
| **4. Results** | *"What exactly did each experiment or ablation show?"* | **Evidence-by-evidence quantitative report** (4-move paras; active past tense; parenthetical callouts `99.7%`) | `To [verb]..., we...` openers, exact metrics ± SD, `compared with`/`respectively`, parenthetical `(Fig. X)`/`(Table X)`, negative/unfavorable controls, narrow in-scope takeaways | Grammatical-subject figure callouts (`Figure 1 shows...`), granular Methods dumps (`Adam optimizer`, `learning rate`, `batch size`, `PyTorch 2.x`), broad Discussion/Limitations speculation, redundant end-of-Results summary |
| **5. Discussion** | *"Why did it happen, how does it compare with literature, and what are the limits?"* | **Causal interpretation & literature context** (5-move arc; median 5 paras) | Opening qualitative synthesis (distinct wording from Abstract/Results), mechanistic explanations, non-combative literature comparison, explicit limitations paired with concrete remedies | Re-tabulating raw `±` decimals verbatim (`>=6` `±` values), pasting Results/Abstract sentences, granular Methods dumps, pre-Conclusion mini-summaries |
| **6. Conclusion** | *"What is the durable take-home lesson for the field?"* | **Conceptual takeaway** (~95–150 w, 4–5 crisp sents; never >260 w) | High-level conceptual advance, core methodological principle, key boundary condition, forward-looking utility (`Taken together, ...`) | Re-listing decimal metrics (`>=5–8` metrics), `(Fig. X)`/`(Table X)` callouts, introducing new citations, pasting Abstract/Discussion/Results sentences verbatim |
| **7. Figure Legends** | *"How do I read every panel, symbol, and statistic without reading the body?"* | **Self-contained visual & statistical key** (mean 19.5 w/sent; present tense for encodings, past for sampling; **0% `we/our`**) | Concise nominal title, sequential panel keys (`a, b, ...`), axis/color/symbol definitions, exact `n`, error-bar/boxplot definitions, statistical test & exact *P*-value convention, abbreviations, Source Data note | First-person `we/our/us` (`0%` target), mechanistic Discussion overflow (`These findings suggest...`, `One possible explanation...`), training/software minutiae dumps, pasting Discussion prose |
| **8. Table Captions** | *"What rows, columns, units, and highlights appear in this table?"* | **Terse nominal title + compact footnotes** (title 8–16 w; **0% `we/our`**; `<110 w` total) | Terse nominal title (`Table 1 \| ...`), bold/underline convention, concise unit/abbreviation/missing-value footnotes, exact `n` | First-person `we/our/us` (`0.0%` in 159-paper corpus), interpretive Discussion prose or sensitivity commentary (>110 w bloat), pasting Results/Discussion sentences |

### Concrete ❌ Cut-and-Paste vs. ✅ Role-Distinct Rewrite Examples Across Sections
- **❌ Pasted across Abstract / Results / Discussion / Conclusion (FAILS `R19`)**:
  - *Abstract*: `"On the scaffold-split rat benchmark, our pre-trained D-MPNN achieved an R² of 0.379 compared with 0.312 for the from-scratch baseline."`
  - *Results*: `"On the scaffold-split rat benchmark, our pre-trained D-MPNN achieved an R² of 0.379 compared with 0.312 for the from-scratch baseline (Table 2)."`
  - *Conclusion*: `"On the scaffold-split rat benchmark, our pre-trained D-MPNN achieved an R² of 0.379 compared with 0.312 for the from-scratch baseline (Table 2)."`
- **✅ Role-Distinct Altitude Across All Sections (PASSES `R19`)**:
  - *Abstract (headline synthesis)*: `"Across 3,299 compounds, multi-modal pre-training improved rat pharmacokinetic prediction over from-scratch models (R² = 0.379 compared with 0.312), although performance declined under external scaffold shift."`
  - *Methods (reproducible protocol, past passive)*: `"Each encoder was fine-tuned under identical five-fold Bemis–Murcko scaffold splits and evaluated by coefficient of determination (R²) and root-mean-square error."`
  - *Results (experiment purpose + exact comparative table anchor)*: `"To isolate the contribution of pre-training, we compared each fine-tuned encoder with its from-scratch counterpart under identical scaffold splits (Table 2). The pre-trained D-MPNN yielded an R² of 0.379 ± 0.018 in rats, exceeding the from-scratch baseline (0.312 ± 0.021)."`
  - *Discussion (mechanistic interpretation, no raw table dump)*: `"Pre-training conferred its largest advantage in the smaller rat dataset, consistent with representation transfer compensating for limited labeled chemical space."`
  - *Conclusion (conceptual principle, zero raw decimal laundry list)*: `"Under a unified scaffold-split protocol, multi-modal pre-training consistently enhanced pharmacokinetic generalization when labeled coverage was sparse, while external scaffold shift remained the primary boundary condition."`
  - *Figure Legend (objective panel & stat key, 0% `we/our`)*: `"Fig. 2 | Cross-model benchmark across species. a, Distribution of test R² across five scaffold-split folds for rat clearance (n = 1,420 compounds). Center lines, box limits, and whiskers denote median, interquartile range, and 1.5× IQR, respectively."`

---

## 1. Abstract — Standardized Sentence-by-Sentence Blueprint (Empirical Median: 8 Sentences; ~180–265 Words)

Keep the Abstract linear, self-contained, and scannable (**7–10 sentences** [corpus median 8.0, IQR 7–9]; mean **21–25 words/sentence**; **0 em-dashes**; **0 citations**; **0 `(Fig. X)`/`(Table X)` callouts**; **0 sentences copied from the body**).

| Sentence Slot | Functional Role | Target Length | Must Include / Distinct From Body | Corpus-Backed Sentence Templates |
|---|---|---:|---|---|
| **S1 — Broad Context / Stakes** | Anchor the field and real-world/biological stakes in one crisp stroke | 14–22 w | **Broader & tighter than Intro P1** — zero citations, zero historical review | `[Phenomenon/X] is a critical determinant of [outcome/Y].` / `[X] has emerged as an important [class/strategy] for [application].` |
| **S2 — Specific Bottleneck / Gap** | Name the exact technical or biological bottleneck blocking progress | 16–24 w | **Distills Intro P2–P4 into 1 sharp contrast** — no listing individual prior papers | `However, current [approaches] are limited by [bottleneck A] and [bottleneck B].` / `Although [X] has been widely studied, [Y] remains poorly characterized.` |
| **S3 — Explicit Study Pivot** *(corpus median: S3, rel. pos 0.40)* | Announce the study objective and core methodological concept | 18–26 w | **Higher conceptual altitude than Intro P_final** — state *what* and *why*, not a step-by-step stage list | `Here, we present/report [Framework/Method], a [approach] that integrates [A] and [B] to [goal].` / `In this study, we investigated whether [X] improves [Y] across [scope].` |
| **S4 — Conceptual Study Design** | State data scale, core architecture, or experimental system at bird's-eye level | 18–26 w | **Never paste Methods minutiae** (no optimizer, batch size, learning rate, seed, or software versions) | `Using [N compounds/strains/datasets], we [core design action] under a unified [evaluation/screening] strategy.` |
| **S5 — Primary Headline Result** | Deliver the single strongest quantitative comparison cleanly | 18–28 w | **Synthesized headline metric**, not a verbatim Results sentence or full table dump | `[Model/Strategy] improved [primary metric] compared with [key baselines] ([X] compared with [Y]).` / `Engineered [organism] produced [titer] of [product], representing a [N]-fold increase.` |
| **S6 — Decisive Ablation / Mechanistic Contrast** | Highlight the key secondary insight, unexpected control, or mechanistic driver | 18–26 w | **Selects the single most informative nuance** from Results (not every sub-analysis) | `Notably, [unexpected/ablation finding], indicating that [core factor] drove [effect].` / `Furthermore, [secondary mechanism/validation] revealed [finding].` |
| **S7 — Generalization / External Validation / Caveat** *(optional if 7–8s)* | State external/prospective validation or critical boundary condition transparently | 16–25 w | **Honest scope anchor** matching Title & Discussion limitations | `In external validation on [dataset/system], [metric/trend], although [relative advantage/caveat].` |
| **S8 — Field-Level Takeaway** | Close with grounded scientific or practical significance (zero hype) | 16–24 w | **Distinct wording from Conclusion** — concise utility/principle statement | `These findings highlight the importance of [X] for [Y] and provide a reproducible basis for [application].` / `Taken together, [framework/resource] will be useful for [broader field].` |

**Common Abstract Defects to Fix (Checked Deterministically by `R19`)**
- Copying sentences verbatim from Introduction, Results, or Conclusion → **re-synthesize** at Abstract altitude (`sim < 0.78`, `< 14` contiguous identical words).
- Including `[1]` citations, `(Figure 1)`/`(Table 1)` pointers, or Methods minutiae (`Adam optimizer`, `learning rate`, `batch size`, `Python 3.x`, `GitHub URL`) → delete or relocate to Methods/Results.
- Stacking dataset size + split design + 3 comparators + secondary species into one 60-word sentence → split into crisp S4 + S5 + S6 (~22–26 w each).
- Using ambiguous back-references (`both comparators`, `the former`) instead of naming the exact baseline/encoder clearly.
- Exceeding page 1 together with Title + Authors + Keywords in standard journal manuscripts.

---

## 2. Introduction — Standardized Paragraph & Sentence-by-Sentence Blueprint (4–6 Paras; Zero Result Leaks)

The Introduction answers **why this problem matters**, **what prior work achieved and where it stops**, and **what this study sets out to do** — **never** what results were obtained, and **never** recycling Abstract sentences verbatim.

### Paragraph-by-Paragraph Funnel & Internal Sentence Anatomy
Every background paragraph `P1..P(N-1)` follows a tight **3-part internal sentence cadence**:
- **Sentence 1 (Topic Sentence)**: Declares the exact funnel layer of that paragraph (zero dangling throat-clearing).
- **Sentences 2–4 (Cited Evidence & Structural Contrast)**: Synthesizes prior studies cleanly (`[Approach A] predicts/produces X [ref]. In contrast, [Approach B] aims to...`; cite real references verified via `csbl ref-check`).
- **Closing Sentence (Bottleneck / Bridge Sentence)**: Isolates the exact unresolved gap that logically compels the next paragraph.

| Paragraph | Funnel Layer | Internal Sentence-by-Sentence Role | What to Exclude |
|---|---|---|---|
| **P1 — Broad Importance & Paradigm Context** *(3–5 sents)* | Wide clinical, biological, or industrial stakes | **S1** domain importance → **S2–S3** dominant paradigm & why it matters [refs] → **S4** transition to the central technical challenge | Generic textbook clichés; pasting Abstract S1 verbatim; mentioning your own tool/dataset |
| **P2 — Core Bottleneck** *(3–5 sents)* | Fundamental scientific or data constraint | **S1** core bottleneck (e.g., label scarcity, low titer, distribution shift) → **S2–S3** mechanistic reasons why standard methods struggle [refs] → **S4** consequence for downstream utility | Your own sample counts, preprocessing parameters, or experimental outcomes |
| **P3 — Technical Lineage & Unresolved Gap 1** *(4–6 sents)* | Prior methodological families & where they stop | **S1** widely used strategy class (`A widely used strategy for addressing [bottleneck] is...`) → **S2–S4** grouped survey of representative prior approaches (`including A [ref], B [ref], and C [ref]`) → **S5** sharp limitation (`However, these approaches have primarily focused on [X] rather than [Y].`) | Paper-by-paper chronological laundry lists (`Smith did X. Lee did Y. Kim did Z.`); pedantic `"Throughout this study, 'X' denotes..."` meta-definitions (`R18`) |
| **P4 — Direct Prior Work & Exact Unresolved Gap 2** *(4–5 sents; split into P4+P5 if 5–6 para Intro)* | Closest competing/adjacent studies & confounding gap | **S1** adjacent motivating evidence (`Evidence for [X] was reported by... [ref]`) → **S2–S3** direct prior studies in the target task (`Several studies have applied [X] to [Y] [refs]`) → **S4–S5** exact unresolved methodological gap (`However, each study evaluates [X] under a distinct [protocol]. Consequently, [specific question] remains unresolved.`) | Combative tone against prior authors; premature claims of superiority |
| **P_final (STRICTLY ONE!) — Study Design Overview** *(median 5 sents; corpus median = 5.0)* | Blueprint of the current study ONLY (**ZERO results**) | **S1 (Aim + Overview Anchor)**: `Here, we systematically evaluate/developed [X] for [Y] under a unified [protocol] (Figure 1).` *(re-framed at design altitude — NOT pasted from Abstract S3!)*<br>**S2 (Scope/Positioning)**: `Rather than proposing [unclaimed novelty], we [core design contribution] across [N] stages.`<br>**S3–S4 (Linear Stage Walkthrough)**: `First, [Stage 1]. Second, [Stage 2]. Third, [Stage 3].`<br>**S5 (Validation Objective — NO OUTCOMES)**: `Finally, we perform [ablation/external validation] on [dataset] to test whether [research question].` | **ANY numerical result** (`R² = 0.379`, `p < 0.001`, `outperformed`), **ANY ablation winner** (`the pair selected by ablation`), **ANY external-validation drop**, or **a 2nd overview/summary paragraph** (`R19` HARD ERROR!) |

### Zero-Result-Leak & Anti-Copy-Paste Checklist for Introduction (`R19`)
- **Remove** any mention of which candidate won the ablation (`the pair selected by ablation`), final numerical metrics (`R² = 0.379`, `AUROC = 0.91`, `p < 0.001`), which candidate degraded performance (`adding X reduced accuracy`), or whether external performance dropped (citing prior work's published metrics *with* a citation `[12]` is fine; reporting your own study's outcomes is forbidden).
- **Collapse** any 2nd/3rd trailing overview paragraph into strictly ONE final `Here, we...` / `In this study, we...` paragraph.
- **Move** any premature dataset preprocessing details, hyperparameter values, or pedantic terminology definitions (`R18`) to Materials and Methods.
- **Rewrite** any sentence matching the Abstract (`sim >= 0.78`) so Introduction provides cited background & study-design architecture rather than echoing Abstract prose.

---

## 3. Materials and Methods — Standardized Subsection & Sentence Blueprint (Impersonal Past Passive; `we < 2%`)

Materials and Methods provides an **unambiguous, reproducible recipe** so an independent lab can replicate every dataset filter, experiment, equation, and statistical test without guessing — **zero** benchmark outcomes, **zero** ablation winners, and **zero** Discussion speculation (`Core 5-Prof` benchmark: median `we/our = 0.0%`, `0.0%` result leaks).

| Subsection / Paragraph Slot | Functional Role | Voice & Tense | Must Include / Distinct From Results | Corpus-Backed Templates |
|---|---|---|---|---|
| **M1 — Data / Strains / Materials Acquisition** | Identify every source, organism, cohort, or public database with versions & citations | **Past passive** (`was retrieved`, `were obtained`) | Exact accession/release date, inclusion & exclusion criteria, sample counts *before* modeling; cite every external resource at first mention | `[Dataset/Strains] were retrieved from [Source] (release [vX]) [ref]. Entries lacking [criterion] or failing [QC filter] were excluded, yielding [N] unique [items].` |
| **M2 — Preprocessing, Deduplication & Splits** | Specify exact curation, normalization, and train/validation/test partitioning | **Past passive** | Deduplication rule, target transformation (e.g., $\log_{10}$), leakage-free split rule (scaffold/cluster/temporal), exact seed/fold count | `Duplicate records were aggregated by [median/mean]. Compounds were partitioned into [K]-fold [Bemis–Murcko scaffold] splits to prevent structural leakage.` |
| **M3 — Model Architecture / Experimental Protocol** | Define mathematical formulation or wet-lab assay step-by-step (1 action/sent) | **Present tense** for standing equations; **past passive** for procedures | Formal definitions of operators/symbols, assay concentrations/temperatures/durations, exact hardware/software versions | `The message-passing operator updates node states as [Eq.]. All neural models were implemented in [PyTorch vX] and trained using [AdamW] with [learning rate / batch size].` |
| **M4 — Baselines, Controls & Ablation Design** | Define *what* comparators and controls were run (**without** saying which won!) | **Past passive** | Equal-budget tuning protocol, control conditions, parameter search grid (cross-reference Supplementary Methods for full tables) | `To evaluate [component], [ablation variants] were trained under identical splits and hyperparameter budgets (Supplementary Methods S1).` |
| **M5 — Evaluation Metrics, Applicability Domain & Statistics** | Define every metric, error bar (`mean ± SD`), similarity index, and hypothesis test | **Past passive** (execution) + **present tense** (definitions) | Explicit statistical test, multiple-testing correction, and pre-specified significance threshold (`p < 0.05 was considered statistically significant`) | `Predictive accuracy was assessed using [R²] and [RMSE] reported as mean ± SD across [K] folds. Pairwise differences were tested with [two-sided Wilcoxon signed-rank test]; p < 0.05 was considered statistically significant.` |

### Methods Role-Boundary Checklist (`R19`)
- **Convert first-person bloat (`we/our > 5%`, HARD FAIL `> 15%`)** to crisp past passive (`We trained the model` → `The model was trained`).
- **Delete result/ablation leaks** (`Model A achieved R² = 0.89 and outperformed all baselines` → move to Results; pre-specified statistical cutoffs like `p < 0.05 was considered statistically significant` are allowed!).
- **Delete interpretive prose** (`One possible explanation...`, `Taken together,...`, `Future work should...` → move to Discussion).
- **Merge orphan 1-sentence paragraphs** into coherent 4–7 sentence procedural blocks (mean 18–25 words/sentence) and do not copy-paste Methods sentences into Results.

---

## 4. Results — Standardized 4-Move Paragraph & Sentence Blueprint (Evidence-First Quantitative Report)

Across 3,700 Results sentences in the CSBL corpus, high-impact Results paragraphs report **experimental evidence in strict logical sequence** using active past tense, parenthetical visual anchors (`99.7%` in Core 5-Prof), and zero Methods parameter dumps or broad Discussion speculation.

| Sentence Slot (per Paragraph) | Functional Role | Voice & Tense | Must Include / Distinct From Methods & Discussion | Corpus-Backed Templates |
|---|---|---|---|---|
| **S1 — Purpose / Experiment Opener (Move 1)** | State *why* this experiment, comparison, or control was run before giving numbers | **Active past** (`To [verb]..., we...`) | Links directly to the hypothesis/stage in Intro `P_final`; **never** open with `Figure X shows...` (`R19` HARD FAIL) | `We first evaluated [X] across [N datasets] (Table 1).` / `To isolate the effect of [factor], we compared [A] with [B] under identical [splits] (Fig. 2a).` |
| **S2–S4 — Direct Quantitative Report (Move 2)** | Deliver primary outcomes with exact metrics ± SD and crisp parallel comparisons | **Past tense** (data observed) | Exact numbers with units, `compared with` (never loose `vs.`), `respectively`, parenthetical anchors `(Fig. 2b; Table 2)` | `[Model A] achieved the highest [metric] ([val1] ± [sd1]), exceeding [Baseline] ([val2] ± [sd2]; p = [val], Fig. 2b).` / `[A], [B], and [C] yielded [metrics] of [x], [y], and [z], respectively.` |
| **S5 — Secondary Contrast / Negative Control (Move 3)** | Report unexpected, unfavorable, or boundary-condition outcomes transparently | **Past tense** | Standalone sentence(s) for negative/metric-dependent findings — never hide unfavorable controls in footnotes | `However, this advantage did not persist on the [external cohort] (Fig. 3c).` / `Notably, adding [X] reduced [metric] from [a] to [b], despite [X] performing strongly alone.` |
| **S6 — Narrow In-Scope Takeaway / Bridge (Move 4)** | State only the direct empirical inference supported by this paragraph's data | **Present/past** (restrained) | Strictly **in-scope** takeaway; **zero** literature review, broad mechanistic speculation, or future-work prescriptions | `These results indicate that [X] drove [A], whereas [Y] primarily affected [B].` / `We next tested whether [this pattern] generalized to [external system].` |

### Results Role-Boundary Checklist (`R19`)
- **Zero grammatical-subject figure/table callouts** (`Figure 2 shows that...` / `Table 1 presents...` → lead with the scientific finding and anchor parenthetically `(Fig. 2)` / `(Table 1)`).
- **Zero granular Methods dumps** (`AdamW optimizer`, `learning rate of 1e-4`, `batch size of 64`, `PyTorch 2.x`, `random seed 42` → relocate to Materials and Methods; mention only the high-level condition needed to interpret the comparison).
- **Zero Discussion/Limitations overflow** (`One possible explanation...`, `Limitations of this study...`, `Future studies should...` → move to Discussion).
- **Move quantitative sensitivity analyses into Results** (not buried in Discussion/Limitations or Table footnotes), split >220-word overloaded paragraphs cleanly, and **delete redundant end-of-Results mini-summaries** immediately preceding Discussion.

---

## 5. Discussion & Limitations — Standardized 5-Move Paragraph Blueprint (Causal Interpretation & Context)

Discussion answers **why the observed patterns occurred**, **how they compare with published studies**, and **what limits their generalization** — without re-tabulating every `±` decimal already printed in Results or copying sentences verbatim from Abstract/Results (`corpus median = 5 paragraphs`).

| Paragraph Slot | Functional Role | Voice & Tense | Must Include / Distinct From Results & Conclusion | Corpus-Backed Templates |
|---|---|---|---|---|
| **D1 — Opening Qualitative Synthesis (Move 1)** | Answer the central research question directly at qualitative synthesis altitude | **Active past → present** | Re-express the core pattern in **fresh wording** (distinct from Abstract S5 & Results); state major asymmetries across groups/conditions without dumping raw `±` tables | `In this study, we investigated whether [core question] under a unified [design]. Across [scope], [approach] consistently improved [outcome], although gains varied substantially across [regimes].` |
| **D2–D3 — Mechanistic & Methodological Interpretation (Move 2)** | Explain *why* primary and unexpected/negative findings occurred | **Calm hedged present/past** | Grounded causal/biophysical/statistical explanations for surprises (especially negative results); zero hype or overclaiming | `Notably, neither [A] nor [B] reliably predicted [outcome]. One possible explanation is that [mechanism/data property]... This finding cautions against interpreting [X] as [Y].` |
| **D4 — Non-Combative Literature Context (Move 3)** | Place findings fairly beside prior studies with explicit comparability caveats | **Past (prior work) / present (principles)** | Balanced, non-adversarial comparisons (`achieved higher/lower ... than Author et al. [ref]`) + explicit statement of dataset/split differences | `Comparison with previously published [domain] models places these findings in context [refs]. On [benchmark], our framework yielded comparable [metric] to [Author] et al. [ref], whereas differences in [input features/split] preclude direct comparison.` |
| **D5 — Explicit Limitations & Actionable Remedies (Move 4)** | Declare core methodological boundaries and pair each with a concrete next step | **Plain, non-apologetic** (`should be noted`, never `"merit consideration"`) | Numbered `First, ... Second, ... Third, ...` limitations, each paired with a specific experimental or computational path forward | `Several methodological limitations of this study should be noted. First, [constraint A]; these factors could be separated in future work by [specific experiment]. Second, whether [X] transfers to [Y] remains to be evaluated.` |
| **D_end (ONLY if NO separate Conclusion)** | Brief field-level wrap-up when the journal merges Discussion + Conclusion | **Present** | **DELETE** if a separate `Conclusion` section follows (`R19` flags redundant pre-Conclusion mini-summaries!) | `Taken together, these findings establish [principle] and provide practical guidance for [field].` |

### Discussion Role-Boundary Checklist (`R19`)
- **Never copy-paste Results or Abstract sentences verbatim** (`sim < 0.85` vs Results, `< 0.78` vs Abstract).
- **Never dump raw `±` tables (`>=6` `±` values)** or **Methods hyperparameters** (`Adam`, `learning rate`, `PyTorch`) inside Discussion.
- **Always include explicit Limitations + concrete future steps** (unless a dedicated `Limitations` section exists).
- **Never repeat a concluding mini-summary at the end of Discussion** when a separate `Conclusion` section follows.

---

## 6. Conclusion & Key Points — Standardized Sentence-by-Sentence Blueprint (~95–150 Words; Zero Metric Laundry List)

Conclusion synthesizes the **durable conceptual take-home lesson** for the field in **1 crisp paragraph (4–5 sentences; ~95–150 words; max 260 w)** — distinct in wording from Abstract Move 5 and Discussion D1, with **zero `(Fig. X)`/`(Table X)` callouts**, **zero new citations**, and **zero raw decimal laundry lists** (`corpus Discussion↔Conclusion overlap = 3.6%`).

| Sentence Slot | Functional Role | Target Length | Must Include / Distinct From Abstract & Results | Corpus-Backed Templates |
|---|---|---:|---|---|
| **C1 — High-Level Contribution** | Restate what was established at conceptual altitude | 16–24 w | Fresh phrasing (do **not** paste Abstract S3 or Intro P_final S1 verbatim) | `In this study, we established [framework/resource] integrating [A] and [B] for [objective].` |
| **C2 — Primary Qualitative Advance** | Summarize where and how the approach succeeded without re-tabulating decimals | 18–26 w | Qualitative scope & contrast (**avoid** listing `>=5` decimal/percent metrics) | `Under a unified evaluation protocol, this strategy improved [outcome] over [baselines], with the clearest gains in [regime].` |
| **C3 — Core Methodological / Biological Principle** | Distill the single most generalizable insight from ablations or mechanisms | 18–26 w | Elevated from specific benchmark numbers to a transferable principle | `Notably, [key mechanistic/ablation insight], demonstrating that [generalizable principle].` |
| **C4 — Governing Boundary Condition** | State the essential scope limit honestly before deployment | 18–26 w | Connects directly to Discussion Limitations without re-enumerating every caveat | `Because performance remains sensitive to [boundary condition], [prospective validation / applicability assessment] remains essential prior to [deployment].` |
| **C5 — Durable Field Utility** | Close calmly on practical/scientific reusability (zero hype) | 15–22 w | Distinct wording from Abstract S8 (`Taken together, ...`) | `Taken together, this framework provides a reproducible foundation for [broader field task].` |

### Key Points (Journal Highlight Bullets, e.g., 3–5 items for *Briefings in Bioinformatics*)
- 30–50 words per bullet, zero em-dashes, one cohesive sentence per bullet, covering: (1) core methodological design, (2) main internal benchmark gain, (3) key ablation/mechanistic insight, (4) external/prospective validation & applicability domain.

### Conclusion Role-Boundary Checklist (`R19`)
- **Zero `(Fig. X)`/`(Table X)` callouts** (`R19` HARD FAIL).
- **Zero raw metric laundry lists** (`>=8` decimal/percent metrics = `R19` HARD FAIL; `5–7` = `MED`).
- **Zero new citations** and **zero verbatim copy-paste** from Abstract, Introduction, Results, or Discussion.

---

## 7. Figure Legends — Standardized 4-Slot Blueprint *(267-Paper Benchmark: Mean 19.5 w/sent; 0% `we/our`)*

A Figure Legend must let a reader **decode every panel, visual encoding, sample size, and statistical test completely independently of the main text** — with **0% first-person `we/our/us`**, **0% Discussion interpretation**, and **0% Methods training-recipe dumps**.

| Legend Slot | Functional Role | Voice & Tense | Must Include / Distinct From Body | Corpus-Backed Templates |
|---|---|---|---|---|
| **F1 — Concise Bold Title** | Name the figure's overall subject or primary visual comparison in one nominal line | **Nominal phrase** (8–18 w; zero `we/our`) | Journal punctuation (`Fig. 1 \| ...` for *Nature* family; `Figure 1.` for *PNAS*/general); never paste a multi-clause Discussion claim | `Fig. 1 \| Architecture of [Model] and cross-species predictive performance.` |
| **F2 — Sequential Panel Keys (`a, b, ...` / `(A), (B), ...`)** | Describe what each panel displays, its axes, colors, lines, and symbols | **Present tense** for encodings; **past tense** only for a sampling step | Strict match to journal panel labeling; compact semicolons for color/symbol legends (`red, FDA; blue, EMA`); **zero** `we/our` | `a, Schematic of [pipeline]. b, Test R² across [K] scaffold folds. Colored points represent [groups]; dashed horizontal lines indicate [baseline].` |
| **F3 — Sample Sizes, Error Bars & Statistical Definitions** | Satisfy *Nature*-portfolio Reporting Summary completeness in 1–2 crisp sentences | **Present tense** (impersonal) | Exact `n` (biological vs technical replicates), exact boxplot/error-bar/ribbon definitions, exact statistical test & two-sided/adjusted *P* convention | `Center lines, box limits, whiskers, and points represent median, quartiles, 1.5× IQR, and outliers, respectively (n = 5 folds). Statistical significance was assessed using two-sided Wilcoxon signed-rank tests (*P < 0.05; **P < 0.01).` |
| **F4 — Abbreviations & Source Data Close** | Define panel-only acronyms and link Source Data cleanly | **Telegraphic key** | Define every non-standard acronym used in the figure; close with `Source data are provided as a Source data file.` when required | `Abbreviations: AD, applicability domain; IQR, interquartile range. Source data are provided as a Source data file.` |

### Figure Legend Role-Boundary Checklist (`R19`)
- **0% first-person (`we/our/us`)** (`R19` HARD FAIL — Core 5-Prof `95.8%` zero first-person).
- **Zero Discussion overflow** (`One possible explanation...`, `These findings suggest...`, `Taken together...`, `Future work...` → `R19` HARD FAIL; move interpretation to Results/Discussion).
- **Zero Methods hyperparameter dumps** (`Adam optimizer`, `learning rate`, `batch size`, `PyTorch`) and **zero verbatim copy-paste from Discussion**.

---

## 8. Table Captions — Standardized 3-Slot Blueprint *(159-Paper Benchmark: Title 8–16 w; 0.0% `we/our`)*

A Table Caption provides a **terse nominal title** plus **compact, strictly factual footnotes** so every column, unit, boldface convention, and missing-value marker is immediately unambiguous (**0.0% `we/our` across 159 corpus papers**; total length `< 110 words`).

| Caption Slot | Functional Role | Target Length & Voice | Must Include / Distinct From Body | Corpus-Backed Templates |
|---|---|---|---|---|
| **T1 — Terse Nominal Title** | Identify exactly what metric/comparison and cohort the table tabulates | 8–16 w; **nominal phrase** (0% `we/our`) | Exact scope/split/dataset; journal header syntax (`Table 1 \| ...` or `Table 1. ...`) | `Table 1 \| Benchmark performance of candidate evaluators on the held-out scaffold test split.` |
| **T2 — Column & Highlighting Key (Optional)** | Explain bold/underline conventions, units, and metric formats | 1–2 crisp sents (present tense) | Define `mean ± SD`, best/second-best styling, arrows (`↑`/`↓`), and exact `n` | `Values denote mean ± SD across five independent folds (n = 888 compounds). Bold and underlined entries indicate best and second-best scores per column, respectively.` |
| **T3 — Compact Footnotes Only** | Define abbreviations, dashes (`—`), and footnote superscripts (`a, b`) | Short factual list (`< 110 w` total caption) | Strictly definitions & missing-data notes — **relocate** any interpretive commentary or sensitivity discussion into Results/Discussion | `aExcluded due to missing assay metadata. –, not applicable. Abbreviations: AUROC, area under the receiver operating characteristic curve; RMSE, root-mean-square error.` |

### Table Caption Role-Boundary Checklist (`R19`)
- **0% first-person (`we/our/us`)** (`R19` HARD FAIL — `0/159 = 0.0%` in corpus).
- **Zero Discussion/interpretive overflow** (`R19` HARD FAIL) and **zero >110-word footnote bloat** (`MED`).
- **Zero verbatim copy-paste from Results or Discussion**.

---

## 9. 1-Page Prose Cover Letter (No Numbered Lists)

Editors skim Cover Letters in 30–45 seconds. Fit cleanly on **1 single US Letter / A4 page** using **4 cohesive prose paragraphs** (~300–350 words total body; **zero numbered or bulleted lists `1. 2. 3.`**, **zero em-dashes**):

1. **Paragraph 1 — Submission Metadata (1 sentence, ~45–55 w)**: Manuscript title, full author list, article type (e.g., *Problem Solving Protocol* / *Original Research*), and journal name (`Dear Editor-in-Chief,` — verify singular vs plural for the target journal!).
2. **Paragraph 2 — Problem, Approach & Headline Result (3 sentences, ~95–110 w)**: 1 sentence on why the problem remains unsolved → `In this study, we developed...` → 1 sentence with dataset scale and primary benchmark improvement.
3. **Paragraph 3 — Key Methodological Insight, Validation & Journal Fit (3 sentences, ~95–110 w)**: `Notably, [counterintuitive/ablation finding]...` → external/prospective validation + practical caveat → `Taken together, this reproducible protocol offers practical guidance for [journal readership/scope].`
4. **Paragraph 4 — Standard Declarations & Closing (5–6 short sentences, ~85–100 w)**: Originality & exclusivity; all authors' approval; ethics / animal or human compliance; conflict of interest; data & code availability (noting any proprietary restriction transparently); generative AI editing disclosure if applicable; `Thank you for your time and consideration.`
5. **Signature Block**: `Sincerely,` followed by corresponding author(s). For dual co-corresponding authors, use a **2-column borderless table** (`9.5 pt` bold name + `8.5 pt` affiliation/contact, generous center gutter) so the entire letter fits effortlessly on **Page 1** with zero orphan line wraps.
