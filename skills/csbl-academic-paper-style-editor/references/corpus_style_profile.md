# Empirical Reference-Corpus Style Profile (v2.1 — 111-Paper 4-Professor Corpus)

This style profile is grounded in quantitative and discourse-level analysis of **111 full-text parsed high-impact scientific papers** authored by **Sang Yup Lee (KAIST)**, **Hyun Uk Kim (KAIST)**, **Dongsoo Yang (Korea University)**, and **Kyeong Rok Choi (KAIST)** across *Nature*, *Nature Biotechnology*, *Nature Chemical Biology*, *Nature Communications*, *PNAS* (incl. *DeepDDI*, *DeepEC*, *DeepTFactor*, *Paxlovid DDI*), *Genome Biology*, *Nucleic Acids Research*, *Molecular Systems Biology*, *Molecular Cell*, *JACS*, *Advanced Science*, *Briefings in Bioinformatics*, and *Metabolic Engineering*.

- **Bundled Empirical Profile (Works Out-of-the-Box):** All quantitative benchmarks, moves, verb lexicons, and translation rules distilled from the 111-paper corpus are bundled directly inside `references/*.md` (no external files required).
- **Optional Local Full-Text Corpus Path (`.env`):** Set `CSBL_PAPER_CORPUS_DIR=/path/to/reference_corpus` in `.env` if you maintain a local parsed `exemplar_bank/<genre_track>/<section>.json` folder.
- **Coverage:** **96 Research articles** (**17,526 cleaned sentences** across all 8 granular sections, including **356 Figure Legends / 2,313 sentences** and **51 Table Captions**) + **15 curated Reviews** (kept in a separate track).

---

## 1. Quantitative Section-by-Section Benchmarks (All 8 Granular Sections, Research Corpus)

| Section | Corpus Sentences | Median / Mean Sentence Length | Target Range (Revised MS) | Em-dashes / 1k w | Semicolons / 1k w | First-Person (`we`/`our`) | Passive Voice | Parenthetical `(Fig./Table)` : Subject `Fig. X shows` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Abstract** | 297 | 21.0 / 23.1 w | **18–25 w** (max ≤36 w) | **0.00–0.29** | **0.58** | 11–20% | 29–31% | — |
| **Introduction** | 2,530 | 24.0 / 26.9 w | **21–27 w** (max ≤45 w) | **0.04** | <2.0 *(prose)* | 7.9% *(final para)* | 30–49% | **49 : 0 (100%)** |
| **Results** | 6,272 | 25.0 / 26.5 w | **20–26 w** (max ≤45 w) | **0.11** | **2.35** | 8–12% *(strategic)* | 35–45% | **1,562 : 3 (99.8%)** |
| **Discussion** | 1,531 | 24.0 / 25.5 w | **22–27 w** (max ≤45 w) | **0.00** | **1.41** | 14–22% | 21–34% | **98 : 0 (100%)** |
| **Conclusion** | 156 | 23.5 / 24.1 w | **20–26 w** (max ≤40 w) | **0.00** | **1.33** | 13–21% | 18–28% | **4 : 0 (100%)** |
| **Materials & Methods** | 3,882 | 20.0 / 22.5 w | **17–24 w** (max ≤40 w) | **0.00** | <4.5 *(lists/stats)* | **0.0–1.9%** | **75.6%** | **78 : 0 (100%)** |
| **Figure Legends** *(NEW)* | 2,197 | 16.0 / 19.5 w | **15–22 w** (max ≤38 w) | **0.05** | 15–31 *(legend keys)* | **0.2% (target 0%)** | 33.6% | — |
| **Table Captions** *(NEW)* | 51 | 11.0 / 11.4 w | **9–16 w** *(title phrase)* | **0.00** | **0–5** *(footnotes)* | **0.0%** | **3.9%** | — |

---

## 2. Genre-Track Stratification (`ML_AI` vs `Metabolic_Modeling` vs `Metabolic_Engineering`)

Even within the same KAIST/Korea Univ. research lineage, computational/ML manuscripts differ systematically from wet-lab fermentation papers in voice and clause economy. Always route the manuscript to its matching genre track in `exemplar_bank/`:

| Section | `ML_AI` Track (Mean / `we`% / Passive%) | `Metabolic_Modeling` Track (Mean / `we`% / Passive%) | `Metabolic_Engineering` Track (Mean / `we`% / Passive%) |
|---|---|---|---|
| **Abstract** | **21.0 w** · `we` **19.6%** · Pass **16.1%** | **23–27 w** · `we` 7–15% · Pass 35–47% | **23–25 w** · `we` 6–15% · Pass 45–51% |
| **Introduction** | **26.0 w** · `we` **15.0%** · Pass **30.0%** | **27–32 w** · `we` 15–22% · Pass 40.7% | **27.4 w** · `we` 8–12% · Pass 43.7% |
| **Results** | **28.3 w** · `we` **7.2%** · Pass **49.1%** | **24.9 w** · `we` 13.0% · Pass 39.8% | **26.7 w** · `we` 10.6% · Pass 45.4% |
| **Discussion** | **25.5 w** · `we` **20.3%** · Pass **19.5%** | **25.0 w** · `we` 22.8% · Pass 37.0% | **25.7 w** · `we` 13.8% · Pass 34.4% |
| **Methods** | **25.5 w (med 20w)** · `we` **<4.9%** · Pass **71.8%** | **21–24 w** · `we` **<6.1%** · Pass **77.6%** | **20–22 w** · `we` **1.2%** · Pass **75.2%** |
| **Figure Legends** | **23.7 w (med 19w)** · `we` **0.0%** · Pass **37.4%** | **17.4 w** · `we` **0.0%** · Pass 33.3% | **19.5 w** · `we` **0.2%** · Pass 33.4% |

