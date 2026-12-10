---
name: csbl-style-editor
version: "3.3"
updated_at: "2026-12-10"
description: >-
  CSBL style 교정: scientific manuscript English editor, zero-translationese KO->EN translator,
  similar-paper Title & Abstract proposer, 1-page cover letters, and Clean+Tracked DOCX packages
  (377-paper corpus). Use for CSBL style 교정, CSBL 스타일 교정, 논문 제목·초록 교정, 논문 영어 교정, 한영 번역.
---

# CSBL style 교정 (`csbl-style-editor` — Empirical High-Impact Corpus Workflow)

Canonical name: **CSBL style 교정** (`csbl-style-editor`; replaces legacy `csbl-academic-paper-style-editor`). Invoke across Claude Code, OpenAI Codex, and Antigravity (Gemini) via natural language (`"CSBL style 교정"`, `"CSBL 스타일 교정"`, `"CSBL style"`) or directly as `/csbl-style-editor` / `$csbl-style-editor`.

Revise research manuscripts and cover letters in **any scientific domain** (bioinformatics, AI/ML, drug discovery, biology, chemistry, materials, clinical science, engineering) to match the crisp, direct, human prose of top-tier scientific journals—enforced through empirical reference-corpus patterns, 4-gate checklists, parallel subagent audits, and automated stylometric verification.

## Reference Library (Load On Demand)

- **Empirical 377-Paper Balanced Style Profile (Bundled & Portable)**: All quantitative benchmarks, discourse moves, verb lexicons, and KO→EN translation rules distilled from **377 high-impact papers** (**158 Core 5-Professor lineage** [Sang Yup Lee, Hyun Uk Kim, Kyeong Rok Choi, Dongsoo Yang, Jae Yong Ryu] + **219 aligned Tier-1/2 OA papers** balanced at 90–107 papers across all 4 tracks and 56–80 diverse exemplars across all 8 sections) are bundled directly in `references/*.md` so every user gets full out-of-the-box quality. Optionally set `CSBL_PAPER_CORPUS_DIR` in `.env` for local `exemplar_bank/` (`k = 8` distinct-paper Core-first sampling via `scripts/exemplar_loader.py`; expand anytime via `scripts/expand_corpus_oa.py`).
- **Empirical Corpus Targets (v3.0)**: [references/corpus_style_profile.md](./references/corpus_style_profile.md) — quantitative benchmarks from 377 published papers (98,235 cleaned sentences across all 8 granular sections, including 1,616 Figure Legends and 436 Table Captions) stratified by `ML_AI`, `Metabolic_Modeling`, `Metabolic_Engineering`, and `Review`.
- **Section-by-Section Discourse Patterns**: [references/section_patterns_and_moves.md](./references/section_patterns_and_moves.md) — paragraph roles, moves, and exact sentence templates for Abstract, Introduction, Materials and Methods, Results, Discussion, Limitations, Conclusion, Key Points, Figure Legends, Table Captions, and 1-page prose Cover Letters.
- **Verbs, Transitions & Anti-AI Lexicon**: [references/verb_and_syntax_lexicon.md](./references/verb_and_syntax_lexicon.md) — high-frequency reporting/method/interpretive verbs, preferred transitions, banned AI-default diction replacements, and 6 before→after syntactic rewrite patterns.
- **4-Gate Editorial Checklists & Multi-Agent Protocol**: [references/revision_checklists.md](./references/revision_checklists.md) — parallel 3-subagent audit roles and pass/fail gates for IMRaD structure, reference style, factual/numerical fidelity, and DOCX/PDF QA.
- **Granular ≥95-Score 3-Axis Adversarial Style-Alignment Loop (v2.2)**: [references/adversarial_95_loop_protocol.md](./references/adversarial_95_loop_protocol.md) + [scripts/adversarial_95_workflow.py](./scripts/adversarial_95_workflow.py) — parallel per-unit & per-paragraph 3-Axis Judge (**Sentence Style × Intra-Paragraph Cohesion & Flow × Meaning Preservation vs. Original Anchor**, weakest-link `min() >= 95` gate) → Holistic Reviser → Deterministic Fidelity Gate → Safe Best-Round Checkpointing → Final Semantic-Drift Auditor covering all 8 manuscript parts with Genre-Track Routing, Clean-English Guard, and optional Korean-source back-check (`source_korean`).
- **Scientific Title & Abstract Crafting Guide (Domestic · International · 377-Paper Corpus)**: [references/title_and_abstract_guide.md](./references/title_and_abstract_guide.md) + [scripts/benchmark_title_abstract.py](./scripts/benchmark_title_abstract.py) (`csbl title-bench`) — empirical 377-paper title benchmarks by track, international journal limits (*Nature*, *Science*, *Cell*, *PNAS*, *NAR*, *BiB*) and scientometric findings (Letchford 2015, Jamali & Nikzad 2011), Korean editorial/translation guides (KCSE, KAMJE, Wordvice/Editage Korea), live OpenAlex + Europe PMC similar-paper benchmarking, Title–Abstract Promise–Delivery alignment audit, and 3–5 ranked Title proposal protocol.
- **Korean → English Manuscript Translation Guide**: [references/korean_to_english_translation_guide.md](./references/korean_to_english_translation_guide.md) — proposition-first KO→EN drafting rules, 20+ Korean academic translationese replacements, hedge calibration, `유의미한` statistical guard, and KO→EN + ≥95-score alignment integration.

