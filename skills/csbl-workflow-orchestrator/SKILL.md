---
name: csbl-workflow-orchestrator
version: "2.5"
updated_at: "2026-12-08"
description: >-
  CSBL 최상위 워크플로우 오케스트레이터(v2.4). 불명확한 요청·교과목 개설 계획서(개설학기·평가비율 % 사전 설문)를
  Frontier Grilling으로 확정한 뒤 도메인 조사(facts.md) -> 단일/3-LLM 비교 -> Pre-Guard -> Goldfish Triage
  고도화(>=95) -> 템플릿 추출·진화까지 일괄 지휘.
---

# CSBL Cross-LLM Workflow Orchestrator (`csbl-workflow-orchestrator` v2.4)

Antigravity(Gemini), Claude Code, OpenAI Codex **어느 도구에서 시작하든 동일한 사업화급 파이프라인**을 지휘한다. 상세 규격은 `docs/PREFLIGHT_PROTOCOL.md`, `GLOSSARY.md`, `docs/NEGATIVE_RULE_LEDGER.md`를 참조한다.

## 1. Frontier Design-Tree Grilling (작업 전 불명확성 해소)

사실 조회(파일·CSV·문헌·법령 확인)는 에이전트가 직접 수행하고, **인간 의사결정만** 아래 형식으로 1라운드에 묶어 확인한다(`"예"` 한 마디로 추천안 전체 수락 가능):

```text
❓ Q1 - 도메인·최신 자료 사전 조사: 제공 자료만 쓸까요, 최신 규제(FDA/OECD/식약처·계류 법안)·벤치마크를 조사해 facts.md를 먼저 고정할까요?
➡️ 추천: 도메인 사전 조사 후 출처 기반 facts.md 확정

❓ Q2 - 실행 엔진 및 목표 품질: 현재 도구 단독(single)으로 진행할까요, Claude·Codex·Gemini 3-LLM 비교 후 Goldfish Triage 2-3라운드 고도화(목표 Peer-2 >= 95, 자동 롤백)로 진행할까요?
➡️ 추천: 핵심 산출물은 3-LLM Arena + 최대 3라운드(목표 95점), 일반 작업은 single + 2라운드

❓ Q3 - [교과목 개설 계획서·개발 결과보고서·강의계획서 작성 시 필수] 개설 학년도·학기, 대상 학년·학기, 평가 항목 및 반영 비율(합계 100%), 형성평가·AI 규정을 먼저 확정할까요?
➡️ 추천: 미지정 항목만 1라운드 사전 설문(`course_intake_survey.md`)으로 확정 후 `course_spec.json` 잠금(`course_spec_guard.py`) → 집필 착수
```

## 2. 작업 유형별 `csbl-*` 스킬 라우팅

| 요청 유형 | 연결 스킬 | `--kind` |
|---|---|---|
| CSBL style 교정 (논문 영문 교정 · 한영 번역 · 커버레터) | `csbl-style-editor` | `manuscript` |
| 교과목 개발 계획서·결과보고서 (서식1·2 HWPX+도식) | `csbl-gov-proposal-kit` + `csbl-course-syllabus-quiz` (`R13` 사전 설문 필수) | `report_bundle` |
| 국가사업 계획서 그림+A4 HWPX+BK21 PPTX | `csbl-gov-proposal-kit` | `proposal_figure` / `report_bundle` |
| 연구제안서 16:9 도식(SVG+PNG) | `csbl-proposal-figures` | `proposal_figure` |
| 과제 결과보고서(HWPX+PPTX+그래프) · Nature 플롯 | `csbl-research-report`, `csbl-nature-plots` | `report_bundle` |
| 3종 대학 강의 통합 패키지(30~40장 PPTX+Colab+HTML) · 기존 PPTX 변환 | `csbl-lecture-bundle` (단일 강의 덱은 `csbl-lecture-deck`) | `deck` |
| 영문 세미나·초청강연 편집형 PPTX (Slide Master + 100점 QA) | `csbl-english-seminar-deck` | `deck` |
| 국문 과제·성과보고회 PPTX · 학회 구두발표 · 이미지→PPTX 복원 | `csbl-project-deck` (`NavyReportDeck` v2.1), `csbl-research-talk`, `csbl-image-to-pptx` | `deck` |
| 인터랙티브 HTML 강의노트 · 의사결정 분석 HTML | `csbl-interactive-html`, `csbl-analysis-report` | `interactive_html` |
| RFP 전략 분석 · 학술지 심사평 · 실라버스/시험 · 특허 | `csbl-grant-rfp-analyzer`, `csbl-peer-review-referee`, `csbl-course-syllabus-quiz`, `csbl-patent-disclosure` | `pi_document` |
| 리버틀 · 회의록 · ML 재현성 감사 · 개념 설명 영상 | `csbl-rebuttal-letter`, `csbl-lab-meeting-minutes`, `csbl-ml-reproducibility-audit`, `csbl-explainer-video` | `pi_document` |
| 반복 실수 구조적 근절 (`pstack /correct`) | `csbl-correct` (`csbl correct mine\|scaffold\|record\|audit`) | — |
| 수동 유틸리티 (컨텍스트 0 부하) | `/csbl-goldfish-review`, `/csbl-handoff`, `/csbl-drift-check`, `/csbl-skill-eval`, `/csbl-sync` | — |

## 3. 실행 워크플로우 (`csbl` CLI v2.3)

```bash
# 1) 도메인 조사 -> 3-LLM 비교(--resume) -> Mechanical Guard -> Goldfish Triage 3라운드(>=95) -> 템플릿 추출
csbl run \
  --skill csbl-project-deck --kind deck \
  --research-topic "AI NAMs 간독성 QIVIVE 및 OECD QAF 최신 규제 동향" \
  --brief ./work/prompt.md --mode compare --rounds 3 --target 95.0 --resume --distill \
  --out-dir ./work/arena_run

# 2) What-If 분기(기존 라운드에서 다른 전략/모델 실험)
csbl fork --from-dir ./work/arena_run/codex --out-dir ./work/arena_branch_claude --label try_claude_refiner

# 3) 95+ 우승 템플릿을 csbl_skills GitHub 저장소에 반영
csbl evolve --skill csbl-project-deck --from-template ./work/arena_run/distilled_template --name gold_v1 --apply --push
```

## 4. 완료 보고 체크리스트
- [ ] `facts.md` 및 `GLOSSARY.md` 정합성 확인 (미시행 계류 법안 오기 0건)
- [ ] 참고문헌·인용·BibTeX가 포함된 작업은 `csbl ref-check <산출물> [--check-urls]` 실존·서지 일치·철회 검증 통과 (`verdict == PASS`, `HIGH = 0`; 오프라인 exit 2를 통과로 간주 금지)
- [ ] `csbl guard` 잔여 결함 0건, `Auto High = 0`, `Peer-2 >= 목표 점수` (`Self-Bias Δ` 병기)
- [ ] `events.jsonl` 로그 + 우승 산출물 + `distilled_template/` 경로 안내
