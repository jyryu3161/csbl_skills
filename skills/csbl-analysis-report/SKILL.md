---
name: csbl-analysis-report
version: "2.0"
updated_at: "2026-12-06"
description: >-
  계산·실험 데이터 분석 결과를 의사결정자용 Executive Summary와 학술 논문형 본문, 7열 의사결정 권고표,
  가정 등록부, Base64 내장 자립형 HTML(다운로드·오프라인 완벽 호환)로 작성하는 CSBL 통합 분석 보고서 스킬.
  Use for HTML 분석 보고서, 기술 검토 보고서, 컨설팅+논문형 리포트, decision-grade report, or $csbl-analysis-report.
---

# CSBL Unified Analysis & Decision-Grade HTML Report (`csbl-analysis-report` v2.0)

기존 4종 분석 보고서 스킬(`analysis-report`, `korean-analysis-report`, `consulting-paper-report`, `decision-grade-report`)의 장점을 하나로 통합해 **Claude Code · OpenAI Codex · Antigravity(Gemini)** 어디서나 동일 품질로 단일 자립형(standalone) HTML 기술·의사결정 보고서를 생성한다.

## 1. 이중 독자 구조 (Executive Summary + 학술 논문 본문)

하나의 HTML 문서로 **의사결정자**(앞 2화면)와 **기술 검증자**(전체 본문) 모두를 만족시킨다.

1. **표지 & 문서 관리표**: 제목, 부제, 작성팀, 작성일, 버전, 데이터 범위, 재현성 정보(seed, 표본 수 `N`).
2. **Executive Summary**:
   - 1문단 현황 요약
   - 3–5개 핵심 KPI 카드 (값 + 단위 + 비교 기준/신뢰구간)
   - 3–5개 핵심 발견 (각 항목에 수치와 본문 섹션/그림 교차 참조 `§3`, `그림 1`)
   - **7열 의사결정 권고표 (Decision Row Test)**:
     `대상(ID) | 근거 등급(계산/문헌/병합) | 효과 크기(제약조건 명시) | 인과 메커니즘 | 반론·실패모드 | 실행 경로·난이도 | 우선순위(우선/중기/검토)`
3. **초록 & 키워드**: 목적 → 방법 → 핵심 수치 → 해석.
4. **자동 목차 & 번호 매긴 본문 (`§1` ~ `§8`)**:
   `1. 배경과 목적` → `2. 데이터와 분석 방법` → `3. 분석 결과` → `4. 모델·벤치마크 검증` → `5. 부정적·중립적 결과 및 민감도 분석` → `6. 한계 및 교란 변수` → `7. 후속 실험·데이터 제안` → `8. 결론 및 참고문헌(DOI/URL)`.
5. **부록 A — 가정 등록부 (Assumption Register)**: `ID | 가정 내용 | 적용 값 | 근거(문헌/측정/가정) | 신뢰도 | 결과 민감도`.
6. **부록 B — 산출 파일 및 재현 명령어**: CSV, 코드, 그림 파일 경로 및 실행 커맨드.

## 2. 과학적 정직성 및 제약 결합 원칙 (Decision-Grade Rules)

- **제약 조건 결합 표기**: 사용자가 선택한 임계값·허용오차·유의수준 하에서 계산된 값은 반드시 열 제목이나 캡션에 제약을 함께 적는다(예: `기준 대비 95% 수율 구간에서의 flux`).
- **반론(Counter-argument) 열 필수**: 모든 권고 행에 실패 가능성(기질 저해, 외삽 한계, 미측정 교란 변수 등)을 솔직히 기입한다.
- **부정적 결과도 독립 발견으로 보고**: 유의하지 않거나 기대와 반대인 결과를 숨기지 않고 독립 소절이나 표 행으로 기록한다.
- **모든 수치에 검정·추론 단위·보정 명시**: 표본 수 `n`, 통계 검정명, 다중비교 보정(FDR/Bonferroni), 신뢰구간(95% CI 또는 P10–P90)을 병기한다.
- **3단계 상태 인라인 표기 (`csbl-korean-writing-style` v2.0)**: 추정을 실측처럼 쓰지 말고 핵심 수치·모듈 옆에 `실측` / `구현됨` / `미측정` 상태를 인라인으로 명시하며, 이전 보고와 평가·분할 기준이 바뀌었으면 직접 비교 불가 한계를 함께 고지한다.
- **불일치 숨김 금지**: 파일 간 수치가 다르면 재계산 후 조정표(Reconciliation Table)를 공개한다.

## 3. 패키징 및 시각화 규격 (3-LLM 범용)

- **본문·표·캡션**: 한국어(영문 요청 시 영문). `csbl-korean-writing-style` v2.0(결과 우선 BLUF, 명사구 제목, 문어체 어미, 광의 고유어→협의 한자어, 구어체·의인화·군더더기 배제)을 준수하고 `csbl guard <파일> --apply`를 실행한다. **그림 내부 축·범례·주석**: 영문 권장(한글 폰트 깨짐 방지 및 저널 재활용 용이).
- **직접 작도 원칙**: 모든 정량 데이터 그래프는 원자료 CSV/JSON에서 `csbl-nature-plots` 규격(300 dpi PNG + 편집가능 SVG, Okabe-Ito 팔레트, 상·우 스파인 제거)으로 직접 생성한다. 개념 모식도·바이오 삽화가 필요한 경우에만 **`csbl-proposal-figures` v3.0**의 **Gemini Nano Banana 3 기본 하이브리드 파이프라인**(내장 `image-generator` 또는 `csbl image` → `nb3_figure_tools.py matte`·`bbox-audit`)을 사용한다.
- **단일 자립형 HTML 필수**: 모든 `<img src="data:image/png;base64,...">`를 base64로 내장해 오프라인·이메일·웹브라우저 어디서나 그림이 깨지지 않게 배포한다(`localStorage`·외부 CDN 스크립트 금지).
- **문체 규칙**: 이모지 금지, 작업 과정 나레이션("1차 분석에서는 ~를 해보았다") 금지, AI 상투어(`혁신적`, `획기적`, `극대화`, `압도적`)와 em-dash(`—`) 금지.
- **참고 서식 지정 시 렌더링 검증**: 특정 HTML/PDF/HWPX/DOCX 보고서 서식을 참고하도록 요청받은 경우 반드시 `csbl template-check --template <서식> --output <생성파일> --render-dir ./_template_qa`로 양측을 렌더링해 나란히 비교 PNG를 시각 검수한다.

## 4. 종료 전 필수 자가 검수 체크리스트

- [ ] HTML 내 외부 이미지 깨짐(`{{artifact:...}}` 미치환, 상대경로 `src="fig.png"`) 0건 — 모든 그림 Base64 내장 확인
- [ ] 권고표 7열(특히 인과 메커니즘 + 반론/실패모드) 및 부록 A 가정 등록부 완비
- [ ] 본문·표·Executive Summary 간 수치 100% 일치
- [ ] 헤드리스 Chrome으로 1440px(데스크톱) 및 420px(모바일) 렌더 확인 — 가로 넘침·표 잘림 0건
- [ ] `§8 참고문헌(DOI/URL)` 및 본문 인용 문헌 전체가 `csbl ref-check <report_standalone.html> --check-urls`로 실존·서지 일치·철회 여부(`verdict == PASS`, `HIGH = 0`) 검증을 통과했는가?
- [ ] AI 상투어·em-dash(`—`)·이모지 0건

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-analysis-report --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
