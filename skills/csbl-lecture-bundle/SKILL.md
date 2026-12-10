---
name: csbl-lecture-bundle
version: "1.0"
updated_at: "2026-12-08"
description: >-
  PDF 교재·Markdown·기존 PPTX로부터 주제 중심 3종 대학 강의 패키지(네이티브 제목틀·1-shape 편집형
  Slide Master 30~40장 PPTX, LaTeX OMML/MathML 수식, diagram-design/svg-diagram/csbl-nature-plots
  전문 도식 라우팅, Ponytail Colab, 목적 중심 HTML)를 생성·변환하고 100점 라운드 검수로 검증하는 CSBL 통합 강의 스킬.
---

# CSBL University Lecture Bundle (`csbl-lecture-bundle` v1.0)

PDF 교재 챕터, Markdown 원자료, 또는 기존 `.pptx` 발표자료로부터 **서로 정합된 3종 대학 강의 자료(발표자료 PPTX · Ponytail Colab `.ipynb` · 자립형 Interactive HTML)**를 생성하거나, 기존 `.pptx`를 표준 대학 강의 슬라이드 마스터 양식으로 재정렬하는 CSBL 통합 교육 스킬이다.

## 지원 모드

- **Mode A (신규 3종 패키지 생성)**: PDF 챕터(`--extract-figures`) 또는 Markdown 원자료 + 기초 배경 조사 + 스토리보드 선행 → 30~40장 PPTX + Ponytail Colab + 목적 중심 Interactive HTML.
- **Mode B (기존 PPTX 양식 변환)**: 기존 `.pptx`를 `scripts/restyle_pptx.py`로 파싱해 텍스트·표·이미지·발표자 노트를 보존하면서 표준 **대학 강의 슬라이드 마스터(네이티브 제목 플레이스홀더)** 양식으로 일괄 변환.

---

## 핵심 설계 규약 (전 산출물 공통)

1. **주제 중심 · 주차/교과목 독립성**: 별도 요청이 없는 한 `1주차`, `WEEK 01`, 특정 교과목명, 학사 평가·제출 양식을 배제하고 순수 개념 주제로만 구성한다. 슬라이드 마스터 바닥글은 선택적 최소 저자 표기(`--footer`) 또는 빈칸으로 둔다.
2. **원자료 메인 + 기초 배경 보강 + 스토리보드 선행**: `scripts/extract_source.py`로 원자료와 PDF 그림을 추출한 뒤, 학생이 막힘없이 이해할 수 있도록 선수 기초 개념을 조사·보강해 **반드시 `storyboard.md`를 먼저 작성**한다.
3. **대학 강의 디자인 & 교수자 수정 용이성 (`scripts/lecture_deck_kit.py` v2.4)**:
   - 표지(`Lecture Cover`) · 섹션 구분(`Section Divider`) · 본문(`Content Standard`) 레이아웃 모두 **PowerPoint 네이티브 제목 플레이스홀더(`<p:ph type="title"/>`)**를 유지해 제목을 지워도 입력 틀과 서식이 남는다.
   - 머리글 구분선은 `y = 1.00 in`으로 올리고, 보조 설명 문장(`lead`)은 헤더가 아니라 **구분선 아래 본문 영역(`y = 1.18 in`)**에 배치한다.
   - Stanford CS224N · MIT · Beamer Metropolis 계통의 절제된 팔레트(흰 캔버스 `#FFFFFF`, Oxford Navy `#1B365D`, Charcoal `#2D3748`, Academic Crimson `#9B2C2C`)를 쓰며 **하단 컬러 요약/전환 박스를 넣지 않는다**(구두 전환 멘트는 Speaker Notes에 수록).
   - **겹침 도형 0건 · 단일 도형 편집**: 모든 카드(`add_card`)와 코드 박스(`add_code_box`)는 내부 텍스트 프레임을 가진 **1개 단일 도형(그림자 제거)**으로 생성하고, 이미지 테두리는 `picture.line`을 직접 사용한다(본문 평균 객체 수 ≤ 6개, 겹침 0건).
   - 표준 분량은 **30~40장**(한 슬라이드 = 한 핵심 개념), 마지막은 **핵심 요약(Summary)**으로 마무리하며 **확인문제·퀴즈 슬라이드는 넣지 않는다.**
