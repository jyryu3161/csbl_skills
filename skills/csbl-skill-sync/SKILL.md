---
name: csbl-skill-sync
version: "1.0"
updated_at: "2026-12-07"
disable-model-invocation: true
description: Capture skill bugs or improvements discovered in another project session, generalize safely (zero PII/private project data), verify manifests, and sync to csbl_skills GitHub.
---

# CSBL Cross-Session Skill Updater (`csbl-skill-sync`)

다른 프로젝트 폴더에서 작업하다가 특정 `csbl-*` 스킬의 버그, 누락 규칙, 개선점을 발견했을 때 **현재 세션을 떠나지 않고도 중앙 `csbl_skills` 저장소와 GitHub에 안전하게 반영**하기 위한 표준 프로토콜이다.

## 핵심 구조: 왜 수정 즉시 3개 툴에 반영되는가?

- `~/.claude/skills/csbl-*`, `~/.agents/skills/csbl-*`, `~/.gemini/config/skills/csbl-*`는 모두 중앙 저장소(`csbl_skills/skills/csbl-*`)를 가리키는 **심볼릭 링크(symlink)**다.
- 따라서 어떤 프로젝트에서든 심볼릭 링크를 통해 스킬을 수정하면 Claude · Codex · Antigravity 3개 툴에 즉시 반영된다.
- 단, **프로젝트 내부 복사본(`.claude/skills/csbl-*`)을 따로 만들거나 수정하면 drift(불일치)가 발생**하므로 절대 복사본을 만들지 말고 중앙 저장소를 수정한 뒤 `csbl sync`로 검증·푸시한다.

## 표준 업데이트 절차 (어느 프로젝트 폴더에서든 실행 가능)

1. **원인 일반화 (Privacy First — 가장 중요)**:
   - 현재 프로젝트의 비공개 정보(특정 균주명, 미공개 과제번호, 환자/학생 개인정보, 로컬 절대경로 `/Users/...`, API 키)를 **반드시 제거하고 범용 과학/엔지니어링 규칙으로 일반화**한다.
2. **스킬 반영 (2가지 경로 중 선택)**:
   - **경로 A — 1줄 규칙·트랩 추가 (컨텍스트 비대화 방지 권장)**:
     ```bash
     csbl sync --skill csbl-<스킬명> \
       --lesson "발견한 문제/함정 (범용 표현)" \
       --fix "재발 방지 규칙/해결 방법"
     ```
     (`skills/csbl-<스킬명>/LEARNED_RULES.md`에 안전하게 누적 기록; 전역 금지 규칙은 `--scope ledger`로 `docs/NEGATIVE_RULE_LEDGER.md`에 기록)
   - **경로 B — `SKILL.md` 또는 헬퍼 Python 스크립트 직접 수정**:
     - 중앙 저장소의 `skills/csbl-<스킬명>/` 파일을 직접 편집한다(`SKILL.md` frontmatter `description`은 360자 이하 유지).
   - **경로 C — 반복 실수(2회 이상)의 구조적 근절 (`csbl-correct` / `pstack /correct` 권장)**:
     - 같은 실수가 2회 이상 반복되었다면 문서 메모(Tier 5)에 머물지 말고 `csbl-correct`(`/csbl-correct`, `csbl correct scaffold` + `record --verify-proof`)로 아키텍처·스키마·린트·회귀 테스트(Tier 1–4)에 반영해 `docs/RULE_ENFORCEMENT_TABLE.md`와 `csbl verify --strict`로 자동 차단한다.
3. **사전 감사 (Dry-Run — 누수·심볼릭 링크·매니페스트 검증)**:
   ```bash
   csbl sync
   ```
   - 3개 툴 심볼릭 링크 상태 + 현재 프로젝트 내 고립 복사본 탐지
   - API 키 · 로컬 경로 · `.env`의 `CSBL_PRIVATE_BLOCKLIST` 누수 차단
   - `csbl verify --strict` (frontmatter, Python 문법, 버전 동기화) 자동 실행
4. **GitHub 반영 (`pull --rebase` + `push`)**:
   ```bash
   csbl sync --push -m "fix(csbl-<스킬명>): 변경 요약"
   ```
5. **다른 컴퓨터 / 연구실 학생 PC에서 최신 반영 받기**:
   ```bash
   csbl sync --pull
   ```
