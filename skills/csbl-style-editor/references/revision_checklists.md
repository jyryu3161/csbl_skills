# 4-Gate Editorial Checklists & Multi-Agent Audit Protocol

Using explicit, gated checklists alongside empirical pattern tables prevents regressions where fixing sentence flow accidentally introduces factual drift, drops citations, or reintroduces AI-styled phrasing.

---

## Multi-Agent Parallel Review Protocol (Recommended for Full Manuscripts)

When editing a full research manuscript (>2,500 words), launch **3 read-only research subagents in parallel** before applying edits:

1. **Subagent 1 — Structural & IMRaD Role Auditor**
   - Audits paragraph- and sentence-level functional roles across **ALL 8 sections** (`Abstract`, `Introduction`, `Materials and Methods`, `Results`, `Discussion`, `Conclusion`, `Figure Legends`, `Table Captions`).
   - Flags: **verbatim/near-verbatim sentence copy-paste across ANY section pair (`R19`)**, Abstract citations/callouts/Methods minutiae, Introduction >1 pivot para or result leaks, Methods first-person bloat / result-ablation leaks / speculation, Results subject-position `Figure X shows...` / Methods hyperparameter dumps / Discussion overflow / redundant end-of-Results summaries, Discussion raw `±` table dumps / Methods dumps / pre-Conclusion summaries / missing limitations, Conclusion `(Fig./Table)` callouts / decimal metric laundry lists / word bloat, and Figure Legend or Table Caption first-person `we/our` / Discussion overflow / footnote bloat.
2. **Subagent 2 — Reference-Style Copyeditor**
   - Benchmarks every paragraph against [corpus_style_profile.md](./corpus_style_profile.md), [section_patterns_and_moves.md](./section_patterns_and_moves.md), and [verb_and_syntax_lexicon.md](./verb_and_syntax_lexicon.md).
   - Flags: em-dashes, clause-splicing colons/semicolons, >40-word over-nested sentences, dangling modifiers, `versus` / AI-diction violations, voice inconsistency (e.g., active `we` bloat in Methods), and Cover Letter length/bullet issues.
3. **Subagent 3 — Factual, Numerical, Citation & Supplementary Consistency Auditor**
   - Cross-checks every number, sample size, ± SD, p-value, and percentage across Abstract, main text, Tables, Figures, Legends, Supplementary Material, and Cover Letter.
   - Flags: semantic drift / overstatement (e.g., `"known drugs"` → `"known approved drugs"`, `"capped"` → `"winsorized"`), broken or out-of-order citations, symbol mismatches between text and figure panels (e.g., `H_m` vs `z_m`, raw `d_h`), and missing cross-references to Supplementary sections/tables/figures.

Reconcile all three reports before editing, resolving any tension in favor of **100% scientific and numerical fidelity** first, then **IMRaD clarity**, then **reference-corpus style**.

---

## Gate 1: Structure & IMRaD Paragraph-Role Checklist
- [ ] **Title & Similar-Paper Benchmark**: Audited via `benchmark_title_abstract.py` (`csbl title-bench`) against real comparable papers & target-journal limits (0 deadwood openers, 0 hype/AI-slop, 0 trailing periods/em-dashes, unpacked noun stacks, matching `Sentence case`/`Title Case`), with **3–5 ranked Title proposals** delivered and 100% Promise–Delivery alignment with the Abstract.
- [ ] **Cross-Section Role Separation & Zero Copy-Paste Across ALL 8 Sections (`R19`)**: **0** verbatim or near-verbatim sentences copied across ANY section pair (`Abstract ↔ Body`, `Conclusion ↔ Intro/Results/Discussion`, `Discussion ↔ Intro/Results`, `Methods ↔ Results`, `Figure Legends/Table Captions ↔ Results/Discussion`); each section expresses shared findings strictly at its own functional altitude (verified by `audit_manuscript_style.py --strict`).
- [ ] **Abstract (S1–S8)**: Standardized 8-sentence / 5-move executive synthesis (~180–265 w or journal cap), self-contained, **0 citations**, **0 `(Fig. X)`/`(Table X)` callouts**, **0 Methods minutiae**, ≥60% Title key terms front-loaded in first 100 words, fits on Page 1 with Title + Authors + Keywords.
- [ ] **Introduction (P1–P(N-1) + P_final)**: 4–6 paragraph funnel (`Topic → Cited Evidence/Contrast → Gap/Bridge`) + **strictly ONE** closing design paragraph (`Here, we...` / `In this study, we...`, ~5 sents) with **zero leaked current-study results** and **zero sentences copied from Abstract**.
- [ ] **Materials and Methods (M1–M5)**: Reproducible procedural steps in impersonal past passive (`we` < 2%, HARD FAIL >15%; present tense for equations only); all datasets, software, metrics, splits, and statistical cutoffs defined before Results; **0 result/ablation leaks** and **0 Discussion speculation**.
- [ ] **Results (4-Move Arc)**: Every paragraph opens with a purpose/sequence cue (`To examine..., we...`), anchors figures/tables parenthetically `(Table X)`/`(Fig. X)` (**0 subject-position `Figure X shows...`**), has **0 granular Methods hyperparameter dumps**, **0 Discussion/Limitations overflow**, places quantitative sensitivity analyses in Results, splits >220-word paragraphs, and omits redundant end-of-Results mini-summaries.
- [ ] **Discussion & Limitations (D1–D5)**: Opens with qualitative synthesis distinct from Abstract/Results (`In this study, we investigated...`), explains unexpected findings calmly, contextualizes literature non-combatively, pairs every limitation with a concrete future step, avoids raw `±` metric table dumps (`>=6`) and Methods dumps, and omits pre-Conclusion mini-summaries.
- [ ] **Conclusion (C1–C5)**: Concise conceptual synthesis (~95–150 words, max 260 w) closing with `Taken together, ...`, with **0 `(Fig./Table)` callouts**, **0 decimal metric laundry lists**, **0 new citations**, and **0 copied sentences**.
- [ ] **Figure Legends (F1–F4) & Table Captions (T1–T3)**: Bold nominal title + sequential panel keys (`a,` / `(A)`), **0% `we/our/us`**, explicit `n`, boxplot/error-bar, and statistical-test definitions, **0 Discussion overflow**, **0 Methods hyperparameter dumps**, Table captions concise (`<110 w`).
- [ ] **Cover Letter**: **1 single page**, **4 cohesive prose paragraphs**, **zero numbered/bulleted lists**, accurate journal editor salutation (`Editor-in-Chief` vs `Editors-in-Chief`), and all required disclosures (originality, authorship, ethics/animal, COI, data/code availability, AI disclosure if applicable).

