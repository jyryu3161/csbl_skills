#!/usr/bin/env bash
# gov-proposal-kit를 Codex·Antigravity의 사용자(전역) 스킬로 등록한다. 복사하지 않고 심볼릭 링크를 걸어
# 키트를 고치면 두 도구에 바로 반영된다.
#   bash gov-proposal-kit/scripts/install_skill.sh            # 등록
#   bash gov-proposal-kit/scripts/install_skill.sh --remove   # 해제
# 위치(공식 문서 기준)
#   Codex       ~/.agents/skills/<이름>/SKILL.md
#   Antigravity ~/.gemini/config/skills/<이름>/SKILL.md  (App·CLI·IDE 공통)
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
NAME="csbl-gov-proposal-kit"   # 스킬 이름(키트 폴더 이름과 별개)
TARGETS=("$HOME/.agents/skills" "$HOME/.gemini/config/skills")

for dir in "${TARGETS[@]}"; do
  link="$dir/$NAME"
  if [[ "${1:-}" == "--remove" ]]; then
    if [[ -L "$link" ]]; then rm "$link"; echo "해제: $link"; fi
    continue
  fi
  mkdir -p "$dir"
  if [[ -e "$link" && ! -L "$link" ]]; then
    echo "건너뜀: $link 가 링크가 아닌 실제 폴더임(직접 확인 후 지울 것)" >&2
    continue
  fi
  ln -sfn "$KIT" "$link"
  echo "등록: $link -> $KIT"
done
