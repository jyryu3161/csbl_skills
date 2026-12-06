---
name: csbl-workflow-orchestrator
version: "2.2"
updated_at: "2026-12-06"
description: >-
  CSBL 전 작업의 최상위 지휘(Orchestrator) 스킬. 요청이 불명확할 때 사전 스코핑 질문(단일 툴 vs 3-LLM 비교,
  반복 라운드 1~3회, 목표 점수 90~95+, 도메인·최신 자료 사전 조사 여부)을 먼저 확인하고,
  도메인 자료조사(facts.md) -> 단일 또는 Claude·Codex·Gemini 3-LLM 동시 비교 -> 2~3라운드 체크리스트 고도화 ->
  우승 산출물·프롬프트 템플릿 추출(distill) 및 csbl_skills GitHub 지속 진화(evolve)까지 일괄 수행한다.
  Use for 최고 품질 제작, 3개 LLM 비교 실행, 라운드 반복 개선, 템플릿 고도화, 스킬 오케스트레이션,
  새 작업 기획부터 검수까지, or $csbl-workflow-orchestrator.
---

# CSBL Cross-LLM Workflow Orchestrator (`csbl-workflow-orchestrator` v2.2)

Antigravity(Gemini), Claude Code, OpenAI Codex **어느 도구에서 시작하든 동일한 최상위 품질 파이프라인**을 지휘하는 메타-오케스트레이터 스킬이다. 상세 프로토콜은 저장소 루트의 `docs/PREFLIGHT_PROTOCOL.md`를 따른다.

## 1. 작업 착수 전 Pre-Flight Scoping Gate (불명확할 때 반드시 먼저 확인)

사용자 요청에 아래 항목이 명시되지 않았다면 작업을 바로 시작하지 말고 **간결한 확인 질문 1회**로 합의한 뒤 진행한다(사용자가 `"기본값으로 진행"`을 원하면 권장값을 즉시 적용).

1. **적용 스킬 및 산출물 포맷**: 아래 매핑표에서 대상 `csbl-*` 스킬 확인(복합 산출물 가능).
2. **도메인 지식 · 최신 자료 조사 여부 (권장: 예)**:
   - 제공 자료만 사용할지, 아니면 웹/문헌/규제(FDA·OECD·식약처·국회 법안 현황·최신 벤치마크) 사전 조사를 수행해 출처가 고정된 `facts.md`를 먼저 만들지 확인.
3. **실행 엔진 모드**:
   - **단일 실행 (빠름)**: 현재 열린 도구(Antigravity / Claude Code / Codex)에서 직접 제작 + 자가 검수.
   - **3-LLM Arena 비교 (권장 — 핵심 과제·논문·템플릿 확보)**: `claude`, `codex`, `gemini`(`agy`) 3개 툴을 동시 호출해 블라인드 채점(`Peer-2`, `Self-Bias Δ` 분리) 후 **최고 득점안을 우승 템플릿으로 선정**.
4. **반복 개선 라운드 & 목표 점수**:
   - 라운드 수: `1` (초안) / `2` (표준 고도화) / **`3` (제출·사업화급, 권장)**
   - 목표 `Peer-2` 점수: `>= 90` / `>= 93` / **`>= 95` (`Auto High = 0`, 권장)**
5. **우승 프롬프트·템플릿 추출 및 저장소 반영 여부**:
   - 목표 점수 달성 후 `distilled_template/`(재사용 프롬프트·빌드 코드·체크리스트)를 추출할지, `csbl_skills` GitHub 저장소(`csbl evolve`)까지 업데이트할지 확인.

## 2. 작업 유형별 `csbl-*` 스킬 자동 라우팅

