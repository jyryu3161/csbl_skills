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

## 0.5. Cross-Section Role Separation & Zero Copy-Paste Invariant (`R19`)

Every IMRaD section serves a **distinct communicative altitude and reader task**. Across **267 published Research papers** in the CSBL 377-paper corpus, near-verbatim sentence overlap (`sim >= 0.80`) between the Abstract and body sections is virtually zero (**Abstract↔Methods `0.0%`**, **Abstract↔Results `0.8%`**, **Abstract↔Discussion `1.9%`**, **Abstract↔Conclusion `2.7%`**, **Abstract↔Introduction `5.2%`**; **Intro↔Discussion `1.5%`**, **Intro↔Conclusion `2.3%`**).

**Hard Rule (`R19`, enforced deterministically by `audit_manuscript_style.py --strict` and `adversarial_95_workflow.py`)**:
- **NEVER copy-paste sentences verbatim (or near-verbatim, `sim >= 0.78` / `>= 14` contiguous identical words) from Introduction, Methods, Results, Discussion, or Conclusion into the Abstract (or recycle sentences across Intro ↔ Discussion/Conclusion).**
- Even when two sections discuss the **same core fact or number**, each section MUST re-express it at its own functional altitude:

| Section | Core Reader Question | Altitude & Granularity | Strictly Belongs Here | Strictly Forbidden Here |
|---|---|---|---|---|
| **Abstract** | *"Should I read this paper, and what is the headline story?"* | **Executive synthesis** (median 8 sentences, ~180–265 w; self-contained) | Broad stakes (1s) → gap (1s) → conceptual approach (1–2s) → synthesized headline metrics & key validation (3–4s) → field-level implication (1s) | Pasted sentences from Intro/Results/Conclusion; citations `[1]`; `(Fig. 1)`/`(Table 1)` callouts; optimizer/learning-rate/seed minutiae |
| **Introduction** | *"Why is this unsolved, where did prior work stop, and what did we design?"* | **Cited literature funnel → study blueprint** (4–6 paras; final para = 5 sents) | Cited background, fundamental bottleneck, technical lineage, exact confounding/unresolved gap, **single** final `Here, we...` design walkthrough + `(Fig. 1)` | Any current-study numerical outcomes, ablation winners, external-set drops, Methods parameter specs, >1 overview paragraph, pasted Abstract sentences |
| **Materials & Methods** | *"How can I reproduce every step exactly?"* | **Procedural protocol** (past passive, `we < 2%`) | Datasets, exclusions, splits, equations (present tense), hyperparameters, software versions, statistical tests | Result leaks, ablation winners, interpretive claims |
| **Results** | *"What exactly did each experiment/ablation show?"* | **Evidence-by-evidence quantitative report** (4-move paras) | `To [verb]..., we...` openers, exact metrics ± SD, `compared with`/`respectively`, `(Fig. X)`/`(Table X)`, negative/unfavorable controls, narrow in-scope takeaways | Broad literature review, speculative mechanisms, redundant end-of-Results summary |
| **Discussion** | *"Why did it happen, how does it compare with literature, and what are the limits?"* | **Causal interpretation & context** (5-move arc) | Opening qualitative synthesis (different wording from Abstract/Results), mechanistic explanations, non-combative literature comparison, limitations paired with concrete remedies | Re-tabulating all Results decimals verbatim, pasting Abstract sentences, pre-conclusion mini-summaries |
| **Conclusion** | *"What is the durable take-home lesson for the field?"* | **Conceptual takeaway** (~95–140 w, 4–5 sents) | High-level conceptual advance, main methodological principle, key boundary condition, forward-looking utility (`Taken together, ...`) | Re-listing ≥5 raw decimal metrics, pasting Abstract Move 5 or Intro closing paragraph verbatim |

### Concrete ❌ Cut-and-Paste vs. ✅ Role-Distinct Rewrite Example
- **❌ Pasted across sections (FAILS `R19`)**:
  - *Abstract*: `"On the scaffold-split rat benchmark, our pre-trained D-MPNN achieved an R² of 0.379 compared with 0.312 for the from-scratch baseline."`
  - *Results*: `"On the scaffold-split rat benchmark, our pre-trained D-MPNN achieved an R² of 0.379 compared with 0.312 for the from-scratch baseline (Table 2)."`