4. **전문 LaTeX 수식 입력 규약 (`scripts/latex_math_kit.py`)**:
   - 수식 블록이나 핵심 공식에 일반 ASCII 문자열(`p^N`, `pass^k`, `sum_i`)을 그대로 쓰지 않는다.
   - **PPTX**: `deck.add_equation(..., latex=r"...", mode="hybrid")`를 호출한다. `pandoc`으로 생성한 **PowerPoint 네이티브 클릭 편집 가능 OMML 수식**(`<mc:Choice Requires="a14"><p:sp>...<a14:m><m:oMathPara>`)과 LibreOffice·프리뷰 왜곡 방지용 **600 dpi Computer Modern LaTeX PNG**(`<mc:Fallback><p:pic descr="LaTeX: ...">`)를 단일 `<mc:AlternateContent>`에 함께 탑재한다.
   - **Interactive HTML**: `latex_math_kit.latex_to_html_mathml(r"...", display=True)`로 **오프라인 표준 HTML5 MathML(`<math>` + `<annotation encoding="application/x-tex">`)**을 생성해 외부 CDN JS 없이 브라우저 네이티브로 렌더링한다.
   - **Colab (`.ipynb`)**: Markdown 셀의 모든 인라인·디스플레이 수식을 표준 LaTeX(`$...$`, `$$...$$`)으로 작성한다.
5. **다이어그램·그래프 전문 스킬 라우팅 (직접 네모·화살표 겹치기 금지)**:
   시각 자료는 슬라이드 코드에서 도형을 겹쳐 그리지 말고, 성격에 맞는 전문 스킬로 위임해 제작한 뒤 슬라이드에 삽입한다.

| 시각 자료 유형 | 위임할 전문 스킬 / 도구 | 출력 및 필수 검수 |
|---|---|---|
| **교재·논문 원그림** | `scripts/extract_source.py --extract-figures` (`pdfimages`) | 원본 300 dpi PNG + 출처 각주 |
| **아키텍처·흐름도·시퀀스·상태도·스윔레인·계층도 (54종)** | **`diagram-design`** 또는 **`svg-diagram`** (CJK 친화 기술 SVG) | 편집 가능 `.svg` + 고해상도 `.png` → **`diagram-review`** (`PASS` 필수) |
| **정량 데이터 그래프·확률 곡선·분포·벤치마크** | **`csbl-nature-plots`** (`ng_plot_kit.py` + `audit_plot.py`) | Python 직접 작도 `300–600 dpi PNG` + 편집 가능 `.svg` (모사 곡선 시 `(예시/모사)` 명시) |
| **교재 스타일 개념 일러스트 (비트맵 삽화)** | **Gemini Nano Banana 3 기본**: 내장 **`image-generator`** (`nb3_figure_tools.py matte`) 또는 **`csbl image`** (`GEMINI_IMAGE_MODEL=auto` `pro`/`flash`; OpenAI GPT Image 2.6+ 폴백) | 순백 무텍스트 생성 → flood-fill 투명화·여백 트림 + 픽셀 시각 검수 |
| **기존 이미지·스크린샷의 편집 가능 PPTX 도형 복원** | **`csbl-image-to-pptx`** | 픽셀 좌표 실측 네이티브 PowerPoint 도형 복원 |