| 요청 유형 | 연결 스킬 | 평가 `--kind` |
|---|---|---|
| 논문 영문 교정 · 국문→영문 번역 · 커버레터 | `csbl-academic-paper-style-editor` | `manuscript` |
| 국가사업 계획서 그림+A4 HWPX+BK21 PPTX | `csbl-gov-proposal-kit` | `proposal_figure` / `report_bundle` |
| 연구제안서 16:9 도식(SVG+PNG) | `csbl-proposal-figures` | `proposal_figure` |
| 과제 결과보고서(HWPX+PPTX+그래프) | `csbl-research-report` | `report_bundle` |
| Nature Genetics 스타일 데이터 그래프 | `csbl-nature-plots` | `report_bundle` |
| 과제 선정/성과 발표 PPTX | `csbl-project-deck` | `deck` |
| 대학 국문·영문 강의 PPTX | `csbl-lecture-deck` | `deck` |
| 국제학회 구두발표 PPTX | `csbl-research-talk` | `deck` |
| 인터랙티브 HTML 강의노트 | `csbl-interactive-html` | `interactive_html` |
| 의사결정·기술 분석 HTML 보고서 | `csbl-analysis-report` | `interactive_html` |
| 국가과제 공고문/RFP 전략 분석 | `csbl-grant-rfp-analyzer` | `pi_document` |
| 국제학술지 논문 심사평 (Referee) | `csbl-peer-review-referee` | `pi_document` |
| 15주 강의계획서 · 실습 · 시험/루브릭 | `csbl-course-syllabus-quiz` | `pi_document` |
| 직무발명신고서 · 특허 청구항 초안 | `csbl-patent-disclosure` | `pi_document` |
| 논문 리버틀(Rebuttal) · 회의록 · ML 재현성 감사 | `csbl-rebuttal-letter`, `csbl-lab-meeting-minutes`, `csbl-ml-reproducibility-audit` | `pi_document` |
| 이미지→편집가능 PPTX 복원 / 개념 설명 영상 | `csbl-image-to-pptx`, `csbl-explainer-video` | `deck` |

## 3. 실행 워크플로우 (Antigravity · Claude Code · Codex 동일 명령)

```bash
# 1) (선택) 도메인 지식·최신 자료 사전 조사 -> 출처 기반 facts.md 구축
csbl research --topic "AI NAMs 간독성 예측 및 OECD QAF 최신 규제 동향" --out ./work/facts.md

# 2) 단일 또는 3-LLM 비교 + 최대 3라운드 자동 체크리스트 고도화(>=95) + 우승 템플릿 추출
csbl run \
  --skill csbl-project-deck --kind deck \
  --brief ./work/prompt.md --facts ./work/facts.md \
  --mode compare --rounds 3 --target 95.0 --distill \
  --out-dir ./work/run_arena

# 3) 95점+ 달성한 우승 템플릿·학습 규칙을 csbl_skills 저장소에 반영 (드라이런 -> 적용/푸시)
csbl evolve --skill csbl-project-deck \
  --from-template ./work/run_arena/distilled_template \
  --name ai_nams_gold_v1 --apply --push
```

- **논문 번역·교정 3-LLM 비교 시**:
  ```bash
  python3 <repo>/skills/csbl-academic-paper-style-editor/scripts/run_3llm_manuscript_loop.py \
    --mode translate --input draft_ko.md --track ML_AI --agents claude,codex,gemini --out-dir ./work/ms_arena
  ```
- **이미 만들어진 산출물 이어서 2–3라운드 개선 시**:
  ```bash
  csbl refine --kind deck --run-dir ./work/existing --facts ./work/facts.md \
    --generator codex --max-rounds 3 --target 95.0
  ```

## 4. 완료 보고 및 자가 검수 체크리스트

- [ ] Pre-Flight 합의 사항(모드·목표점수·라운드·자료조사 범위) 준수 확인
- [ ] `facts.md` 수치·규제 현황(계류 법안 vs 시행 법령 구분)과 최종 산출물 100% 일치 확인
- [ ] `Auto High = 0` 및 `Peer-2 >= 목표점수` (`Self-Bias Δ` 별도 병기) 달성 확인
- [ ] 우승 산출물 경로 + `distilled_template/`(재사용 프롬프트·체크리스트) + 선택적 `csbl evolve` 반영 안내 제시
