---
name: csbl-proposal-figures
version: "3.1"
updated_at: "2026-12-10"
description: >-
  국가·민간 연구개발과제(과기정통부·식약처·NRF·민간 연구재단 등) 제안서용 Gemini Nano Banana 3 기본
  하이브리드 편집가능 SVG+PNG 도식(`nb3_figure_tools.py`·`svg_figure_kit.py`), 16:9·A4 이중 캔버스,
  2-테마 색채·6단계 폰트·Chrome `getBBox()`·반-AI-slop·본문 1:1 정합 스킬.
---

# CSBL Proposal Figures v3.1 — Gemini Nano Banana 3 하이브리드 & 16:9 편집가능 제안서 도식 규격

국가·민간 R&D 과제 제안서(과기정통부, 식약처, NRF, 민간 연구재단 등)의 **연구개념도·전체 모식도**를 **Gemini Nano Banana 3 (`gemini-nano-banana-3`) 통일 3D 반평면 일러스트 + 100% 텍스트 편집 가능한 벡터 SVG** 하이브리드 방식과 **기존 16:9 와이드 순수 SVG (`svg_figure_kit.py` v2.0)** 방식으로 제작하고, Chrome `getBBox()` 픽셀 감사·PIL 무여백 감사·확대 크롭 시각 검수까지 통과시키는 범용 CSBL 스킬이다.
*(참고: **A4 150.0 mm 세로 보고서·교과목 개발보고서·국가 재정지원사업용 사방 `0 px` 무여백 Exact-Fit v3.2 순수 벡터 도식**은 `csbl-gov-proposal-kit`의 `scripts/components.py` + `scripts/icons_bio.py` + `tokens/style_exact_fit.json` + `references/exact_fit_style_prompt.md`와 연계한다.)*

## 1. 기본 이미지 생성 엔진: Gemini Nano Banana 3 (`gemini-nano-banana-3`, Default)

- **일러스트 생성 기본 원칙**: 개념·실험·시스템 삽화가 포함된 제안서 도식은 **Gemini Nano Banana 3 최신 모델**을 기본으로 사용한다.
  - **Antigravity(`agy` / Gemini) 환경**: 내장 **`image-generator` 서브에이전트(Gemini Nano Banana 3)**를 패널별 핵심 시각 개체 단위로 병렬 호출한다(별도 API 키 불필요).
  - **CLI / API 환경 (`csbl image`)**: `scripts/image_asset_gen.py` 기본 공급자가 **Gemini Nano Banana 3**(`CSBL_IMAGE_PROVIDER=auto`, `GEMINI_IMAGE_MODEL=auto`, 기본 티어 `pro` → **`gemini-nano-banana-3`** [네이티브 RGBA 투명·2K–8K 지원 + `/v1beta/models` 자동 최신 탐색] / 고속 초안 `--tier flash` → `gemini-3.1-flash-image-preview`)로 설정되어 있다. OpenAI GPT Image 2.6+(`--provider openai`, `sunburst`/`flare`)는 명시 요청 또는 `GEMINI_API_KEY` 미설정 시 보조 폴백으로만 사용한다(퇴역한 `imagen-3*`·`gemini-2*`·`gpt-image-1*`·`dall-e-*` 절대 금지).
- **문자 없는 스프라이트 + 네이티브 투명 또는 경계 연결 투명화(Flood-Fill Matting)**:
  - **절대 금지**: 이미지 생성 모델에게 한글·영문 라벨, 화살표, 축 숫자를 직접 그리게 하지 않는다(오탈자·흐림·후편집 불가).
  - 모든 일러스트는 **글자·숫자·라벨·워터마크 0건**으로 생성한다. `gemini-nano-banana-3` API의 네이티브 `TRANSPARENT` RGBA 출력이 없는 경우(또는 Antigravity `image-generator`의 `#FFFFFF` 출력)에는 반드시 **`PURE SOLID WHITE (#FFFFFF)` 배경 · 그림자 없음**으로 생성한 뒤 **`scripts/nb3_figure_tools.py matte`**로 외곽 연결 BFS flood-fill 투명화(`transparent_outer_border == True`)를 수행해 내부 흰색 영역과 하이라이트를 100% 보존한다.