6. **Ponytail 클린 코드 Colab (`.ipynb`)**: `references/ponytail_colab_style.md`와 `scripts/colab_nb_kit.py`를 따른다. 과잉 추상화·불필요한 래퍼 클래스 없이 표준 라이브러리 우선 5~20줄 함수로 작성하며, 원리 체감용 짧은 직관 실험 + 교재 원본 코드 + 학생 `TODO`/자가 점검(`assert`) + 선택형 API 호출 셀(`google.colab.userdata`/`os.environ`, 키 없이 CPU 100% 실행 통과)로 구성한다.
7. **목적 중심 Interactive HTML (`.html`)**: 발표자료에 없는 서술형 해설을 충실히 유지하고, 장식용 슬라이더 대신 정적 슬라이드로 이해하기 어려운 **실제 데이터 흐름·실행 루프·수식 계산을 단계별로 드러내는 2~3개 핵심 추적기**만 구현한다(`assets/ssu-theme-v2.css` 인라인, 오프라인 자립, `420–500px` 모바일·인쇄 대응).
8. **반-AI-Slop 및 참고문헌 실존 검증**: `stop-slop-ko`(`scripts/slop_scan.py`) WARN 0건 + `korean-humanizer`(KatFishNet) 기준 자연스러운 교수자 문체를 유지하고, 참고문헌·DOI·arXiv 인용 시 `csbl ref-check`로 실존 여부를 검증한다.

---

## 표준 실행 및 100점 라운드 품질 게이트

1. **원자료 추출**:
   ```bash
   python3 <skill_dir>/scripts/extract_source.py \
     --input "<source.pdf|source.md>" --start-page 1 --end-page 30 \
     --extract-figures --chapter-id ch01 --out-dir "<work>/source"
   ```
2. **스토리보드(`storyboard.md`) → 전문 스킬 도식·수식 준비 → 3종 빌더 실행** (`slides`, `colab`, `html`).
3. **통합 QA 실행 (LibreOffice 전수 렌더 · Colab 실행 · HTML/Chrome/Slop 검사)**:
   ```bash
   python3 <skill_dir>/scripts/validate_bundle.py \
     --pptx "<deck.pptx>" --ipynb "<lab.ipynb>" --html "<note.html>" \
     --qa-dir "<work>/_qa" --execute-colab
   ```
4. **라운드 기반 100점 검수 (`references/quality_rubric.md`, 최대 3라운드)**:
   - **Part A (자동 계량 40점)** + Goldfish 패킷 생성:
     ```bash
     python3 <skill_dir>/scripts/score_bundle.py \
       --pptx "<deck.pptx>" --ipynb "<lab.ipynb>" --html "<note.html>" \
       --storyboard "<work>/storyboard.md" --source-md "<work>/source/chapter_source.md" \
       --qa-dir "<work>/_qa" --round 1 --target 95.0
     ```
   - **Part B (독립 Fresh-Context Goldfish 심사 60점)**: 작성 맥락이 없는 신규 읽기 전용 리뷰어에게 `quality_rubric.md`, `goldfish_packet_r01.md`, 렌더 PNG만 전달해 `critic_r01.json` 수령.
   - **합산 판정**: `--critic-json "<work>/_qa/review_rounds/critic_r01.json"`으로 재실행해 **총점 ≥ 95.0 · Hard Blocker 0건 · A1~A5/B1~B5 전 항목 80% 이상** 충족 시 `PASS`, 미달 시 `PROPOSE FIX`를 원본 빌더에 반영해 Round N+1 재실행(최대 3라운드, 단조 하락 방지).
5. **Mode B 기존 PPTX 변환**:
   ```bash
   python3 <skill_dir>/scripts/restyle_pptx.py \
     --input "<existing.pptx>" --output "<restyled.pptx>" --lang ko --footer "Soongsil University"
   ```

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건(원자료 범위, 언어, 대상 학년, 바닥글 표기, 목표 점수)이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·기초 배경 보강**: 원자료만 쓸지, 선수 배경 개념과 최신 문헌을 사전 조사해 `storyboard.md`에 반영할지 확인한다.
2. **실행 엔진 선택**: 단독 실행(`single`) vs 3-LLM 비교 후 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 기본 100점 루브릭 95.0점 이상(최대 3라운드, Hard Blocker 0건).
4. **지속 개선**: 반복 결함은 `csbl-correct`로 구조적 린트에 반영하고 `csbl sync`로 중앙 `csbl_skills`에 동기화한다.
