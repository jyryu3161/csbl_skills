---
name: csbl-rebuttal-letter
version: "0.1"
updated_at: "2026-12-06"
description: >-
  국제 학술지 피어리뷰 코멘트에 대한 Point-by-Point Response Letter를 작성하고,
  원고 수정 위치(Page/Line/Figure/Table)와 변경 전후 인용을 100% 대조 검증하는 CSBL 논문 리비전 스킬.
---

# CSBL Point-by-Point Rebuttal Letter (Blueprint v0.1)

## 핵심 절차
1. **리뷰어 코멘트 원자화**: Reviewer 1/2/3의 각 문단을 Major/Minor 번호(`R1-M1`, `R1-m2`)로 누락 없이 분해한다.
2. **근거·실험 매핑 표 생성**: 각 항목별 `[수용 / 부분수용 / 정중반박]`, 추가 실험·분석 근거, 원고 수정 위치(`Section, p.X, lines Y-Z`, `Fig. X`, `Supplementary Table X`)를 매핑한다.
3. **응답서 초안 작성**:
   - 문체: 공손하되 방어적이지 않고 데이터 우선(`We thank the reviewer for raising this important point. To address this, we performed...`).
   - 모든 수정 사항은 응답서 본문 안에 **수정 후 발췌문(block quote)**을 직접 수록해 리뷰어가 원고를 뒤지지 않아도 확인 가능하게 한다.
4. **정합성 및 참고문헌 실존 감사 (필수)**: `csbl-style-editor`(CSBL style 교정)와 연계해 응답서의 수치·인용문·그림 번호가 수정본 DOCX(Clean/Tracked)와 100% 일치하는지 교차 검증하고, 리비전 과정에서 신규 추가하거나 인용한 모든 참고문헌·DOI·PMID·arXiv가 실제 존재하는지 `csbl ref-check <response_to_reviewers.md>`(Crossref/PubMed/OpenAlex/arXiv 실존·저자·연도·제목 대조, `verdict == PASS`)로 반드시 검증한다. 기억에 의존한 신규 문헌 추가를 절대 금지하며, 오프라인(`INCOMPLETE`, exit 2) 상태에서는 검증 완료로 보고하지 않는다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-rebuttal-letter --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
