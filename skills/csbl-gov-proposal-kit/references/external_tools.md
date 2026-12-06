# 외부 도구 조사 (GitHub, 2026-12-06 확인)

별은 GitHub API 값이다. 키트에 이미 쓴 것은 **채택**, 필요할 때 붙일 것은 **선택**으로 표시했다.

## 도식 조판·배치
| 도구 | 용도 | 판단 |
|---|---|---|
| fontTools (fonttools/fonttools) | 한글 글자 폭 측정, 부분 글꼴 내장, 윤곽선 변환 | **채택**(figkit) |
| drawsvg (cduck/drawsvg), svg.py | 파이썬 SVG 작성 | 선택. figkit은 직접 SVG를 써서 의존성을 줄였다 |
| uharfbuzz (harfbuzz/uharfbuzz) | 커닝·합자까지 반영한 정밀 측정 | 선택. 지금은 fontTools 고급 폭으로 충분하다 |
| stretchable (+Taffy) | 파이썬 Flexbox/Grid 자동 배치 | 선택. 카드 수가 바뀌는 그림을 일반화할 때 쓴다 |
| Graphviz `-Tjson`, elkjs | 흐름도 자동 배치(좌표만 받아 우리 양식으로 다시 그림) | 선택. 노드·화살표가 많은 체계도에 쓴다 |
| D2, Mermaid, draw.io | 빠른 초안이나 손편집 인계 | 선택. 한글 라벨은 `foreignObject`를 끄고, Mermaid는 `htmlLabels:false`로 쓴다 |

## 색
| 도구 | 용도 | 판단 |
|---|---|---|
| coloraide (facelessuser/coloraide) | OKLCH·HCT 단계, WCAG 대비, 색각 이상 모의 | 선택. 팔레트를 새로 만들 때 쓴다(지금 대비는 fig_audit에 직접 구현함) |
| Adobe Leonardo, Radix Colors | 대비 목표로 단계 색 생성, 12단계 UI 색 | 참고 |
| Paul Tol / Okabe–Ito | 색각 안전 범주색 | 범주가 4개를 넘는 그래프에 쓴다 |

## 생성·평가 연구
| 도구 | 가져온 것 |
|---|---|
| SlideAudit (UIST 2025) | 결함 27종 목록. 배치 결함은 코드로 재야 한다는 근거(VLM F1 0.33~0.66) |
| SciFig-Eval | 예/아니오 채점표, 여러 평가자 평균, 단일 1~10점 반대 |
| PaperBanana (Google) | 충실성·가독성을 1순위, 간결성·심미성을 2순위로 두는 계층 채점, 3회 정제 루프 |
| AutoFigure-Edit | 긴 글에서 편집 가능한 SVG로 가는 반복 정제(가장 가까운 선행 사례) |
| PPTAgent/PPTEval, AutoPresent | 내용·디자인·일관성 3축, 코드 기반 배치 점수 |
| Paper2Poster | PaperQuiz: 그림만 보고 질문에 답하게 해 정보 전달량을 잰다(다음 단계 후보) |

## 한글 문서
| 도구 | 용도 | 판단 |
|---|---|---|
| kordoc (chrisryugj/kordoc) | HWPX 생성, 검증, 렌더, 개조식·AI 문체 lint | **채택**(validate, render, lint) |
| python-hwpx (airmang/python-hwpx) | 파이썬 HWPX 편집, 쪽 배치 추정 | 선택. 기존 서식 HWPX에 그림틀을 꽂을 때 쓴다 |
| rhwp (edwardkim/rhwp) | HWP/HWPX 뷰어, 글자 겹침 검사 | 선택. 한컴 없이 하는 2차 렌더 확인 |
| pyhwpx | 한컴 COM 자동화(Windows) | 선택. 최종 쪽 넘김을 실제 한컴으로 확인 |
| kiwipiepy, kss | 형태소·문장 분리 | 선택. 개조식 종결 검사를 더 정밀하게 할 때 쓴다 |
| py-hanspell | 네이버 맞춤법(현재 고장) | 쓰지 않음 |

## 발표
| 도구 | 용도 | 판단 |
|---|---|---|
| python-pptx | PPTX 작성 | **채택**(NavyDeck) |
| ppt-master `svg_to_pptx`, svg2ooxml | SVG를 PowerPoint 도형으로 변환(슬라이드 안에서 그림 편집 가능) | 선택. 지금은 PNG를 넣고 편집용 SVG를 함께 준다 |

## SVG 품질
| 도구 | 용도 | 판단 |
|---|---|---|
| Chrome headless | SVG → PNG(글꼴 내장 SVG를 정확히 그림) | **채택**(render.py) |
| resvg, CairoSVG | 대체 렌더러 | 선택 |
| Playwright `getBBox` + Shapely | 실제 렌더 상자로 겹침 확인 | 선택. figkit은 측정값을 layout.json에 직접 기록한다 |
| SVGO | 배포용 최적화 | 선택. `convertShapeToPath`, `mergePaths`, `removeViewBox`는 끈다 |
