# CSBL Skills (`csbl_skills`)

> **Commercial-Grade Cross-LLM Research, Manuscript, Grant Proposal, Teaching & PI Operating Suite**  
> Identical, publication-grade output quality across **Antigravity (Gemini)**, **Claude Code**, and **OpenAI Codex**.

![Version](https://img.shields.io/badge/version-2.15.0-1B365D)
![Skills](https://img.shields.io/badge/skills-33%20csbl--*-0072B2)
![Compatibility](https://img.shields.io/badge/plugins-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex-009E73)
![Benchmarks](https://img.shields.io/badge/blind%20judgments-368%20verified-D97706)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/license-MIT-4B5563)

[30-Second Install](#30-second-native-install--openai-image-api-setup) &ensp;·&ensp;
[OpenAI Image Key Setup](#openai-image-api-key-env-설정-안내) &ensp;·&ensp;
[33 Skills Guide (역할·호출 예시)](#complete-catalog--33-csbl--skills-역할--자연어-호출-가이드) &ensp;·&ensp;
[Cross-Project Sync (`csbl sync`)](#타-프로젝트-세션에서-스킬-수정-반영-csbl-sync) &ensp;·&ensp;
[Benchmarks (368 Judgments)](#empirical-benchmark-evidence-368-blind-3-llm-judgments) &ensp;·&ensp;
[CLI Reference](#daily-playbook--csbl-cli-reference)

---

Developed by the **Computational Systems Biology Lab (CSBL), Soongsil University**, `csbl_skills` standardizes every high-value scientific and academic PI workflow—*Nature*-tier English manuscript editing and KO→EN translation, national R&D grant narratives and proposals (HWPX + PPTX + 16:9 editable SVG figures), GEM/RNA-seq/TF multi-omics pipelines, weekly literature radar, student draft mentoring, *Nature Genetics* direct Python plots, interactive HTML lecture notes, RFP strategy, and peer-review refereeing—into one native **Cross-Harness Plugin + 30 Agent Skills + Unified `csbl` CLI**.

Any **new graduate student, new researcher/staff member, or fresh macOS/Linux workstation** can install it in one command and reproduce **90–97/100 (Peer-2 verified)** outputs across Antigravity, Claude Code, and OpenAI Codex.

---

## Architecture: The Empirically Verified Quality Flywheel

```mermaid
flowchart LR
  P0["Stage 0: Frontier Grilling\n(Design-tree Q1/Q2 + ➡️ defaults;\nagent looks up facts)"] --> P1["Stage 1: Domain Research\n(`csbl research` -> `facts.md`\n+ canonical `GLOSSARY.md`)"]
  P1 --> P2["Stage 2: Execution + Pre-Guard\nSingle OR 3-LLM Arena (`--resume`)\n-> `csbl guard --apply` (<1 ms)"]
  P2 --> P3["Stage 3: Blind 3-LLM Audit\n40-pt Auto + 60-pt Peer-2\n(`Self-Bias Δ` separated)"]
  P3 --> P4["Stage 4: Goldfish Triage Refine\nStateless PROPOSE FIX / CONTEST\nvs Negative-Rule Ledger + Rollback"]
  P4 --> P5["Stage 5: Distill & Evolve\n`csbl distill` (Golden Template)\n-> `csbl evolve --apply --push`"]
  P5 -. "Compounds baseline quality\nfor every team member" .-> P0
```

### Six Engineering Pillars (Every One Quantitatively Benchmarked)
1. **Programmatic Builders Over Freehand Formatting**: Bundled Python kits (`pptx_navy_kit.py`, `hwpx_navy_kit.py`, `figkit.py` + `components.py` + `icons_bio.py` [Exact-Fit v3.2 0 px], `svg_figure_kit.py`, `ng_plot_kit.py`, `lecture_deck_kit.py`, `academic_talk_kit.py`, `ssu-theme-v2.css`) lifted deliverables **+11 to +20 pts** over starter-template filling.
2. **Frontier Design-Tree Grilling ([docs/PREFLIGHT_PROTOCOL.md](docs/PREFLIGHT_PROTOCOL.md))**: Resolves scope, domain research, single vs 3-LLM Arena mode, round count (`1–3`), and target `Peer-2` score (`90 / 93 / 95+`) using numbered `Q1/Q2 + ➡️` defaults before drafting. Agents look up facts; humans make decisions.
3. **Deterministic Mechanical Pre-Guard & Live Reference Existence Verifier (`csbl guard` + `csbl ref-check`)**: Zero-LLM `<4 ms` EN+KO mechanical pre-guard fixes safe defects before judging (**`+2.0 Auto / +1.75 Peer-2`, reaching `95.50/100`**), while `csbl ref-check` verifies every cited DOI, PMID, PMCID, arXiv ID, BibTeX, and free-text reference live against **Crossref · PubMed · OpenAlex · DataCite · arXiv**—catching fabricated IDs, DOI metadata hijacking, and retracted papers (never faking a pass when offline).
4. **Stateless Goldfish Triage + Negative-Rule Ledger ([docs/NEGATIVE_RULE_LEDGER.md](docs/NEGATIVE_RULE_LEDGER.md))**: Fresh-context synthesizer deduplicates 3-judge critiques and classifies `PROPOSE FIX / CONTEST / DECLINE` before patching (**`+2.25 Peer-2` / `+13.50 pt` swing vs raw dump, `3.4×` faster**), backed by **Safe Best-Round Checkpointing & Automatic Rollback**.
5. **Append-Only JSONL Event Log (`events.jsonl`)**: Single-source-of-truth execution log (`scripts/run_log.py`) delivering instant crash recovery (`--resume`, `0.055 ms`) and What-If branching (`csbl fork`).
6. **Empirically Optimal Effort & Context Hygiene**: 60-cell / 180-judgment effort tuning proved **`medium` effort peaks all 3 models** (`+1.75 pts` vs `high`, `-32.2%` latency), while manual utility separation cut permanent always-loaded context by **`-41.2%`**.

---

## 30-Second Native Install & OpenAI Image API Setup

See [docs/ONBOARDING.md](docs/ONBOARDING.md) for system rendering tools (LibreOffice, Poppler, Chrome, `kordoc`, Korean fonts) and first-day lab walkthroughs.

### Option A — Native Plugin Install (Per AI Tool)

<details open>
<summary><strong>Antigravity CLI (<code>agy</code>)</strong></summary>

```bash
agy plugin install https://github.com/jyryu3161/csbl_skills
```
</details>

<details open>
<summary><strong>Claude Code</strong> (32 skills + 6 slash commands: <code>/csbl-skills:csbl-run</code>, <code>compare</code>, <code>refine</code>, <code>evolve</code>, <code>sync</code>, <code>correct</code>)</summary>

```bash
claude plugin marketplace add jyryu3161/csbl_skills
claude plugin install csbl-skills@csbl-skills
```
</details>

<details open>
<summary><strong>OpenAI Codex CLI</strong> (via <code>.codex-plugin/plugin.json</code> &amp; <code>.agents/plugins/marketplace.json</code>)</summary>

```bash
codex plugin marketplace add jyryu3161/csbl_skills
codex plugin add csbl-skills@csbl-skills
```
</details>

### Option B — Universal All-in-One Setup (All 3 Tools + `csbl` CLI + Python Deps)
```bash
git clone https://github.com/jyryu3161/csbl_skills.git
cd csbl_skills

# Interactive setup: creates .env, symlinks all 30 skills + 5 Claude commands across Claude/Codex/Antigravity, installs `csbl` CLI & deps
python3 scripts/csbl_cli.py setup --pip
```

Non-interactive / dry-run preview:
```bash
bash install.sh --dry-run              # Preview symlinks without modifying home dirs
bash install.sh --pip                  # Apply symlinks + install ~/.local/bin/csbl + pip deps
csbl doctor && csbl verify --strict    # Verify Python, rendering tools, Korean fonts, CLIs & 6 manifests
```

---

### OpenAI Image API Key (`.env`) 설정 안내

> [!IMPORTANT]
> **제안서·국가사업계획서에 AI 3D 과학·바이오 일러스트(투명 PNG)를 생성해 SVG에 합성할 때는 Gemini Nano Banana 3가 기본입니다(Antigravity 내장 `image-generator`는 별도 키 불필요; CLI `csbl image`는 `.env`의 `GEMINI_API_KEY` 우선, `OPENAI_API_KEY` 보조 폴백).**  
> *(반면, 순수 벡터 SVG 도식, Nature Genetics 데이터 그래프, HWPX/PPTX 보고서·발표, Interactive HTML, 논문 번역·교정, RFP 분석, 심사평은 로컬 로그인된 Claude·Codex·Antigravity CLI만으로 **API 키 없이도 100% 동작**합니다.)*

1. 저장소 루트에서 `.env` 파일을 생성(또는 `install.sh`가 자동 생성한 `.env` 열기):
   ```bash
   cp .env.example .env   # .env는 .gitignore에 등록되어 GitHub에 절대 업로드되지 않습니다
   ```
2. `.env`에 이미지 생성 기본값(**Gemini Nano Banana 3 기본**, OpenAI GPT Image 2.6+ 폴백) 및 모델·Effort 기본값을 설정 *(Antigravity 내장 `image-generator`는 별도 키 없이 Nano Banana 3 직접 실행)*:
   ```dotenv
   # [이미지 생성 기본값] Gemini Nano Banana 3+ 우선 (`csbl image` / `scripts/image_asset_gen.py`)
   # `CSBL_IMAGE_PROVIDER=auto` -> Gemini Nano Banana 3 (`pro`: `gemini-nano-banana-3` / `flash`: `gemini-3.1-flash-image-preview`) 우선,
   # GEMINI_API_KEY 미설정 또는 `--provider openai` 지정 시 OpenAI GPT Image 2.6+ (`sunburst`/`flare`) 폴백
   CSBL_IMAGE_PROVIDER=auto
   GEMINI_API_KEY=여기에_본인_키_입력
   GEMINI_IMAGE_MODEL=auto
   GEMINI_IMAGE_TIER=pro                     # `pro`(고정밀 기본) 또는 `flash`(고속 초안)
   OPENAI_API_KEY=
   OPENAI_IMAGE_MODEL=auto
   OPENAI_IMAGE_TIER=sunburst

   # [선택] 직접 API 호출 시에만 입력 (일반 CLI 사용 시 비워둬도 됨)
   ANTHROPIC_API_KEY=

   # [60셀 벤치마크 검증 권장 기본값] 3개 모델 모두 5개 분야 평균 최고점 = `medium`
   CSBL_CLAUDE_MODEL=sonnet                  # 바이오·독성 주제 Opus 오탐 차단 방지
   CSBL_CLAUDE_EFFORT=medium                 # 주의: Claude CLI에서 `xhigh` 금지 (타임아웃)
   CSBL_CODEX_EFFORT=medium                  # 논문 한영 번역 최고 품질 시 `--effort high` 권장
   CSBL_GEMINI_GEN_MODEL=gemini-4-neon-medium
   CSBL_GEMINI_JUDGE_MODEL=gemini-4-neon-medium
   CSBL_GEMINI_EFFORT=medium

   # [선택] 로컬 377편 균형 참고논문 풀텍스트 폴더가 있는 경우에만 지정 (미지정 시 내장 프로파일 자동 사용)
   CSBL_PAPER_CORPUS_DIR=

   # [선택] 타 프로젝트 세션에서 `csbl sync --push` 시 공개 저장소 유출을 차단할 비공개 키워드(쉼표 구분)
   CSBL_PRIVATE_BLOCKLIST=
   ```
3. Gemini Nano Banana 3 이미지 생성 연동 및 자동 탐색 테스트:
   ```bash
   csbl image --list-models
   csbl image \
     --prompt "Clean scientific semi-flat 3D microfluidic chip with dual channels, pure white background, no text" \
     --out /tmp/test_chip.png --tier pro --transparent
   ```

---

## Complete Catalog — 33 `csbl-*` Skills (역할 · 자연어 호출 가이드)

설치 후 **자동(`auto`, 28종)** 스킬은 자연어로 설명하면 AI가 알아서 선택하며, **수동(`manual`, 5종)** 유틸리티는 상시 토큰 절감(`~1.7k tokens`)을 위해 `/스킬명`으로 직접 호출합니다.

### 1. 워크플로우 지휘 · 구조적 실수 근절(`pstack /correct`) · 독립 리뷰 · 동기화 유틸리티 (7)
| 스킬명 | 모드 | 핵심 역할 (Role) | 자연어 사용 예시 (When to Use) | 주요 산출물 |
|---|---|---|---|---|
| [`csbl-workflow-orchestrator`](skills/csbl-workflow-orchestrator/SKILL.md) | `auto` | 사전 스코핑(Frontier Grilling) → 도메인 조사 → 단일/3-LLM 비교 → Goldfish 2–3라운드(≥95) → 템플릿 추출·진화 일괄 지휘 | *"이 주제로 자료조사부터 3-LLM 비교, 95점 이상 3라운드 개선까지 해줘"* | `facts.md`, 우승 산출물, `distilled_template/` |
| [`csbl-correct`](skills/csbl-correct/SKILL.md) | `auto` | **`pstack /correct` 구조적 실수 근절 엔진**: 반복되는 AI·스킬 실수를 문서 메모가 아닌 최상위 계층(아키텍처→스키마→린트→실패 증명 회귀 테스트)으로 반영하고 `RULE_ENFORCEMENT_TABLE.md` 및 `csbl verify --strict`로 영구 차단 | *"방금 이 실수 pstack correct로 반영해줘"*, *"/csbl-correct 자주 실수하는 거 구조적으로 막아줘"* | 강제 린트/테스트 코드, `docs/RULE_ENFORCEMENT_TABLE.md` |
| [`csbl-goldfish-review`](skills/csbl-goldfish-review/SKILL.md) | `manual` | 이전 대화 없는 독립 Goldfish 리뷰 + `PROPOSE FIX/CONTEST/DECLINE` 트리아지 (과수정 방지) | `/csbl-goldfish-review draft.md facts.md` | `goldfish_review_report.md` |
| [`csbl-handoff`](skills/csbl-handoff/SKILL.md) | `manual` | Antigravity ↔ Claude Code ↔ Codex 간 작업 이어받기용 타임스탬프·PII 제거 핸드오프 문서 생성 | `/csbl-handoff 다음엔 Codex로 PPTX 마무리할 거야` | `$TMPDIR/csbl_handoff_*.md` |
| [`csbl-drift-check`](skills/csbl-drift-check/SKILL.md) | `manual` | 최신 `facts.md`·CSV 데이터와 논문·HWPX·PPTX 간 수치·정책 불일치(Drift) 자동 검출 | `/csbl-drift-check ./report_dir ./facts.md` | `YYYY-MM-DD_DRIFT_REPORT.md` |
| [`csbl-skill-sync`](skills/csbl-skill-sync/SKILL.md) | `manual` | 다른 프로젝트 세션에서 발견한 스킬 버그·규칙을 비공개 정보 제거 후 `csbl_skills` 및 GitHub에 안전 반영 | `/csbl-sync` 또는 *"방금 문제 스킬에 반영하고 GitHub에 올려줘"* | `LEARNED_RULES.md`, GitHub commit |
| [`csbl-skill-eval`](skills/csbl-skill-eval/SKILL.md) | `manual` | 스킬 수정/통합 시 자동 40점 + 3-LLM 블라인드 60점(`Self-Bias Δ` 분리) 회귀 평가 | `/csbl-skill-eval` 또는 `csbl compare` | `_eval/summary.json`, 비교 리포트 |

### 2. 논문 집필 · 한영 번역 · 문헌 동향 · 피어리뷰 (5)
| 스킬명 | 모드 | 핵심 역할 (Role) | 자연어 사용 예시 (When to Use) | 주요 산출물 |
|---|---|---|---|---|
| [`csbl-style-editor`](skills/csbl-style-editor/SKILL.md) | `auto` | **CSBL style 교정** — **377편 균형 고영향 저널 코퍼스**(4트랙 × 8섹션 **2,188개 균형 예시**) 기반 논문 영어 교정(**`--triage` 경량/전면 자동 판정 + `--min-retention 0.85` + `R15`–`R19` 초록↔본문 문장 복사 차단·초록/서론 문장별 역할 표준화·Track Changes `CSBL Style Editor`**), **유사 논문 실시간 조사 기반 제목 3–5안 제안·초록 정합 감사(`csbl title-bench`, 국내외 제목 작성 가이드 통합)**, 무번역투 KO→EN 번역, 1페이지 커버레터, Clean+Tracked DOCX | *"이 국문 초고 CSBL style 교정으로 영문 번역하고 유사 논문 조사해서 제목 5개 제안해줘"*, *"이 영문 원고 CSBL style 교정(Track Changes) + 제목·초록·서론 역할 점검해줘"* | `revised_manuscript.md`, `title_abstract_benchmark.md`, `*_clean.docx`, `*_tracked.docx`, `editorial_notes.md` |
| [`csbl-literature-radar`](skills/csbl-literature-radar/SKILL.md) | `auto` | PubMed·bioRxiv·PDF 최신 논문을 CSBL 관점으로 브리핑(우선순위 매트릭스, 저널클럽 심층 카드, 연구실 적용 아이디어 3건, 검증된 BibTeX) | *"이번 주 AI-ADMET·GEM 최신 논문 4편 저널클럽 브리핑이랑 연구실 적용 아이디어 만들어줘"* | `literature_radar.md`, `references.bib` |
| [`csbl-peer-review-referee`](skills/csbl-peer-review-referee/SKILL.md) | `auto` | 국제학술지 심사위원(Referee) 관점 정밀 심사(판정·누수/재현성 감사표·Major/Minor 코멘트·편집장 비공개 의견) | *"이 투고 원고 Briefings in Bioinformatics 기준으로 심사평 써줘"* | `referee_report.md` |
| [`csbl-rebuttal-letter`](skills/csbl-rebuttal-letter/SKILL.md) | `auto` | 저널 피어리뷰 코멘트에 대한 Point-by-Point 리버틀 레터(수정 위치·전후 인용 100% 추적) | *"리뷰어 1, 2 코멘트 답변서(rebuttal) 작성해줘"* | `response_to_reviewers.md` |
| [`csbl-korean-writing-style`](skills/csbl-korean-writing-style/SKILL.md) | `auto` | 한국어 보고서·과제 문체 규격 v2.0(명사구 제목, 문어체 어미, 광의 고유어→협의 한자어, 결과 우선 BLUF, `실측/구현됨/미측정` 인라인 표기, 참조 정합성 & 서식 렌더링 게이트) | *"이 중간보고서 공식 한국어 보고 문체로 다듬고 실측/미측정 구분해줘"* | 교정된 국문 문서 |

### 3. 국가연구개발과제 · 제안서 본문 · 16:9 도식 · 특허 (5)
| 스킬명 | 모드 | 핵심 역할 (Role) | 자연어 사용 예시 (When to Use) | 주요 산출물 |
|---|---|---|---|---|
| [`csbl-grant-rfp-analyzer`](skills/csbl-grant-rfp-analyzer/SKILL.md) | `auto` | 과기정통부·식약처·연구재단 공고문/RFP 해부(Go/No-Go, 배점 공략표, KPI 추적표, 연차별 예산·컨소시엄, Red-Team 방어 Top 5) | *"이 식약처 공고문 RFP 분석해서 수주 전략서 만들어줘"* | `rfp_analysis.md` |
| [`csbl-grant-narrative-writer`](skills/csbl-grant-narrative-writer/SKILL.md) | `auto` | RFP 배점표 1:1 매핑과 탈-AI 문체로 국가 R&D 과제제안서 본문(필요성·동향비교·창의성·연차별 전략·Plan B·8열 KPI·도식 연동) 집필 | *"식약처 AI-NAMs 과제제안서 본문 배점표 맞춰 작성해줘"* | `proposal_narrative.md` |
| [`csbl-gov-proposal-kit`](skills/csbl-gov-proposal-kit/SKILL.md) | `auto` | 국가 재정지원사업(BK21·특성화)·교과목/연구개발 보고서용 **Exact-Fit v3.2 150 mm 0 px 도식**(10종 컴포넌트·19종 AI/바이오 벡터 아이콘·Anti-AI-Slop·PIL 0 px 감사·HWPX `ls=100%` 6태그 밀착 삽입) + 개조식 A4 HWPX + BK21 PPTX 동시 제작 | *"국가사업·교과목 보고서 도식을 150mm 여백 0px Exact-Fit v3.2로 그려서 HWPX·PPTX에 넣어줘"* | `*.svg`, `*.png` (2100 px), `*.hwpx`, `*.pptx`, `content.json` |
| [`csbl-proposal-figures`](skills/csbl-proposal-figures/SKILL.md) | `auto` | 국가·민간 R&D 과제 제안서용 **Gemini Nano Banana 3 기본 하이브리드 편집가능 SVG+PNG** (`nb3_figure_tools.py` flood-fill 투명화·Chrome `getBBox()` 0-overflow 감사·4분할 확대 크롭·2-테마 색채 통일·6단계 고가독성 폰트·16:9 `svg_figure_kit.py` 겸용) | *"과제 제안서 연구개요도를 Nano Banana 3 일러스트와 편집가능 SVG로 만들어줘"* | `*.svg` (`<text>`+`aria-label`), `*.png`, `build_fig.py` |
| [`csbl-patent-disclosure`](skills/csbl-patent-disclosure/SKILL.md) | `auto` | AI·바이오 연구성과의 산학협력단·변리사 제출용 직무발명신고서(종래기술 한계, 정량 실시예, 독립항/종속항 청구항 초안, 도면 부호, 선공개 리스크) | *"이 모델 특허 직무발명신고서랑 청구항 초안 써줘"* | `invention_disclosure.md` |

### 4. 결과보고서 · 의사결정 분석 · 출판급 그래프 · 바이오 파이프라인 (4)
| 스킬명 | 모드 | 핵심 역할 (Role) | 자연어 사용 예시 (When to Use) | 주요 산출물 |
|---|---|---|---|---|
| [`csbl-research-report`](skills/csbl-research-report/SKILL.md) | `auto` | 과제 연차·단계·최종 결과보고서 **1:1 매칭 모던 네이비 HWPX(평서체·`ls=100%` 6태그 밀착 그림 삽입) + PPTX(개조식) + Nature 직접 그래프 + 9열 증빙 KPI표** | *"이 실험 CSV로 1차년도 과제 결과보고서 HWPX랑 발표 PPTX 같이 만들어줘"* | `*.hwpx`, `*.pptx`, `*.png`, `*.svg` |
| [`csbl-nature-plots`](skills/csbl-nature-plots/SKILL.md) | `auto` | 원자료 CSV/JSON에서 *Nature Genetics* 수준 다중 패널(`a–d`) 그래프 직접 작도(Okabe-Ito 팔레트, TeX 수식, 300 dpi PNG + 편집가능 SVG) | *"이 CSV 데이터로 Nature 스타일 4패널 그래프 코드로 그려줘"* | `*.png` (300–600 dpi), `*.svg`, `plot_*.py` |
| [`csbl-analysis-report`](skills/csbl-analysis-report/SKILL.md) | `auto` | 의사결정자용 Executive Summary + 학술 본문 + 7열 권고표(인과 메커니즘·반론 포함) + 가정 등록부 + Base64 내장 단일 HTML | *"이 분석 결과 컨설팅+논문형 오프라인 HTML 보고서로 정리해줘"* | `*_standalone.html` |
| [`csbl-gem-omics-pipeline`](skills/csbl-gem-omics-pipeline/SKILL.md) | `auto` | 신입 연구원용 GEM 큐레이션(HiGHS·이중 EGC·memote·KO 4대 게이트), Bulk RNA-seq 이소폼 스위치(DTE/DTU·인과유전자), TF 드라이버(ULM+발현 교차검증) SOP | *"GEM EGC랑 성장률 저하 디버깅 SOP 적용해줘"*, *"Bulk RNA-seq DTU 분석 체크해줘"* | `pipeline_sop_audit.md`, 코드·체크리스트 |

### 5. 발표자료(PPTX) & 이미지 복원 (5)
| 스킬명 | 모드 | 핵심 역할 (Role) | 자연어 사용 예시 (When to Use) | 주요 산출물 |
|---|---|---|---|---|
| [`csbl-english-seminar-deck`](skills/csbl-english-seminar-deck/SKILL.md) | `auto` | **후편집 최적화 영문 학술세미나 PPTX**: 진짜 Slide Master·네이티브 제목 Placeholder·무적층 단일개체(평균 5~10개/장, `D7` 강제)·111편 학술 영문(KO→EN 번역 & EN 교정)·100점 `≥95` QA 게이트 | *"이 발표자료 영문 학술세미나 PPTX로 번역/교정해서 만들어줘"*, *"수정하기 쉬운 영문 세미나 슬라이드 만들어줘"* | `*.pptx` (flat editable), `qa_scorecard_en.md` |
| [`csbl-project-deck`](skills/csbl-project-deck/SKILL.md) | `auto` | 국가과제 선정평가·연차계획·성과보고회(국문) **Navy Master v2.1 PPTX** (`csbl_report_deck.py` 20색 단일 네이비·Keynote 무멈춤 + `audit_deck.py` D1–D10 자동 감사 + Nature 직접 그래프) | *"과제 선정평가·성과보고회 15분 발표 PPTX 만들어줘"* | `*.pptx`, `build_deck.py` |
| [`csbl-lecture-deck`](skills/csbl-lecture-deck/SKILL.md) | `auto` | 대학 전공 강의용 PPTX — 국문(SSU Pantone 308/3135/325 개조식) 및 영문 EMI(Assertion-Evidence) 모두 지원 | *"생물정보학 5주차 국문/영문 강의 슬라이드 만들어줘"* | `*.pptx`, `build_lecture.py` |
| [`csbl-research-talk`](skills/csbl-research-talk/SKILL.md) | `auto` | 국제학회·세미나·랩미팅 구두발표용 Assertion-Evidence 학술 PPTX (결론형 헤드라인·인용 각주·발표자 노트) | *"국제학회 12분 영문 구두발표 슬라이드랑 스크립트 만들어줘"* | `*.pptx`, speaker notes |
| [`csbl-image-to-pptx`](skills/csbl-image-to-pptx/SKILL.md) | `auto` | 기존 다이어그램·슬라이드 스크린샷·논문 그림을 픽셀 좌표 실측해 완전히 편집 가능한 PPTX 도형으로 복원 | *"이 이미지랑 똑같이 편집 가능한 PPTX 슬라이드로 복원해줘"* | `*.pptx` (100% editable shapes) |

### 6. 인터랙티브 교육 · 강의 운영 · 학생 지도 · 영상 · 랩 운영 (7)
| 스킬명 | 모드 | 핵심 역할 (Role) | 자연어 사용 예시 (When to Use) | 주요 산출물 |
|---|---|---|---|---|
| [`csbl-lecture-bundle`](skills/csbl-lecture-bundle/SKILL.md) | `auto` | **주제 중심 3종 대학 강의 통합 패키지 (Mode A 신규 + Mode B 기존 PPTX 변환)**: 네이티브 제목틀·1-shape 편집형 Slide Master 30~40장 PPTX, **LaTeX OMML/MathML 수식**, **`diagram-design`/`svg-diagram`+`diagram-review`/`csbl-nature-plots`/`csbl image` 전문 도식 라우팅**, Ponytail Colab `.ipynb`, 목적 중심 오프라인 HTML, **100점 라운드 검수 게이트(≥95)** | *"이 PDF 챕터로 35장 강의 슬라이드, Colab 실습, 인터랙티브 HTML 한 세트로 만들고 95점 넘게 검수해줘"*, *"기존 PPTX를 대학 강의 마스터 양식으로 깔끔하게 변환해줘"* | `*.pptx`, `*.ipynb`, `*.html`, `storyboard.md`, `review_summary.md` |
| [`csbl-interactive-html`](skills/csbl-interactive-html/SKILL.md) | `auto` | ≥4개 실시간 조작 위젯·KaTeX 수식·접이식 퀴즈·420px 모바일 대응·인쇄 CSS를 갖춘 단일 자립형 Interactive HTML 강의노트 | *"QIVIVE와 Conformal Prediction 인터랙티브 HTML 강의노트 만들어줘"* | `*.html` (단일 파일) |
| [`csbl-course-syllabus-quiz`](skills/csbl-course-syllabus-quiz/SKILL.md) | `auto` | 15주 CLO 정렬 강의계획서, Python/Colab 실습 명세, Python 검산 완료 중간/기말 시험문제 + 채점 루브릭·모범답안 | *"AI 신약개발 15주 강의계획서랑 중간고사 계산문제·루브릭 출제해줘"* | `syllabus.md`, `exam_rubric.md` |
| [`csbl-student-mentoring-review`](skills/csbl-student-mentoring-review/SKILL.md) | `auto` | 대학원생 논문 초안·랩미팅 슬라이드·실험노트에 대한 지도교수 피드백(강점 3가지, 논리 공백 Top 5, 통계·누수 감사표, 그림 수정, 다음 주 DoD 실행표) | *"학생 논문 초안 지도교수 관점에서 논리 공백이랑 다음 주 할 일 리뷰해줘"* | `mentoring_review.md` |
| [`csbl-explainer-video`](skills/csbl-explainer-video/SKILL.md) | `auto` | 논문·슬라이드·과학 개념을 1920×1080 60fps 모션그래픽 + 오프라인 한국어 TTS + 자막(SRT) + 합성 BGM/SFX(-18 LUFS) 영상으로 제작 | *"FBA 개념 60초 한국어 내레이션 모션그래픽 영상 만들어줘"* | `*.mp4`, `*.srt`, `*_source.zip` |
| [`csbl-lab-meeting-minutes`](skills/csbl-lab-meeting-minutes/SKILL.md) | `auto` | 주간 랩미팅·과제 회의 메모/녹취록을 핵심 논의·의사결정·담당자/기한별 액션아이템 표준 회의록으로 정리 | *"오늘 랩미팅 녹취록 액션아이템 중심 회의록으로 정리해줘"* | `minutes_YYYYMMDD.md` |
| [`csbl-ml-reproducibility-audit`](skills/csbl-ml-reproducibility-audit/SKILL.md) | `auto` | 바이오/화학정보 AI 코드·실험 설계의 데이터 누수, 스캐폴드 분할 타당성, 시드 고정, 베이스라인 공정성, 공개 준비도 감사 | *"이 학습 코드 투고 전에 데이터 누수랑 재현성 감사해줘"* | `reproducibility_audit.md` |

---

## 타 프로젝트 세션에서 스킬 수정 반영 (`csbl sync`)

다른 과제나 논문 폴더에서 Antigravity · Claude Code · Codex 세션을 실행하다가 스킬 버그나 개선점을 발견했을 때, **세션을 옮기지 않고 어느 디렉토리에서든** 중앙 `csbl_skills`와 GitHub에 안전하게 반영할 수 있습니다.

1. **자동 실시간 연동(심볼릭 링크)**: `~/.claude/skills/csbl-*`, `~/.agents/skills/csbl-*`, `~/.gemini/config/skills/csbl-*`는 모두 중앙 `csbl_skills/skills/csbl-*`를 가리키는 심볼릭 링크입니다. 중앙 파일을 수정하면 **수정 즉시 3개 툴 모두에 반영**됩니다. *(프로젝트 폴더 안에 복사본을 만들지 마세요.)*
2. **어느 프로젝트에서든 실행하는 3단계 동기화 (`csbl sync`)**:
   ```bash
   # (1) 1줄 일반화 규칙 추가 (비공개 균주·과제명·로컬경로 자동 차단, SKILL.md 비대화 방지)
   csbl sync --skill csbl-proposal-figures \
     --lesson "SVG width에 mm/pt 단위가 붙으면 float 변환 오류 발생" \
     --fix "svg_figure_kit.py에서 viewBox 우선 파싱 및 물리 단위 제거"

   # (2) 3툴 심볼릭 링크·고립 복사본 탐지 + 개인정보/API키/블록리스트 누수 감사 + verify --strict
   csbl sync

   # (3) 검증 통과 후 충돌 방지(pull --rebase) + 커밋 + GitHub 푸시
   csbl sync --push -m "fix(csbl-proposal-figures): handle physical SVG units safely"

   # (4) 다른 연구실 PC / 신입 대학원생 PC에서 최신 스킬 내려받기 + 신규 심볼릭 링크 자동 생성
   csbl sync --pull
   ```
3. **대화형 세션에서 바로 요청하기**: Claude Code에서는 `/csbl-sync`, 어느 툴에서든 *"방금 겪은 문제를 일반화해서 `csbl-xxx` 스킬에 반영하고 `csbl sync --push`로 올려줘"*라고 말하면 됩니다. (상세: [skills/csbl-skill-sync/SKILL.md](skills/csbl-skill-sync/SKILL.md), [docs/EVOLUTION_GUIDE.md](docs/EVOLUTION_GUIDE.md))

---

## Daily Playbook & `csbl` CLI Reference

### Core CLI Examples
```bash
# 1. End-to-end: Domain Research -> 3-LLM Arena (--resume) -> Mechanical Guard -> Goldfish Refine (>=95) -> Distill
csbl run \
  --skill csbl-project-deck --kind deck \
  --research-topic "AI NAMs hepatotoxicity QIVIVE and OECD QAF status" \
  --brief ./work/prompt.md --mode compare --rounds 3 --target 95.0 --resume --distill \
  --out-dir ./work/project_deck_arena

# 2. Manuscript KO->EN translation or English style editing across Claude, Codex, and Gemini
csbl manuscript --mode translate --input ./work/draft_ko.md --track ML_AI \
  --agents claude,codex,gemini --out-dir ./work/ms_arena

# 3. Benchmark Model x Effort tiers (low/medium/high/xhigh) on any skill
csbl benchmark-efforts --skill csbl-peer-review-referee --kind pi_document \
  --brief ./brief.md --facts ./source.md --efforts low,medium,high,xhigh --apply-guard --out-dir ./eff_bench

# 4. Zero-LLM deterministic mechanical pre-guard (<1 ms) & What-If branch forking
csbl guard ./work/ms_arena/codex --apply
csbl fork --from-dir ./work/ms_arena/codex --out-dir ./work/ms_branch_claude --label try_claude

# 5. Distill a 95+ winner & continuously evolve `csbl_skills` on GitHub
csbl distill --run-dir ./work/project_deck_arena/codex --skill csbl-project-deck --out-dir ./work/distilled
csbl evolve --skill csbl-project-deck --from-template ./work/distilled --name mfds_gold_v1 --apply --push
```

### Complete `csbl` CLI Reference (19 Commands)
| Command | Purpose |
|---|---|
| `csbl setup [--pip] [--yes] [--dry-run]` | Fresh-machine onboarding (`.env`, 33 skill + 6 command symlinks across 3 tools, `csbl` CLI, `doctor`) |
| `csbl doctor` | Verifies Python packages, LibreOffice, Poppler, Chrome, `kordoc`, Korean fonts, CLIs, `.env` |
| `csbl verify [--strict]` | Validates all 6 plugin manifests, version sync, 33 `SKILL.md` frontmatters, 76 Python scripts, 5 proof test suites (EN+KO+Ref+Correct+Deck), `RULE_ENFORCEMENT_TABLE.md`, and context budget |
| `csbl sync [--relink] [--lesson "..." --fix "..."] [--push] [--pull]` | Cross-project skill sync from any directory: symlink/drift audit, PII/secret/blocklist leak guard, lesson patcher, `pull --rebase` & push |
| `csbl correct audit\|mine\|record\|scaffold` | **`pstack /correct` engine**: mines git history & `LEARNED_RULES.md` for recurring mistakes, scaffolds lint + failing-then-passing proof tests, registers rules in `docs/RULE_ENFORCEMENT_TABLE.md`, and blocks repeated Tier-5 docs-only rules or expired exceptions |
| `csbl list` | Displays all 33 `csbl-*` skills with version, `[auto]`/`[manual]` mode, and summary |
| `csbl research --topic "..." --out facts.md` | Compiles a citation-anchored domain & regulatory fact-sheet (`facts.md`) before drafting |
| `csbl guard <file_or_dir> [--apply] [--parity <en.md>] [--json]` | Zero-LLM `<4 ms` EN+KO mechanical pre-guard (`µ→μ`, em-dash, Korean contractions `됐다→되었다`/`했다→하였다`, anti-AI-slop v2.1 lint, structural refs & KO↔EN parity) |
| `csbl ref-check <file_or_dir> [--bib refs.bib] [--check-urls] [--strict] [--report-md ref_audit.md]` | Verifies real existence, author/year/title fidelity (anti-DOI-hijacking), and retraction status of every cited reference across `.md`/`.bib`/`.tex`/`.html`/`.docx`/`.hwpx`/`.pptx` via live Crossref · PubMed · OpenAlex · DataCite · arXiv (exit `2` if offline) |
| `csbl image --prompt "..." --out <file> [--tier sunburst\|flare] [--list-models]` | Generates scientific PNG/SVG/GIF illustrations via OpenAI API always using the latest GPT Image 2.6+ model (`OPENAI_IMAGE_MODEL=auto` -> `/v1/models` discovery; currently `gpt-image-2.6-sunburst` flagship / `gpt-image-2.6-flare` fast; auto-upgrades deprecated `1.x`) |
| `csbl template-check --template <ref> --output <gen> [--render-dir ./_template_qa]` | Renders BOTH reference template & generated report (`.hwpx`/`.docx`/`.pptx`/`.html`/`.pdf`) to PNG, builds side-by-side comparison sheets (`LEFT: Template \| RIGHT: Output`), and verifies page/margin/font/table/placeholder fidelity |
| `csbl run --skill ... --mode single\|compare --rounds 1..3 --target 95 [--resume] [--distill]` | Flagship end-to-end orchestrator (Research → Single/3-LLM Arena → Guard → Goldfish Refine → Distill) |
| `csbl compare --skill ... --kind ... [--effort low\|medium\|high\|xhigh] [--resume]` | Runs any skill identically across Claude · Codex · Gemini with `events.jsonl` resume & blind Peer-2 scoring |
| `csbl refine --kind ... --run-dir ... [--max-rounds 3] [--target 95] [--no-triage]` | Runs Stateless Goldfish Triage + in-place patching + Safe Best-Round Checkpointing & automatic rollback |
| `csbl fork --from-dir ... --out-dir ... [--label ...]` | Forks any completed run (`events.jsonl` + deliverables) into an isolated What-If branch |
| `csbl benchmark-efforts --skill ... --kind ... --efforts low,medium,high,xhigh` | Benchmarks Model × Reasoning-Effort speed vs blind Peer-2 quality on any task |
| `csbl manuscript --mode translate\|revise --input ... --track ...` | 3-LLM KO→EN translation or English revision + `audit_manuscript_style.py --strict` |
| `csbl distill --run-dir ... --skill ... --out-dir ...` | Extracts `golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, `provenance.json`, and assets |
| `csbl evolve --skill ... --from-template ... [--apply] [--push]` | Hygiene-checked promotion of Golden Templates into `skills/<skill>/templates/`, `LEARNED_RULES.md`, `CHANGELOG.md` & GitHub |

**Claude Code Plugin Slash Commands (`commands/`):** `/csbl-skills:csbl-run` · `/csbl-skills:csbl-compare` · `/csbl-skills:csbl-refine` · `/csbl-skills:csbl-evolve` · `/csbl-skills:csbl-sync` · `/csbl-skills:csbl-correct`

---

## Empirical Benchmark Evidence (368 Blind 3-LLM Judgments)

### Suite F — v2.5 Korean Report Writing Upgrade & Template-Fidelity Gate (Controlled A/B: 26 Blind Judgments + 12-File Mechanical Audit)
Evaluated high-signal Korean technical report principles inspired by [`JangHyun-bin/korean-report-skills`](https://github.com/JangHyun-bin/korean-report-skills) (Apache-2.0, re-implemented cleanly in zero-dependency MIT Python preserving CSBL's `0 em-dash` invariant):

| Experiment / Check | Control (`csbl-korean-writing-style` v1.0) | Treatment (`v2.0` + `ko_report_guard`) | Measured Impact | Decision |
|---|---|---|---|---|
| **K1 (DILI Interim Report, Codex + Gemini)** | Codex `78.00`, Gemini `86.50` (Mean `82.25`) | Codex **`85.00`**, Gemini **`88.00`** (Mean **`86.50`**) | **`+4.25 pts` Mean Peer-2** (`+7.00` Codex, `+1.50` Gemini) | **Adopted** (`csbl-korean-writing-style` v2.0) |
| **K1-b (ADME Interim Report, Blind Score + Pairwise)** | Mean Peer-2 `87.75` (`KRS=1, KRG=1`), Pairwise `1/4` | Mean Peer-2 `87.50` (`KRS=0, KRG=0`, Judge Peer `+0.5` both), Pairwise **`3/4` (75%)** | **Combined 4-pair Mean `+2.00 pts` (`85.00→87.00`), 75% Blind Pairwise Win Rate, `0` lint defects** | **Adopted** (`ko_report_guard.py` wired into `csbl guard`) |
| **K2 (12 Real Korean Deliverables Mechanical Scan)** | 49 spoken contractions (`됐다`/`했다`), 1 register mix, 1 heading jump | **`49/49` auto-fixed in `3.27 ms/file`** (0 false corruptions in code/quotes) | **Zero-LLM `<4 ms` Korean polish + structural ref check** | **Adopted** + unit-tested in `csbl verify --strict` |
| **`korean-report-doc` Node/Playwright HTML Builder** | CSBL already ships native HWPX + PPTX + standalone HTML + Chrome QA | Adding Node 20 + Playwright + KaTeX bundle duplicates existing kits | Heavy runtime deps without HWPX/PPTX support | **Rejected** full rewrite; **Adopted** inline `실측/구현됨/미측정` states & `csbl template-check` render fidelity gate |

### Suite E — v2.4 Tier-1 PI & Bio-Pipeline Skills (4 New Skills × 3 LLMs = 12 Runs, 36 Blind Judgments, Round 1 `medium` Effort)
All 4 new Tier-1 skills passed 100% completion (`12/12`), `0` High auto issues, `0` AI clichés, and `0` em-dashes on Round 1 straight out of the box:

| New Tier-1 Skill (`medium` effort, Round 1) | Codex (Auto / Peer-2 / Time) | Claude `sonnet` (Auto / Peer-2 / Time) | Gemini `4-neon` (Auto / Peer-2 / Time) | Round 1 Winner |
|---|---:|---:|---:|---|
| **`csbl-literature-radar`** *(4-Paper CSBL Radar + Leakage Audit)* | `40.0` / **96.25** / `141s` | `40.0` / **89.25** / `88s` | `40.0` / **90.75** / `152s` | **Codex (`96.25`)** |
| **`csbl-student-mentoring-review`** *(PhD Draft w/ 5 Planted Flaws)* | `36.7` / **92.92** / `140s` | `40.0` / **91.25** / `84s` | `40.0` / **92.50** / `126s` | **Codex (`92.92`)** |
| **`csbl-grant-narrative-writer`** *(MFDS 15억 AI-NAMs Proposal)* | `38.0` / **90.50** / `255s` | `40.0` / **83.00** / `91s` | `38.0` / **86.25** / `226s` | **Codex (`90.50`)** |
| **`csbl-gem-omics-pipeline`** *(GEM EGC + DTU + TF Repressor SOP)* | `34.0` / **85.00** *(Judge 51.0)* / `222s` | `40.0` / **87.50** / `130s` | `40.0` / **84.25** / `150s` | **Claude (`87.50`)** |

*(Auto-audit findings immediately folded back into v2.4.0 `SKILL.md`: explicit `- [ ]` pre-submission checklist requirement in `csbl-grant-narrative-writer` and mandatory Track summary Markdown table in `csbl-gem-omics-pipeline`.)*

### Suite D — 5-Domain × 3-Model × 4-Effort Benchmark (60 Cells / 180 Blind Judgments)
Controlled benchmark across **5 flagship scientific workflows** (`E1` Referee Review, `E2` KO→EN Manuscript Translation, `E3` 16:9 Proposal Figure, `E4` National Gov Proposal Kit [SVG+HWPX+PPTX], `E5` Research Report Bundle [HWPX+PPTX+Nature Plot]) comparing `low`, `medium`, `high`, and `xhigh` reasoning efforts:

| Model | Effort | E1 Referee | E2 KO→EN | E3 16:9 Fig | E4 Gov Kit | E5 Report | **5-Domain Mean Peer-2** | Avg Time (s) | OK | Self-Bias Δ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Codex (`gpt-6.2-sol`)** | `low` | 96.50 | 93.25 | 89.05 | 84.08 | 78.92 | **88.36** | 207.1s | 5/5 | `-2.20` |
| **Codex (`gpt-6.2-sol`)** | **`medium`** | **97.00** | 91.75 | 90.05 | **87.33** | 83.67 | **🏆 89.96** | **310.3s** | **5/5** | **`-1.10`** |
| **Codex (`gpt-6.2-sol`)** | `high` | 96.00 | **95.25** | 89.30 | 82.08 | 86.42 | **89.81** | 365.3s | 5/5 | `-0.85` |
| **Codex (`gpt-6.2-sol`)** | `xhigh` | 94.00 | 95.00 | **91.10** | 83.25 | 85.67 | **89.80** | 422.8s | 5/5 | `-1.75` |
| **Claude (`sonnet`)** | `low` | 92.00 | 91.00 | 88.85 | 78.42 | 85.00 | **87.05** | **113.8s** | 5/5 | `+1.40` |
| **Claude (`sonnet`)** | **`medium`** | 89.75 | 91.00 | 86.10 | 83.67 | **93.00** | **🏆 88.70** | **185.0s** | **5/5** | **`-0.45`** |
| **Claude (`sonnet`)** | `high` | 92.00 | 89.25 | 89.10 | 58.67 | 92.75 | **84.35** | 353.6s | 5/5 | `+0.40` |
| **Claude (`sonnet`)** | `xhigh` | 91.25 | 87.50 | *FAIL (timeout)* | *FAIL (timeout)* | *FAIL (timeout)* | 35.75 | 504.0s | 2/5 | `+2.12` |
| **Gemini (`4-neon`)** | `low` | 92.00 | 90.00 | 89.45 | 81.75 | 83.75 | **87.39** | 175.4s | 5/5 | `+3.95` |
| **Gemini (`4-neon`)** | **`medium`** | 90.75 | 90.00 | 89.15 | 84.00 | 90.75 | **🏆 88.93** | **248.3s** | **5/5** | **`+4.25`** |
| **Gemini (`4-neon`)** | `high` | 86.00 | 91.50 | 89.15 | 86.08 | 88.25 | **88.20** | 377.0s | 5/5 | `+6.85` |
| **Gemini (`4-neon`)** | `xhigh` | 87.50 | 87.25 | 89.40 | 82.58 | 87.00 | **86.75** | 483.8s | 5/5 | `+5.60` |

#### Task-Specific Model & Effort Cheat Sheet (Data-Backed Recommendations)
| Task Category | Fastest High-Quality Pick | Highest Absolute Quality Pick | Avoid |
|---|---|---|---|
| **All-Around Default (`.env`)** | **Claude `medium`** (`88.70`, `185s`) | **Codex `medium`** (`89.96`, `310s`) / **Gemini `medium`** (`88.93`, `248s`) | Claude `xhigh` (3/5 timeouts) |
| **국제학술지 심사평 (`referee`)** | **Codex `low`** (`96.50`, `89s`) / **Gemini `low`** (`92.00`, `85s`) | **Codex `medium`** (**`97.00`**, `101s`) | Gemini `high` (`86.00`, Bias `+11.0`) |
| **논문 한영 번역 (`KO→EN`)** | **Claude `low`/`medium`** (`91.00`, `58–62s`) / **Codex `low`** (`93.25`, `131s`) | **Codex `high`** (**`95.25`**) / **Gemini `high`** (`91.50`) | Gemini/Claude `xhigh` |
| **연구제안서 16:9 도식 (`proposal-figures`)** | **Codex `medium`** (`90.05`, `156s`) / **Gemini `low`** (`89.45`, `166s`) | **Codex `xhigh`** (**`91.10`**, `424s`) | Claude `xhigh` (timeout) |
| **국가사업보고서 3종 (`gov-proposal-kit`)** | **Gemini `medium`** (`84.00`, `286s`) | **Codex `medium`** (**`87.33`**) / **Gemini `high`** (`86.08`) | Claude `high`/`xhigh` (timeouts) |
| **연구과제 결과보고서 (`research-report`)** | **Claude `medium`** (**`93.00`**, `239s`, Auto `40/40`) | **Claude `medium`** (**`93.00`**) / **Gemini `medium`** (`90.75`) | Codex/Claude `low`, Claude `xhigh` |

---

### Suite A — AI NAMs v2.0/v2.1 Core Deliverables (7 Categories × 3 LLMs = 21 Runs, 63 Blind Judgments)
| Generator LLM | Auto (/40) | Avg Peer-2 (/100) | Gain vs v1.0 | Self-Bias Δ (`self - peer`) |
|---|---:|---:|---:|---:|
| **OpenAI Codex** | **40.0** | **93.7** | **+6.74** | `-1.82` (strict on self) |
| **Claude (`sonnet`)** | **40.0** | **91.7** | **+1.46** | `-0.93` (balanced) |
| **Gemini (`agy`)** | **39.7** | **87.0** | **+4.20** | `+6.75` (lenient on self) |

### Suite B — v2.2 Manuscript KO→EN & PI Workflow Skills (9 Runs, 27 Blind Judgments, Round 1)
| Skill Tested (Round 1) | Codex (Auto / Peer-2 / Δ) | Claude `sonnet` (Auto / Peer-2 / Δ) | Gemini `agy` (Auto / Peer-2 / Δ) | Winner |
|---|---:|---:|---:|---|
| **`csbl-style-editor`** *(KO→EN; formerly `csbl-academic-paper-style-editor`)* | `40.0` / **91.75** / `-3.25` | `40.0` / **91.25** / `+2.75` | `40.0` / **90.25** / `+8.25` | **Codex** *(1.5-pt spread)* |
| **`csbl-grant-rfp-analyzer`** *(2027 AI NAMs RFP)* | `40.0` / **94.25** / `-2.75` | `40.0` / **89.75** / `+2.75` | `40.0` / **86.25** / `+8.75` | **Codex** |
| **`csbl-peer-review-referee`** *(8-Trap Paper)* | `38.0` / **93.75** / `-3.25` | `40.0` / **90.00** / `+6.50` | `40.0` / **89.00** / `+5.00` | **Codex** |

### Suite C — v2.3 Controlled A/B Validation of External Harness Patterns (36 Blind Judgments)
We evaluated patterns from [`google/elephant-goldfish-model`](https://github.com/google/elephant-goldfish-model), [`deepseek-ai/deepseek-harness`](https://github.com/deepseek-ai/deepseek-harness), and [`mattpocock/skills`](https://github.com/mattpocock/skills) under controlled A/B testing—**shipping only what produced verified quantitative gains**:

| Candidate Pattern (Source Repo) | Control (Baseline) | Treatment (Candidate) | Measured Impact | Decision |
|---|---|---|---|---|
| **Stateless Goldfish Triage + Negative-Rule Ledger** (`google/EGM`) | Raw 3-judge dump: `91.75 → 80.50` (`-11.25`, >480s) | Goldfish Triage: `90.25 → 92.50` (`+2.25`, `142s`, Codex `+4.0`) | **`+13.50 pt` swing, `3.4×` faster** | **Adopted** (`refine_loop.py` + `csbl-goldfish-review`) |
| **Deterministic Mechanical Pre-Guard** (`deepseek-harness` + `mattpocock/retro`) | `csbl-peer-review-referee`: Auto `38.0`, Peer-2 `93.75` | Pre-Guard (`0.84 ms`, 0 LLM calls): Auto `40.0`, Peer-2 **`95.50`** | **`+2.0 Auto / +1.75 Peer-2` (≥95!)** | **Adopted** (`csbl guard` auto-wired) |
| **Append-Only `events.jsonl` Resume + Monotonic Rollback** (`deepseek-harness`) | No resume; R2 regression unchecked | Monotonic R1→R2: `91.25 → 91.75`; JSONL resume `0.055 ms` | **`0%` regression, instant resume/fork** | **Adopted** (`run_log.py`, `csbl fork`, `--resume`) |
| **Context-Load Pruning + Manual Utility Split** (`mattpocock/writing-for-agents`) | `8,359` always-loaded chars/turn (22 skills) | `4,913` always-loaded chars/turn (25 skills!) | **`-41.2%` permanent context load** | **Adopted** (`csbl verify --strict`) |
| **Native 3-Tool Plugin Manifests** (`google/EGM` + `mattpocock`) | Symlink script + Claude manifest only | `.codex-plugin/` + `.agents/plugins/` + `.claude-plugin/` + `agy` | **1-line install across all 3 tools** | **Adopted** (6 manifests version-synced) |
| **Pure Positive Copyediting (no banned-word list)** (`mattpocock/writing-for-agents`) | Paired `banned → replacement`: Mean Peer-2 **`90.08`** (`312s`) | Positive-only targets: Mean Peer-2 `89.25` (`347s`) | **`-0.83 pts`, `+11%` slower** | **Rejected** (kept paired ban→replacement rules) |
| **Bloated Unverified Inline Spec Injection** (Exp 1 naive prompt) | Concise brief: Mean Peer-2 **`85.42`** (`209s`) | 19.6k-char brief w/ unverified assumptions: `82.84` (`305s`) | **`-2.58 pts`** *(exposed 8k trunc bug)* | **Rejected** inline; adopted as **interactive Frontier Grilling** + 24k eval window |

---

## Roadmap: PI & Lab Expansion Candidates

- **Shipped in v2.4.0 (Tier 1 Complete)**: `csbl-literature-radar`, `csbl-grant-narrative-writer`, `csbl-student-mentoring-review`, `csbl-gem-omics-pipeline`, and cross-project `csbl-skill-sync` (`csbl sync`).
- **Next — Tier 2 (Quarterly/Semester)**: `csbl-recommendation-letter` (영문/국문 추천서), `csbl-email-correspondence` (저널 편집장·공동연구·CRO 공식 이메일), `csbl-irb-dmp-compliance` (IRB·데이터관리계획 DMP·Zenodo 공개 점검).
- **Private Local Only (Never Public)**: Lab expense sheets, receipt collectors, and internal university budget reconciliation containing student PII stay strictly separated in a private repo (`csbl_skills_private`).

---

## Repository Layout & Governance

```text
csbl_skills/
├── .claude-plugin/          # Native Claude Code plugin & marketplace manifests
├── .codex-plugin/           # Native OpenAI Codex plugin manifest
├── .agents/plugins/         # Native Codex marketplace manifest
├── .gemini/                 # Review styleguide & Negative-Rule Ledger hook
├── bin/csbl                 # Unified CLI entrypoint (`~/.local/bin/csbl`)
├── commands/                # 6 Claude Code plugin slash commands (`/csbl-skills:csbl-*`)
├── skills/                  # 31 `csbl-*` skills (26 auto-invoked + 5 zero-context manual utilities)
├── scripts/                 # `csbl_cli.py`, `correct_engine.py`, `verify_references.py`, `sync_skills.py`,
│                            # `ko_report_guard.py`, `template_fidelity.py`, `run_3llm_compare.py`, `refine_loop.py`,
│                            # `benchmark_efforts.py`, `eval_benchmark.py`, `mechanical_guard.py`, `run_log.py`,
│                            # `distill_template.py`, `evolve_skill.py`, `domain_research.py`, `verify_manifests.py`,
│                            # `doctor.py`, `image_asset_gen.py`
├── docs/                    # `RULE_ENFORCEMENT_TABLE.md`, `PREFLIGHT_PROTOCOL.md`, `NEGATIVE_RULE_LEDGER.md`,
│                            # `ONBOARDING.md`, `EVOLUTION_GUIDE.md`
├── benchmarks/              # Calibrated AI NAMs benchmark topic pack (`T3_ai_nams`) & 7-kind rubrics
├── GLOSSARY.md              # Canonical CSBL scientific & harness vocabulary
├── CLAUDE.md / AGENTS.md / GEMINI.md   # Lean tool-specific navigation pointers
├── install.sh / pyproject.toml / requirements.txt / .env.example
└── CHANGELOG.md
```

- [GLOSSARY.md](GLOSSARY.md) · [docs/PREFLIGHT_PROTOCOL.md](docs/PREFLIGHT_PROTOCOL.md) · [docs/NEGATIVE_RULE_LEDGER.md](docs/NEGATIVE_RULE_LEDGER.md) · [docs/ONBOARDING.md](docs/ONBOARDING.md) · [docs/EVOLUTION_GUIDE.md](docs/EVOLUTION_GUIDE.md) · [CHANGELOG.md](CHANGELOG.md)
- **Privacy & Hygiene**: `.env` is git-ignored; `csbl verify --strict` and `csbl evolve` block secrets, PII, and hardcoded local paths automatically.
- **License**: MIT License — see [LICENSE](LICENSE).
