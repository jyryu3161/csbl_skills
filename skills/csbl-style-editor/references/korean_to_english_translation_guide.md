# CSBL style 교정 — Korean → English Scientific Manuscript Translation Guide

Use this guide whenever translating Korean research drafts (국문 초고, 메모, 섹션 초안, 그림 설명, 커버레터) into **publication-grade English** via **CSBL style 교정** (`csbl-style-editor`), aligned with the balanced **377-paper high-impact corpus** (bundled in `references/*.md`, plus optional `$CSBL_PAPER_CORPUS_DIR`).

---

## 1. Core Principle: Direct-to-Corpus Rendering (Zero Translationese)

**Never translate Korean syntax word-for-word** into awkward literal English (번역투) and then patch it afterward. Instead, follow a **3-step proposition-first pipeline**:
1. **Lock Terminology Glossary:** Map recurring Korean technical terms to exact field-standard English equivalents *before* translating paragraph 1 (e.g., `대사흐름분석` → `metabolic flux analysis`, `유전체 수준 대사모델` → `genome-scale metabolic model (GEM)`, `패키징 생존능` → `packaging viability`, `단일세포 섭동` → `single-cell perturbation`).
2. **Decompose Proposition + IMRaD Move:** Identify the exact scientific claim, numbers, caveats, hedge strength, and section move (`Background`, `Gap`, `Purpose opener`, `Quantitative comparison`, `Hedged interpretation`).
3. **Render Directly into Target Genre Track:** Draft directly in the cadence, voice, and verb repertoire of the matching exemplar track (`ML_AI`, `Metabolic_Modeling`, `Hybrid_ML_GEM`, `Metabolic_Engineering`, or `Review`), then run the **≥95-score Adversarial Alignment Loop** (`scripts/adversarial_95_workflow.py`) with `"source_korean"` attached so the final **Semantic-Drift Auditor** cross-checks the polished English back against the original Korean!
4. **Title & Abstract Similar-Paper Benchmarking (Korean → English Title Trap Guard):** NEVER translate Korean titles literally (`~에 관한 연구` ≠ `A study on...`; `새로운 ~ 모델 개발` ≠ `Development of a novel ... model`; unpack Korean noun stacks with `of`/`for`/`using` and hyphenated modifiers). Always consult [title_and_abstract_guide.md](./title_and_abstract_guide.md), run `scripts/benchmark_title_abstract.py` (`csbl title-bench`) on comparable English published papers, and deliver **3–5 ranked English Title proposals** aligned 100% with the translated Abstract.
5. **All-8-Section Altitude Separation (`R19` Anti-Copy-Paste Guard):** Korean drafts frequently paste identical sentences across 초록(Abstract), 서론(Introduction), 방법(Methods), 결과(Results), 토의(Discussion), 결론(Conclusion), and 그림·표 설명(Figure Legends / Table Captions). NEVER reproduce those verbatim duplicates or cross-section role leaks in English! Follow all 8 standardized blueprints in [section_patterns_and_moves.md](./section_patterns_and_moves.md): **Abstract** (S1–S8 executive synthesis; 0 citations/callouts/Methods minutiae), **Introduction** (P1–P(N-1) funnel + strictly ONE closing `Here, we...` design para; 0 leaked results), **Methods** (M1–M5 past passive, 0% `we/our`, 0 result/speculation leaks), **Results** (4-move evidence; parenthetical callouts only, 0 Methods dumps), **Discussion** (D1–D5 causal interpretation + literature + limitations/remedies; 0 raw `±` table dumps), **Conclusion** (C1–C5 conceptual synthesis ~95–150w; 0 Fig callouts/decimal lists), **Figure Legends** (F1–F4; 0% `we/our`, 0 Discussion overflow), and **Table Captions** (T1–T3; 0% `we/our`, `<110w`). Verify 0 violations via `audit_manuscript_style.py --strict`.

---

## 2. Korean Academic Clichés → High-Impact Reference-Corpus Equivalents

