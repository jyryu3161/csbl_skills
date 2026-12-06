---
name: csbl-nature-plots
version: "1.0"
updated_at: "2026-12-06"
description: >-
  Nature Genetics / Nature Biotechnology 수준의 출판급 데이터 그래프를 Python(matplotlib/seaborn)으로 직접 코드 작성해
  고해상도 PNG(300–600 dpi)와 추후 편집 가능한 벡터 SVG/PDF로 동시 생성하고 자동 품질 감사까지 수행하는 CSBL 공통 스킬.
  결과보고서 결과 그림, 논문 본문·보충 그림, 학술발표 데이터 차트 제작에 사용.
---

# CSBL Nature Genetics Style Direct Plotting (`csbl-nature-plots`)

연구 결과보고서와 논문·학술발표의 모든 데이터 그래프는 AI 이미지 생성기가 아니라 **원자료(CSV/TSV/JSON)에서 Python 코드로 직접 계산·작도**한다.

## 핵심 디자인 규격 (Nature Genetics / Nature Portfolio 기준)

1. **판형과 물리 크기 (실제 인쇄 폭 기준)**:
   - 단일 컬럼: `89 mm` (`3.50 in`), 1.5컬럼: `120–136 mm` (`4.72–5.35 in`), 전폭 2컬럼: `180–183 mm` (`7.09–7.20 in`), 최대 높이 `225 mm`.
2. **타이포그래피**:
   - 영문 산세리프 `Arial` / `Helvetica` / `DejaVu Sans`, 국문 병기 시 `NanumGothic` / `AppleGothic` 폴백.
   - 축 라벨 `7–8 pt`, 눈금 라벨 `6–7 pt`, 범례·주석 `6–7 pt`, 패널 라벨 **`a`, `b`, `c`, `d` 소문자 굵게 `9–10 pt`** (좌상단 고정 위치).
3. **색맹 안전(Colorblind-safe) Nature 팔레트**:
   - Primary Navy `#1B365D`, Sky Blue `#0072B2`, Vermilion `#D55E00`, Teal `#009E73`, Amber `#E69F00`, Purple `#CC79A7`, Neutral Gray `#6E7885`, Light Grid `#E5E9F0`.
   - 빨강-초록 단독 대조 금지; 선 종류·마커 모양·직접 라벨을 병용한다.
4. **축·선·여백 절제**:
   - 상단·우측 스파인 제거(`top=False, right=False`), 축 선두께 `0.7 pt`, 바깥쪽 눈금(`direction='out'`), 배경 순백(`#FFFFFF`), 과도한 격자선·3D·그림자 금지.
5. **통계·재현성 명시**:
   - 모든 비교 그래프에 표본 수(`n`), 중심·산포 정의(mean ± s.d. 또는 median ± IQR), 검정 방법 및 정확한 *P* 값(또는 효과크기)을 표기한다.
   - 원자료와 100% 일치해야 하며, 임의 수치 보간·조작을 금지한다.
6. **편집 가능 출력 (이중 저장)**:
   - `matplotlib.rcParams['svg.fonttype'] = 'none'`을 설정해 텍스트가 경로로 깨지지 않고 Illustrator/Inkscape/Figma에서 추후 수정 가능한 `.svg`와 인쇄용 `300 dpi .png`를 항상 함께 저장한다.

## 사용 절차

1. `scripts/ng_plot_kit.py`의 `apply_ng_style()`과 `NG_PALETTE`, `add_panel_label()`, `add_stat_bracket()`, `save_dual()`을 임포트한다.
2. 데이터 파일(CSV/JSON)을 직접 읽어 통계량을 계산하고 멀티패널(`a`, `b`, `c`, `d`)을 조판한다.
3. `python3 scripts/audit_plot.py <figure.png> <figure.svg>`로 해상도, 여백 잘림, SVG 텍스트 편집 가능성, 파일 무결성을 검증한 뒤 PNG를 눈으로 확인한다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-nature-plots --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
