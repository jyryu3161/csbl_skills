---
name: csbl-lecture-deck
version: "2.1"
updated_at: "2026-12-08"
description: >-
  대학 강의 발표자료 PPTX를 국문(SSU Pantone 308/3135/325 개조식)과 영문 EMI(Assertion-Evidence 학술 스타일)
  모두 프로그래매틱 빌더(`lecture_deck_kit.py`)로 제작하고 렌더링·시각 검수까지 마치는 CSBL v2.0 스킬.
---

# CSBL Lecture Deck v2.0 (국문 SSU / 영문 EMI 공용)

1단계 벤치마크에서 국문 1위(`ssu-lecture-deck`, +18.3점)와 영문 1위(`academic-pptx`, +19.7점)의 검증된 레이아웃을 단일 Python 빌더 `scripts/lecture_deck_kit.py`로 통합하고, 3-LLM이 지적한 결함(키커 줄바꿈 겹침, 근거 없는 합성 수치 혼입, 차트 범례 겹침)을 구조적으로 제거한 v2.0 규격이다.

## 두 가지 공식 모드

### Mode 1: 국문 강의 (`LectureDeck(lang="ko")`) — SSU 스타일
- **색상**: SSU Pantone 308 `#00587C`, 3135 `#008EAA`, 325 `#64CCC9`, 다크 잉크 `#06283A`, 헤어라인 `#D3DBDF`.
- **문체**: 제목은 **개념 명사구** (수사의문문·비유·카피 금지), 본문은 일관된 `~임 / ~함 / ~됨` 개조식.
- **레이아웃 변주 (6~7장)**: 다크 선언형 표지 → 2단 헤어라인 개념·수치 예시 → 네이티브 비교표/도식 → Python 직접 작도 그래프(원자료 수치 기반, 예시 곡선이면 캡션에 `예시/모사 곡선` 명시 필수!) → 코드 + 우측 여백 번호 주석 → 확인문제 3문항(발표자 노트에 해설 포함).

### Mode 2: 영문 EMI 강의 (`LectureDeck(lang="en")`) — Academic Assertion-Evidence
- **색상**: Clean Navy `#162B4D`, Accent Blue `#1D5B9E`, Teal `#0F766E`, crisp white background, Arial font.
- **문체**: Crisp academic English, assertion titles stating the core takeaway, explicit symbol definitions, zero filler prose.
- **레이아웃 변주 (6~7장)**: Clean academic cover → Policy/Motivation & Core Definitions → Quantitative Framework (Native Table + Worked Example) → Direct Matplotlib Figure (legend placed strictly in empty whitespace!) → Conformal/Algorithmic Pipeline or Annotated Code → In-Class Review Checkpoints + Instructor Notes.

## v2.0 품질 게이트 (종료 전 필수)
1. **원자료 외 수치 금지**: 강의 원자료에 없는 수치를 사실처럼 넣지 않는다. 설명용 곡선·예시 데이터는 그림 제목/캡션에 `(예시/모사)` 또는 `(Illustrative)`를 반드시 명시한다.
2. **전문 LaTeX 수식 및 전문 도식 스킬 위임**: 수식은 일반 텍스트(`p^N`, `sum_i`) 대신 `csbl-lecture-bundle/scripts/latex_math_kit.py`(PowerPoint 네이티브 OMML + 600 dpi Computer Modern Fallback)로 입력하고, 구조도·흐름도·시퀀스는 `diagram-design` 또는 `svg-diagram` + `diagram-review`(`PASS`), 정량 차트는 `csbl-nature-plots`, 바이오·개념 삽화는 **Gemini Nano Banana 3 기본**(내장 `image-generator` + `nb3_figure_tools.py matte` 또는 `csbl image` `GEMINI_IMAGE_MODEL=auto` `pro`/`flash`; OpenAI GPT Image 2.6+ 폴백)으로 위임한다. *(30~40장 슬라이드 마스터 네이티브 제목틀 + 1-shape 수정형 PPTX · Ponytail Colab · 목적 중심 HTML 3종 통합 패키지는 **`csbl-lecture-bundle`**을 사용한다.)*
3. **키커 1줄 고정**: 키커는 28자 이내 단문(`02 / DEFINED APPROACHES`)으로 유지해 제목과 절대 겹치지 않게 한다.
4. **네이티브 표 전용**: ASCII 파이프(`|`) 텍스트 표 절대 금지 — `deck.add_table()`만 사용.
5. **참고문헌 실존 확인**: 슬라이드 각주·읽기 자료에 인용한 모든 논문·교재·DOI·URL은 `csbl ref-check <deck.pptx> --check-urls`로 실존 여부(`verdict == PASS`)를 검증한다.
6. `bash <skill_dir>/scripts/render_pptx_preview.sh <deck.pptx> <_self_check> 120` 실행 후 모든 슬라이드 PNG를 직접 눈으로 확인하고 결함 발견 시 수정 후 재렌더한다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-lecture-deck --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
