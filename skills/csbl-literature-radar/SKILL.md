---
name: csbl-literature-radar
version: "1.0"
updated_at: "2026-12-07"
description: >-
  PubMed·bioRxiv·PDF 최신 논문을 CSBL(계산시스템생물학·AI 신약개발·대사모델링·NAMs) 관점으로 브리핑해
  우선순위 매트릭스, 저널클럽 심층 카드, 연구실 적용 아이디어 3건, 검증된 BibTeX를 작성.
  Use for 논문 브리핑, 문헌 동향, 저널클럽, literature radar.
---

# CSBL Literature Radar & Journal Club Synthesizer (`csbl-literature-radar` v1.0)

연구책임자(PI)와 대학원생이 주간·월간 최신 문헌(PubMed, bioRxiv, arXiv, 제공 PDF/초록 묶음)을 **15분 안에 핵심만 파악하고 CSBL 연구실의 다음 실험·모델링 아이디어로 전환**할 수 있도록 구조화된 문헌 브리핑(`literature_radar.md`)과 검증된 BibTeX(`references.bib`)를 작성한다.

## 1. 핵심 원칙 (Zero-Hallucination Bibliography)

1. **서지 정보 날조 절대 금지 & 실존 검증 필수 (Strict Citation Integrity + `csbl ref-check`)**:
   - DOI, PMID, PMCID, arXiv ID, 저자명, 출판 연도, 저널명, 샘플 수, 성능 수치는 **제공된 원문/PDF/실시간 DB 조회에서 직접 확인된 값만** 기재한다.
   - 종료 전 반드시 `csbl ref-check literature_radar.md --bib references.bib --strict --report-md ref_audit.md`로 **Crossref · NCBI PubMed · OpenAlex · DataCite · arXiv 실존 여부, 저자·연도·제목 일치(DOI 하이재킹 차단), 철회(Retracted) 여부를 검증(`verdict == PASS`, `HIGH = 0`)**한다.
   - 네트워크 차단으로 `INCOMPLETE`(exit code 2)가 반환되면 절대 통과로 간주하지 말고, 네트워크 허용 실행 또는 웹 검색으로 실존을 직접 확인하거나 미확인 항목에 `[DOI 확인 필요]`/`[실존 미검증]`을 명시한다.
2. **프리프린트 vs 피어리뷰 구분**: `bioRxiv` / `medRxiv` / `arXiv` 프리프린트는 반드시 `[Preprint - 미심사]` 배지를 명시하고 동료심사 완료 논문과 구분한다.
3. **방법론적 엄밀성 감사 포함**: 단순히 저자 초록의 주장(marketing claim)을 옮겨 적지 말고, **데이터 분할 누수(random vs scaffold/cluster split), 외부 독립 코호트 유무, 베이스라인 공정성, 코드/데이터 공개 여부**를 비판적으로 평가한다.
4. **탈-AI 문체**: `혁신적`, `획기적`, `패러다임 전환`, `게임 체인저`, `극대화`, `시너지`, em-dash(`—`)를 금지하고 정량 근거 중심으로 서술한다.

## 2. 필수 출력 구조 (`literature_radar.md` + `references.bib`)

1. **Executive Radar Header**:
   - 조사 기간/범위, 탐색 키워드(또는 제공 PDF 목록), 스크리닝 편수 → 핵심 선정 편수.
   - 이번 주/이 주제의 **핵심 기술 트렌드 3줄 요약** (무엇이 실제로 작동했고, 무엇이 아직 과장인지).
2. **문헌 우선순위 매트릭스 (Priority Triage Table)**:
   - `순위 | 논문(1저자, 연도, 저널/Preprint) | 핵심 방법론 & 데이터셋 | 핵심 정량 결과(베이스라인 대비) | 코드/데이터 | CSBL 적합도(1–5) | 핵심 한계·주의점`
   - 우선순위 기준: `Relevance(CSBL 핵심 주제 정합성) × Methodological Rigor(검증 엄밀성) × Actionability(즉시 활용 가능성)`.
3. **저널클럽 심층 분석 카드 (Deep-Dive Cards, 상위 1–3편)**:
   - 각 편마다 6개 고정 항목:
     1. **해결하려는 병목 (Research Gap)**
     2. **핵심 아키텍처 / 실험 설계 (Core Method)**
     3. **검증 설계 & 핵심 수치 (Validation & Numbers — `n`, 분할 방식, 외부검증, 통계 검정)**
     4. **재현성·누수 감사 (Code/Data Availability & Leakage Risk)**
     5. **저널클럽 토론 질문 3개 (학생들과 짚어볼 비판적 질문)**
     6. **한 줄 판정 (Adopt / Benchmark Only / Watch / Skip)**
4. **CSBL 연구실 적용 플레이북 (Lab Actionability — 구체적 아이디어 3건)**:
   - 각 아이디어마다:
     - **접목 대상**: CSBL 핵심 파이프라인(예: AI 신약/ADMET 예측, GEM/FBA 대사모델링, 멀티오믹스/이소폼/TF 드라이버, NAMs/QIVIVE 독성 예측).
     - **구체적 적용 설계**: 입력 데이터 → 변경/추가 모듈 → 비교 베이스라인 → 성공 기준(정량 KPI).
     - **2주 파일럿 실행안 (Minimal Viable Test)**: 담당 학생 1명이 2주 내 검증할 수 있는 최소 실험과 예상 리스크.
5. **검증된 BibTeX 블록 (`references.bib`)**:
   - 확인된 서지 정보만 포함한 표준 BibTeX 엔트리(미확인 필드는 빈 값이나 주석 `% [VERIFY]` 처리, 가짜 DOI 절대 생성 금지).

## 3. 종료 전 필수 자가 검수 체크리스트

- [ ] `csbl ref-check literature_radar.md --bib references.bib --strict` 실행 결과 모든 논문의 실존·저자·연도·제목·DOI/PMID/arXiv가 검증 완료(`verdict == PASS`, `HIGH = 0`, 철회 논문 0건, 날조 0건)되었는가?
- [ ] 프리프린트(`[Preprint - 미심사]`)와 피어리뷰 출판 논문이 명확히 구분되었는가?
- [ ] 우선순위 매트릭스, 심층 분석 카드(토론 질문 포함), CSBL 연구실 적용 아이디어 3건(2주 파일럿 포함), BibTeX가 모두 포함되었는가?
- [ ] 각 논문의 데이터 누수·외부검증·코드 공개 여부를 비판적으로 평가했는가?
- [ ] AI 상투어 및 줄표(`—`)가 0건인가?

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

주제 범위나 분석 대상 논문(PDF/DOI 목록 vs 키워드 탐색)이 불명확하면 **1회의 사전 확인(`docs/PREFLIGHT_PROTOCOL.md`)**으로 ① 대상 기간·키워드(또는 첨부 PDF), ② 저널클럽 심층 카드 편수(기본 3편), ③ CSBL 중점 접목 분야(AI 신약/ADMET, GEM/대사공학, 멀티오믹스, NAMs/독성)를 확정한 뒤 작성한다.
