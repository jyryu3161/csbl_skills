---
name: csbl-lab-meeting-minutes
version: "0.1"
updated_at: "2026-12-06"
description: >-
  CSBL 주간 랩미팅 및 과제 추진회의 메모·녹취록·발표자료를 표준 회의록(핵심 논의, 의사결정, 담당자·기한별 액션아이템, 다음 미팅 확인사항)으로 정리한다.
---

# CSBL Lab Meeting & Project Minutes (Blueprint v0.1)

## 표준 출력 구조
1. **회의 메타**: 일시, 참석자, 과제/세션 구분
2. **발표자별 핵심 진행 요약**: 목표 → 금주 결과(정량 수치) → 병목/이슈
3. **확정된 의사결정 (Decisions)**: 결정 내용, 근거, 영향 범위
4. **액션아이템 표**: `No. | 작업 내용 | 담당자 | 기한 | 완료 기준(Deliverable)`
5. **차주 점검 항목**: 미확정 수치·데이터·행정 기한 리마인더

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-lab-meeting-minutes --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
