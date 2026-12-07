---
name: csbl-correct
version: "1.0"
updated_at: "2026-12-07"
description: >-
  pstack /correct 방식의 구조적 실수 근절 스킬. 반복되는 에이전트·스킬 실수를 문서 메모가 아닌
  최상위 강제 계층(아키텍처→스키마→린트/가드→회귀 증명 테스트→문서)으로 반영하고,
  실제 과거 실수에서 실패함을 증명한 뒤 RULE_ENFORCEMENT_TABLE에 등재. Use for /correct, pstack correct, 반복 실수 구조적 방지.
---

# CSBL Structural Mistake Eliminator (`csbl-correct` — `pstack /correct` Engine)

반복되는 에이전트 실수나 사용자가 교정한 오류를 **"다음엔 주의하라"는 문서 메모로 덮지 않고, 구조적으로 재발 불가능하게 만드는** 스킬이다(Lauren Tan의 `pstack /correct` 방법론을 `csbl_skills` 및 타 프로젝트 저장소에 맞게 네이티브 구현).

> **핵심 원칙 (Contributor-As-Agent Assumption)**: 모든 미래 에이전트는 자기가 연 파일 몇 개만 보고, 가장 가까운 예시를 복제하며, 통과하는 가장 짧은 경로를 택한다. 따라서 **문서 한 줄 추가보다 저장소 구조·스키마·린트·회귀 테스트로 잘못된 경로를 물리적으로 차단**해야 한다.

---

## 1. 5단계 구조적 강제 사다리 (Highest Practical Tier First)

실수 유형(같은 실수 2회 이상 발생 또는 치명적 1회 오류)을 발견하면 반드시 아래 **위에서 아래 순서**로 가장 강한 계층에 반영한다:

| 순위 | 강제 계층 | 구체적 반영 방법 (`csbl_skills` 기준) |
|---|---|---|
| **Tier 1** | **아키텍처 · 단일 진실 원천 (SSOT)** | 잘못된 경로를 아예 호출 불가하게 제거, 레거시/중복 스크립트 삭제, 빌더 내부에서 강제 고정(예: `hwpx_navy_kit.py` `ls=100%`, `refine_loop.py` 자동 롤백) |
| **Tier 2** | **스키마 · 타입 · 설정 계약** | 잘못된 상태를 표현 불가하게 고정(예: JSON 토큰 스키마, `.env.example` 기본값 계약, `SKILL.md` YAML frontmatter 계약) |
| **Tier 3** | **린트 · 가드 · CI 검사 (오류 메시지에 정확한 수정법 명시!)** | `scripts/ko_report_guard.py`, `scripts/verify_references.py`, `scripts/template_fidelity.py`, `scripts/fig_audit.py`, `audit_manuscript_style.py`, `scripts/verify_manifests.py` 등에 결정적 규칙 추가 |
| **Tier 4** | **행동 증명 회귀 테스트 (Proof Test)** | 과거 실수의 최소 재현 샘플에서 **실패(FAIL)**하고 정상 샘플에서 **통과(PASS)**하는 단위 테스트를 추가해 `csbl verify --strict`에 연결 |
| **Tier 5** | **문서 · `SKILL.md` 규칙 (최후 수단)** | 기계적 판별이 불가능한 주관적 판단에만 제한적으로 허용. **동일 Tier 5 규칙이 `Recurrences >= 2`가 되면 `csbl verify --strict`가 즉시 FAIL을 발생시켜 Tier 1–4 승격을 강제한다.** |

---

## 2. 표준 실행 절차 (`/csbl-correct` · `csbl correct`)

1. **실수 클래스 수집 & 중복 군집화 (`mine`)**:
   ```bash
   csbl correct mine --repo . --limit 60
   ```
   - 최근 `git log`(`fix:`/`revert`/`guard`), `LEARNED_RULES.md`, 현재 세션에서 사용자가 교정한 실수를 검토해 **실수 클래스(Class)**로 일반화한다(비공개 과제명·학생 정보·로컬 경로 절대 제거).
   - 이미 `docs/RULE_ENFORCEMENT_TABLE.md`에 있는 규칙인데 재발했다면, **현재 강제 계층이 너무 낮다**는 뜻이므로 반드시 상위 계층(Tier 1–4)으로 승격한다.

2. **스캐폴드 생성 & 최상위 계층 구현 (`scaffold`)**:
   ```bash
   csbl correct scaffold --rule-id R13 --target ko_guard \
     --mistake "반복되는 실수 클래스 요약" \
     --fix "오류 메시지에 명시할 정확한 수정 방법"
   ```
   - 선택한 Tier(1–4)에 맞게 실제 코드/가드를 구현한다.
   - **린트 오류 메시지 규칙**: 단순 `"규칙 위반"` 금지 — 반드시 **무엇이 잘못되었고 어떤 파일/함수/표현으로 고쳐야 하는지** 오류 메시지 안에 명시한다.

3. **실패 증명 (Prove It Fails on a Real Past Mistake — 필수!)**:
   - 해당 실수의 실제 과거 사례(최소 재현 입력)를 테스트에 넣어:
     - **나쁜 입력 → 새 검사기가 반드시 FAIL**
     - **수정된 정상 입력 → 새 검사기가 반드시 PASS**
     임을 직접 실행해 증명한다.
   - 로컬 명령과 CI(`csbl verify --strict`)에서 **완전히 동일한 검사**가 돌도록 연결한다.

4. **규칙 강제 표 등록 및 감사 (`record` + `audit`)**:
   ```bash
   csbl correct record \
     --mistake "일반화된 실수 클래스" \
     --tier 3 \
     --enforcer scripts/ko_report_guard.py \
     --proof scripts/test_korean_report_guards.py \
     --recurrences 2 --verify-proof

   csbl correct audit
   csbl verify --strict
   ```
   - 예외가 불가피한 줄에는 반드시 만료일과 승인자를 명시한다:
     `# csbl-ignore: R03 reason="한시적 사유" expires=YYYY-MM-DD approved=pi`
     (만료일이 지나면 `csbl correct audit`와 `csbl verify --strict`가 자동 차단한다.)

5. **타 프로젝트 세션에서 발견한 실수 동기화 (`csbl sync`)**:
   - 다른 프로젝트에서 작업 중이었다면 비공개 정보 제거 후 `csbl sync --push -m "fix(correct): enforce Rxx ..."`로 중앙 `csbl_skills`와 GitHub에 반영한다.
   - 구조적으로 완전히 불가능해진 과거 규칙은 `docs/RULE_ENFORCEMENT_TABLE.md`에서 `Retired`로 정리하고 불필요한 문서 규칙을 덜어낸다.

---

## 3. 종료 전 필수 자가 검수 체크리스트

- [ ] 반복 실수(2회+)를 문서(Tier 5)로만 적지 않고 **Tier 1–4 구조적 강제 수단**으로 반영했는가?
- [ ] 새 가드/린트의 오류 메시지가 **정확한 수정 방법**을 직접 안내하는가?
- [ ] 실제 과거 실수 재현 샘플에서 **실패(FAIL)**하고 정상 샘플에서 **통과(PASS)**하는 Proof Test를 실행해 증명했는가?
- [ ] `docs/RULE_ENFORCEMENT_TABLE.md`에 등재되고 `csbl correct audit` + `csbl verify --strict`가 **0 errors / 0 warnings**로 통과했는가?
- [ ] 비공개 데이터·로컬 경로·시크릿 유출이 0건(`csbl sync` Leak Guard PASS)인가?
