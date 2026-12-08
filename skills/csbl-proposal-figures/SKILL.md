---
name: csbl-proposal-figures
version: "2.4"
updated_at: "2026-12-07"
description: >-
  식약처·신진·중견 연구개발과제 제안서 16:9 편집가능 SVG+PNG 도식(`svg_figure_kit.py`, 2240×1260 px) 및
  반-AI-slop(`diagram-review` 연계)·현장 용어 정합·PIL 무여백 감사. A4 150 mm 무여백 도식은
  `csbl-gov-proposal-kit` Exact-Fit v3.2와 연계.
---

# CSBL Proposal Figures v2.4 — 식약처형 편집가능 16:9 SVG + PNG 규격

1·2단계 3-LLM 벤치마크 1위(최고 Peer-2 93.8점) 스킬의 v2.2 업그레이드판이다.
*(참고: **A4 150.0 mm 세로 보고서·교과목 개발보고서·국가 재정지원사업용 사방 `0 px` 무여백 Exact-Fit v3.2 도식**이 필요할 때는 `csbl-gov-proposal-kit`의 `scripts/components.py` + `scripts/icons_bio.py` + `tokens/style_exact_fit.json` + `references/exact_fit_style_prompt.md`를 함께 사용한다.)*

## v2.2 핵심 규격 (95점+ 달성 · 반-AI-slop · 무여백 감사)

1. **16:9 와이드 비율 + A4(150mm) 인쇄 가독성 보장**:
   - **기본 캔버스 `2240 × 1260 px` (정확한 16:9 비율)** 사용 — 16:9 발표 슬라이드와 A4 보고서(150mm 폭 삽입 시 379 dpi) 모두에 여백 낭비 없이 자연스럽게 배치된다.
   - 150mm 폭 삽입 시 `30 px = 5.7 pt`, `32 px = 6.1 pt`, `36 px = 6.8 pt`.
   - **절대 금지**: `29 px` 미만 텍스트(작은 배지·각주 포함 모든 텍스트 ≥ `30 px` 유지 → 자동 감사 `min_print_font_pt` 만점 확보).
   - 가로가 넉넉하므로 핵심 연구 흐름(3~4열 좌→우 전개)을 상단 주 영역에 넓게 배치하고, 하단에는 요약 KPI/로드맵 띠와 적용 한계 띠를 컴팩트하게 배치한다.
2. **텍스트 나열 금지 → 시각화 우선 설계**:
   - 불릿 5줄 나열 대신 `svg_figure_kit.py` v2.0의 시각 부품 활용:
     - `add_hbar_row()` — 모델 성능(AUROC 등) 수평 비교 막대
     - `add_kpi_pill()` — `초과달성`(청록) / `달성`(진청) / `부분달성`(슬레이트) 상태 배지
     - `add_metric_card()` — 큰 핵심 수치(36–42px) + 1줄 설명
     - `add_limitation_strip()` — 하단 한계·적용범위 명시 띠
   - **서사 흐름**: 좌→우(1단계 문제·데이터 → 2단계 통합 모델·기전 → 3단계 외부 검증·성능) + 하단(KPI 달성표 + 2차년도 로드맵 + 한계 띠).
3. **추후 100% 텍스트 수정 가능 구조**:
   - 모든 문구는 `<g id="..." aria-label="문구" data-role="역할"><text ...>문구</text></g>`로 감싸 `svg_figure_kit.py edit` 또는 Illustrator/Figma에서 글자만 즉시 수정 가능.
4. **색채 절제 · 반-AI-slop · 용어·사실 100% 정합**:
   - 흰 바탕 `#FFFFFF`, 연청 패널 `#F3F7FB`/`#E3EDF6`, 진청 헤더 `#1C5488`(그라데이션 `#2682BC→#4687B7`), 청록 성과 강조 `#157A6E`, 남색 본문 `#23384D`. 원색 빨강 금지. 주황(`#C9551F`) 강조는 그림 1장당 최대 3곳 이하(주황 알약 글자는 WCAG AA 대비상 `navy`).
   - **반-AI-slop 절대 금지**: 우상단 회색 부제, `M1~M5` 임의 모듈 코드, 드롭섀도(`feDropShadow`)·글로우, 장식 이모지, 파일명·경로·`snake_case` 함수명·백틱·원시 `^` 표기, **본문을 그대로 반복하는 장식 칩·중복 배지**, **실제 데이터 흐름과 다른 대칭 화살표·최하단 띠 위 무의미한 `▼`·`VS`+`확장` 충돌 기호**, **자기평가성 구호(`단계적으로 완성`, `확장 가치`, `고도화 체계`, `허브 역할`)** 금지.
   - **본문↔도식 1:1 정합 (`diagram-review` 연계)**: 본문·사실표에 없는 정책명·수치 혼입 금지, 보도 기준/추정 단서 병기, 본문 용어 및 구성 요소 번호(`①~⑤`) 100% 일치, 비관용 AI·컨설팅 직역어(`컨설팅`·`실행 궤적`·`저장소 동결`) 및 과도한 세부 문항·분 수 남발 배제, 다수 도식 배치 시 동일 카드 그리드 기계 복제 금지.
   - **외곽 공백 최소화 & HWPX 무여백 삽입**: PIL 비흰색 바운딩 박스 외곽 여백을 최소화하고, HWPX 삽입 시 이미지 문단 `ls=100%` + OWPML `<hp:pic>` 6태그 동기화를 유지한다.
   - **OpenAI API 일러스트 생성 시 최신 모델 강제**: 3D 바이오 일러스트(오가노이드·세포 등)를 OpenAI API로 생성할 때는 반드시 `csbl image` (`scripts/image_asset_gen.py`, `OPENAI_IMAGE_MODEL=auto` → `/v1/models` 자동 탐색, 현재 **`gpt-image-2.6-sunburst`** 기본 / 고속 초안 `--tier flare` → **`gpt-image-2.6-flare`**)를 사용한다(퇴역한 `gpt-image-1*`·`dall-e-*` 금지).
   - 사실표 외 수치 창작 금지, 미제정 법률 시행 표기 금지, AI 상투어·줄표(`—`) 금지.

## 필수 자가 검수 루프 (종료 전 반드시 실행)

1. `svg_figure_kit.py`의 `save_and_render(svg_path, png_path)`로 SVG + PNG 동시 저장.
2. `python3 <skill_dir>/scripts/svg_figure_kit.py audit <fig_editable.svg> <fig.png>` (무여백 검증 시 `--exact-fit` 추가) → **40/40 (issues 0)** 확인.
3. 렌더링된 PNG를 이미지 읽기 도구로 직접 열어 모든 패널의 텍스트 잘림·경계 침범·막대-숫자 겹침·가독성·아키텍처 화살표 정확성(`diagram-review` 기준)을 눈으로 검증하고, 중요 제출 도식은 이종 모델 교차 시각 감사 후 결함 발견 시 즉시 수정·재렌더한다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-proposal-figures --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
