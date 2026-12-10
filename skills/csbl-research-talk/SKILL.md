---
name: csbl-research-talk
version: "2.1"
updated_at: "2026-12-08"
description: >-
  국제학회·세미나·랩미팅 구두발표 PPTX(영문 또는 국문)를 Assertion-Evidence 학술 규격 프로그래매틱 빌더(`academic_talk_kit.py`)와
  Nature Genetics 직접 그래프로 제작하고 렌더링·시각 검수까지 마치는 CSBL v2.0 스킬.
---

# CSBL Academic Research Talk v2.0 (학회·세미나 구두발표)

1단계 벤치마크에서 `academic-pptx`가 `csbl-research-talk` (`starter.pptx`)를 +11.3점 앞선 결과와 3-LLM의 모든 High 지적(표지 3줄 넘침, ASCII 텍스트 표 금지, 4장 분량 부족)을 반영해 7~8장 정식 국제학회 발표 규격으로 업그레이드한 v2.0 스킬이다.

## 표준 7~8장 국제학회 발표 아크
1. **Cover (`add_cover`)**: 자동 크기 조절 네이비 헤더(절대 넘침 없음) + Key Finding 요약 + 소속·코호트 요약.
2. **Motivation & Regulatory/Scientific Gap**: 기존 접근법의 정량 한계와 본 연구의 핵심 연구 질문(Research Question).
3. **Study Design & Multi-Modal Framework**: 데이터셋 분할(개발군 vs 독립 외부군), 모달리티 통합 아키텍처, 검증 기준.
4. **Controlled Quantitative Benchmark (Native PPT Table)**: `add_table()` 네이티브 표로 모델별 5-fold CV / 외부 평가군 성능 및 대응 통계 검정 *P*값 제시 (**ASCII 파이프 표 절대 금지**).
5. **Primary Evidence (Direct Nature Genetics Plot)**: `ng_plot_kit.py`로 원자료 CSV에서 직접 그린 다중 패널 그래프 크게 배치 + 우측 핵심 정량 해석.
6. **Uncertainty / Conformal Coverage & Modality Ablation**: 신뢰 포함률·판정보류율·모달리티별 ΔAUROC 기여도 분석.
7. **Limitations & Year-2 Outlook / Take-Home**: 명시적 한계(좌측) + 2차년도 확장 로드맵 & Take-Home Message(우측), 발표자 노트 포함.

## v2.1 품질 게이트 (종료 전 필수)
- **편집형 영문 세미나 덱 연계**: 영문 초청강연·세미나 발표에서 PowerPoint/Keynote 직접 편집성과 100점 품질 게이트가 중요하면 **`csbl-english-seminar-deck`**(`csbl_seminar_en.py` + `deck_quality_gate.py`, 1-shape flat Slide Master, Keynote 무멈춤)을 우선 사용한다.
- **전문 도식·수식·이미지 위임**: 아키텍처/흐름도는 `diagram-design`/`svg-diagram` + `diagram-review`(`PASS`), 제안서형 하이브리드 개념도는 `csbl-proposal-figures` v3.0, 정량 차트는 `csbl-nature-plots`, LaTeX 수식은 `csbl-lecture-bundle/scripts/latex_math_kit.py`(네이티브 OMML), 3D 바이오 삽화는 **Gemini Nano Banana 3 기본**(내장 `image-generator` + `nb3_figure_tools.py matte` 또는 `csbl image` `GEMINI_IMAGE_MODEL=auto`, OpenAI GPT Image 2.6+ 폴백)으로 위임한다.
- ASCII 텍스트 표 0건(반드시 `add_table()`), 모든 슬라이드에 주장형 영문/국문 제목(Assertion Title) + 표본 수·단위·통계 검정 명시.
- **참고문헌·각주 실존 검증 필수**: 슬라이드 본문·각주·발표자 노트에 인용된 모든 선행 논문(DOI/PMID/저자·연도)은 반드시 `csbl ref-check <talk.pptx>`로 실존 여부와 서지 일치(`verdict == PASS`)를 확인한다.
- `bash <skill_dir>/scripts/render_pptx_preview.sh <talk.pptx> <_self_check> 120` 실행 후 모든 슬라이드 PNG를 직접 열어 표지 넘침·텍스트 겹침·그림 가독성 확인 후 0결함일 때만 종료한다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-research-talk --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
