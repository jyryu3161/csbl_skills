# Gemini Nano Banana 3 Hybrid Proposal Figure Guide (`csbl-proposal-figures` v3.1)

국가·민간 R&D 과제 제안서 전반(생명과학·AI·공학·융합 분야 공통)에서 비전공 시니어 평가자도 한눈에 이해할 수 있는 **Gemini Nano Banana 3 (`gemini-nano-banana-3`) + 편집 가능 벡터 SVG 하이브리드 도식** 표준 제작 가이드이다.

---

## 1. 5단계 표준 제작 파이프라인

1. **레이아웃·메시지 잠금 (본문 1:1 동기화)**
   - 도식 각 열의 핵심 문구·정량 지표·증감 방향(예: 상한 제한 vs 감소/증가 목표)을 제안서 본문과 먼저 1:1로 맞춘다.
   - 비전공 평가자가 바로 이해하기 어려운 내부 모델 약어·수식 직역어·압축 전문조어(AI-slop)는 직관적인 한국어로 풀되, 학계 표준 영문 분석 기법명·화학/생체 물질명·단위는 국제 표준 영문 표기를 유지한다.
2. **Gemini Nano Banana 3 (`gemini-nano-banana-3`) 텍스트-프리 스프라이트 병렬 생성**
   - **Antigravity(`agy`)**: 내장 `image-generator` 서브에이전트(Gemini Nano Banana 3)를 패널별 핵심 시각 개체 단위로 병렬 호출한다.
   - **CLI / API**: `csbl image --prompt "<subject>" --out assets/<name>.png` (기본값 `CSBL_IMAGE_PROVIDER=auto`, `GEMINI_IMAGE_MODEL=auto`, `tier=pro` → **`gemini-nano-banana-3`**; 네이티브 `TRANSPARENT` RGBA + 2K/4K/8K `imageConfig` 지원, 불투명 출력 시 자동 flood-fill 투명화 폴백 포함).
   - **범용 프롬프트 틀**:
     ```text
     Clean publication-grade scientific illustration (Nature / Cell graphic style, soft 3D semi-flat editorial vector aesthetic, crisp lighting, NO harsh shadows, NO drop shadows on background) of <SPECIFIC SCIENTIFIC OR ENGINEERING SUBJECT> on a PURE SOLID WHITE (#FFFFFF) background.
     Color harmony: navy #1A4F82, deep teal #146E75, soft coral #C95434, slate #4A6572.
     Strict rules:
     - ABSOLUTELY NO TEXT, NO LETTERS, NO NUMBERS, NO AXIS LABELS, NO WATERMARKS anywhere.
     - Pure uniform solid white (#FFFFFF) background with generous margin on all 4 sides.
     ```
   - **구체성·정합성 체크**:
     - 추상적·빈 기구 대신 실제 내용물·반응·데이터 패턴·공정 단계가 드러나게 구체적으로 지시한다.
     - 본문에서 채택하지 않은 실험 모델·장비·시각 메타포가 섞여 들어가지 않도록 생성 직후 매 스프라이트를 육안 검수한다.
3. **경계 연결 Flood-Fill 투명화 (`nb3_figure_tools.py matte`)**
   ```bash
   python3 skills/csbl-proposal-figures/scripts/nb3_figure_tools.py matte \
     raw_sprite.jpg assets/sprite_clean.png --white-thr 242 --pad 10
   ```
   - 외곽 테두리에서 시작하는 BFS flood-fill을 사용해 도형·실험 기구·차트 카드 내부의 흰색 영역과 하이라이트를 구멍 내지 않고 외부 배경만 `alpha = 0`으로 제거한다.
   - 출력 JSON에서 `"transparent_outer_border": true`를 확인한다.
4. **편집 가능 벡터 SVG 조립 + Chrome 2× DPR 렌더링**
   - 모든 스프라이트는 `<image href="data:image/png;base64,..." preserveAspectRatio="xMidYMid meet"/>`로 삽입하고, **모든 글자·박스·화살표·흐름 곡선은 순수 SVG `<g id="..." aria-label="..."><text ...>`**로 작성한다.
   - Headless Chrome `--force-device-scale-factor=2`로 `1800×1320` → `3600×2640 px`(170 mm 삽입 시 538 DPI) 고해상도 PNG를 출력한다.
