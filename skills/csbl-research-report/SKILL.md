---
name: csbl-research-report
version: "2.2"
updated_at: "2026-12-07"
description: >-
  연구과제 연차·단계·최종 결과보고서를 모던 네이비 1:1 매칭 HWPX(평서체) + PPTX(개조식) +
  Nature Genetics 직접 그래프(300dpi PNG + 편집가능 SVG) + 9열 증빙 성과표로 동시 제작하고
  반-AI-slop·참고문헌 실존·무여백 시각 검수까지 마치는 CSBL 통합 결과보고 스킬 (v2.2).
---

# CSBL Research Report v2.0 (HWPX + PPTX + Nature Genetics Direct Plots)

1단계·2단계 벤치마크 우승 스킬(`csbl-matched-report-pptx-hwpx`)에 `research-results-report`의 9열 증빙 성과표 규격과 `csbl-nature-plots` 직접 그래프 모듈을 결합하고, 3-LLM 평가에서 지적된 모든 조판 결함을 패치한 v2.0 정식 규격이다.

## 핵심 규칙 (v2.0 품질 게이트)

1. **사실·증빙·참고문헌 100% 실존 정합**: 제공된 사실표·CSV·JSON에 없는 수치·기관명·법령 시행일을 절대 지어내지 않으며, 수록하는 모든 참고문헌은 DOI·arXiv·PubMed·공식 URL 실접속(HTTP 200)으로 실존 여부를 100% 검증한다(허위·추정 문헌 절대 금지). 미달/부분달성 지표와 한계(caveat)를 숨기지 않고 명시한다.
2. **PPTX ↔ HWPX 1:1 구조 일치**: 장 번호(`01`~`0N`), 핵심 수치, KPI 표, 삽입 그림 집합이 두 파일에서 완전히 일치해야 한다.
3. **Nature Genetics 직접 그래프 필수 (`ng_plot_kit.py`)**:
   - 모든 데이터 그래프는 원자료 CSV/JSON에서 Python matplotlib으로 직접 계산·작도한다(AI 이미지 생성 금지). 단, 연구개념도·바이오 기전 모식도에 유기적 삽화가 필요할 때는 **`csbl-proposal-figures` v3.0**의 **Gemini Nano Banana 3 기본 하이브리드 방식**(내장 `image-generator` 또는 `csbl image` `GEMINI_IMAGE_MODEL=auto` → `nb3_figure_tools.py matte`·`bbox-audit`)을 사용한다.
   - `apply_ng_style()` 적용, 4패널(`a, b, c, d`) 또는 2~3패널 구성, 상·우 스파인 제거, Okabe-Ito 색맹안전 팔레트, 표본 수 `n`·*P*값·*R*²·오차막대 명시, 범례는 막대/데이터와 겹치지 않는 여백 배치, TeX 수식 위첨자(`$\mathrm{...}$`) 사용(글리프 경고 0), **300 dpi PNG + `svg.fonttype='none'` 편집가능 SVG 동시 저장**.
4. **매체별 문체 분리 & 탈-AI (`csbl-korean-writing-style` v2.2 준수)**:
   - **HWPX**: 문서 전체를 학술 평서체(`~이다 / ~한다 / ~하였다`)로 통일 (`~임/~함` 혼용 0건).
   - **PPTX**: 한 줄 결론형 헤드메시지 + 간결한 개조식(`~임 / ~함`).
   - **반-AI-slop 차단**: 상투어(`혁신적·획기적·극대화·압도적·선도적·패러다임 전환·고도화 체계·허브 역할`)와 em-dash(`—`) 0건, 한 문단 3연속 동일 어미(`~도록 ...하였다`) 분산, 180자 3중 괄호 장문 분할, 비관용 압축 조어(`미마운트·비상속·무변경·비인덱스·선제 설정`)·비관용 AI/컨설팅 직역어(`실행 궤적·1:1 컨설팅·도구화 패턴·저장소 동결`)·이중 피동·산문 `×` 식·연월 마침표 불일치(`YYYY.M.` 통일)·본문 인라인 쪽수(`pp. XXX`)·초시계식 과잉 수치화·본문↔도식 용어/사실 이탈 0건.