---

## Core Invariants (Non-Negotiable)

1. **100% Scientific, Numerical & Reference Fidelity**: Never alter, round inconsistently, invent, or drop any experimental metric, sample size, statistical value, threshold, grant number, or methodological caveat. Never upgrade weak claims (`known drugs` ≠ `known approved drugs`; `capped` ≠ `winsorized`). Never fabricate or alter citations/DOIs/PMIDs; whenever references exist or are added/edited, MUST verify real reference existence and author/year/title fidelity via `csbl ref-check <manuscript> [--bib refs.bib]` (Crossref/PubMed/OpenAlex/DataCite/arXiv).
2. **Strict ALL-8-SECTION IMRaD Role Boundaries & Zero Cross-Section Copy-Paste (`R19`)**: Every one of the **8 manuscript sections** (`Abstract`, `Introduction`, `Materials and Methods`, `Results`, `Discussion`, `Conclusion`, `Figure Legends`, `Table Captions`) operates at its own functional altitude (287-paper empirical overlap: Abstract↔Methods `0.0%`, Results `0.8%`, Discussion `1.9%`, Conclusion `2.7%`, Intro `5.2%`; Discussion↔Conclusion `3.6%`, Results↔Conclusion `4.5%`, Figure Legends↔Discussion `1.9%`; Core 5-Prof Methods `we` median `0.0%`; Table Captions `we` `0.0%`). **NEVER copy sentences verbatim/near-verbatim across ANY section pair**, and enforce every section's standardized blueprint in [references/section_patterns_and_moves.md](./references/section_patterns_and_moves.md): **Abstract** (S1–S8 executive synthesis; 0 citations/callouts/Methods minutiae), **Introduction** (P1–P(N-1) funnel + strictly ONE closing `Here, we...` design para; 0 leaked results), **Methods** (M1–M5 past passive, `we < 2%`; 0 result/ablation leaks or speculation), **Results** (4-move quantitative evidence; parenthetical callouts only, 0 Methods dumps/Discussion overflow), **Discussion** (D1–D5 causal interpretation + literature + limitations/remedies; 0 raw `±` table dumps or pre-Conclusion mini-summaries), **Conclusion** (C1–C5 conceptual synthesis ~95–150w; 0 Fig/Table callouts or decimal laundry lists), **Figure Legends** (F1–F4 self-contained key; 0% `we/our`, 0 Discussion overflow), and **Table Captions** (T1–T3 terse title + compact footnotes; 0% `we/our`, 0 Discussion overflow). Enforced deterministically by `style_rules.py`, `audit_manuscript_style.py --strict`, and `adversarial_95_workflow.py` Phase 1.5.
3. **Zero Em-Dashes (`—`) & Crisp Rhythm**: Author prose uses **0 em-dashes** (retain en-dashes `–` solely for numeric ranges and compound modifiers), **0 independent-clause explanatory colons**, minimal clause-splicing semicolons, and **20–27 word mean sentence length**.
4. **Anti-AI Lexicon & Formal Register Discipline**: Eliminate non-corpus LLM defaults (`versus` in prose → `compared with`/`respectively`; `attained` → `achieved`/`showed`; `lowered` → `reduced`/`decreased`; `surpassed` → `exceeded`/`outperformed`; `benchmarked` → `compared`/`evaluated`; `conferred` → `provided`; `underscored` → `revealed`/`highlighted`; `Critically,` → `Notably,`; `Nevertheless,` → `However,`; `albeit` → `although`; `precluded`/`amortizing`/`indispensable`/`merit consideration`; informal/sports verbs `trailed`/`trailing`/`pinpoint`/`roughly`/`outpaced`/`bolstered`/`showcased`).
5. **Zero Inanimate Possessives (`'s`), Zero Telegraphic Compression, Zero Domain-Alien `corpora` & Zero Pedantic Intro Meta-Definitions (`R18`)**: Never use inanimate `'s`/`’s` (`compound's`, `model's`, `endpoint's`, `subset's` → write `the X of Y`; reserve `'s` strictly for named eponyms such as `Student's t-test` and `manufacturer's`). Under strict journal word limits, compress by cutting genuinely redundant clauses—never by writing `~15%`, prose `>3,000`, `(0.37 rat; 0.39 mouse)`, `[ACR]` inside parens, dropped articles before singular `from-scratch ...`, or casual `, so ` splices. In biomedical/cheminformatics/ML manuscripts, replace NLP-borrowed `auxiliary corpora / corpus` with `auxiliary datasets / dataset` (or `data sources`), and never place pedantic meta-definitions (`Throughout this study, "modality" denotes ...`) in the Introduction—fold the distinction seamlessly into the pipeline sentence or move formal definitions to Materials and Methods. Enforced deterministically by `scripts/style_rules.py` and `audit_manuscript_style.py --strict`.
6. **1-Page Bullet-Free Cover Letters**: Always write cover letters as **4 cohesive prose paragraphs** (~300–350 body words, zero `1. 2. 3.` numbered/bulleted lists) fitting cleanly on **1 single page** with verified journal editor salutation (`Editor-in-Chief` vs `Editors-in-Chief`) and all mandatory disclosures.
7. **Baseline Triage & Minimal-Edit Author-Voice Preservation (`R17`)**: Before launching a heavy rewrite on an already-written English manuscript, ALWAYS run `audit_manuscript_style.py <draft> --triage`. If the draft is already clean publication-grade English (`LIGHT_TOUCH` recommended: `<=4.0` defects/1k words and `0` essayistic clichés), apply **surgical light-touch copyediting** (`--light-touch` / `--min-retention 0.85`), fixing ONLY actual defects, word-limit overages, and journal-guideline items while keeping clean author sentences verbatim (`>=85–95%` word retention). Reserve full multi-round adversarial paraphrasing (`FULL_ALIGN`) for rough ESL drafts, KO→EN translations, or drafts with heavy AI/essayistic drift.
8. **Never Modify Source Originals, Canonical Track Changes Author (`R15`) & Zero Post-Loop Manual Prose Edits**: Always read source manuscripts and journal templates read-only into a fresh dated submission folder. When running the full `adversarial_95_workflow.py` loop (mining full-body Review JATS XMLs via `exemplar_loader.py` for Review tracks and actively eliminating essayistic clichés per `R16`), emit final DOCX prose directly from converged ≥95 output and verify via `--require-converged <workflow_output.json> --strict`; when running `LIGHT_TOUCH` surgical copyediting, verify via `--orig <original.docx> --min-retention 0.85 --strict`. Always attribute Track Changes revisions strictly to `w:author="CSBL Style Editor"` (`style_rules.CANONICAL_TRACKED_AUTHOR`).
9. **Evidence-Based Title Proposal & Title–Abstract Alignment**: Whenever editing a full manuscript, translating a Korean draft, or revising a Title/Abstract, ALWAYS consult [references/title_and_abstract_guide.md](./references/title_and_abstract_guide.md) and run `scripts/benchmark_title_abstract.py` (`csbl title-bench`) to survey comparable peer-reviewed papers (OpenAlex + Europe PMC, including target journal when specified). Eliminate deadwood Korean openers (`A study on...`), hype (`Novel`, `Revolutionizing`), long noun stacks, trailing periods, em-dashes, and unexplained niche acronyms; verify Title–Abstract Promise–Delivery alignment and PubMed/Scholar SEO front-loading; and present **3–5 ranked Title proposals** alongside real comparable published titles (never fabricate comparable papers when offline).

