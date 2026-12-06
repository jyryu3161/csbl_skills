---
name: csbl-ml-reproducibility-audit
version: "0.1"
updated_at: "2026-12-06"
description: >-
  바이오·화학정보 ML/AI 연구 코드와 실험 설계의 데이터 누수(data leakage), 분할 타당성(scaffold/cluster split),
  시드 고정, 베이스라인 공정성, GitHub/Zenodo 공개 준비도를 감사하는 CSBL 연구 재현성 스킬.
---

# CSBL ML/AI Reproducibility & Leakage Audit (Blueprint v0.1)

## 5대 감사 게이트
1. **분할·누수 검사**: 정규화/스케일링/특성선택/임베딩 사전학습이 train 분할 내부에서만 적합(fit)되었는지, 화학구조(Bemis-Murcko scaffold)·유사도 군집·배치·공여자 단위로 누수가 없는지 검증.
2. **베이스라인 공정성**: 단순 평균·선형·전통 ML(RF/XGBoost) 베이스라인이 동일 분할·동일 지표·충분한 튜닝으로 비교되었는지 확인.
3. **불확실성·보정**: 다중 시드/교차검증 분산(mean ± s.d. 또는 95% CI), 클래스 불균형 지표(AUROC + AUPRC + Balanced Accuracy), 적용 범위(applicability domain) 보고 여부 확인.
4. **코드·환경 재현성**: `environment.yml`/`requirements.txt` 버전 고정, 난수 시드 고정, 1-command 재현 스크립트 및 샘플 입력 검증.
5. **공개 윤리·라이선스**: 환자/민감 정보 제거, 외부 데이터셋·모델 라이선스 표기, DOI/Zenodo 아카이브 준비.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-ml-reproducibility-audit --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