**Key Routing Takeaway:** For ML/AI and computational benchmarking papers, never force wet-lab fermentation passives (`is enhanced optimizing...`) or strain-production framing into the Abstract/Discussion—draw exemplars from **`ML_AI` + `Metabolic_Modeling`**, while keeping **Methods** universally crisp and past-passive (`~18–22 w`, `we` ≈ 0%, passive ~75–77%).

---

## 3. Six Defining Signatures of This Writing Style

1. **Zero Em-Dashes (`—`) in Author Prose**
   - Em-dashes occur at **0.00–0.11 per 1,000 words** across all 8 sections (virtually exclusively inside cited reference titles or table N/A cells).
   - Paired em-dash asides (`X—which does Y—leads to Z`) are the #1 marker of AI-edited prose. Replace them with commas, clean parentheses, relative clauses, or two shorter sentences.
   - Retain **en-dashes (`–`)** solely for numeric ranges (`3–9`, `1975–2022`) and established compound modifiers (`drug–drug`, `sequence–function`, `training–validation`).

2. **Crisp Sentence Rhythm (17–26 Words Mean; Break >40-Word Chains)**
   - Keep procedural Methods sentences to **one operation per sentence** (median 17–20 words), Results sentences to **one quantitative claim or comparison per sentence** (median 20–25 words), and Figure legend sentences **concise and descriptive** (median 16 words).

3. **Context-Specific Punctuation Discipline**
   - **Body prose (Abstract/Intro/Results/Discussion/Conclusion)**: Semicolons appear almost exclusively inside parenthetical lists (`(rat, n = 913; mouse, n = 276)`) — never to splice independent sentences (`; however,`). Colons introduce explicit lists or formal definitions only — never `Clause A: because Clause B`.
   - **Figure Legends**: Semicolons ARE standard (15–31/1k) specifically for **color/abbreviation/statistical legend keys** (`red, FDA only; blue, EMA only; error bars, s.d.`).

4. **Section-Specific Voice Discipline**
   - **Methods**: Impersonal **past passive** (`was retrieved`, `were filtered`, `was performed`, `were calculated`; `we` < 2%), switching to **present tense** only for mathematical definitions or invariant equations.
   - **Figure Legends & Table Captions**: **0% first-person `we/our`**; present tense for what panels depict (`Boxplots illustrate...`, `Error bars represent...`) and past tense only for specific experimental actions performed (`sequences were subsampled...`).
   - **Results**: Strategic active `we` (~8–13%) to motivate each analytical step (`To examine..., we...`, `Next, we...`), paired with clean past-tense reporting verbs (`showed`, `achieved`, `exhibited`, `yielded`, `decreased`).
   - **Abstract / Intro Closing / Discussion / Conclusion**: Confident, direct `In this study, we...` / `Here, we...` framing paired with understated interpretive hedging (`These results suggest that...`, `may be attributed to...`, `remains to be investigated`).

5. **Parenthetical Figure/Table Anchoring (99.8% of Callouts)**
   - Put scientific findings in the grammatical subject and anchor visual evidence parenthetically:
     - **Preferred**: `The one-hot SVM achieved the highest MCC (0.8660; Table 1).`
     - **Avoid**: `Table 1 shows that the one-hot SVM achieved...` (<0.2% of corpus callouts).

6. **Zero Inanimate Possessives (`'s`) & Full Formal English Under Word Limits**
   - Across 423,566 cleaned words of the reference corpus, `'s` appears at only **0.20 per 1,000 words** and is restricted almost exclusively to named eponyms (`Student's t-test`, `Young's modulus`, `Dulbecco's`) and `manufacturer's`.
   - Always rewrite inanimate `'s` (`A compound's profile`, `each endpoint's space`) as formal `of`-phrases (`The profile of a compound`, `the space of each endpoint`), and never trade grammatical completeness (`~15%`, prose `>3,000`, dropped articles) to hit a journal word budget.

---

## 4. Clean-English Guard & Custom Corpus Profiling

- **Never imitate L2 slips:** Published papers occasionally contain minor non-native article omissions (`using [SYSTEM] instrument`) or typos. Target **clean, publication-grade English** following the corpus's rhetorical moves, sentence rhythm, voice ratios, and verb repertoire.
- To build or update a custom local corpus from your own reference PDFs/Markdown/DOCX files:
  ```bash
  python3 <skill_dir>/scripts/extract_corpus_style.py /path/to/your_reference_papers_dir
  ```
  (If you use a local MinerU-parsed exemplar bank, set `CSBL_PAPER_CORPUS_DIR` in `.env`.)