---

## 5-Stage Execution Workflow

### Mode B: Korean → English Manuscript Translation (When Input Is Korean)
When the user provides a Korean manuscript draft, outline, section prose, Figure legends, or Cover Letter notes for English translation:
1. Read [references/korean_to_english_translation_guide.md](./references/korean_to_english_translation_guide.md) first.
2. **Lock a Bilingual Terminology Glossary** for recurring domain terms before drafting so terminology stays 100% uniform across all 8 sections and Figures/Tables.
3. **Translate Directly into the Target Genre Track** (`ML_AI`, `Metabolic_Modeling`, `Hybrid_ML_GEM`, `Metabolic_Engineering`, or `Review`)—decomposing Korean propositions into exact English IMRaD moves (eliminating translationese, removing Intro result leaks, converting Methods to past passive `we < 2%`, converting `그림 X는 ~을 보여준다` to finding-first + `(Fig. X)`, and calibrating Korean hedges accurately).
4. **Flag Ambiguities Explicitly**: Never guess unstated *p*-values behind colloquial `유의미한`, missing `n`, or unspecified error bars; list them in a concise **Translator Verification Table**.
5. **Run Stage 3.5 (≥95-Score Loop) & Stage 5 (Audit)** with `"source_korean"` populated in `units.json` so the post-convergence **Semantic-Drift Auditor** back-checks the final ≥95-score English directly against the original Korean meaning!

