# CSBL style 교정 — Scientific Title & Abstract Crafting Guide (Domestic · International · Empirical 377-Paper Synthesis)

Use this guide whenever **drafting, translating (KO→EN), auditing, or proposing revisions** for a manuscript's **Title** and **Abstract** under `csbl-style-editor` (**CSBL style 교정**).

Rather than polishing a title in isolation, CSBL style combines three evidence layers:
1. **Live Similar-Paper Benchmarking** (`scripts/benchmark_title_abstract.py`): survey 15–30 real peer-reviewed papers on the same topic and (when known) in the target journal via OpenAlex + Europe PMC before proposing titles or restructuring the abstract.
2. **Empirical 377-Paper CSBL Corpus Norms**: quantitative title & abstract patterns distilled across 377 high-impact papers (`ML_AI`, `Metabolic_Modeling`, `Metabolic_Engineering`, `Review`).
3. **Authoritative International & Domestic (Korean) Editorial Standards**: *Nature* Portfolio, *Science*, *Cell Press*, *PNAS*, *NAR*, *Briefings in Bioinformatics*, ICMJE/EQUATOR, scientometric citation studies (Letchford et al. 2015; Jamali & Nikzad 2011; Paiva et al. 2012), and Korean editorial/translation guides (KCSE, KAMJE, Wordvice/Editage/Enago Korea).

---

## 1. Empirical Title Benchmarks from the 377-Paper CSBL Corpus

Measured directly across all **377 published papers** (`158 Core 5-Professor lineage` + `219 aligned Tier-1/2 papers`):

| Cohort / Genre Track | Papers | Words (Median / Mean / P90) | Chars (Median / Mean / P90) | Colon (`:`) Share | Dominant Title Structures | `"Novel"` Rate | `"A study on/of"` |
|---|---:|---:|---:|---:|---|---:|---:|
| **All 377 Papers** | 377 | **12.0** / 11.7 / 16 | **92** / 94 / 131 | 20.7% | Descriptive nominal (61.5%), Tool/short colon (11.7%), Gerund (10.3%), Compound colon (8.8%), Declarative (7.2%) | **0.8%** | **0.5%** |
| **Core 5-Prof Lineage** | 158 | **12.0** / 12.0 / 17 | **97** / 99 / 133 | 9.5% | **Descriptive nominal (79.1%)**, Declarative (5.7%), Gerund (5.1%), Colon (9.5%) | **1.3%** | **0.6%** |
| **`ML_AI`** | 90 | **11.0** / 11.6 / 15 | **90** / 92 / 125 | **36.7%** | Descriptive nominal (46.7%), **`ToolName: Subtitle` (32.2%)**, Gerund (8.9%), Declarative (7.8%) | **0.0%** | 1.1% |
| **`Metabolic_Modeling`** | 90 | **13.0** / 13.3 / 20 | **100** / 106 / 149 | 11.1% | Descriptive nominal (58.9%), **Declarative (15.6%)**, Gerund (14.4%), Colon (11.1%) | 1.1% | **0.0%** |
| **`Metabolic_Engineering`** | 107 | **12.0** / 12.0 / 16 | **97** / 100 / 133 | 8.4% | **Descriptive nominal (81.3%)**, Compound/tool colon (8.4%), Declarative (4.7%), Em-dash **0.0%** | 1.9% | 0.9% |
| **`Review`** | 90 | **10.0** / 10.0 / 14 | **80** / 80 / 111 | **28.9%** | Descriptive nominal (55.6%), **Compound colon (20.0%)**, Gerund (14.4%), Tool colon (7.8%) | **0.0%** | **0.0%** |