- **✅ Role-Distinct Altitude (PASSES `R19`)**:
  - *Abstract (synthesizes across experiments cleanly)*: `"Across 3,299 compounds, multi-modal pre-training improved rat pharmacokinetic prediction over from-scratch models (R² = 0.379 compared with 0.312), although performance declined under external scaffold shift."`
  - *Results (explicit experiment purpose + exact comparative table anchor)*: `"To isolate the contribution of pre-training, we compared each fine-tuned encoder with its from-scratch counterpart under identical scaffold splits (Table 2). The pre-trained D-MPNN yielded an R² of 0.379 ± 0.018 in rats, exceeding the from-scratch baseline (0.312 ± 0.021)."`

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

## 3. Materials and Methods (Reproducible Protocol Voice)

- **Voice & Tense**: Overwhelmingly **past passive** (`was retrieved`, `were filtered`, `were transformed`, `was optimized`, `were calculated`; `we` < 2%) for everything performed; **present tense** solely for standing mathematical formulations (`The operator acts on H...`, `Softmax normalization converts these scores...`).
- **One Procedural Step per Sentence**: Retrieval → filtering/exclusions → deduplication/aggregation → splitting → target transformation → architecture/pre-training → optimization → evaluation metrics → applicability-domain / statistical definitions.
- **No Result Leaks**: Never reveal which subset or hyperparameter won inside Methods (unless explicitly noting a tuned setting cross-referenced to Supplementary Methods, e.g., `(detailed in Supplementary Methods 7)`).
- **Define Every Term & Cite Every Corpus Before Results**: Define every structural/statistical metric (e.g., Bemis–Murcko scaffolds, Tanimoto coefficient $T_c$, ± SD definition) and cite every public dataset or software package at first mention in Methods.
- **No Orphan 1-Sentence Paragraphs**: Merge fragmented 1–2 sentence sub-steps into coherent thematic paragraphs of 4–7 crisp sentences (mean 18–25 words/sentence).

---

## 4. Results (4-Move Narrative Arc per Paragraph)

Across 3,700 Results sentences in the reference corpus, strong Results paragraphs follow a transparent 4-move progression:

| Move | Role | Corpus-Backed Templates |
|---|---|---|
| **Move 1: Purpose / Sequence Opener** | State *why* an experiment, comparison, or control was run before giving numbers | `We first evaluated [X] on [dataset] (Table 1).` / `To select/examine/separate/test [question], we [action] (Table X).` / `Next, we repeated [analysis] on [subset].` |
| **Move 2: Direct Quantitative Report** | Deliver primary numbers cleanly using `compared with` and `respectively` | `[Model A] achieved the highest [metric] ([val1] ± [sd1]).` / `Compared with [Baseline], [Model A] improved [metric] by [Δ1] in [Group 1] and [Δ2] in [Group 2].` / `[A], [B], and [C] achieved [metrics] of [x], [y], and [z], respectively.` |
| **Move 3: Secondary Contrast / Negative Result** | Report unexpected, unfavorable, or metric-dependent outcomes openly in standalone sentences | `However, [advantage] did not persist on [external set].` / `Notably, adding [X] reduced [metric] from [a] to [b], even though [X] was the strongest standalone [component].` / `Notably, two findings did not favor [adopted model]. First, ... Second, ...` |
| **Move 4: Understated Takeaway / Bridge** | Interpret strictly within scope (no broad speculation) and bridge to the next subsection | `These results indicate/suggest that [concise conclusion].` / `Thus, [X] accounted for [A], whereas [Y] contributed more strongly to [B].` / `[X] was therefore selected primarily for [reason].` |

