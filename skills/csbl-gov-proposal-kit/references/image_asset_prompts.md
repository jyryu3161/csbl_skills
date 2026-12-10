# 이미지 에셋 프롬프트 (선택)

국가사업 도식은 구조가 중심이라 기본은 벡터 아이콘(`scripts/icons.py`)이다.
사실적인 일러스트(장기칩, 오가노이드 단면, 실험실 장면 등)가 메시지에 꼭 필요할 때만 래스터 에셋을 만들어 카드 안에 넣는다.

## 생성 조건
- **기본 엔진 = Gemini Nano Banana 3**:
  - **Antigravity(`agy`)**: 내장 **`image-generator` 서브에이전트(Gemini Nano Banana 3)**로 순백(`#FFFFFF`) 배경·무텍스트 일러스트를 생성한 뒤 `skills/csbl-proposal-figures/scripts/nb3_figure_tools.py matte`로 경계 연결 flood-fill 투명 PNG(`transparent_outer_border == true`, 내부 흰색 반사광·카드 보존)로 변환한다.
  - **CLI / API (`csbl image`)**: `scripts/image_asset_gen.py` 기본 공급자가 **Gemini Nano Banana 3**(`CSBL_IMAGE_PROVIDER=auto`, `GEMINI_IMAGE_MODEL=auto`, 기본 `pro` → **`gemini-nano-banana-3`** [네이티브 RGBA 투명·2K–8K 지원 + 불투명 시 자동 flood-fill 투명화] / 고속 `--tier flash` → `gemini-3.1-flash-image-preview`)이다. OpenAI GPT Image 2.6+(`--provider openai`, `OPENAI_IMAGE_MODEL=auto` → `gpt-image-2.6-sunburst` / `gpt-image-2.6-flare`)는 보조·명시 폴백으로 사용한다(구형 `imagen-3*`·`gemini-2*`·`gpt-image-1*`·`dall-e-*` 사용 금지). 키는 환경변수(`GEMINI_API_KEY`, `OPENAI_API_KEY`)로만 받는다.
- 순백 `#FFFFFF` 배경(그림자 없음) + 글자·숫자·라벨·워터마크 0건으로 만든 뒤 투명 PNG로 변환한다. 글자·화살표·수치는 항상 SVG 쪽에서 작성하고 Chrome `getBBox()` 감사(`nb3_figure_tools.py bbox-audit`)로 겹침 0건을 확인한다.
- 만든 파일은 `assets/<이름>.png`에 두고 `figkit.Fig.raw()`에 `<image>`로 넣는다. 출처와 프롬프트는 `assets/provenance.json`에 남긴다.

## 기본 프롬프트 틀 (Gemini Nano Banana 3 기본)
```
Clean publication-grade scientific illustration of {대상}, Nature/Cell semi-flat 3D vector editorial style with gentle soft shading,
palette harmonized with navy #1A4F82, deep teal #146E75, soft coral #C95434, and neutral slates,
PURE SOLID WHITE (#FFFFFF) background with generous white margin on all 4 sides, NO drop shadows on background,
NO text, NO letters, NO numbers, NO labels, NO watermarks, consistent 30-degree three-quarter view,
suitable for a Korean research proposal diagram.
```
- 예: `{대상}` = "a microfluidic organ-on-a-chip with two channels and a porous membrane"
- 예: `{대상}` = "a cross-section of a human liver organoid"

## 넣은 뒤 검사
- 다시 빌드해 `fig_audit`를 돌린다. 래스터는 A4 팔레트 검사 대상에서 빠지므로, 판정 F6(아이콘 일관성)과 F3(양식 부합)을 꼭 확인한다.
- 삽입 크기에서 형태가 알아보이는지 `render.py insert`로 줄인 미리보기를 본다.
