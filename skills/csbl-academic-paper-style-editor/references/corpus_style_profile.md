# Empirical Reference-Corpus Style Profile (v3.0 — 377-Paper Balanced 5-Professor + Tier-1 Corpus)

This style profile is grounded in quantitative and discourse-level analysis of **377 full-text parsed high-impact scientific papers** (**98,235 cleaned sentences** across **287 Research articles** [72,699 sentences / 1,793,843 words] + **90 Reviews** [25,536 sentences]; **309 lossless Europe PMC JATS XMLs** + **65 MinerU 4.2.2** + **3 born-digital PNAS**; **245 Tier-1** + **132 Tier-2** venues):

- **Core 5-Professor Lineage (`core_5prof`, 158 papers — always prioritized first by `exemplar_loader.py`):** **Sang Yup Lee (KAIST, 145)**, **Hyun Uk Kim (KAIST, 31)**, **Kyeong Rok Choi (KAIST, 6)**, **Dongsoo Yang (Korea Univ./KAIST, 6)**, and **Jae Yong Ryu (Soongsil Univ./KAIST, 5)** across *Nature*, *Nature Biotechnology*, *Nature Chemical Biology*, *Nature Communications*, *PNAS* (incl. *DeepDDI*, *DeepEC*, *DeepTFactor*, *Paxlovid DDI*), *Genome Biology*, *Nucleic Acids Research*, *Molecular Systems Biology*, *Molecular Cell*, *JACS*, *Advanced Science*, *Briefings in Bioinformatics*, and *Metabolic Engineering*.
- **Aligned Tier-1/2 Track-Balancing Cohort (`aligned_tier1`, 219 lossless OA JATS XML papers):** Close systems-biology collaborators (**Bernhard Palsson**, **Jens Nielsen**) and high-impact OA venues (*Nature Communications* [115 total], *Nucleic Acids Research* [52], *Molecular Systems Biology* [27], *PNAS* [20], *Genome Biology* [14], *CSBJ* [13], *Briefings in Bioinformatics* [11]) added specifically to eliminate track and section imbalance in `ML_AI`, `Metabolic_Modeling`, `Review`, `abstract`, `conclusion`, `figure_legends`, and `table_captions`.
- **Bundled Empirical Profile (Works Out-of-the-Box):** All quantitative benchmarks, moves, verb lexicons, and translation rules are bundled directly inside `references/*.md` (no external files required).
- **Optional Local Full-Text Corpus Path (`.env`):** Set `CSBL_PAPER_CORPUS_DIR=/path/to/local_corpus` in `.env` to activate the **2,188-exemplar balanced local `exemplar_bank/`** via `scripts/exemplar_loader.py` (default `k = 8` distinct papers/section, Core-5-Prof ranked first). Expand or rebuild any local corpus cleanly via `scripts/expand_corpus_oa.py`.

---

## 1. Balanced Exemplar Bank Coverage (Zero Track / Section Imbalance)

Every track and section was expanded from the prior 111-paper imbalanced baseline (`ML_AI` = 7 papers, `conclusion` = 1, `table_captions` = 3, `Review discussion` = 3) to balanced pools capped at **80 diverse OCR-free exemplars per section** (max 2–3 per paper, round-robin paper diversity, Core-5-Prof ranked first):

| Genre Track | Total Papers (`Core 5-Prof`) | `abstract` | `introduction` | `results` | `discussion` | `conclusion` | `methods` | `figure_legends` | `table_captions` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`ML_AI`** | **90** (`10`) | **80** *(80p)* | **80** *(80p)* | **80** *(80p)* | **80** *(70p)* | **61** *(55p)* | **80** *(69p)* | **80** *(80p)* | **78** *(51p)* |
| **`Metabolic_Modeling`** | **90** (`21`) | **80** *(80p)* | **80** *(80p)* | **80** *(80p)* | **80** *(79p)* | **75** *(57p)* | **80** *(80p)* | **80** *(80p)* | **80** *(65p)* |
| **`Metabolic_Engineering`** | **107** (`107`) | **80** *(80p)* | **80** *(80p)* | **80** *(80p)* | **80** *(72p)* | **56** *(44p)* | **80** *(80p)* | **80** *(80p)* | **63** *(43p)* |
| **`Review`** *(separate track)* | **90** (`20`) | **80** *(80p)* | **80** *(80p)* | 20 *(thematic)* | **80** *(80p)* | **80** *(72p)* | 33 *(survey)* | **80** *(80p)* | **80** *(64p)* |