- **내용 충실성·구체적 시각화 원칙**:
  - 텅 빈 기구·무관한 소품·범용 추상 아이콘을 피하고, 본문에서 다루는 실험·데이터·공정·시스템의 핵심 구조와 동작이 그림만 보고도 직관적으로 읽히도록 구체적으로 묘사한다.
  - 제안서 본문에서 채택하지 않은 실험 모델·장비·방법론이 일러스트에 오기입되지 않도록 모든 스프라이트를 본문 설계와 대조한다.

## 2. 이중 캔버스·색채 통일·폰트 규격 (v3.1 — v2.4 기존 규격 100% 유지)

1. **용도별 캔버스 선택**:
   - **A4 별첨 1쪽 / 다열 연구개요도(DOCX/HWPX 삽입용 · 하이브리드)**: `1800 × 1320` (`170 mm × 124.67 mm`, 2× DPR 렌더 `3600 × 2640 px`). DOCX 내장 시 `nb3_figure_tools.py embed-png --target-width 2400 --width-mm 170`으로 OOXML `<wp:extent>` EMU 비율을 1:1 동기화한다.
   - **16:9 와이드 제안서·발표 겸용 (`svg_figure_kit.py` v2.0 기존 규격 유지)**: **`2240 × 1260 px`** (150 mm 폭 삽입 시 379 dpi; `30 px = 5.7 pt`, `32 px = 6.1 pt`, `36 px = 6.8 pt`). **절대 금지**: 작은 배지·각주 포함 `29 px` 미만 텍스트(모든 텍스트 `≥ 30 px` 유지 → 자동 감사 `min_print_font_pt` 만점). 텍스트 불릿 5줄 나열 대신 `add_hbar_row()`(수평 성능 막대), `add_kpi_pill()`(`초과달성`·`달성`·`부분달성`), `add_metric_card()`(36–42 px 핵심 수치), `add_limitation_strip()`(하단 한계·적용범위 띠) 시각 부품을 활용한다.
2. **2-테마 색채 통일 규약 (열·역할별 일관성 + 기존 팔레트 호환)**:
   - **배경·문제 제기 열(예: `연구의 필요성`)**: **네이비-블루 단일 테마** — 헤더 `#1A4F82→#297AB6`(기존 16:9 진청 `#1C5488`, `#2682BC→#4687B7` 호환), 외곽선 `#C5D5E4`, 소제목 `#163554`, 요약 박스 `#E8F1F8` / 테두리 `#C5D9EC` / 글자 `#163554`·`#1C5488`.
   - **해결·추진·검증 열(예: `연구내용 1·2`)**: **딥 틸(청록) 단일 테마** — 헤더 `#146273→#1D8A88`, 외곽선 `#B5D6D4`, 소제목 `#11444E`, 내부 컨테이너 `#F6FBF9` / 테두리 `#AFD6D1`, 짙은 내부 띠 `#146E75`, 화살표 `#157A6E`, 요약 박스 `#E6F4F2` / 테두리 `#AED6D1` / 글자 `#11444E`·`#116B62`.
   - **의미 강조색 절제**: 원색 빨강(`#FF0000`)·무지개 카드 혼용 금지. **웜 코랄(`#A83E22`, `#FDF3EF`/`#E9BFB0`)**은 문제·위험·억제 요인에만, **차분한 인디고(`#4D3E87`)**는 대조군·보조 상태에만 제한 사용한다. 기존 16:9 주황(`#C9551F`) 강조는 그림 1장당 **최대 3곳 이하**(주황 알약 글자는 WCAG AA 대비상 `navy`)로 유지한다.
   - **하단 `핵심 목표` 배너**: 좌측 네이비에서 우측 딥 틸로 자연스럽게 연결하는 그라데이션(`#1A4572 → #185C75 → #157074`)으로 통합한다.
3. **6단계 통일 폰트 위계 (A4 `1800 × 1320` 기준, 동급 박스 편차 0 px)**:
   - 열 헤더 **`28.5px`**(태그 `21.5px`) · 모든 섹션 소제목 **`24.0px`** · 모든 상·하단 요약 박스 **`20.4px`** · 핵심 개념/물질/지표 라벨 **`18.0–21.2px`** · 세부 목록/보조 라벨 **`14.4–15.2px`**(전 줄 동일) · 하단 `핵심 목표` 배너 **`35.0 / 29.5 / 24.2px`**.
   - 동급 형제 컴포넌트(각 열 하단 요약 박스, 좌우 대조 지표 카드, 순차 단계 라벨)는 반드시 **정확히 같은 `font-size`와 박스 높이**를 공유한다.