### Results Placement Rules
- **Move quantitative sensitivity analyses into Results**: Any numerical analysis (e.g., boundary-clipping impact, subgroup exclusions, sensitivity correlations) belongs in Results, not buried in Limitations.
- **Delete redundant end-of-Results mini-summaries**: Do not end Results with a paragraph that repeats the section's takeaways right before Discussion opens.
- **Split >220-word overloaded paragraphs**: When a Results paragraph covers both primary cross-model rankings AND separate caveats/unfavorable findings, split into two crisp paragraphs (`Cross-model comparison` + `Unfavorable findings`).

---

## 5. Discussion & Limitations (5-Move Interpretive Arc)

Discussion interprets **what the results mean**, **why unexpected outcomes occurred**, **how they sit beside prior studies**, and **what limits their scope** — without re-tabulating every decimal already in Results.

1. **Move 1 — Opening Synthesis (Paragraph 1)**: Open directly with `In this study, we investigated whether [core question], using [key design feature] to isolate [effect].` Summarize the central qualitative pattern and any asymmetry across groups/species.
2. **Move 2 — Mechanistic / Methodological Interpretation (Paragraphs 2–3)**: Explain the most surprising or methodologically important findings using calm causal framing:
   - `Notably, neither [A] nor [B] reliably indicated [outcome].`
   - `One possible explanation for [effect] is that [mechanism/data property]...`
   - `This result cautions against interpreting [X] as [Y] and confirms that [Z] is the more reliable criterion.`
3. **Move 3 — Non-Combative Literature Context**:
   - `Comparison with previously published [domain] studies places these results in context (Supplementary Text).`
   - `On [scale], [our method] achieved slightly higher [metric] than [Author] et al. [ref]... In contrast, our model showed lower [metric] than [Author 2] et al. [ref], whose models additionally incorporate [extra input].`
   - Always close with an explicit comparability caveat when datasets/splits differ.
4. **Move 4 — Limitations & Concrete Next Steps**:
   - Open plainly: `Several methodological limitations of this study should be noted. First, ... Second, ... Third, ...` (avoid apologetic filler like `"merit consideration"`).
   - Pair each limitation with a concrete, actionable experimental or computational remedy: `These factors could be separated in future work by [specific experiment].` / `Whether [X] transfers effectively without [Y] remains to be investigated.`
   - Relocate bloated interpretive footnotes out of Table captions into Discussion so Table captions stay concise and self-contained.
5. **Delete Redundant Pre-Conclusion Mini-Summaries**: Never keep a summary paragraph at the end of Discussion right before a separate `Limitations` or `Conclusion` section.

---

## 6. Conclusion & Key Points

### Conclusion (~95–140 words; 4–5 crisp sentences; NO raw metric laundry list)
- **Sentence 1**: `In this study, we developed [artifact/framework] via [method] for [goal].`
- **Sentence 2**: Qualitative statement of primary gain and where it was clearest (`Under a unified evaluation protocol, this [approach] improved [outcome] over [baseline], with the clearest gains in [group].`).
- **Sentence 3**: Core methodological lesson (`Notably, [counterintuitive finding], demonstrating that [general principle].`).
- **Sentence 4**: Key boundary condition / caveat (`Because [limitation/drop], [prospective validation / domain assessment] remain necessary before deploying [approach] for [use case].`).
- **Sentence 5**: Grounded forward-looking close (`Taken together, this framework offers a reproducible basis for [broader task].`).

### Key Points (Journal Highlight Bullets, e.g., 3–5 numbered items for *Briefings in Bioinformatics*)
- 30–50 words per bullet, zero em-dashes, one cohesive sentence per bullet, covering: (1) core methodological design, (2) main internal benchmark gain, (3) key ablation/mechanistic insight, (4) external/prospective validation & applicability domain.

---

## 7. 1-Page Prose Cover Letter (No Numbered Lists)

Editors skim Cover Letters in 30–45 seconds. Fit cleanly on **1 single US Letter / A4 page** using **4 cohesive prose paragraphs** (~300–350 words total body; **zero numbered or bulleted lists `1. 2. 3.`**, **zero em-dashes**):

