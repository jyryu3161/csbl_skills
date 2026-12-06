---
name: csbl-skill-eval
version: "1.0"
updated_at: "2026-12-06"
description: >-
  CSBL 스킬의 버전 변경·통합·신규 작성 시 동일 표준 가상 벤치마크(T1 연구 트랙 / T2 강의 트랙)로
  2단계 토너먼트(후보 스킬 비교 → 승자 스킬 × Claude·Codex·Gemini 교차 실행)와
  자동 코드 감사(40점) + 3-LLM 블라인드 채점(60점, 자기 채점 편향 별도 표기)을 수행하는 회귀 평가 스킬.
---

# CSBL Skill Regression & Multi-LLM Benchmark Harness (`csbl-skill-eval`)

스킬을 수정하거나 통합할 때 감으로 판단하지 않고 **동일 주제 · 동일 데이터 · 블라인드 3-LLM 채점**으로 품질 상승을 검증한다.

## 평가 체계 (100점 = 자동 40 + 3-LLM 판정 60)

1. **자동 코드 감사 (40점)**: `scripts/eval_benchmark.py`가 HWPX/PPTX/HTML/SVG/PNG 무결성, 폰트 임베딩, 텍스트 편집 가능성, 금지어·줄표 린트, 수치·원자료 정합성을 결정적으로 계측한다.
2. **3-LLM 블라인드 채점 (60점)**: 제작에 참여한 모델까지 포함해 `claude`, `codex`, `gemini`(`agy`) 3개 모델 모두 블라인드 ID로 채점한다.
3. **자기 채점 편향(Self-Bias) 분리 표기**:
   - `all3_mean`: 3개 평가자 단순 평균
   - `peer_mean`: 제작 모델을 제외한 타 2개 평가자 평균
   - `self_bias_delta = self_score - peer_mean` (+면 자기 편향 관대, -면 자기 비판 엄격)

## 실행 명령

```bash
# 단일 산출물 평가 (자동 40 + 3-LLM 블라인드 60 + Self-Bias Δ)
python3 <repo>/scripts/eval_benchmark.py \
  --kind report_bundle|proposal_figure|deck|interactive_html|manuscript|pi_document \
  --run-dir <산출물_폴더> --facts <기준_사실표> \
  --generator claude|codex|gemini --candidate-label CAND-A

# 동일 스킬을 Claude·Codex·Gemini 3개 도구에서 동시 실행 + 블라인드 비교 + 우승 템플릿 선정
python3 <repo>/scripts/run_3llm_compare.py \
  --skill csbl-academic-paper-style-editor \
  --kind manuscript --brief <prompt.md> --facts <source.md> --out-dir <out_dir>

# Round 2~3 체크리스트 기반 자동 반복 개선 루프 (Peer-2 >= 95.0 도달까지)
python3 <repo>/scripts/refine_loop.py \
  --kind deck --run-dir <산출물_폴더> --facts <기준_사실표> \
  --generator codex --max-rounds 3 --target 95.0
```

## 승격 게이트 (`canonical/` 진입 조건)
- 자동 High 결함 0건
- `total_peer`(타 LLM 평균 합산) ≥ 90점 (핵심 문서·발표·그래프 스킬 ≥ 93~95점)
- 직전 `canonical/` 버전 대비 점수 동등 이상 및 결함 감소 확인 후 `archive/<skill>_YYYY-MM-DD/` 백업 → `scripts/sync_skills.sh --dry-run` 확인 → `--apply` 반영.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-skill-eval --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
