---
name: csbl-interactive-html
version: "2.0"
updated_at: "2026-12-06"
description: >-
  대학 강의·과학 개념을 단일 자립형 Interactive HTML 강의노트로 제작하는 CSBL v2.0 통합 스킬.
  `ssu-interactive-lecnote`(1·2단계 1위, 90.2점)와 `interactive-lecture-builder`의 수식 엄밀성을 통합하고,
  420px 모바일 오버플로우 방지, ≥4 슬라이더·접근성 규약, 자동 감사(check_note_v2.py) 및 Chrome 시각 자가검수를 표준화했다.
---

# CSBL Interactive HTML Lecture Note v2.0

단일 오프라인 `.html` 강의노트 제작의 최종 표준 규격이다.

## v2.0 필수 계약 (자동 40/40 + 3-LLM 95점+ 달성 규격)

1. **단일 자립형 HTML**: CSS·JS·데이터 모두 인라인. 외부 JS 프레임워크(React/D3/Plotly) 및 `localStorage`/`sessionStorage` 금지. 시드 고정 의사난수(`mulberry32`)만 사용(`Math.random()` 금지).
2. **SSU 디자인 토큰 + 420px 모바일 무넘침 CSS**:
   - `assets/ssu-theme-v2.css`를 반드시 인라인한다(`main { min-width: 0; max-width: 100%; }`, `.eq, table, .widget { max-width: 100%; overflow-x: auto; }`, `svg.plot { width: 100%; max-width: 100%; height: auto; }`).
   - 팔레트: `#00587C` (주 강조), `#008EAA` (보조), `#64CCC9` (세 번째), `#06283A` (잉크), `#35414A` (본문), `#6E7C85` (보조 회색), `#D3DBDF` (헤어라인), `#F1F5F6` (위젯 패널), `#FFFFFF` (배경).
3. **필수 문서 골격 (ID 정확히 준수)**:
   - 좌측 고정 목차(`<nav class="toc">`) + 본문(`<main>`)
   - `#goals`(학습목표), 번호 매긴 본문 절(`#sec1`~`#sec4`), `#summary`(핵심 요약), `#glossary`(용어표), `#quiz`(정답 접이식 `<details>` 확인문제 3문항), `#sources`(데이터 출처 및 단순화 안내).
   - 문체: 개념 명사구 제목, `~임 / ~함 / ~됨` 개조식(위젯 지시는 `~할 것` 허용).
4. **위젯 필수 계약 (Codex/Gemini/Claude 공통 40/40 보장)**:
   - **최소 4개 위젯**, 모든 위젯은 `<figure class="widget">` 안에 다음 요소를 모두 갖춘다:
     - `.widget-controls`: 전체 페이지 합계 **최소 4개 이상의 `<input type="range" aria-label="...">` 슬라이더** (필요 시 `<select>` 병용 가능, 단 슬라이더만으로 대체하지 말 것!).
     - **초기값 복원 버튼** (`초기값 복원`).
     - **`<svg role="img" aria-label="...">` 또는 `<canvas role="img" aria-label="...">`** 실시간 그래프(고정 축 `xlim`/`ylim` 변수 명시, 슬라이더 `input` 이벤트 즉시 갱신, 그래프 내 라벨·범례가 선과 절대 겹치지 않게 여백 배치!).
     - **`<figcaption class="observe">관찰 · ...</figcaption>`** — 주의: CSS에 `::before`로 `"관찰 ·"`를 중복 추가하지 않음!
5. **과학·수식 정확성**:
   - 원자료의 모든 수치·공식·예시·확인문제 정답을 100% 정확히 반영하고, 위젯이 계산하는 수식이 원자료 예시와 정확히 일치해야 함.

## 필수 자가 검수 루프 (종료 전 반드시 실행)

1. `python3 <skill_dir>/scripts/check_note_v2.py <output.html>` 실행 → **PASS (error 0, warn 0)** 확인.
2. `#sources` 절 및 본문에 논문·DOI·PMID·외부 참고 URL이 포함된 경우 반드시 `csbl ref-check <output.html> --check-urls`로 실존 여부 및 서지 일치(`verdict == PASS`, `HIGH = 0`)를 검증한다.
3. Chrome headless로 데스크톱(`1440×1200`)과 모바일(`420×1000`) 스크린샷을 찍어 이미지 읽기 도구로 직접 확인하고, 420px 가로 넘침·SVG 라벨 겹침·초기 상태 깨짐이 있으면 즉시 수정한다.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-interactive-html --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