1. **Paragraph 1 — Submission Metadata (1 sentence, ~45–55 w)**: Manuscript title, full author list, article type (e.g., *Problem Solving Protocol* / *Original Research*), and journal name (`Dear Editor-in-Chief,` — verify singular vs plural for the target journal!).
2. **Paragraph 2 — Problem, Approach & Headline Result (3 sentences, ~95–110 w)**: 1 sentence on why the problem remains unsolved → `In this study, we developed...` → 1 sentence with dataset scale and primary benchmark improvement.
3. **Paragraph 3 — Key Methodological Insight, Validation & Journal Fit (3 sentences, ~95–110 w)**: `Notably, [counterintuitive/ablation finding]...` → external/prospective validation + practical caveat → `Taken together, this reproducible protocol offers practical guidance for [journal readership/scope].`
4. **Paragraph 4 — Standard Declarations & Closing (5–6 short sentences, ~85–100 w)**: Originality & exclusivity; all authors' approval; ethics / animal or human compliance; conflict of interest; data & code availability (noting any proprietary restriction transparently); generative AI editing disclosure if applicable; `Thank you for your time and consideration.`
5. **Signature Block**: `Sincerely,` followed by corresponding author(s). For dual co-corresponding authors, use a **2-column borderless table** (`9.5 pt` bold name + `8.5 pt` affiliation/contact, generous center gutter) so the entire letter fits effortlessly on **Page 1** with zero orphan line wraps.

---

## 8. Figure Legends & Table Captions *(Empirical Benchmarks: 342 Legends / 51 Captions)*

### Figure Legends (Median 16 w / Mean 19.5 w per sentence; 0% `we/our`; 0 em-dashes)
Every main Figure legend follows a clean **4-part self-contained template** matching *Nature Communications*, *Nature Biotechnology*, *PNAS*, and *Genome Biology*:

1. **Concise Bold Title Sentence (1 nominal phrase, 8–18 words, zero results claims unless journal-specific):**
   - `Fig. 1 | Architecture of [Model] and prediction performance across [task].` (*Nature* family uses `|` or `.`; *PNAS* uses `.`)
2. **Sequential Panel Descriptions (`a,` / `(A)` matching exact journal convention):**
   - Open each panel with a compact nominal label (`a, Network architecture of DeepECtransformer.`), followed by 1–3 short **present-tense** descriptive sentences (`Each data point represents...`, `Colored cells indicate...`, `Dashed lines denote...`).
   - Switch to **past tense** only when noting a specific sampling/experimental step (`Sequences were subsampled across d = 3–9.`).
3. **Explicit Visual & Statistical Definitions (Mandatory for *Nature*-portfolio Reporting Summary compliance):**
   - Always define boxplots/error bars/ribbons cleanly in one sentence:
     `Center lines, box limits, whiskers, and points represent median, upper and lower quartiles, 1.5× interquartile range, and outliers, respectively.`
     `Error bars and shaded ribbons indicate the minimum–maximum range across n = 3 independent runs.`
   - Always state exact sample sizes (`n = 10,000 sequences per condition`, `n = 888 per model`) and color/symbol keys using clean semicolons (`red, FDA only; blue, EMA only; orange, both`).
4. **Abbreviation Key & Source Data Close (No Discussion Overflow):**
   - List panel-specific abbreviations concisely (`Abbreviations: ...`) and close with `Source data are provided as a Source data file.` when applicable.
   - **Never** embed mechanistic interpretation or multi-sentence Discussion takeaways inside a Figure legend—keep legends strictly descriptive and self-contained.

### Table Captions (Median 11 w / Mean 11.4 w; 0% `we/our`; 0 em-dashes)
1. **Title Line (1 nominal phrase, 8–16 words):** `Table 1 | Classification performance of candidate viability evaluators on the held-out AAV9 test split.`
2. **Short Column/Highlighting Key (1–2 crisp sentences, optional):** Define metrics/abbreviations and bold/underline conventions (`Bold values indicate the best performance in each column.`).
3. **Strict Footnote Hygiene:** Keep table footnotes short (symbol definitions, `n`, missing-value notes). Relocate interpretive prose or sensitivity-analysis discussions out of Table footnotes into Results or Discussion.
