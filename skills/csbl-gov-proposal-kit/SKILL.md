---
name: csbl-gov-proposal-kit
version: "1.5"
updated_at: "2026-12-07"
description: >-
  교육부·과기정통부 국가 재정지원사업(BK21·특성화대학) 및 교과목 개발계획서·결과보고서용 무여백 Exact-Fit v3.2 도식
  (150 mm 0 px SVG·PNG, 10종 컴포넌트, 19종 아이콘), 개조식·평서체 HWPX, BK21 PPTX 제작 및 사전 설문·95+·반-AI-slop 검증.
---

# 국가사업 사업계획서 그림·문안·발표 키트

참고 양식은 「첨단산업 특성화대학 재정지원사업(바이오) 사업계획서」와 그 발표자료, 그리고 4·5단계 BK21 회의자료 덱이다.
이 양식으로 **그림 1장 + 본문 1쪽 + 발표 1장**을 같은 `content.json`에서 만든다. 자동 검사와 다중 평가자로 채점하고, 95점 이상이 될 때까지 고친다.

이 문서의 경로는 모두 **키트 폴더**(이 SKILL.md가 있는 폴더) 기준이다. 스킬 폴더가 링크로 설치돼 있으면 `realpath`로 실제 위치를 확인하고, 명령은 그 절대 경로로 실행한다. 완성 예시는 키트 실제 위치 옆의 `examples/동물대체시험법_필요성/`에 있다.

## 먼저 볼 자료
- [참고 양식 요약](references/style_brief.md): 평가자에게도 그대로 주는 기준이다. 처음 한 번은 [참고자료 검토](references/reference_review.md)도 읽는다.
- 그림을 만들기 전에 [그림 설계 기준](references/figure_design_standard.md), [무여백 Exact-Fit 스타일·프롬프트 가이드](references/exact_fit_style_prompt.md), [디자인 토큰](tokens/style.json)(및 무여백 프리셋 [tokens/style_exact_fit.json](tokens/style_exact_fit.json))을 확인한다.
- 공용 도형 컴포넌트 10종(`scripts/components.py`)과 AI·생물정보 평면 벡터 아이콘 19종(`scripts/icons_bio.py`)을 바로 불러 쓴다.
- 문안은 [문체 기준](references/writing_standard.md), 발표는 [발표 기준](references/deck_standard.md)을 따른다.
- 채점·반복 방법과 Claude·Codex·Gemini 명령은 [평가 체계](references/evaluation.md)에 있다.
- 래스터 일러스트가 꼭 필요할 때만 [이미지 에셋 프롬프트](references/image_asset_prompts.md)를 쓴다. 외부 도구는 [외부 도구 조사](references/external_tools.md)를 본다.
- 새 주제는 `python3 <키트>/scripts/new_topic.py <새 주제 폴더>`로 시작한다. 완성 예시를 복사하고 빌드 스크립트의 키트 경로를 고정하므로 어느 프로젝트 폴더에서든 빌드된다.

## 작업 순서
0. **교과목 개발 계획서·결과보고서 필수 사전 설문 (`R13`, 해당 시 최우선 실행)**: 교과목 개설 계획서(서식 1)나 개발 결과보고서(서식 2)를 작성할 때는 **초안을 쓰기 전에** 반드시 미확정 핵심 사항—① **개설 예정 학년도·학기 및 반복 주기**, ② **대상 학년·학기·이수구분**, ③ **평가 기준 및 항목별 반영 비율(%) 합계 100%**(중간고사 유무 vs 형성평가 방식), ④ **생성형 AI 활용 규정·실습 환경**, ⑤ **지정 서식 파일·목표 분량·문체**—을 1라운드 설문(`ask_question` 또는 `❓ Q1~Q5 + ➡️ 추천안`)으로 먼저 확정하고 `course_spec.json`으로 잠근다(`csbl-course-syllabus-quiz/references/course_intake_survey.md`, `scripts/course_spec_guard.py`).
1. **사실부터 확인한다.** 수치·연도·제도명을 출처와 함께 `facts.md`에 적는다. 확인되지 않은 값은 `○○`로 두고 단정하지 않는다(예: 법안 계류를 '시행'으로 쓰지 않음).
2. **`content.json`을 쓴다.** `figure`(보고서용 150 mm), `figure_deck`(발표용 가로 305×114 mm), `document`(A4 1쪽), `deck`(슬라이드) 절에 같은 메시지를 매체에 맞는 길이로 나눠 적는다.
3. **빌드한다.** `build_figure.py`, `build_figure_deck.py`, `build_doc.py`, `build_deck.py`를 차례로 실행한다(예시 폴더 참고).
   그림은 `.svg`(글자 편집 가능, 부분 글꼴 내장), `_outline.svg`(글자를 윤곽선으로 바꿔 어디서나 같게 보임), `.png`, `.layout.json`(자동 검사용)으로 나온다.