*(Counts in parentheses denote unique papers contributing to each section pool, e.g., `80p` = 80 distinct papers.)*

---

## 2. Quantitative Section-by-Section Benchmarks (All 8 Granular Sections, Research Corpus)

Benchmarks below show the **Core 5-Professor Lineage (138 Research papers)** alongside the **Full Balanced Research Corpus (287 Research papers, 72,699 sentences)**. Target ranges preserve the crisp, zero-em-dash Sang Yup Lee / KAIST lineage voice:

| Section | Sentences (`Core` / `Full`) | Median / Mean Length (`Core` / `Full`) | Target Range (Revised MS) | Em-dash / 1k w (`Core` / `Full`) | Semicolon / 1k w (`Core`) | First-Person `we/our` (`Core` / `Full`) | Passive Voice (`Core` / `Full`) | Parenthetical `(Fig./Table)` : Subject `Fig. X shows` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Abstract** | 978 / 2,161 | 23.0/23.8 · 22.0/23.4 w | **18–25 w** (max ≤36 w) | **0.09** / 0.14 | **0.56** | 15.6% / 24.9% | 32.7% / 26.9% | — |
| **Introduction** | 5,311 / 9,115 | 24.0/25.6 · 24.0/25.8 w | **21–27 w** (max ≤45 w) | **0.04** / 0.20 | <2.0 *(prose)* | 8.6% / 12.4% *(final para)* | 44.4% / 38.8% | **409:1 (99.8%)** / 485:3 |
| **Results** | 10,935 / 27,521 | 24.0/26.0 · 24.0/26.2 w | **20–26 w** (max ≤45 w) | **0.07** / 0.16 | **3.22** | 10.5% / 19.0% *(strategic)* | 43.4% / 37.4% | **2,115:7 (99.7%)** / 5,245:66 |
| **Discussion** | 2,823 / 6,858 | 24.0/25.6 · 25.0/26.3 w | **22–27 w** (max ≤45 w) | **0.06** / 0.26 | **1.76** | 14.8% / 24.2% | 35.1% / 31.9% | **213:1 (99.5%)** / 476:4 |
| **Conclusion** | 503 / 1,124 | 25.0/26.1 · 25.0/26.5 w | **20–26 w** (max ≤40 w) | **0.08** / 0.23 | **1.37** | 21.9% / 29.0% | 29.6% / 27.1% | **6:0 (100%)** / 20:0 |
| **Materials & Methods** | 6,515 / 17,573 | 20.0/22.7 · 21.0/23.0 w | **17–24 w** (max ≤40 w) | **0.01** / 0.15 | <4.5 *(lists/stats)* | **2.5%** *(target <2%)* | **76.7%** / 69.0% | **144:0 (100%)** / 414:3 |
| **Figure Legends** | 3,260 / 8,005 | 16.0/19.0 · 17.0/21.2 w | **15–22 w** (max ≤38 w) | **0.53** *(0 prose)* | 12–23 *(legend keys)* | **0.2%** *(target 0%)* | 33.5% / 36.3% | **20:0 (100%)** / 51:0 |
| **Table Captions** | 123 / 342 | 11.0/12.3 · 11.0/13.0 w | **9–16 w** *(title phrase)* | **0.00** / 0.00 | **2–3** *(footnotes)* | **0.0%** / 0.0% | **11.4%** / 9.4% | — |

---

## 3. Genre-Track Stratification (`ML_AI` vs `Metabolic_Modeling` vs `Metabolic_Engineering` vs `Review`)

