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

## 1. Abstract (5-Move Linear Arc; ~180–265 Words)

Keep the Abstract linear, self-contained, and scannable (8–12 sentences; mean 21–25 words/sentence; 0 em-dashes; 0 semicolons).

| Move | Role | Length | Signature Templates |
|---|---|---|---|
| **Move 1: Problem / Motivation** | Establish broad importance of the target problem or system | 1 sentence (12–22 w) | `[X] constrains/determines [Y].` / `[X] is an important [class] with broad applications in [Y].` |
| **Move 2: Specific Bottleneck** | State why current approaches fall short *(optional if merged into Move 1)* | 1 sentence | `However, current [approaches] face the challenges of [A] and [B].` / `Although [X] is well established, [Y] remains largely unexplored.` |
| **Move 3: Explicit Study Pivot** | Name the study objective and core approach clearly | 1–2 sentences | `In this study, we investigated whether [X] improves [Y] through [approach].` / `Here, we report/present a [framework] combining [A] and [B] to [goal].` |
| **Move 4: Method Steps + Key Quantitative Results** | Walk chronologically through design, primary metrics, critical control/ablation, and validation | 4–6 short sentences (18–28 w each) | `First/Initially, [N components] were [verb] using [method].` → `Subsequently, [selected subset] was integrated to [task].` → `On [dataset], [model] achieved [metric], exceeding [baseline 1] and [baseline 2].` → `Notably, [unexpected/ablation result].` → `In external validation on [dataset], [metric] decreased to [X], although [relative finding].` |
| **Move 5: Grounded Takeaway** | State methodological or practical significance without hype | 1 sentence | `These findings highlight the importance of [X] for [Y] and indicate [practical implication/caveat].` / `The [strategy] developed here will be useful for [broad application].` |

**Common Abstract Defects to Fix**
- Stacking dataset size + split design + 3 comparators + secondary species into one 60-word sentence → split into two crisp 25-word sentences.
- Using ambiguous back-references (`both comparators`, `the former`) instead of naming the exact baseline/encoder clearly.
- Exceeding page 1 together with Title + Authors + Keywords in standard journal manuscripts.

---

## 2. Introduction (4–6 Paragraph Funnel; Strict Zero-Result-Leak Rule)

The Introduction answers **why this problem matters**, **what prior work achieved and where it stops**, and **what this study sets out to do** — **never** what results were obtained.

### Standard Funnel Structure
1. **Paragraph 1 — Broad Importance & Framing**: Clinical, biological, technological, or industrial stakes of `[PROBLEM]`; contrast the dominant paradigm (`[Approach A] predicts/produces X [ref]. In contrast, [Approach B] aims to...`).
2. **Paragraph 2 — Core Bottleneck**: Identify the fundamental constraint (e.g., label scarcity, low yield, structural shift, computational cost) using short declarative sentences. Avoid inserting your own dataset counts or preprocessing choices here.
3. **Paragraph 3 — Technical Lineage & Unresolved Gap 1**: Review prior methodological strategies (`A widely used strategy for addressing [bottleneck] is...`, `Various [methods] have also been developed, including A [ref], B [ref], and C [ref]. However, these approaches have primarily focused on [X] rather than [Y].`).
4. **Paragraph 4 — Adjacent Evidence & Unresolved Gap 2** *(optional in 4–5 para Intros)*: Synthesize closely related literature motivating your specific design choice (`Evidence for [X] was reported by [Author] et al. [ref]...`). Close cleanly with a declarative gap sentence: `As a result, [specific approach] remains largely unexplored.`
5. **Paragraph 5 — Direct Prior Work in the Target Domain**: Survey prior papers targeting the same problem (`Several studies have applied [X] to [Y].`) and isolate the exact confounding or methodological gap (`However, each study evaluates [X] under a distinct [protocol]. Consequently, reported performance differences may confound [A] with [B].`).
6. **Final Paragraph (ONLY ONE) — `"Here, we..."` or `"In this study, we..."` Study Overview**:
   - **Rule**: Exactly **one** closing paragraph announces the current study. Never allow 2–4 trailing paragraphs that summarize findings, ablation winners, or external-validation conclusions.
   - **Sentence 1 (Aim + Overview Figure)**: `Here, we systematically evaluate [X] for [Y] under a unified [protocol] (Figure 1).` OR `In this study, we developed [X] to address [Y] (Figure 1).`
   - **Sentence 2 (Scope/Positioning, optional)**: `Rather than proposing [unclaimed novelty], we [core design contribution] across [N] stages.`
   - **Sentences 3–5 (Linear Stage Walkthrough)**: `First, [Stage 1].` → `Second, [Stage 2].` → `Third, [Stage 3].`
   - **Closing Sentence (Validation Goal — NO RESULTS)**: `Finally, we perform [ablation/validation] on [dataset] to examine/test whether [research question].`

### Zero-Result-Leak Checklist for Introduction
- **Remove** any mention of which candidate won the ablation (`the pair selected by ablation`), final numerical metrics (`R² = 0.379`), which candidate degraded performance (`adding X reduced accuracy`), or whether external performance dropped.
- **Move** any premature dataset preprocessing details or parameter counts to Materials and Methods.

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