5. **조판 안전 규칙 (v2.0 패치 내장)**:
   - 표지 제목은 2줄 이내 권장(3줄 시 자동 축소되나 24자/줄 이내 유지), 하단 메타 항목은 4개 이내 간결 문구.
   - `add_facts_strip()` 각 셀은 라벨 1줄 + 값·단위 1줄로 제한.
   - `NavyHwpxReport.add_figure_grid(..., cols=1)`은 A4 전폭(최대 가독성)으로 삽입하며 캡션에 `"그림 1."` 중복 접두어를 쓰지 않아도 자동 번호 부여.
   - KPI 성과표에는 `지표 | 승인 목표 | 확인 실적 | 달성률 | 판정 | 증빙·단서`를 모두 포함한다.

## 필수 자가 검수 루프 (종료 전 반드시 실행)

1. `python3 <skill_dir>/scripts/validate_hwpx.py <report.hwpx> --check-modern --pptx <deck.pptx>` → **PASS** 확인.
2. `python3 <skill_dir>/../csbl-nature-plots/scripts/audit_plot.py <fig.png> <fig.svg>` → **40/40** 확인.
3. `bash <skill_dir>/scripts/render_pptx_preview.sh <deck.pptx> <_self_check_pptx> 120` 및 `kordoc render <report.hwpx> --format png -d <_self_check_hwpx>` 실행 후, 생성된 PNG(그래프·슬라이드·HWPX 1쪽)를 이미지 읽기 도구로 직접 눈으로 확인해 텍스트 겹침·잘림·범례 충돌이 1건이라도 있으면 즉시 코드 수정 후 재생성한다.
4. **반-AI-slop & 참고문헌 실존 최종 게이트**: 본문 Markdown에 `csbl guard <report.md> --apply`(`ko_report_guard.py` v2.1)를 실행해 플래그 0건을 확인하고, 참고문헌·선행연구·DOI·PMID·URL이 포함된 경우 반드시 `csbl ref-check <출력폴더> --check-urls`로 실존 여부·저자·연도·제목 일치·철회 여부(`verdict == PASS`, `HIGH = 0`)를 검증한다(오프라인 `INCOMPLETE` exit 2는 미검증 상태). 중요 최종 보고서는 `korean-humanizer`·`stop-slop-ko`·`diagram-review` 기준으로 독립 이종 모델 2인(예: Gemini Neon + GPT Astra/Codex)의 교차 AI-slop 점검을 거쳐 교집합 결함만 최소 침습으로 교정한다.

## 참고 서식 파일 제공 시 필수 렌더링 충실도 검증 및 HWPX 무여백 그림 삽입

사용자가 기관·부처 지정 서식 파일(`.hwpx` / `.docx` / `.pptx` / `.pdf`)을 참고하라고 지정한 경우:
1. 서식을 임의로 재설계하지 말고 원본 서식의 페이지 규격·여백·폰트·헤더/푸터·표 열 구조를 그대로 계승한다.
2. **HWPX 1:1 무여백 그림 삽입 레시피**: 도식·결과 그림은 외곽 여백 `0 px`(Exact-Fit) PNG로 준비하고, 한글 문단 줄간격을 반드시 **`ls=100%`**(`treatAsChar="1"` 하단 30~60 mm 공백 방지)로 고정하며 `<hp:pic>` 6개 크기·클립 태그(`orgSz`, `curSz`, `sz`, `imgRect`, `imgClip`, `imgDim`)를 본문 폭(`TEXT_WIDTH`, 예: A4 30 mm 여백 기준 `42519 HWPUNIT = 150.0 mm`)에 1:1 동기화한다.
3. 잔여 안내문(`작성요령`, `○○○`, `[입력]`, `{{...}}`)을 0건으로 제거하고, 한국어 문체·어미·참조 정합성은 `csbl-korean-writing-style` v2.0(`csbl guard --apply`)을 따른다.
4. **완료 전 필수 렌더링 비교**: 반드시 `csbl template-check --template <서식파일> --output <생성파일> --render-dir ./_template_qa`로 양측 페이지를 PNG 렌더링하고, 생성된 나란히 비교 이미지(`side_by_side/compare_p*.png`)를 직접 시각 검수해 서식 일치(`verdict == PASS`, `HIGH = 0`)를 확인한다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-research-report --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