### Stage 1: Baseline Diagnostic, Edit-Mode Triage (`R17`) & Optional Custom Corpus Profiling
1. Run the bundled stylometric auditor with `--triage` on the draft manuscript to establish baseline defects and decide **LIGHT_TOUCH (`--min-retention 0.85`) vs. FULL_ALIGN** before editing:
   ```bash
   python3 <skill_dir>/scripts/audit_manuscript_style.py <draft_manuscript> --triage
   ```
2. **If the user provides their own folder of reference papers** (different journal or lab style), mine that folder first and use its metrics alongside [references/corpus_style_profile.md](./references/corpus_style_profile.md):
   ```bash
   python3 <skill_dir>/scripts/extract_corpus_style.py <reference_papers_dir>
   ```
3. **Similar-Paper Title & Abstract Benchmarking (Mandatory whenever Title or Abstract is in scope)**: Run `benchmark_title_abstract.py` (`csbl title-bench`) to retrieve 15–25 real comparable papers (field + target journal) and audit Title–Abstract alignment against domestic/international standards before proposing titles or editing the abstract:
   ```bash
   python3 <skill_dir>/scripts/benchmark_title_abstract.py \
       --manuscript <draft_manuscript> \
       [--journal "<Target Journal>"] \
       --track ML_AI|Hybrid_ML_GEM|Metabolic_Modeling|Metabolic_Engineering|Review \
       --out-dir <out_dir>
   ```

### Stage 2: Parallel Multi-Agent Audit (Full Manuscripts >2,500 Words)
Invoke **3 read-only audit passes** (in parallel via subagents when supported by Claude Code, Codex, or Antigravity, or sequentially) following [references/revision_checklists.md](./references/revision_checklists.md):
1. **Structural & IMRaD Role Auditor** — checks Intro result leaks, Methods leaks, misplaced quantitative sensitivity analyses, orphan paragraphs, redundant mini-summaries, and word-count balance.
2. **Reference-Style Copyeditor** — audits every paragraph against [references/section_patterns_and_moves.md](./references/section_patterns_and_moves.md) and [references/verb_and_syntax_lexicon.md](./references/verb_and_syntax_lexicon.md) (verbs, passive/active voice, `To [verb]..., we...` openers, parenthetical `(Figure X)`/`(Table X)` callouts, sentence length, em-dash and AI-diction elimination).
3. **Factual, Citation & Supplementary Consistency Auditor** — verifies every number across text/tables/figures/supplementary material, sequential citations `[1]–[N]`, symbol alignment with figure diagrams, and semantic precision.

*(For short single-section edits or cover letters alone, perform the 4-gate checklist directly without spawning subagents unless requested.)*