4. **평가 라운드를 돌린다.**
   `python3 <키트>/scripts/evaluate.py <주제 폴더> --round N --judges claude,codex,gemini`
   빌드, 미리보기(HWPX→kordoc, PPTX→Keynote/LibreOffice), 자동 검사, 평가자 판정, 합산이 한 번에 돈다. 결과는 `평가/roundN/report.md`에 남는다.
5. **고친다.** `report.md`의 미통과 사유와 High·Med 지적을 `content.json`이나 빌드 스크립트에서 고친다. 판정이 엇갈리면 사실표와 참고 양식을 근거로 정하고, 반박하는 경우 그 사유를 보고서에 적는다.
6. **통과 조건을 확인한다.** 그림·문안·발표가 각각 합계 95점 이상이어야 한다. 판정 항목마다 평균이 상한의 80 % 이상이고, 자동 High 결함이 없고, 평가자가 2명 이상이어야 한다. 통과하면 `out/`의 파일을 넘긴다.

## 지킬 것
- 그림 글자는 삽입 크기 기준으로 문서 6.8 pt 이상(Exact-Fit 150 mm 마스터 7.6 pt+), 슬라이드 11 pt 이상이어야 한다. 보고서용 그림을 슬라이드에 줄여 넣지 말고 발표용 변형을 따로 만든다.
- **무여백 Exact-Fit & 반-AI-slop 규약(v1.3)**: 보고서용 150 mm 도식은 사방 외곽 흰 여백 `0 px`(`BBoxFill >= 99.5%`, `X_CARD_R = 149.75 mm`, `H = 101~106 mm`)으로 제작하고 `fig_audit.py --exact-fit`으로 검증한다.
  - **금지 시각 슬롭**: 배너 우상단 회색 부제, `M1~M5` 임의 코드, 드롭섀도·이모지, 코드·경로·원시 캐럿(`^`), 최하단 결론 띠 위·비순차 행 간 무의미한 `▼` 화살표, 본문과 동어반복되는 우측 캡슐 칩·`~원칙` 알약, 대립(`VS`)과 발전(`확장`)의 충돌 병치, 실제 데이터 흐름과 다른 대칭 화살표(예: 스킬→DB 직결 오독).
  - **본문↔도식 100% 사실·용어 대조**: 본문에 없는 정책명·수치 혼입 금지, 보도 기준/추정 단서 병기, 이질·비관용 용어(`컨설팅`→`개별 지도`, `실행 궤적`→`실행 과정·기록`, `저장소 동결`→`버전 고정`, `캡스톤`↔`졸업 프로젝트`, `재적재`↔`재반영`) 0건, 본문 `N대 구성 요소` 번호(`①~⑤`) 완결, 배너·결론 띠 자기평가성 구호(`단계적으로 완성`, `확장 가치`, `연구 가치`, `허브 역할`, `고도화 체계`, `공정 평가`) 대신 구체적 기능·운영 문구 기재.
  - **문안 자연화·인라인 쪽수 금지·참고문헌 100% 실존 검증 (`csbl-korean-writing-style` v2.2)**: 본문·표 속 인라인 참고 쪽수(`pp. XXX`, `p. XXX`, `장(쪽)`) 금지(학술지 수록 쪽수는 `참고문헌`에만 표기), 초시계식 분 단위 활동 쪼개기 및 자의적 과잉 수치화 지양, 모든 참고문헌의 DOI·arXiv·공식 URL 실존(HTTP 200) 100% 검증 필수(가짜·추정 문헌 절대 금지).
  - **HWPX 1:1 삽입 & 최종 교차 탈-AI 감사**: 이미지 문단 줄간격 `100%`(`ls=100`)와 `<hp:pic>` 6태그 동기화를 적용하고, 문안·교과목 개발보고서(원본 서식 모노크롬 유지, 코드·함수명·경로 배제)는 `csbl guard <파일> --apply` + `korean-humanizer`·`stop-slop-ko`·`diagram-review` 기준의 **2-모델 교차 탈-AI 감사(예: Gemini Neon + GPT Astra/Codex)**로 마감한다.