5. **Chrome `getBBox()` 전수 감사 + 4분할 확대 크롭 + DOCX/HWPX 삽입 검증**
   ```bash
   python3 skills/csbl-proposal-figures/scripts/nb3_figure_tools.py bbox-audit fig.svg --min-pad 6 --summary-only
   python3 skills/csbl-proposal-figures/scripts/nb3_figure_tools.py crops fig.png _qa_crops/
   python3 skills/csbl-proposal-figures/scripts/nb3_figure_tools.py embed-png fig.png embed.png --target-width 2400 --width-mm 170
   ```
   - DOCX 삽입 시 반환된 `ooxml_cx_emu` / `ooxml_cy_emu`를 `<wp:extent>`와 `<a:ext>`에 정확히 반영해 찌그러짐을 원천 차단한다(HWPX는 `ls=100%` + `<hp:pic>` 6태그 동기화).
   - 전체 PNG, 확대 크롭 4장, 문서 렌더 첨부 페이지를 모두 이미지 읽기 도구로 육안 확인한다.

---

## 2. 2-테마 색채 통일 토큰표 (문제 제기 vs. 연구내용)

| 역할 | 헤더 그라데이션 | 외곽선 | 소제목 | 내부 카드 (배경 / 테두리) | 내부 짙은 띠 / 화살표 | 요약 박스 (배경 / 테두리 / 글자 1·2) |
|---|---|---|---|---|---|---|
| **배경·문제 제기 열 (좌열)** | `#1A4F82 → #297AB6` | `#C5D5E4` | `#163554` | `#F8FAFC` / `#D4E0EC` | — | `#E8F1F8` / `#C5D9EC` / `#163554`·`#1C5488` |
| **연구내용·해결·검증 열 (중·우열)** | `#146273 → #1D8A88` | `#B5D6D4` | `#11444E` | `#F6FBF9` / `#AFD6D1` | `#146E75` / `#157A6E` | `#E6F4F2` / `#AED6D1` / `#11444E`·`#116B62` |
| **의미 강조: 문제·위험·억제 요인** | — | — | — | `#FDF3EF` / `#E9BFB0` | — | 글자 `#A83E22` / 보조 `#5E291A` |
| **의미 강조: 대조군·보조 상태** | — | — | — | `#F4F2FA` / `#D5CEEA` | — | 글자 `#4D3E87` / 보조 `#64559C` |
| **하단 핵심 목표 배너** | `#1A4572 → #185C75 → #157074` | — | — | — | 구분선 `#7DB4BC` | 제목 `#FFFFFF` / 부제 `#D6F0F2` |

---

## 3. 6단계 고가독성 폰트 규격 (`1800 × 1320` / A4 170 mm 삽입 기준)

| 계층 | 적용 대상 | `font-size` | 170 mm 인쇄 환산 | 통일 규칙 |
|---|---|---:|---:|---|
| **Tier 1 (배너)** | 하단 `핵심 목표` 라벨 / 주 문장 / 보조 문장 | `35.0 / 29.5 / 24.2 px` | `9.4 / 7.9 / 6.5 pt` | 상단 헤더급 시각 비중 유지 |
| **Tier 2 (열 헤더)** | 다열 상단 태그 / 대제목 | `21.5 / 28.5 px` | `5.8 / 7.6 pt` | 전 열 동일 높이·동일 크기 |
| **Tier 3 (소제목)** | 모든 패널·단계 소제목 | `24.0 px` | `6.4 pt` | 전 열 모든 소제목 100% 동일 |
| **Tier 4 (요약 박스)** | 각 열 하단 요약 박스 + 주요 결론 박스 | `20.4 px` | `5.5 pt` | 전 열 하단 박스 높이(`98 px`)·글자 크기 100% 동일 |
| **Tier 5 (핵심 라벨)** | 핵심 영문 용어(`21.2 px`), 예측·지표 카드(`18.0–19.5 px`), 단계 라벨(`17.4–18.4 px`) | `17.4–21.2 px` | `4.7–5.7 pt` | 동급 형제 카드 간 편차 0 px |
| **Tier 6 (세부 목록)** | 세부 항목 나열·보조 부제 | `14.4–15.2 px` | `3.9–4.1 pt` | 전 줄 동일 크기, 최소 6 px 좌우 여백 |