---

## Gate 2: Reference-Corpus Writing Style Checklist
- [ ] **Em-dashes (`—`)**: **0** in author prose across Abstract, Main Body, Key Points, Table captions, Figure legends, Supplementary Material, and Cover Letter (permitted only inside cited reference titles or table N/A cells).
- [ ] **Sentence Length**: Mean sentence length **20–27 words** across sections; no unsplit >55-word multi-clause monsters.
- [ ] **Colons & Semicolons**: **0** independent-clause explanatory colons (`A: because B`); semicolons restricted to parenthetical lists, citations, or funding lines (<1.5 / 1,000 words in main body).
- [ ] **Anti-AI Diction**: **0** occurrences of `attained`, `surpassed`, `lowered`, `benchmarked`, `conferred`, `underscored`, `precluded`, `amortiz*`, `indispensable`, `albeit`, `Critically,`, `Nevertheless,`, `merit consideration`, `delve`, `tapestry`, `paramount`, `holistic`, `leveraging`.
- [ ] **Comparisons**: Use `compared with` / `and ..., respectively` instead of prose `versus` (keep hyphenated compounds such as `observed-versus-predicted`).
- [ ] **Voice**: Methods predominantly past passive (`we` < 2%); Results uses strategic `To [verb]..., we...` + past reporting verbs (`showed`, `achieved`, `yielded`, `reduced`, `decreased`); parenthetical `(Figure X)` / `(Table X)` in ≥95% of visual callouts.

---

## Gate 3: Scientific Fidelity, Citations & Cross-Document Consistency Checklist
- [ ] **Zero Lost Numbers**: Global number-set diff between original manuscript and revised manuscript confirms **0 lost experimental metrics, sample sizes, thresholds, or grant numbers**.
- [ ] **Zero Semantic Drift**: No upgraded claims, invented causal mechanisms, altered caveats, or substituted technical definitions (e.g., nearest-neighbor vs 5-nearest-neighbor, training set vs training and validation sets, human vs rodent models).
- [ ] **Sequential Citations & Real Reference Existence (`csbl ref-check`)**: Every numbered reference `[1]–[N]` (main) and `[1]–[M]` (supplementary) appears in strict first-appearance order with zero missing, duplicate, or stray `(Author, Year)` tags, AND every reference passes `csbl ref-check <manuscript>` against live Crossref/PubMed/OpenAlex/DataCite/arXiv (0 fabricated IDs, 0 author/year/title mismatches, 0 retracted papers; never accept `INCOMPLETE` exit code 2 as verified).
- [ ] **Typography & Notation**: Consistent Unicode Greek (`μ` U+03BC, not `µ` U+00B5), proper subscripts/superscripts (no raw `_` or `^` outside code/column identifiers), consistent hyphenation (`2-fold`, `3-fold`, `five-fold`), and reconciled mathematical symbols between prose and figure diagrams.
- [ ] **Supplementary Cross-References**: Every Supplementary Method, Text, Figure, and Table is explicitly cited in the main manuscript (or linked cleanly from another cited Supplementary item).

---

## Gate 4: Executable Verification & Visual QA Checklist (DOCX / Submission Packages)
- [ ] Run automated stylometric & title/abstract alignment audits:
  ```bash
  python3 <skill_dir>/scripts/benchmark_title_abstract.py --manuscript <clean_manuscript> [--journal "<Target Journal>"] --out-dir <out_dir>
  python3 <skill_dir>/scripts/audit_manuscript_style.py <clean_manuscript> [--title "<title>" --journal "<Target Journal>"] [--orig <orig_manuscript>] [--tracked <tracked_docx>]
  ```
- [ ] **Clean vs. Tracked Invariant** *(when delivering both Clean and Track Changes DOCX)*:
  - Clean DOCX: `<w:trackRevisions/>` absent, `<w:ins>` = 0, `<w:del>` = 0, review comments = 0.
  - Tracked DOCX: `<w:trackRevisions/>` enabled, full-paragraph deletions properly marked (`pPr/rPr/w:del` + `<w:del>`), original author review comments preserved if present.
  - **Accept-All Equivalence**: Programmatically accepting all revisions in Tracked DOCX reproduces the exact text of Clean DOCX (`EXACT MATCH`).
- [ ] **Visual PDF / PNG Inspection**: Convert key deliverables via LibreOffice (`soffice -env:UserInstallation=file:///tmp/lo_profile --headless --convert-to pdf ...`) and inspect rendered PNGs (`pdftoppm -png -r 105`) to verify:
  - Cover Letter = **1 page** with clean signature alignment and no orphan line wraps.
  - Page 1 of manuscript fits Title + Authors + Abstract (+ Keywords if required by template).
  - Landscape tables fit cleanly (ideally 1 page each) with no clipped text.
  - Embedded supplementary figures and captions stay together without overlapping or overflowing page margins.
