# 이미지 에셋 프롬프트 (선택)

국가사업 도식은 구조가 중심이라 기본은 벡터 아이콘(`scripts/icons.py`)이다.
사실적인 일러스트(장기칩, 오가노이드 단면, 실험실 장면 등)가 메시지에 꼭 필요할 때만 래스터 에셋을 만들어 카드 안에 넣는다.

## 생성 조건
- OpenAI API 이미지 생성 시 항상 최신 GPT Image 모델(`OPENAI_IMAGE_MODEL=auto` → `/v1/models` 자동 탐색, 현재 최신 **`gpt-image-2.6-sunburst`** [고정밀 최종본 기본] / **`gpt-image-2.6-flare`** [고속 초안])을 `scripts/image_asset_gen.py` (`csbl image`)로 호출한다(구형 `gpt-image-1*`·`dall-e-*` 사용 금지). 키는 환경변수(`OPENAI_API_KEY`, `GEMINI_API_KEY`)로만 받는다.
- 정사각형 1024 px, 투명 배경, 글자 없이 만든다. 글자는 항상 SVG 쪽에서 쓴다.
- 만든 파일은 `assets/<이름>.png`에 두고 `figkit.Fig.raw()`에 `<image>`로 넣는다. 출처와 프롬프트는 `assets/provenance.json`에 남긴다.

## 기본 프롬프트 틀
```
Isolated scientific illustration of {대상}, clean semi-flat vector style with soft shading,
palette limited to navy #1E3A6E, blue #2F5FA7, sky #4F8FD1, teal #1F7A86 and light grey,
white highlights, no text, no labels, no background, transparent PNG, centered, 
consistent 30-degree three-quarter view, suitable for a Korean government project proposal diagram.
```
- 예: `{대상}` = "a microfluidic organ-on-a-chip with two channels and a porous membrane"
- 예: `{대상}` = "a cross-section of a human liver organoid"

## 넣은 뒤 검사
- 다시 빌드해 `fig_audit`를 돌린다. 래스터는 A4 팔레트 검사 대상에서 빠지므로, 판정 F6(아이콘 일관성)과 F3(양식 부합)을 꼭 확인한다.
- 삽입 크기에서 형태가 알아보이는지 `render.py insert`로 줄인 미리보기를 본다.
