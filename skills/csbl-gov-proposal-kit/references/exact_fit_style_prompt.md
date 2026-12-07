# 국가사업보고서형 무여백 Exact-Fit 도식 스타일 & 프롬프트 가이드 (v1.2 / Exact-Fit v3.2)

> 보고서(HWPX·MD) 본문 폭(`150.0 mm`)에 사방 외곽 흰 여백 `0 px`(`BBoxFill = 100.00%`)으로 밀착 삽입되는 국가사업·대학 보고서용 도식 제작 규격 및 재사용 프롬프트이다. 10종 실전 벤치마크에서 `fig_audit` 평균 **40.00/40**, 독립 시각 심사 **98.35/100 (High 0 · Med 0)**을 검증받았다.

---

## 1. 바로 복사해 쓰는 제작 프롬프트 템플릿

```markdown
[도식 제작 지시 — csbl-gov-proposal-kit Exact-Fit v3.2]

`csbl-gov-proposal-kit`의 `scripts/figkit.py`, `scripts/components.py`, `scripts/icons_bio.py`,
`tokens/style_exact_fit.json`을 사용하여 A4 보고서(본문 폭 150.0 mm) 삽입용 무여백 벡터 도식
(SVG + 윤곽선 SVG + 2100 px 356 dpi PNG + layout.json)을 제작하라.

1. 무여백 Exact-Fit 캔버스 규격
- 폭 W = 150.0 mm, 높이 H = 101.0 ~ 106.0 mm (카드 내부 죽은 여백 금지)
- 사방 외곽 흰 여백 0.0 mm: 상단 리본 y = 0.0, 하단 결론 띠 y_end = H, 좌우 x = 0.0 ~ 150.0
- 우측 외곽선 카드 끝 X_CARD_R = 149.75 mm (stroke 최대 0.45 mm 기준 x2 <= 149.975 mm → 0.0 px 절삭 방지)
- 좌측 세로 라벨 기둥 LABEL_W = 10.0 mm, 본문 영역 X0 = 11.8 mm, CW = 137.95 mm
- 빌드 후 `components.check_exact_fit(png, svg)` 통과 필수 (L/T/R/B <= 2 px, BBoxFill >= 99.5%, max_x2 <= 150.0 mm)

2. 5구역 도식 문법 (`scripts/components.py` 공용 컴포넌트 사용)
- [상단 리본] `draw_banner(f, tag, title)` (h=9.2 mm, 좌측 흰 알약 + 10.6 pt EB 한 줄 결론)
- [좌측 세로 라벨] `draw_row_label(f, y, h, text, key)` (w=10.0 mm, 슬레이트 그라데이션, 세로 2~4자)
- [중앙 3행] `draw_header_card` / `draw_accent_card` / `draw_timeline` / `draw_chevron_row` / `draw_bridge` / `draw_down_cue` / `draw_feedback_loop` 조합
- [벡터 아이콘] `scripts/icons_bio.py` (19종, `badge="panel"`) 또는 `scripts/icons.py`만 사용
- [하단 결론 띠] `draw_goal(f, y, tag, title)` (h=9.8 mm, y_end = H)

3. 색·타이포·반-AI-slop 절대 규칙
- 12색 공식 팔레트만 사용 (`navy #1E3A6E`, `blue #2F5FA7`, `sky #4F8FD1`, `teal #1F7A86`, `accent #C9551F` 등)
- 주황(`accent`)은 핵심 수치·경고에만 그림 1장당 3곳 이하, 주황 알약 내부 글자는 `navy` (WCAG AA)
- 글자 크기(150 mm 기준): 최소 7.6 pt 이상, 최대 6종 이하 (`NanumSquare_ac`)
- 금지: 우상단 회색 부제, `M1~M5` 임의 코드, 드롭섀도·글로우, 이모지·래스터, 파일명·경로·`snake_case` 함수명·백틱·원시 캐럿(`^`), 소제목–직후 본문 어구 중복
- 금지(아키텍처·문구 슬롭): 최하단 결론 띠 위·비순차 행 간 무의미한 `▼` 화살표, 본문을 그대로 반복하는 우측 캡슐 칩·`~원칙` 알약, 대립(`VS`)과 발전(`확장`)의 충돌 병치, 실제 데이터 흐름과 다른 대칭 화살표, 배너·결론 띠의 자기평가성 구호(`단계적으로 완성`, `확장 가치`, `연구 가치`, `허브 역할`, `고도화 체계`, `간결한·공정 평가`)
- 필수 정합: 본문·표에 없는 정책명·수치 혼입 금지, 보도 기준/추정 단서 병기, 본문 용어(`컨설팅`·`졸업 프로젝트`·`재반영`·`비GPU` 등) 및 `N대 구성 요소` 번호(`①~⑤`) 1:1 일치, 다수 도식 제작 시 동일 타임라인/카드 그리드 복제 금지(`diagram-review` 기준 교차 검증)

4. 제작 대상 내용
- [도식 제목, 3개 행 구성, 핵심 수치·키워드, 하단 결론 문구 기입]
```

---

## 2. 공용 컴포넌트 10종 (`scripts/components.py`) 및 아이콘 19종 (`scripts/icons_bio.py`)

- **컴포넌트**: `draw_banner`, `draw_goal`, `draw_row_label`, `draw_down_cue`, `draw_bridge`, `draw_header_card`, `draw_accent_card`, `draw_timeline`, `draw_chevron_row`, `draw_feedback_loop`, `check_exact_fit`
- **AI·생물정보·소프트웨어·보안 아이콘 (`icons_bio.py`)**: `dna`, `terminal`, `agent_loop`, `database`, `doc_check`, `target_gap`, `graph_wiki`, `monitor_ai`, `plug_mcp`, `book_code`, `chart_bars`, `container_box`, `search_doc`, `grad_cap`, `layers`, `people`, `person`, `shield`, `shield_warn`
- **바이오·동물대체시험 아이콘 (`icons.py`)**: `mouse`, `mice`, `person`, `people`, `funnel`, `organoid`, `screen_ai`, `doc_check`, `not_equal`

---

## 3. 한글(HWPX) 1:1 무여백 삽입 필수 레시피

PNG 외곽 여백을 `0 px`로 만들어도 HWPX 문단·`<hp:pic>` XML 설정이 어긋나면 한글(HWP) 화면에 상하·좌우 여백이 다시 생긴다.

1. **이미지 문단 줄간격 `100%` 고정**: `treatAsChar="1"` 인라인 이미지 문단에 `ls=130~160`이 들어가면 이미지 높이의 30~60%만큼 하단 유령 공백이 생기므로 반드시 `lineSpacing type="PERCENT" value="100"` (`keepWithNext="1"`, `prev=120`, `nxt=40`)으로 고정한다.
2. **삽입 폭을 본문·표 폭(`TEXT_WIDTH`)과 1:1 일치**: 좌우 여백 30 mm 기준 `PIC_MAXW = 42519 HWPUNIT (150.0 mm)`, 좌우 여백 20 mm 기준 `48189 HWPUNIT (170.0 mm)` 또는 프레임 폭에 1:1 일치.
3. **OWPML `<hp:pic>` 6개 크기·클립 태그 완전 동기화**: `orgSz`, `curSz`, `sz`, `imgRect(pt1/pt2/pt3)`, `imgClip(0..nw, 0..nh)`, `imgDim(nw, nh)` 6개 태그를 모두 동일한 `(nw, nh)`로 맞추고 `scaMatrix=(1, 1)`을 유지한다.