### Verified High-Impact Exemplar Titles by Track
- **`ML_AI` (Tool + Subtitle)**: `DeepTFactor: A deep learning-based tool for the prediction of transcription factors` (*PNAS*, 11w, 83c)
- **`ML_AI` (Crisp Descriptive)**: `Functional annotation of enzyme-encoding genes using deep learning with transformer layers` (*Nat. Commun.*, 11w, 90c)
- **`ML_AI` (Declarative)**: `Deep learning enables high-quality and high-throughput prediction of enzyme commission numbers` (*PNAS*, 11w, 94c)
- **`ML_AI` (Compact Application)**: `Computational prediction of interactions between Paxlovid and prescription drugs` (*PNAS*, 9w, 80c)
- **`Metabolic_Modeling` (Declarative)**: `Genome-scale knockout simulation and clustering analysis of drug-resistant breast cancer cells reveal drug sensitization targets` (*PNAS*, 15w, 128c)
- **`Metabolic_Modeling` (Resource/Database)**: `MIBiG 4.0: advancing biosynthetic gene cluster curation through global collaboration` (*NAR*, 10w, 84c)
- **`Metabolic_Engineering` (Nominal Signature)**: `Metabolic engineering of Escherichia coli for the biosynthesis of nylon 6 and nylon 6,6 monomers` (*PNAS*, 15w, 96c)
- **`Review` (Compact / Compound)**: `Artificial intelligence for natural product drug discovery` (*Nat. Rev. Drug Discov.*, 7w, 58c) / `Beyond petrochemicals: challenges and opportunities in industrial-scale biomanufacturing` (*Nat. Commun.*, 8w, 88c)

---

## 2. International Journal & Scientometric Title Standards

### A. Target-Journal Hard Limits & House Style
Always check the target journal's exact author instructions (and verify live against recent published titles in that journal via `benchmark_title_abstract.py --journal "<Venue>"`):

| Journal / Publisher | Length Cap | Preferred Style | Punctuation / Formatting Rules |
|---|---|---|---|
| ***Nature*** | **≤ 75 chars** (incl. spaces) | Crisp descriptive or declarative | **No punctuation/colons**, no obscure abbreviations, Sentence case |
| ***Nature Communications*** | **≤ 15 words** | Crisp descriptive nominal | Avoid punctuation, active verbs, and technical acronyms; Sentence case |
| ***Nature Biotechnology*** | **≤ 90 chars** (typ. ≤ 15w) | Concise descriptive / method | Avoid jargon & obscure acronyms; Sentence case |
| ***Science*** (AAAS) | **≤ 96 chars** (incl. spaces) | **Declarative** favored | No puns, catchphrases, or unstandardized acronyms; Sentence case |
| ***PNAS*** | **< 135 chars** (incl. spaces) | Descriptive, broad audience | Avoid colons/punctuation, numbers, acronyms, and puns; Sentence case |
| ***Cell / Cell Systems*** | **~10–12 words** (85–145 chars) | Crisp, high-clarity advance | Avoid non-standard abbreviations; Title or Sentence case per journal |
| ***Nucleic Acids Research (NAR)*** | Concise (typ. 8–15 words) | `ToolName: Subtitle` or descriptive | Sentence case (first word + proper nouns/tool names capitalized) |
| ***Briefings in Bioinformatics*** | Concise (typ. 10–16 words) | Method/protocol or `ToolName: Subtitle` | Clear computational & biological scope; Title or Sentence case |
| ***Metabolic Engineering*** | Concise (typ. 10–16 words) | Descriptive nominal (`Metabolic engineering of...`) | Italicize species names (*Escherichia coli*); Sentence case |

### B. Empirical Scientometrics & Editorial Consensus
- **Brevity Advantage (Letchford et al., 2015, *R. Soc. Open Sci.* — ~140,000 Scopus papers)**: Shorter, information-dense titles consistently correlate with higher citation rates because readers scan, comprehend, and recall them faster. Target **10–15 words** (**≤ 120 characters**, or stricter per target journal).
- **Title Structure & Visibility (Jamali & Nikzad, 2011, *Scientometrics*; Paiva et al., 2012, *Clinics*)**:
  - **Descriptive nominal** (`Prediction of X using Y`) and **`ToolName: Subtitle`** work best for methods, software, and benchmarking papers; **Declarative** (`X enables/reveals Y`) works best when a single sharp mechanistic or empirical finding dominates.
  - **Avoid interrogative (question `?`) titles** for original research articles (only 0.5% of CSBL corpus; lower citation rate in scientometric studies).
- **4 Core Elements to Encode (without bloat)**:
  1. **Target phenomenon / outcome / task** (front-loaded for PubMed & Google Scholar SEO)
  2. **Key method / model / intervention** (specific, not generic `"novel approach"`)
  3. **Biological system / species / data scope** (when defining applicability: *in vivo*, *E. coli*, human liver, cross-species)
  4. **Study design / article role** (when required by EQUATOR: e.g., systematic review, benchmark, protocol, database)