- 색은 토큰 팔레트만 쓴다. 주황은 문제 수치에만 쓰고, 그림 1장에 3곳 이하로 둔다.
- 본문은 개조식(~임·~함·~음)으로 쓰고, `❑ → • (키워드) → -` 위계를 따른다. 한 항목은 2줄(약 64자) 이내로 쓰며, 넘치는 근거는 `-` 아래로 내린다.
- AI 상투어(혁신적·획기적·극대화…)와 줄표(—)는 쓰지 않는다. 결재·제출용은 `kordoc lint --munche --slop`을 통과시킨다.
- HWPX는 `kordoc validate`를 통과해야 한다. kordoc 미리보기는 근사 렌더이므로 최종 쪽 넘김은 한컴에서 한 번 확인한다.
- **사실·참고문헌 실존 검증 필수 (`csbl ref-check`)**: `facts.md`, `content.json`, HWPX/PPTX에 인용하는 모든 선행논문·통계·DOI·PMID·공식 출처 URL은 기억에 의존해 쓰지 말고 `csbl ref-check <주제 폴더> --check-urls`로 실존 및 저자·연도·제목 일치(`verdict == PASS`, `HIGH = 0`)를 반드시 확인한다(오프라인 `INCOMPLETE` exit 2를 통과로 간주 금지).
- 평가 지시문과 결과물에 개인 정보(이름·연락처·이메일)를 넣지 않는다. 외부 평가자(Codex·Gemini)에게는 결과물 그림과 글자만 보낸다.

## 3-LLM 동일 실행 · 비교 · 교차 평가 (Claude Code · OpenAI Codex · Antigravity/Gemini)
| 도구 | 부르는 법 | 평가자 조합 |
|---|---|---|
| **Claude Code** | `/csbl-gov-proposal-kit` 또는 자연어 요청 (`CSBL_CLAUDE_MODEL=sonnet` 권장) | `--judges claude,codex,gemini` |
| **OpenAI Codex** | `$csbl-gov-proposal-kit` 또는 자연어 요청 | `--judges claude,codex,gemini` |
| **Antigravity (Gemini)** | `/csbl-gov-proposal-kit` 또는 자연어 요청 (`agy` / `gemini` CLI 자동 감지) | `--judges claude,codex,gemini` |

- **3개 LLM 동시 생성·비교 후 최고안 선택**:
  1. 각 LLM에 동일한 `facts.md`와 프롬프트를 주어 `new_topic.py` → `content.json` → `build_*.py`를 독립 실행하거나, 저장소 루트의 `python3 scripts/run_3llm_compare.py --skill csbl-gov-proposal-kit ...`을 사용한다.
  2. `scripts/judge.py`는 `.env`의 `CSBL_CLAUDE_MODEL`, `CSBL_GEMINI_CLI`, `CSBL_GEMINI_JUDGE_MODEL`을 자동 로드하므로 세 도구에서 완전히 동일한 채점 파이프라인이 동작한다.
  3. 지금 쓰는 도구가 평가자 중 하나면 그 판정만으로 통과시키지 않고 반드시 타 LLM 평가자(Peer-2)와 함께 95점 이상을 확인한다.
  4. 래스터 바이오 일러스트가 필요한 경우 **Gemini Nano Banana 3**를 기본으로 사용한다(Antigravity에서는 내장 `image-generator` 서브에이전트 + `csbl-proposal-figures/scripts/nb3_figure_tools.py matte`, CLI에서는 `csbl image` / `scripts/image_asset_gen.py` `GEMINI_IMAGE_MODEL=auto` `pro`/`flash`, OpenAI GPT Image 2.6+은 폴백). 텍스트는 일러스트에 넣지 않고 SVG 벡터로만 조판한다.
- 전체 설치는 저장소 루트의 `bash install.sh` 한 번으로 Claude Code(`~/.claude/skills`), Codex(`~/.codex/skills`, `~/.agents/skills`), Antigravity(`~/.gemini/config/skills`)에 동일 연결된다.

## 참고 서식 파일 제공 시 필수 렌더링 충실도 검증 게이트

사용자가 교육부·과기정통부 등 지정 양식(`.hwpx` / `.pptx` / `.pdf`)을 제공한 경우 원본 페이지 규격·여백·표 열 구조·헤더/푸터를 그대로 따르고, 완료 전 반드시 `csbl template-check --template <서식파일> --output <생성파일> --render-dir ./_template_qa`로 **양측을 PNG 렌더링해 나란히 비교 이미지(`side_by_side/compare_p*.png`)를 직접 시각 검수**한다(`verdict == PASS`, 잔여 안내문 0건).

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-gov-proposal-kit --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