### Stage 3: Section-by-Section Revision & 1-Page Cover Letter
1. Reconcile all subagent findings prioritizing: **Factual/Numerical Fidelity > IMRaD Structure > Reference-Corpus Style**.
2. Revise each section strictly by its discourse template in [references/section_patterns_and_moves.md](./references/section_patterns_and_moves.md) and [references/title_and_abstract_guide.md](./references/title_and_abstract_guide.md):
   - **Title**: Audit draft title via `benchmark_title_abstract.py` / `audit_manuscript_style.py --title "..." --journal "..."`; strip deadwood (`A study on`), hype (`Novel`, `Revolutionizing`), noun stacks, trailing periods, and obscure acronyms; match target-journal caps & capitalization (`Sentence case` vs `Title Case`); deliver **3–5 ranked Title proposals** (Recommended Target-Journal Optimal, ToolName: Subtitle, CSBL Crisp Descriptive, Declarative Finding-First, Ultra-Compact ≤12w/90c) grounded in real comparable papers.
   - **Abstract**: Standardized S1–S8 / 5-move executive synthesis (~180–265 words, or journal cap e.g. *Nature* ≤200w), **0 sentences copied from body sections (`R19`)**, **0 citations**, **0 `(Fig./Table)` callouts**, **0 Methods minutiae**, 100% Promise–Delivery alignment with the chosen Title, front-loaded domain SEO keywords in first 100 words, fits on Page 1 with Title + Authors + Keywords.
   - **Introduction**: 4–6 paragraph funnel where every P1–P(N-1) follows `Topic → Cited Evidence/Contrast → Gap/Bridge`; collapse any trailing result/summary paragraphs into **strictly ONE** closing ~5-sentence `"Here, we..."` / `"In this study, we..."` design paragraph with **zero leaked results** and **zero sentences copied from Abstract** (`R19`; mark removed paragraphs as tracked deletions in Tracked DOCX).
   - **Materials and Methods**: Standardized M1–M5 protocol blueprint in past passive (`we` < 2%, Core median `0.0%`), present tense for equations only, all datasets/metrics/stat cutoffs defined before Results, **0 result/ablation leaks**, **0 Discussion speculation** (`R19`).
   - **Results**: Standardized 4-move arc (`To [verb]..., we...` → `compared with`/`respectively` report → parenthetical `(Table X)`/`(Fig. X)` only → negative contrast → narrow in-scope takeaway); **0 subject-position `Figure X shows...`**, **0 granular Methods dumps**, **0 Discussion overflow**, split >220-word paragraphs cleanly, delete redundant end-of-Results summary (`R19`).
   - **Discussion & Limitations**: Standardized D1–D5 arc (`In this study, we investigated...` qualitative opening distinct from Abstract/Results → calm mechanistic interpretation → non-combative literature context → plain limitations paired with concrete remedies); **0 raw `±` table dumps**, **0 Methods dumps**, **0 pre-Conclusion mini-summaries** (`R19`).
   - **Conclusion**: Standardized C1–C5 conceptual synthesis (~95–150w, 4–5 sents) closing with `"Taken together, ..."`; **0 `(Fig./Table)` callouts**, **0 decimal metric laundry lists**, **0 new citations**, **0 pasted Abstract/Results/Discussion sentences** (`R19`).
   - **Figure Legends & Table Captions**: Standardized F1–F4 / T1–T3 blueprints — bold nominal title + sequential panel keys (`a,` / `(A)`), **0% `we/our/us`**, explicit boxplot/error-bar/`n`/stat definitions, semicolon legend keys, **0 Discussion overflow**, **0 Methods dumps**, Table captions `<110w` (`R19`).
   - **Cover Letter**: 4 cohesive prose paragraphs (no numbered lists), 1 page max (use a 2-column borderless signature table for dual co-corresponding authors).

### Stage 3.5: Cross-LLM Granular ≥95-Score Adversarial Style-Alignment Loop (Claude · OpenAI Codex · Gemini)
This workflow runs **identically across Claude Code, OpenAI Codex, and Antigravity (Gemini)**:
- **Universal 3-LLM CLI Runner (Works in ALL 3 tools)**: Run [scripts/run_3llm_manuscript_loop.py](./scripts/run_3llm_manuscript_loop.py) to execute KO→EN translation or English manuscript editing identically across `claude`, `codex`, and `gemini`, automatically run `audit_manuscript_style.py --strict`, and perform 3-LLM blind cross-scoring + Self-Bias Δ comparison so you can select the highest-scoring draft as your submission template:
  ```bash
  python3 <skill_dir>/scripts/run_3llm_manuscript_loop.py \
      --mode translate|revise --input <draft.md|docx> \
      --track ML_AI|Hybrid_ML_GEM|Metabolic_Modeling|Metabolic_Engineering|Review \
      --agents claude,codex,gemini --out-dir <out_dir>
  ```
