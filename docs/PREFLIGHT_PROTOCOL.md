# CSBL Pre-Flight Frontier Grilling, Research & Quality Loop Protocol (v2.8)

Every `csbl-*` skill follows this empirically verified 5-stage operating protocol integrating the strongest proven primitives from `mattpocock/skills`, `deepseek-ai/deepseek-harness`, and `google/elephant-goldfish-model`.

---

## Stage 0 — Frontier Design-Tree Grilling (Ask Only Unsettled Human Decisions)

Before drafting on an underspecified request, map ambiguity as a **design tree** and grill in **rounds** asking only the current **frontier** (decisions whose prerequisites are settled):

- **Golden Split**: *Finding facts is the agent's job, never the user's.* Look up local files, CSVs, `GLOSSARY.md`, or primary web/literature sources yourself. Only bring genuine **human decisions** to the user.
- **Format every frontier round cleanly** so replying `"yes"` accepts all recommendations:
  ```text
  ❓ Q1 - [Decision Title]: <concise options>
  ➡️ Recommended: <default choice>
  ```
- **Standard Frontier Branches** (skip any already specified by the user):
  1. **Scope, Audience & Format**: audience (grant panel / Nature editor / students / patent attorney), language (`KO`/`EN`), format (`16:9 SVG`, `HWPX+PPTX`, `Clean+Tracked DOCX`, `HTML`).
  2. **Domain Research Gate (`facts.md`)**: verify current literature, benchmarks, and regulatory status (FDA/OECD/MFDS/pending bills) into a citation-anchored `facts.md` first, or strictly restrict to provided files?
  3. **Execution Engine**: `Single` (fast in active tool) vs `3-LLM Arena Compare` (`csbl run --mode compare` across Claude · Codex · Gemini → pick blind `Peer-2` winner).
  4. **Refinement Rounds & Quality Gate**: `1` (draft) / `2` (standard) / `3` (flagship) + target `Peer-2` score (`>= 90` / `>= 93` / **`>= 95`, `Auto High = 0`**).
  5. **Template Distillation & Repo Evolution**: extract `distilled_template/` (`csbl distill`) and optionally promote into `csbl_skills` (`csbl evolve --apply --push`)?

### Stage 0-C — 교과목 개설 계획서·개발 결과보고서·강의계획서 필수 사전 설문 게이트 (`R13`)

교과목 개발 계획서(서식 1), 교과목 개발 결과보고서(서식 2), 또는 15주 강의계획서(Syllabus) 작성 시에는 **초안을 작성하기 전에 반드시 아래 5개 미확정 항목을 먼저 설문(`ask_question` 또는 `❓ Q1~Q5 + ➡️ 추천안`)하고 `course_spec.json` / `00_course_spec.md`로 잠근다** (`skills/csbl-course-syllabus-quiz/references/course_intake_survey.md`):
1. **개설 시기 및 대상 학년·학기**: 최초 개설 학년도·학기(1학기/2학기), 반복 개설 주기, 대상 학년·학기, 이수 구분(전공선택/필수), 마이크로디그리(AI-MD)·트랙 참여 여부.
2. **학점·시수·수강 규모·선수 과목**: 학점/시수(이론·실습 배분), 목표 수강 인원·팀 규모, 선수·권장 과목.
3. **평가 기준 및 반영 비율(%) — 합계 정확히 100%**: 평가 항목(기말고사·중간고사·프로젝트·과제·출석 및 태도 등)과 각 항목의 `%` 비율, 중간고사 유무 및 성적 비반영 형성평가(예: 8주차 중간 점검·개별 지도) 방식.
4. **실습 환경 및 생성형 AI 활용 규정**: GPU 유무·도구/API, 과제·프로젝트 AI 허용 범위(AI 활용 기록 의무), 시험 중 AI 금지 여부.
5. **지정 서식 파일·목표 분량·문체**: 대학/사업단 원본 서식 파일(`.hwpx`/`.docx`) 유무, 참고문헌 제외 목표 쪽수, 문체(`csbl-korean-writing-style` v2.2 평서체 vs 개조식).

> **강제 검증 (`scripts/course_spec_guard.py`)**: 사용자가 요청문에 이미 명시한 항목은 재질문하지 않되, **개설 학기·대상 학년·평가 항목과 `%` 비율이 하나라도 미확정이면 에이전트가 임의로 추정해 집필하지 않는다.** 설문 확정 후 `python3 scripts/course_spec_guard.py --spec course_spec.json` 통과를 확인하고, 최종본 완성 후 `--draft <문서>`로 개설 학기·평가 비율 100% 정합을 검증한다.

> **Fast-Pass Rule**: If the user specifies all parameters or says `"기본값으로 진행"`, apply `.env` defaults (`single`, `2 rounds`, `Peer-2 >= 95.0`) immediately. Never inject bloated unverified assumptions into generator prompts (empirically confirmed in Exp 1: `-2.58 pts` when unverified assumptions bloat the brief). *(단, 교과목 계획서·보고서의 개설 학기와 평가 비율 `%`는 사용자가 미지정 시 반드시 1라운드 사전 설문으로 확정한다.)*