---

## 3. Domestic (Korean) Academic Guides & KO→EN Title Pitfalls

Synthesizing guidance from **KCSE (한국과학학술지편집인협의회)**, **KAMJE (대한의학학술지편집인협의회)**, and Korean academic editing standards (**Wordvice / Editage / Enago Korea**), actively eliminate these 7 recurring Korean→English title defects:

1. **Deadwood Korean Literal Openers (`~에 관한 연구`, `~의 분석`, `~의 개발`)**:
   - ❌ `A Study on the Prediction of In Vivo Pharmacokinetics Using Deep Learning`
   - ✅ `Predicting in vivo pharmacokinetics with multi-modal deep learning` (or `Cross-species prediction of in vivo pharmacokinetics using transfer learning`)
   - Delete `A study on/of`, `An investigation of/into`, `Research on`, `A report on`, `The development of`.
2. **Unverifiable Hype & AI-Slop Modifiers (`새로운`, `혁신적인`, `최초의`)**:
   - ❌ `A Novel Innovative Deep Learning Paradigm for Revolutionizing Drug Discovery`
   - ✅ Name the concrete technical mechanism instead (`Pre-trained graph neural networks for...`, `Multi-task transfer learning for...`).
   - Ban empty filler/hype in titles: `Novel`, `New` (as filler), `First` (unless verifiable priority), `Innovative`, `Revolutionary`, `Groundbreaking`, `Cutting-edge`, `Game-changing`, `Paradigm-shifting`, `Unleashing`, `Harnessing`, `State-of-the-art`.
3. **Korean-Order Noun Stacking (명사구 연쇄, ≥ 4 consecutive nouns)**:
   - ❌ `Machine Learning Based Drug-Drug Interaction Prediction Model Performance Evaluation`
   - ✅ Unpack with prepositions (`of`, `for`, `in`, `using`) and proper hyphenated compound modifiers: `Systematic evaluation of machine learning models for drug–drug interaction prediction`.
4. **Article (`a/an/the`) & Pluralization Errors**:
   - Generic uncountable or plural concepts take **no article** (`Prediction of...`, `Genome-scale metabolic models for...`).
   - Singular countable heads (`tool`, `framework`, `atlas`, `method`, `database`) require an article after a colon or at opening (`DeepTFactor: a deep learning-based tool for...`), unless omitted by explicit journal headline style.