4. **추후 100% 텍스트 편집 가능 구조**:
   - 모든 문구는 `<g id="..." aria-label="문구" data-role="역할"><text ...>문구</text></g>`로 감싸 `svg_figure_kit.py edit` 또는 Illustrator·Figma에서 글자만 즉시 수정 가능하게 둔다.
   - 상세 프롬프트·색상 토큰·폰트 위계·체크리스트는 [references/nb3_hybrid_proposal_figure_guide.md](references/nb3_hybrid_proposal_figure_guide.md) 참조.

## 3. 반-AI-slop 절대 금지 & 본문↔도식 1:1 정합 (`diagram-review` + `csbl ref-check`)

- **반-AI-slop 절대 금지 (기존 v2.4 규격 100% 유지)**: 우상단 회색 부제, `M1~M5` 임의 모듈 코드, 드롭섀도(`feDropShadow`)·글로우, 장식 이모지, 파일명·경로·`snake_case` 함수명·백틱·원시 `^` 표기, **본문을 그대로 반복하는 장식 칩·중복 배지**, **실제 데이터 흐름과 다른 대칭 화살표·최하단 띠 위 무의미한 `▼`·`VS`+`확장` 충돌 기호**, **자기평가성 구호(`단계적으로 완성`, `확장 가치`, `고도화 체계`, `허브 역할`)** 금지.
- **비전공 시니어 평가자 가독성**: 내부 모델 약어·수식 직역어·압축 전문조어·비관용 AI/컨설팅 직역어(`컨설팅`·`실행 궤적`·`저장소 동결`)를 제거하고 직관적인 한국어로 쓴다. 단, 학계 표준 영문 분석 기법명·물질명·단위는 국제 표준 영문 표기를 유지한다.
- **본문↔도식 1:1 정합 및 출처 검증**: 본문·사실표에 없는 정책명·수치 혼입 금지, 보도 기준/추정 단서 병기, 본문 용어·정량 목표·증감 방향(상한 제한 vs 감소 목표)·구성 요소 번호(`①~⑤`) 100% 일치, 다수 도식 배치 시 동일 카드 그리드 기계 복제 금지. 도식·캡션에 선행 문헌·규제 출처·정량 수치를 인용하는 경우 반드시 `csbl ref-check`로 실존 및 서지 일치(`verdict == PASS`)를 검증한다.
- **외곽 공백 최소화 & HWPX/DOCX 무여백 삽입**: PIL 비흰색 바운딩 박스 외곽 여백을 최소화하고, HWPX 삽입 시 이미지 문단 `lineSpacing=100%` + `<hp:pic>` 6태그 동기화(고스트 공백 0 mm), DOCX 삽입 시 `nb3_figure_tools.py embed-png` EMU 1:1 동기화를 적용한다.

## 4. 필수 자가 검수 루프 (종료 전 반드시 실행)

1. **스프라이트 투명화 검증**: `gemini-nano-banana-3` 네이티브 투명 PNG 또는 `python3 <skill_dir>/scripts/nb3_figure_tools.py matte <raw.jpg> <sprite.png>` → `"transparent_outer_border": true`.
2. **자동 픽셀·품질 감사**:
   - 하이브리드 도식: `python3 <skill_dir>/scripts/nb3_figure_tools.py bbox-audit <fig.svg> --min-pad 6 --summary-only` (내부 서브카드 JSON `--containers` 권장) → **`verdict == "PASS"`, `flag_count == 0`**.
   - 16:9 `svg_figure_kit.py` 도식: `python3 <skill_dir>/scripts/svg_figure_kit.py audit <fig.svg> <fig.png>` (`--exact-fit` 선택) → **40/40 (issues 0)**.
3. **4분할 확대 크롭 + 문서 삽입 페이지 육안 검수**:
   - `python3 <skill_dir>/scripts/nb3_figure_tools.py crops <fig.png> <_qa_crops>` 실행 후 전체 PNG와 확대 크롭 4장을 이미지 읽기 도구로 직접 열어 겹침·잘림·색상 통일성·과학적 정확성(`diagram-review` 기준)을 확인한다.
   - DOCX/HWPX 삽입 후 LibreOffice/kordoc으로 렌더링한 첨부 페이지를 육안으로 최종 확인한다.

## 5. Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-proposal-figures --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
