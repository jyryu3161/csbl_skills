# Lecture Bundle Pipeline Schema (v1.0)

## 1. 표준 디렉터리 구조

```text
chapters/<topic_slug>/
├── source/
│   ├── chapter_extract.json     # SSOT 메타데이터 + 페이지/절 텍스트 + 추출 이미지 목록
│   ├── chapter_source.md        # 정제된 원문 Markdown
│   └── pdf_figures/fig-*.png    # PDF에서 pdfimages로 추출한 300dpi 원그림
├── storyboard.md                # Stage 1.5 학생 관점 논리 스토리보드 (30~40장 계획)
├── scripts/
│   ├── build_<slug>_slides.py   # Slide Master 기반 PPTX 생성 스크립트
│   ├── build_<slug>_colab.py    # Ponytail 클린 코드 Colab .ipynb 생성 스크립트
│   └── build_<slug>_html.py     # 목적 중심 Interactive HTML 생성 스크립트
├── slides/
│   ├── figures/*.{png,svg}      # 전문 스킬 생성 도식(diagram-design/svg-diagram/csbl-nature-plots/imagegen)
│   └── <slug>.pptx              # 최종 발표자료 (30~40장, 네이티브 제목 틀, LaTeX OMML 수식, 요약 마무리)
├── colab/
│   └── <slug>.ipynb             # 주제 중심 Google Colab 실습 노트북
├── html/
│   └── <slug>.html              # 충실한 텍스트 해설 + 2~3개 핵심 동작·계산 추적기
└── _qa/
    ├── qa_report.json           # 통합 QA 리포트 (Slide Master + stop-slop-ko + Colab 실행 + HTML)
    ├── slides/slide-*.png       # LibreOffice 전수 렌더 슬라이드 검수 이미지
    └── html/
        ├── desktop_1440.png     # Chrome 데스크톱 스크린샷
        └── mobile_500.png       # Chrome 모바일 스크린샷
```

## 2. Mode A (신규 생성) vs Mode B (기존 PPTX 양식 변환)

| 항목 | Mode A (PDF/MD → 3종 패키지) | Mode B (기존 PPTX → 표준 마스터 변환) |
|---|---|---|
| 입력 | PDF 챕터(`--start-page`, `--end-page`, `--extract-figures`) 또는 Markdown | 기존 `.pptx` 파일 |
| 사전 단계 | `storyboard.md` 작성 (배경 개념 보강 + 30~40장 흐름 설계) | `restyle_pptx.py`로 제목·본문·표·이미지·노트 구조 추출 |
| 마스터 적용 | `LectureDeck` Slide Master (`Cover` / `Section Divider` / `Content Standard`) | 동일한 `LectureDeck` Slide Master에 내용·이미지·표 자동 재배치 |
| 반-AI-Slop | `slop_scan.py` (PPTX + HTML `--prose`) | `slop_scan.py` (변환된 PPTX) |

## 3. 산출물별 역할 분담 (중복 제거 및 상호 보완)

- **PPTX (발표자료, 30~40장)**: 한 슬라이드 = 한 핵심 개념. 네이티브 제목 플레이스홀더, 단일 도형 카드(겹침 0), 전문 스킬로 제작한 도식·그래프, `latex_math_kit.py` 기반 네이티브 LaTeX OMML 수식(+600 dpi Computer Modern Fallback)으로 강의실 집중도와 수정 용이성을 동시 확보함.
- **Interactive HTML (읽기·이해 보조 노트)**: 발표자료에 생략된 친절한 서술형 설명과 오프라인 HTML5 MathML(`pandoc --mathml`) 수식을 제공하되, 불필요한 장식용 슬라이더 대신 정적 슬라이드로 이해하기 어려운 **실제 데이터 흐름·실행 루프·확률 계산 과정** 2~3가지만 단계별로 눌러 보게 함.
- **Colab (`.ipynb`, Ponytail 클린 코드)**: 주차·교과목 표기 없이 주제 자체에 집중함. 수식은 LaTeX(`$...$`/`$$...$$`)으로 작성하고, 과도한 추상화 없이 5~15줄의 짧은 함수로 기초 직관 실험 → 교재 원본 코드 → 실제 도구·루프 예제를 깔끔하게 실행함.