5. **Capitalization & Colon Inconsistency**:
   - **Sentence case** (default for *Nature*, *Nature Communications*, *PNAS*, *NAR*, *Genome Biology*, *Metabolic Engineering*): capitalize only the first word, proper nouns/tool names, acronyms, and (journal-dependent) the first word after a colon (`ToolName: a ...` vs `ToolName: A ...` — match the target journal's live published papers!).
   - **Title Case** (APA / IEEE / some Oxford/ACS journals): capitalize major words (≥4–5 letters, nouns, verbs, adjectives, adverbs, first word, first word after `:`); lowercase articles (`a, an, the`), short prepositions (`in, on, of, for, to, by, with`), and coordinating conjunctions (`and, or, but, nor`).
   - **Never** use ALL CAPS or trailing periods (`.`) at the end of a title.
6. **Obscure Acronyms & Unexpanded Abbreviations**:
   - Spell out niche acronyms in the title (e.g., write `genome-scale metabolic models` rather than bare `GEMs` unless standard in that journal's live titles). Universal scientific abbreviations (`DNA`, `RNA`, `CRISPR`, `3D`, `COVID-19`) and a newly introduced **tool name before a colon** (`DeepEC:`, `DeepTFactor:`, `MEMOTE:`) are acceptable.
7. **Inanimate Possessives (`'s`) & Em-Dashes (`—`)**:
   - ❌ `A Compound's In Vivo PK—Predicted by Deep Learning`
   - ✅ `Prediction of in vivo pharmacokinetics of small-molecule compounds using deep learning` (0 em-dashes, 0 inanimate `'s`, en-dash `–` only for ranges/compound modifiers such as `drug–drug`, `genome-scale`).

---

## 4. Similar-Paper Title & Abstract Benchmarking Protocol (Mandatory for Title/Abstract Work)

Whenever editing a full manuscript, translating a Korean draft, or specifically asked to revise/propose a Title or Abstract:

### Step 1: Run Live Similar-Paper Survey (`scripts/benchmark_title_abstract.py`)
```bash
python3 <skill_dir>/scripts/benchmark_title_abstract.py \
  --manuscript <draft.docx|md> \
  [--title "<current draft title>"] \
  [--journal "<target journal name>"] \
  --track ML_AI|Hybrid_ML_GEM|Metabolic_Modeling|Metabolic_Engineering|Review \
  --out-dir <out_dir>
```
- Queries **OpenAlex + Europe PMC** (zero API key) for **15–25 real, peer-reviewed recent similar papers** (field-similar + target-journal comparable papers).
- Computes live comparable title stats (word/char median & P90, colon vs nominal vs declarative ratios, detected journal capitalization style, high-frequency SEO keywords/bigrams) and runs deterministic Title + Title–Abstract Alignment audits.
- *(If offline / network blocked, the script marks `live_search_status: offline`, still runs full deterministic title/abstract audits against the 377-paper corpus profile, and explicitly informs the user that live similar-paper search could not be completed — never fabricate similar papers!)*

### Step 2: Audit Title–Abstract Alignment & PubMed/Scholar SEO
Check all 5 alignment gates before rewriting:
1. **Promise–Delivery Match**: Every core variable, method, species/system, and scope promised in the Title MUST be explicitly substantiated with evidence in the Abstract. Conversely, never leave the paper's headline breakthrough absent from the Title.
2. **Scope Honesty**: Never over-generalize in the Title beyond what the Abstract proves (e.g., if the Abstract only validates *in vivo* rat/mouse PK without prospective human clinical trials, do not write `"Clinical human pharmacokinetics prediction"`).
3. **Front-Loaded Search Terms**: Place high-signal domain terms in the **first 6–8 words of the Title** and **first 100 words of the Abstract** (matching high-frequency canonical terminology observed in the retrieved similar papers, including NCBI MeSH terms for biomedical manuscripts).
4. **Non-Redundant Keywords Strategy**: Choose 5–6 manuscript Keywords that **complement** (not merely copy-paste) Title words—capturing synonyms, broader field terms, and specific methodological labels.
5. **Abstract Architectural Alignment**: Match target-journal abstract format (CSBL 5-move linear arc ~180–265 words; *Nature* single summary paragraph ≤200 words; structured `Background/Methods/Results/Conclusions` if required by journal), zero citations in Abstract, every abbreviation defined at first use in Abstract, zero em-dashes, zero AI-slop diction.

### Step 3: Present 3–5 Ranked Title Proposals + Refined Abstract
In `editorial_notes.md` (and in the final user report), ALWAYS present a **Title Proposal Table** grounded in the retrieved similar papers:

| Rank | Style Archetype | Proposed Title | Words / Chars | Best Fit & Rationale (Citing Similar Papers & Rules) |
|---|---|---|---:|---|
| **1 (Recommended)** | Target-Journal Optimal | `...` | `12w / 89c` | Matches target venue median & Sentence case; front-loads key terms; 0 hype/deadwood |
| **2** | Tool/Method: Subtitle *(if named)* | `ToolName: ...` | `11w / 86c` | Aligns with 32% of `ML_AI` / *NAR* / *BiB* tool papers; maximizes recall |
| **3** | Crisp Descriptive Nominal | `...` | `12w / 92c` | Core CSBL signature (79% of Core 5-Prof papers); zero colon, high clarity |
| **4** | Declarative (Finding-First) | `...` | `13w / 94c` | Highlights main empirical/mechanistic advance (*Science* / *PNAS* / *Metabolic Modeling*) |
| **5** | Ultra-Compact High-Impact | `...` | `9w / 72c` | Fits *Nature* ≤75c / *Nat. Biotechnol.* ≤90c cap; maximizes brevity advantage |

Include a concise **Similar Published Papers Reference List** (3–6 real retrieved comparable papers with journal, year, and DOI) so the author can visually compare their proposed titles side-by-side against actual papers published in the same space.