Across all 377 balanced papers, computational/ML manuscripts remain systematically more active and concise in Abstract/Discussion than wet-lab metabolic engineering papers, while Methods, Figure Legends, and Table Captions share universal discipline across every track. Always route the manuscript to its matching track in `exemplar_bank/`:

| Section | `ML_AI` (90 papers: Mean / `we`% / Pass%) | `Metabolic_Modeling` (90 papers: Mean / `we`% / Pass%) | `Metabolic_Engineering` (107 Core papers: Mean / `we`% / Pass%) | `Review` (90 papers: Mean / `we`% / Pass%) |
|---|---|---|---|---|
| **Abstract** | **22.8 w** · `we` **30.6%** · Pass **18.1%** | **23.4 w** · `we` **28.6%** · Pass **29.2%** | **23.9 w** · `we` **15.7%** · Pass **33.1%** | **23.7 w** · `we` **28.2%** · Pass **17.9%** |
| **Introduction** | **25.9 w** · `we` **17.4%** · Pass **28.4%** | **26.6 w** · `we` **15.5%** · Pass **37.1%** | **25.4 w** · `we` **8.3%** · Pass **44.8%** | **26.1 w** · `we` **9.6%** · Pass **33.1%** |
| **Results** | **26.4 w** · `we` **24.9%** · Pass **32.2%** | **26.1 w** · `we` **19.7%** · Pass **38.3%** | **26.0 w** · `we` **11.1%** · Pass **43.0%** | — *(thematic body)* |
| **Discussion / Body** | **26.1 w** · `we` **35.0%** · Pass **23.8%** | **27.3 w** · `we` **23.7%** · Pass **36.1%** | **25.4 w** · `we` **13.6%** · Pass **35.6%** | **25.0 w** · `we` **4.3%** · Pass **35.6%** |
| **Conclusion** | **27.1 w** · `we` **45.0%** · Pass **18.8%** | **26.7 w** · `we` **25.6%** · Pass **32.6%** | **26.0 w** · `we` **21.5%** · Pass **27.1%** | **25.2 w** · `we` **13.4%** · Pass **24.7%** |
| **Methods** | **23.1 w (med 21w)** · Pass **60.9%** | **23.4 w (med 21w)** · Pass **71.4%** | **22.3 w (med 20w)** · `we` **1.8%** · Pass **77.2%** | — |
| **Figure Legends** | **23.6 w (med 18w)** · `we` **2.6%** · Pass **37.6%** | **20.8 w (med 18w)** · `we` **2.3%** · Pass **38.2%** | **18.8 w (med 16w)** · `we` **0.2%** · Pass **32.8%** | **22.3 w (med 18w)** · `we` **1.1%** |
| **Table Captions** | **12.9 w (med 10w)** · `we` **0.0%** | **13.6 w (med 11w)** · `we` **0.0%** | **12.2 w (med 10w)** · `we` **0.0%** | **13.4 w (med 12w)** · `we` **2.1%** |

**Key Routing Takeaway:** For ML/AI and computational benchmarking papers, draw exemplars from **`ML_AI` + `Metabolic_Modeling`** (`Hybrid_ML_GEM` splits quotas cleanly across tracks while keeping Core-5-Prof papers ranked first), while keeping **Methods** universally crisp and past-passive (`~18–22 w`, `we` < 2%, passive ~75–77%), **Figure Legends** concise (`med 16–18 w`, `we` ≈ 0%), and **Table Captions** terse nominal titles (`med 10–11 w`, `we` = 0%).

---

## 4. Six Defining Signatures of This Writing Style

1. **Zero Em-Dashes (`—`) in Author Prose**
   - Em-dashes occur at only **0.01–0.09 per 1,000 words** across all 6 Core-5-Prof body sections (27,065 sentences).
   - Paired em-dash asides (`X—which does Y—leads to Z`) are the #1 marker of AI-edited prose. Replace them with commas, clean parentheses, relative clauses, or two shorter sentences.
   - Retain **en-dashes (`–`)** solely for numeric ranges (`3–9`, `1975–2022`) and established compound modifiers (`drug–drug`, `sequence–function`, `training–validation`).