- **Antigravity Native Parallel Workflow**: Inside Antigravity, you may also run [scripts/adversarial_95_workflow.py](./scripts/adversarial_95_workflow.py) via `run_workflow` across all 8 granular parts (`abstract`, `introduction`, `results`, `discussion`, `conclusion`, `methods`, `figure_legends`, `table_captions`) following [references/adversarial_95_loop_protocol.md](./references/adversarial_95_loop_protocol.md).
- Route exemplars by manuscript track (`ML_AI`, `Metabolic_Modeling`, `Hybrid_ML_GEM`, or `Metabolic_Engineering`) from bundled `references/*.md` (plus optional `$CSBL_PAPER_CORPUS_DIR/exemplar_bank/` if configured in `.env`).
- Enforce the **Clean-English Guard** (never imitate L2 typos/dropped articles), **Best-Round Checkpointing**, **Cross-Unit Journal Word Budget**, and **Mandatory Post-Convergence Semantic-Drift Audit** before generating final DOCX files.

## Cross-Tool Usage (Claude Code · OpenAI Codex · Antigravity/Gemini)
| Tool | Invocation | Recommended Model (`.env`) | Notes |
|---|---|---|---|
| **Claude Code** | `/csbl-style-editor` or `"CSBL style 교정"` | `CSBL_CLAUDE_MODEL=sonnet` | Uses bundled references + `audit_manuscript_style.py`; zero platform lock-in |
| **OpenAI Codex** | `$csbl-style-editor` or `"CSBL style 교정"` | default Codex CLI model | Uses identical references, glossary lock, and `audit_manuscript_style.py --strict` |
| **Antigravity (Gemini)** | `/csbl-style-editor` or `"CSBL style 교정"` | `CSBL_GEMINI_GEN_MODEL=gemini-4-neon-high` | Supports both `run_3llm_manuscript_loop.py` and native `run_workflow` |

### Stage 4: Build Synchronized Clean & Track Changes Outputs (When Delivering DOCX)
- Preserve target journal typography, margins, heading styles, landscape/portrait table orientation, reference hyperlink formatting, and TIFF figure specs from any provided template package.
- Strip template residue (`word/media/`, `customXml/`, template `<w:docVars>`).
- Generate **both** Clean (`*_clean.docx`: no `<w:trackRevisions/>`, 0 `<w:ins>`/`<w:del>`, 0 review comments) and Tracked (`*_tracked.docx`: `<w:trackRevisions/>` enabled, word/token-level `<w:ins>`/`<w:del>`, full-paragraph deletions marked with `pPr/rPr/w:del`, preserving original author review comments).

### Stage 5: Automated Gate Audit & Visual PDF QA
1. Run the automated stylometric, number-preservation, and Track Changes auditor in strict mode:
   ```bash
   python3 <skill_dir>/scripts/audit_manuscript_style.py <clean_manuscript.docx> \
       --orig <original_manuscript.docx> \
       --tracked <tracked_manuscript.docx> \
       --require-converged <adversarial_95_output.json> \
       --strict
   python3 <skill_dir>/scripts/audit_manuscript_style.py <cover_letter.docx> --cover-letter --strict
   csbl ref-check <clean_manuscript.docx> --report-md ref_audit.md   # Verify every cited reference exists, matches author/year/title, and is not retracted (`verdict == PASS`)
   ```
2. Convert updated DOCX deliverables to PDF via LibreOffice using an isolated profile (`soffice -env:UserInstallation=file:///tmp/lo_profile --headless --convert-to pdf ...`), verify exact page counts (`pdfinfo`), render key pages with `pdftoppm -png -r 105`, and visually inspect:
   - Cover Letter = **1 page** with balanced whitespace and clean signature block.
   - Manuscript Page 1 = Title + Authors + Abstract (+ Keywords).
   - Tracked DOCX deleted paragraphs render cleanly struck-through.
   - Landscape tables and embedded supplementary figures fit cleanly without overflow.

## Completion Report Checklist
Report concisely to the user:
- **Title Proposals & Similar-Paper Benchmark**: 3–5 ranked Title candidates with word/char counts, rationale citing real comparable published papers (from `title_abstract_benchmark.md`) and domestic/international title rules, plus Title–Abstract alignment score.
- Before vs. after stylometric metrics (em-dashes, mean/max sentence length, semicolons, word counts by section).
- Structural & IMRaD fixes applied (especially Introduction consolidation and section relocations).
- Verification results (`audit_manuscript_style.py` hard errors = 0, Clean == Accept-All(Tracked), sequential citations, 0 lost numbers, Cover Letter = 1 page).
- Clickable `file://` links to all generated deliverables.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-style-editor --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