| Korean Draft Pattern | Avoid (Literal Translationese / AI Default) | Preferred Reference-Corpus English |
|---|---|---|
| `~에 대한 연구가 활발히 진행되고 있다` | `research on X is actively being conducted` | `X has been extensively studied [ref].` |
| `~는 매우 중요한 역할을 한다` | `plays a very important/paramount role` | `X is a major determinant of Y` / `plays a key role in Y` |
| `~의 경우, ...` *(sentence opener)* | `In the case of X, ...` *(overused)* | Promote `X` directly to grammatical subject (`For X, ...` or `X showed...`) |
| `본 연구에서는 ~을 개발/평가하였다` | `In this research, we developed...` | `In this study, we developed...` / `Here, we report/evaluate...` |
| `~하고자 하였다 / ~을 확인하기 위해` | `We tried to confirm whether...` | `To examine/determine/evaluate whether ..., we ...` |
| `~을/를 통해 ~을 확인하였다` | `Through X, we confirmed Y` | `We examined Y using X` / `Y was confirmed by X` |
| `기존 방법 대비 우수한 성능을 보였다` | `showed superior performance versus existing methods` | `outperformed existing methods` / `achieved higher [metric] than [baseline]` |
| `A는 X, B는 Y로 나타났다` | `A appeared as X, whereas B appeared as Y` | `A and B achieved [metric] of X and Y, respectively.` / `X compared with Y` |
| `그림 2a는 ~을 보여준다` | `Fig. 2a shows that ...` | `[Finding statement] (Fig. 2a).` *(99.8% parenthetical anchoring!)* |
| `~한 것으로 사료된다 / 판단된다` | `is thought/judged/considered to be` | `These results suggest/indicate that...` / `may be attributed to...` |
| `~에 기인한다 / ~때문인 것으로 보인다` | `is originated from / seems to be because of` | `may be attributed to` / `likely reflects` / `One possible explanation is that...` |
| `한편, ~` | `On the other hand, ...` *(misused for simple contrast)* | `In contrast,` / `However,` / `Meanwhile,` *(only if simultaneous)* |
| `또한, ~ / 게다가, ~` | `Also, ...` / `Besides, ...` | `Furthermore,` / `In addition,` / `Moreover,` |
| `따라서, ~ / 결과적으로, ~` | `So, ...` / `As a consequence of this, ...` | `Therefore,` / `Thus,` / `Consequently,` |
| `종합하면 / 결론적으로` | `In conclusion, ...` *(mid-Results)* / `To sum up,` | `Taken together,` / `Collectively,` |
| `주목할 만한 점은 ~이다` | `Critically, ...` / `What is noteworthy is that...` | `Notably, ...` |
| `~에도 불구하고` | `Notwithstanding ...` / `Albeit ...` | `Despite [noun], ...` / `Although [clause], ...` |
| `향후 연구가 필요하다` | `future study is indispensable / merits consideration` | `remains to be investigated` / `remains an important direction for future work` |
| `~을 수행하였다 / 진행하였다` *(Methods)* | `We conducted/proceeded with ...` | Past passive: `was performed`, `were conducted`, `were calculated` (`we` < 2%) |
| `오차 막대는 ~을 의미한다` *(Legend)* | `Error bars mean ...` | `Error bars represent/indicate ...` |

---

## 3. Section-by-Section Korean → English Rules (All 8 Parts)

1. **Abstract:** Reorganize Korean multi-clause background sentences into the 5-move linear arc (`Problem → Bottleneck → Here, we report/evaluate... → Chronological quantitative results → Grounded takeaway`). Enforce journal word ceiling immediately (e.g., 100–150 w for *Nature Machine Intelligence* / *Nature Communications*; 180–265 w for *Briefings in Bioinformatics*).
2. **Introduction:** Korean drafts frequently leak quantitative results or ablation winners in the final 1–2 Intro paragraphs. Strip all result leaks cleanly, leaving **strictly ONE** closing `"In this study, we..."` / `"Here, we..."` study-overview paragraph.
3. **Materials and Methods:** Convert Korean active/subjectless clauses (`데이터를 수집하고 전처리한 뒤 학습하였다`) into crisp, mono-clausal **past passive** steps (17–24 words/sentence, `we` < 2%, 1 operation per sentence). Use present tense only for mathematical equations/definitions.
4. **Results:** Open each analytical block with a purpose/sequence cue (`To examine..., we...`, `Next, we...`), place findings in the subject with parenthetical `(Fig. 2a)` / `(Table 1)`, and keep comparisons clean (`compared with`, `respectively`).
5. **Discussion & Limitations:** Translate Korean interpretive hedging faithfully (see Calibration Rule below). Pair every Korean-stated limitation (`본 연구의 한계점은 ...`) with a concrete experimental or computational next step.
6. **Conclusion:** Distill Korean conclusion into 4–5 crisp sentences (~95–140 words) without re-listing raw numbers; close with `Taken together, ...` or `This framework will support/enable ...`.
7. **Figure Legends & Table Captions:** Convert Korean panel sentences (`(a) 모델의 전체 구조를 보여준다.`) into compact bold titles + nominal panel labels (`a, Overall architecture of [Model].`) + present-tense descriptions + explicit `n` and error-bar definitions (`0% we`, semicolons for color/legend keys).
8. **Cover Letter:** Render Korean submission cover notes directly into **4 cohesive prose paragraphs** (~300–350 words, 0 bullet/numbered lists, 1 single page).

---

## 4. Scientific Fidelity & Hedge Calibration Rules (KO → EN)

1. **Strict Hedge Calibration (Never Overclaim During Translation):**
   - `입증하였다 / 증명하였다` → `demonstrated` / `confirmed` *(only if directly validated)*
   - `시사한다 / 나타낸다` → `suggested` / `indicated`
   - `~일 가능성이 있다 / ~일 수 있다` → `may` / `could` / `likely reflects` *(never upgrade to `demonstrated` or `caused`!)*
2. **Statistical Term Guard (`유의미한` Trap):**
   - Korean writers often write `유의미한 차이 / 향상` to mean "meaningful/substantial" even without a statistical test.
   - Translate as **`statistically significant`** **ONLY** when the Korean draft or table supplies an explicit *p*-value, confidence interval, or hypothesis test; otherwise translate as **`substantial`**, **`marked`**, or **`pronounced`** and add a brief **Translator Verification Note** asking the author to confirm!
3. **Ambiguity & Missing-Detail Notes:**
   - Never silently guess missing sample sizes (`n`), error-bar types (s.d. vs s.e.m. vs min–max), species/strain names, or exact software versions omitted in a Korean draft—insert a clean `[TODO: confirm ...]` marker or list them in a compact **Translator Verification Table** at the end of your response.
4. **Post-Translation ≥95 Loop Back-Check:**
   - When running `scripts/adversarial_95_workflow.py` on translated drafts, include `"source_korean"` in each unit of `units.json`. Phase 2's **Semantic-Drift Auditor** automatically checks the final ≥95-score English against the original Korean text to ensure 100% factual and nuance fidelity.
