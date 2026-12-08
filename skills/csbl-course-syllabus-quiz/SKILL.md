---
name: csbl-course-syllabus-quiz
version: "1.1"
updated_at: "2026-12-07"
description: >-
  대학 교과목 개설 계획서·15주 강의계획서(Syllabus)·실습 과제·시험 문항·채점 루브릭을 설계하는 CSBL 스킬(v1.1).
  작성 전 필수 사전 설문(개설 학기·대상 학년·평가 항목과 % 합계 100%·AI 규정)으로 `course_spec.json`을 잠그고
  `csbl-korean-writing-style` v2.2 문체를 적용. Use for 교과목 개설 계획서, 강의계획서, 실라버스, 시험문제 출제.
---

# CSBL Course Syllabus, Colab Lab & Exam Designer (`csbl-course-syllabus-quiz` v1.1)

교수의 교과목 개설 계획서·학기 강의계획서·실습·평가 출제 업무를 표준화하는 스킬이다. 15주 주차별 로드맵, 실습 설계, 시험문제·채점 기준이 **학습목표(CLO)와 1:1 정렬(Constructive Alignment)**되도록 작성한다. Claude Code · OpenAI Codex · Antigravity(Gemini)에서 동일하게 동작한다.

## 0. 필수 사전 설문 게이트 (집필 전 반드시 수행 — `R13`)

교과목 개설 계획서·개발 결과보고서·15주 강의계획서를 작성할 때는 **초안을 쓰기 전에** 반드시 [course_intake_survey.md](references/course_intake_survey.md) 기준의 미확정 항목을 사용자에게 1라운드 설문(`ask_question` 또는 `❓ Q1~Q5 + ➡️ 추천안`)으로 확인하고 `course_spec.json`에 잠근다.
- **절대 임의 추정 금지**: ① **개설 예정 학년도·학기 및 반복 주기**(1학기/2학기), ② **대상 학년·학기·이수구분**(전공선택/필수, AI-MD 참여 여부), ③ **평가 기준 및 항목별 반영 비율(%)**(합계 정확히 **100%**, 중간고사 유무 vs 8주차 형성평가·개별 지도 방식), ④ **실습 환경·생성형 AI 활용 규정**(시험 AI 금지·AI 기록 의무), ⑤ **지정 서식 파일·목표 분량·문체**.
- **자동 검증**: 집필 전 `python3 <csbl_skills>/scripts/course_spec_guard.py --spec course_spec.json`으로 누락·합계 100%를 검증하고, 완성 후 `--draft <문서>`로 개설 학기·평가 비율 100% 일치 여부를 검증한다.

## 1. 핵심 설계 원칙

1. **학습목표 정렬(CLO Mapping)**: 모든 주차 주제, 실습 과제, 시험 문항에 대응하는 학습목표 코드(`CLO1`~`CLO5`)를 명시한다.
2. **계산·수치 검증 필수**: 시험문제와 실습 예시의 모든 계산 답안(예: Tanimoto 유사도, AUROC, 민감도/특이도, FBA 선형계획 해, QIVIVE 용량 환산, 혼동행렬 F1/MCC)은 Python으로 직접 검산하여 오답·모호함을 원천 차단한다.
3. **수준별 난이도 배분**: 시험 세트는 기본 개념 이해(30%), 수식·정량 계산(40%), 데이터 해석·방법론 비판(30%) 비율로 설계한다.
4. **AI 시대 평가 무결성**: 단순 암기나 복붙 과제 대신, 데이터 누수 진단·파라미터 민감도 해석·실패 사례 분석 등 비판적 사고를 평가하는 문항과 명확한 부분점수 루브릭을 제공한다.
5. **개인정보 및 `csbl-korean-writing-style` v2.2 탈-AI 문체**: 특정 학생 이름이나 비공개 연락처를 넣지 않으며, 본문·표 인라인 쪽수(`pp. XXX`)·초시계식 분 단위 쪼개기·비관용 직역어(`실행 궤적·1:1 컨설팅·저장소 동결`)·AI 상투어(`혁신적`, `획기적`, `극대화`)·em-dash(`—`)를 금지한다.

## 2. 필수 출력 구성 (요청 범위에 따라 전체 또는 모듈별 생성)

1. **교과목 개요 & 학습목표 (CLO 1–5)**
   - 대상 학년(학부/대학원), 선수 과목, 평가 비율(중간/기말/실습/프로젝트/출석 합계 100%), 생성형 AI 활용 정책(허용 범위 및 출처 표기 규칙).
2. **15주 강의 및 실습 계획표 (Markdown Table)**
   - `주차 | 대주제 | 핵심 개념·수식 | Python/Colab 실습·데이터셋 | 대응 CLO | 과제·평가`
   - 8주차 중간고사, 15주차 기말고사/프로젝트 발표 반영.
3. **실습 과제 명세서 (Lab Assignment Spec)**
   - 목표, 제공 데이터/환경, 단계별 구현 요구사항, 필수 산출물(그래프/표/해석 3문장), 100점 채점 루브릭.
4. **시험 문항 + 모범답안 + 부분점수 채점 루브릭 (Exam Package)**
   - 객관식/단답형, 정량 계산형(풀이 단계별 배점), 사례 분석 서술형(핵심 키워드·감점 기준 표).
   - 각 문항 메타: `[문항번호 | 배점 | 난이도(상/중/하) | 대응 CLO]`.
5. **후속 연계 체크리스트 (`- [ ]`)**
   - 강의 슬라이드(`csbl-lecture-deck`) 및 인터랙티브 강의노트(`csbl-interactive-html`)로 변환할 핵심 주차·위젯 목록.

## 3. 종료 전 필수 자가 검수 체크리스트

- [ ] 사전 설문으로 확정한 개설 학기·대상 학년·평가 비율(합계 100%)이 `course_spec_guard.py --spec course_spec.json --draft <문서>`를 통과하고, 15주 일정이 누락 없이 완결되었는가?
- [ ] 모든 계산 문제의 정답과 풀이 단계가 검산 완료되었는가?
- [ ] 모든 시험 문항·과제에 대응 CLO와 부분점수 채점 루브릭이 연결되었는가?
- [ ] 주교재·참고문헌·주차별 필수 읽기 논문(DOI/PMID/arXiv/ISBN/URL)을 수록한 경우 `csbl ref-check syllabus.md --check-urls`로 실존 및 저자·연도 일치 검증(`verdict == PASS`, 날조 0건)을 마쳤는가?
- [ ] AI 상투어 및 em-dash(`—`)가 0건인가?

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-course-syllabus-quiz --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
