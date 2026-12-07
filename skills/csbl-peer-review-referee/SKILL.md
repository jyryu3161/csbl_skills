---
name: csbl-peer-review-referee
version: "1.0"
updated_at: "2026-12-06"
description: >-
  국제학술지 논문 심사평(Decision, Summary, Leakage/Reproducibility Audit Matrix, Major/Minor Comments, Editor Note)을
  학술 영문으로 작성. Use for 논문 심사평, peer review, referee report, 모의 심사.
---

# CSBL International Journal Peer-Review Referee (`csbl-peer-review-referee` v1.0)

교수·PI가 국제학술지 심사 요청을 수행하거나, 우리 연구실 투고 직전 원고를 **사전 모의 심사(Pre-Submission Mock Review)**할 때 사용하는 전문가 심사평 작성 스킬이다. Claude Code · OpenAI Codex · Antigravity(Gemini)에서 동일하게 실행한다.

## 1. 심사 원칙 (Rigorous, Constructive, Evidence-Anchored)

1. **근거 위치 명시 및 인용 문헌 실존 확인 필수**: 모든 Major/Minor 지적은 원고의 정확한 위치(Section, Paragraph, Table/Figure, exact metric)를 인용한다. 심사평에서 추가 비교·인용을 권고하는 선행 논문·벤치마크를 언급하거나 원고 참고문헌의 실재 여부를 점검할 때는 반드시 `csbl ref-check` 또는 실시간 Crossref/PubMed/OpenAlex/arXiv 조회로 실존 여부·저자·연도·제목·철회 여부를 확인한다(기억에 의존한 가짜 논문 추천 절대 금지).
2. **방법론·통계·누수 우선 검증**: 문체 트집보다 ① 데이터 누수(random split vs scaffold/temporal/external split), ② 베이스라인 공정성(동일 피처/하이퍼파라미터 튜닝 여부), ③ 통계 검정·다중비교 보정·신뢰구간·표본 수(`n`), ④ 외삽/적용영역(Applicability Domain) 및 불확실성 정량화, ⑤ 코드·데이터·체크포인트 재현성(FAIR)을 최우선으로 감사한다.
3. **건설적 대안 제시**: 모든 Major Comment마다 "왜 치명적인가(Impact)"와 "저자가 어떤 추가 실험·재분석·수정을 하면 해결되는가(Actionable Remedy)"를 반드시 함께 적는다.
4. **학술 심사 에티켓 & 탈-AI 영문**: 공격적·감정적 어조를 피하고, AI 상투어(`delve`, `paramount`, `holistic`, `leveraging`, `underscored`, `albeit`, `Critically,`, `Nevertheless,`) 및 em-dash(`—`)를 완전히 배제한다.

## 2. 필수 출력 구조 (`referee_report.md`)

1. **Recommendation & Executive Summary (for Authors)**
   - Recommended Decision (`Accept` / `Minor Revision` / `Major Revision` / `Reject & Resubmit` / `Reject`) + 원고 핵심 기여 1문단 요약 + 강점(2–3개)과 결정적 보완 필요 사항(2–3개) 균형 서술.
2. **Methodological, Statistical & Reproducibility Audit Matrix (Markdown Table)**
   - `Audit Domain | Status (Pass / Concern / Critical) | Manuscript Evidence | Required Action`
   - 필수 감사 항목: Data Splitting & Leakage, External Validation, Baseline Fairness, Statistical Testing & Sample Size (`n`), Uncertainty / Applicability Domain, Code & Data Reproducibility, Claim-to-Evidence Alignment.
3. **Major Comments (Numbered: Major 1, Major 2, ...)**
   - 각 항목 구성:
     - **Location & Evidence**: 원고의 정확한 섹션·수치 인용
     - **Concern**: 과학적/방법론적 문제의 본질
     - **Suggested Action**: 저자가 수정본에서 수행해야 할 구체적 검증·분석·수정 기준
4. **Minor Comments (Numbered: Minor 1, Minor 2, ...)**
   - 표/그림 가독성, 축·단위·오차막대/`n` 누락, 용어 불일치, 과장된 표현(hedging 조정), 참고문헌 보강.
5. **Pre-Decision Verification Checklist (`- [ ]`)**
   - 재심(R1) 시 저자 리버틀에서 반드시 확인할 통과 기준 체크리스트.
6. **Confidential Comments to the Editor**
   - 저널 스코프 적합성, 참신성(Novelty), 윤리·이해상충/데이터 신뢰성 우려 여부, 최종 판정 근거를 편집장용으로 1문단 간결 정리.

## 3. 종료 전 필수 자가 검수 체크리스트

- [ ] 원고의 모든 인용 수치·표본 수·모델명·섹션명이 100% 정확하며, 심사평에 언급한 모든 참고문헌(및 원고 참고문헌 점검 결과)이 `csbl ref-check`로 실존 검증되었는가(날조된 인용 0건)?
- [ ] Audit Matrix, Major Comments(원인+구체적 해결책), Minor Comments, Confidential Note to Editor가 모두 포함되었는가?
- [ ] em-dash(`—`) 0건, AI 금지 어휘(`delve`, `paramount`, `underscored`, `leveraging`, `holistic`, `albeit`, `Critically,`) 0건인가?
- [ ] 논조가 객관적·전문적이며 실제 국제학술지 투고 시스템(ScholarOne/Editorial Manager)에 바로 입력 가능한 수준인가?

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-peer-review-referee --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