2. **Crisp Sentence Rhythm (16–26 Words Median; Break >40-Word Chains)**
   - Keep procedural Methods sentences to **one operation per sentence** (median 20–21 words), Results sentences to **one quantitative claim or comparison per sentence** (median 24 words), Figure legend sentences **concise and descriptive** (median 16–18 words), and Table titles **terse noun phrases** (median 10–11 words).

3. **Context-Specific Punctuation Discipline**
   - **Body prose (Abstract/Intro/Results/Discussion/Conclusion)**: Semicolons appear almost exclusively inside parenthetical lists (`(rat, n = 913; mouse, n = 276)`) — never to splice independent sentences (`; however,`). Colons introduce explicit lists or formal definitions only — never `Clause A: because Clause B`.
   - **Figure Legends**: Semicolons ARE standard (12–23/1k) specifically for **color/abbreviation/statistical legend keys** (`red, FDA only; blue, EMA only; n = 3; error bars, s.d.`).

4. **Section-Specific Voice Discipline**
   - **Methods**: Impersonal **past passive** (`was retrieved`, `were filtered`, `was performed`, `were calculated`; `we` < 2% in Core-5-Prof), switching to **present tense** only for mathematical definitions or invariant equations.
   - **Figure Legends & Table Captions**: **0% first-person `we/our`**; present tense for what panels depict (`Boxplots illustrate...`, `Error bars represent...`) and past tense only for specific experimental actions performed (`sequences were subsampled...`).
   - **Results**: Strategic active `we` (~10–20%) to motivate each analytical step (`To examine..., we...`, `Next, we...`), paired with clean past-tense reporting verbs (`showed`, `achieved`, `exhibited`, `yielded`, `decreased`).
   - **Abstract / Intro Closing / Discussion / Conclusion**: Confident, direct `In this study, we...` / `Here, we...` framing paired with understated interpretive hedging (`These results suggest that...`, `may be attributed to...`, `remains to be investigated`).

5. **Parenthetical Figure/Table Anchoring (99.7% of Core-5-Prof Callouts; 98.9% Overall)**
   - Put scientific findings in the grammatical subject and anchor visual evidence parenthetically:
     - **Preferred**: `The one-hot SVM achieved the highest MCC (0.8660; Table 1).`
     - **Avoid**: `Table 1 shows that the one-hot SVM achieved...` (<0.3% of Core-5-Prof callouts).

6. **Zero Inanimate Possessives (`'s`) & Full Formal English Under Word Limits**
   - Restrict `'s` strictly to named eponyms (`Student's t-test`, `Young's modulus`, `Dulbecco's`) and `manufacturer's`.
   - Always rewrite inanimate `'s` (`A compound's profile`, `each endpoint's space`) as formal `of`-phrases (`The profile of a compound`, `the space of each endpoint`), never trade grammatical completeness (`~15%`, prose `>3,000`, dropped articles) to hit a journal word budget, replace NLP-alien `auxiliary corpora` with `auxiliary datasets`, and omit pedantic Introduction meta-definitions (`R18`).

---

## 5. Clean-English Guard & Expanding / Rebalancing Your Local Corpus

- **Never imitate L2 slips:** Target **clean, publication-grade English** following the corpus's rhetorical moves, sentence rhythm, voice ratios, and verb repertoire.
- **One-Command Open-Access Balanced Corpus Expansion (`scripts/expand_corpus_oa.py`):**
  ```bash
  python3 <skill_dir>/scripts/expand_corpus_oa.py \
      --corpus-dir "$CSBL_PAPER_CORPUS_DIR" --target-per-track 90 --max-exemplars 80
  ```
- **Custom Local PDF/Markdown Profiling (`scripts/extract_corpus_style.py`):**
  ```bash
  python3 <skill_dir>/scripts/extract_corpus_style.py /path/to/your_reference_papers_dir
  ```
