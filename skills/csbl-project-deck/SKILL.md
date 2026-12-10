---
name: csbl-project-deck
version: "2.1"
updated_at: "2026-12-08"
description: >-
  연구과제 선정평가·연차계획·성과보고회(국문) 발표자료 PPTX를 Navy Master v2.1 빌더(`csbl_report_deck.py` / `NavyDeck`),
  자동 10대 품질 감사기(`audit_deck.py` D1–D10), Nature Genetics 직접 그래프로 제작·시각 검수하는 CSBL v2.1 스킬.
---

# CSBL Project & Research Showcase Deck v2.1 (국문 과제·성과보고회 PPTX)

1단계 벤치마크에서 `starter.pptx` 자리표시자 방식(59.7~68.7점) 대비 +11~14점 앞선 `NavyDeck`(`scripts/pptx_navy_kit.py`)에 더해, 실전 국가과제 성과보고회에서 검증된 **Navy Master v2.1 빌더(`scripts/csbl_report_deck.py`, `NavyReportDeck`)**와 **자동 10대 품질 감사기(`scripts/audit_deck.py` D1–D10)**를 통합한 v2.1 규격이다. *(영문 세미나·초청강연 덱은 **`csbl-english-seminar-deck`**을 사용한다.)*

## 표준 6~7장 구성 (평가자 중심)
1. **표지 (`add_cover`)**: 제목 2줄 이내(24자/줄 이하), 핵심 성과 부제, 4열 하단 메타(기간·범위·핵심지표·수행기관).
2. **핵심 성과 및 KPI 달성 현황**: `add_facts_strip()` (4열 KPI 띠) + 네이티브 표(`지표 | 승인 목표 | 확인 실적 | 달성률 | 판정 | 증빙·단서`). 부분달성/미달 항목을 정직하게 명시.
3. **연구 배경·설계 및 다중 모달 아키텍처**: 정책·과학적 근거 + 데이터 분할(개발군/외부군) + 3축 통합 설계.
4. **정량 모델 비교 및 직접 작도 결과 그림**: `ng_plot_kit.py`로 원자료 CSV에서 직접 그린 Nature Genetics 스타일 다중 패널 그래프(`fig_result.png` + `.svg`) 크게 배치 + 우측 핵심 수치·통계 검정 해석.
5. **기전·불확실성·적용범위 심층 분석**: 모달리티 기여도/경로/등각 예측(보류율·확정 정확도) 네이티브 표 + 해석.
6. **한계 진단 및 2차년도 후속 계획**: 현재 한계(소표본·미완료 링테스트·적용범위 외)와 2차년도 구체 대응·마일스톤 표.

## v2.1 품질 게이트 (종료 전 필수)
- **빌더 선택**: 연차/단계/최종평가 및 성과보고회는 `scripts/csbl_report_deck.py`(`NavyReportDeck`: 단일 20색 네이비 팔레트, 5단계 폰트 `44/26/17/14/12 pt`, `<a:ea>` NanumSquare_ac XML 지정, 그림자·발표자 노트 제거로 Keynote 멈춤 방지)를 우선 사용한다(기존 `pptx_navy_kit.py` 호환 유지).
- **전문 도식·수식·이미지 위임**: 구조도/흐름도는 `diagram-design` 또는 `svg-diagram` + `diagram-review`(`PASS`), 제안서형 하이브리드 개념도는 `csbl-proposal-figures` v3.0, 정량 차트는 `csbl-nature-plots`, LaTeX 수식은 `csbl-lecture-bundle/scripts/latex_math_kit.py`(네이티브 OMML), 3D 바이오 삽화는 **Gemini Nano Banana 3 기본**(Antigravity 내장 `image-generator` + `nb3_figure_tools.py matte`, CLI `csbl image` `GEMINI_IMAGE_MODEL=auto` `pro`/`flash`, OpenAI GPT Image 2.6+ 폴백)으로 위임한다.
- 모든 본문 슬라이드: 한 줄 결론형 개조식 헤드메시지(`~임/~함/~음/~됨`, 62자 이내), AI 상투어·줄표(`—`) 0건.
- 모든 수치는 사실표·CSV·JSON과 100% 일치 (미제정 법률 시행일·없는 수치 창작 금지).
- 슬라이드 본문·각주에 선행 논문·DOI·PMID·공식 출처 URL을 인용한 경우 반드시 `csbl ref-check <deck.pptx> --check-urls`로 실존 및 서지 일치(`verdict == PASS`)를 확인한다.
- `python3 <skill_dir>/scripts/audit_deck.py <deck.pptx>`(HIGH 0건) 및 `bash <skill_dir>/scripts/render_pptx_preview.sh <deck.pptx> <_self_check> 130` 실행 후 슬라이드 PNG를 직접 열어 텍스트 겹침·표지 잘림·그림 가독성 확인 후 0결함일 때만 종료한다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-project-deck --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
5. **참고 서식 PPTX/PDF 지정 시 필수 렌더링 검증**: 발주처·기관 지정 발표 서식이 주어진 경우 원본 마스터·슬라이드 비율·폰트·헤더/푸터를 유지하고, 완료 전 `csbl template-check --template <서식파일> --output <생성PPTX> --render-dir ./_template_qa`로 양측 슬라이드를 PNG 렌더링해 나란히 시각 검수(`verdict == PASS`)한다.