---

## Stage 1 — Domain Research & Canonical Glossary Locking (`facts.md` + `GLOSSARY.md`)

1. Run `csbl research --topic "..." --out facts.md` (or inspect local CSVs/docs) separating **Verified Metrics**, **Enacted vs. Pending Regulations**, and **`[확인 필요]`** items. Every cited paper, DOI, PMID, arXiv ID, or regulatory URL entered into `facts.md` MUST be verified via live lookup (`csbl ref-check facts.md`).
2. Consult `GLOSSARY.md` (pure canonical terminology, zero implementation clutter) so terms stay 100% consistent across prose, tables, figures, and slides.

---

## Stage 2 — Execution + Mechanical Pre-Guard (`events.jsonl` Resumable)

1. Execute single-tool OR 3-LLM Arena via `csbl run` / `csbl compare --resume` / `csbl manuscript`. All steps append to an immutable **`events.jsonl`** (`scripts/run_log.py`) supporting zero-cost crash resume and What-If branching (`csbl fork`).
2. Run **Deterministic Mechanical Pre-Guard** (`csbl guard <dir> --apply`, `<4 ms`, zero LLM cost) before blind judging to clear safe EN+KO mechanical defects (`µ→μ`, em-dash, safe AI phrases, Korean contractions `됐다→되었다`/`했다→하였다`, redundant Korean phrases, and structural reference/register lint).
3. **Mandatory Reference-Template Fidelity Render Gate**: Whenever the user supplies a reference form/template file (`.hwpx`, `.docx`, `.pptx`, `.html`, `.pdf`), NEVER rebuild a divergent layout from scratch. Preserve the template's page size, margins, fonts, headers/footers, and tables, remove 100% of leftover template placeholders (`작성요령`, `○○○`, `[입력]`), run `csbl template-check --template <ref> --output <gen> --render-dir ./_template_qa`, and visually inspect the rendered side-by-side PNG pages (`LEFT: Template | RIGHT: Output`) before reporting completion (`verdict == PASS`, `HIGH = 0`).
4. **Mandatory Reference Existence & Citation Integrity Gate (`csbl ref-check`)**: Whenever ANY skill produces, edits, reviews, or cites references, BibTeX entries, DOIs, PMIDs, arXiv IDs, prior-art literature, or reading lists, NEVER rely on model memory. Run `csbl ref-check <file_or_dir> [--bib refs.bib] [--check-urls] --report-md ref_audit.md` against live authoritative databases (Crossref, NCBI PubMed, OpenAlex, DataCite, arXiv) to confirm every reference actually exists, matches its cited author/year/title (blocking DOI hijacking), and is not retracted (`verdict == PASS`, `HIGH = 0`). If `csbl ref-check` returns `INCOMPLETE` (exit code `2`, offline/sandbox), NEVER claim references are verified: re-run with network access or live web lookup, or flag `[참고문헌 실존 미검증]` explicitly.

---

## Stage 3 — Stateless Goldfish Triage + Monotonic Refinement (Rounds 2–3)

1. Run blind 3-LLM evaluation (`eval_benchmark.py`: 40-pt Auto + 60-pt Peer-2 + `Self-Bias Δ`).
2. Run **Stateless Goldfish Synthesizer & Triage** (`refine_loop.py`, default ON) against `docs/NEGATIVE_RULE_LEDGER.md`: deduplicates 3-judge findings and classifies each into `PROPOSE FIX (Primary)`, `PROPOSE FIX (Notes Only)`, or `CONTEST / DECLINE` (verified `+2.25 Peer-2 / +13.50 swing vs raw dump, 3.4x faster` in Exp 4).
3. Patch in-place with **Safe Best-Round Checkpointing & Automatic Rollback** (monotonic non-regression guaranteed).

---

## Stage 4 — Golden Template Distillation & Continuous Evolution

Once `Peer-2 >= target` and `Auto High = 0`:
1. `csbl distill` extracts `golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, `provenance.json`, and reusable builder assets.
2. `csbl evolve --skill <csbl-*> --from-template <dir> [--apply] [--push]` runs automated secret/PII/path/syntax hygiene checks and commits validated improvements back to `https://github.com/jyryu3161/csbl_skills`.
3. **Structural Mistake Elimination (`csbl-correct` / `pstack /correct`)**: Whenever the user corrects a recurring mistake (`>= 2` occurrences), NEVER stop at a passive doc line. Run `csbl correct` (`mine` → `scaffold` → implement Tier 1–4 Architecture/Schema/Lint/Proof Test → prove it fails on a real past mistake → `record --verify-proof`) so `docs/RULE_ENFORCEMENT_TABLE.md` and `csbl verify --strict` make the mistake permanently impossible.
