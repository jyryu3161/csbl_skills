#!/usr/bin/env bash
# install.sh — One-command installer for csbl_skills across Claude Code, OpenAI Codex, and Antigravity (Gemini),
# plus the unified `csbl` CLI (`~/.local/bin/csbl`).
#
# Usage:
#   bash install.sh                  # Symlink all csbl-* skills (3 tools) + Claude commands + `csbl` CLI + .env
#   bash install.sh --dry-run        # Preview all links without modifying home directories
#   bash install.sh --claude         # Install to Claude Code (~/.claude/skills) only
#   bash install.sh --codex          # Install to Codex (~/.agents/skills) only
#   bash install.sh --antigravity    # Install to Antigravity (~/.gemini/config/skills) only
#   bash install.sh --no-cli         # Skip symlinking ~/.local/bin/csbl
#   bash install.sh --remove         # Unlink all csbl-* skills and ~/.local/bin/csbl
#   bash install.sh --pip            # Also install Python dependencies from requirements.txt
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SKILLS_DIR="$REPO/skills"
DRY_RUN=0
REMOVE=0
DO_PIP=0
INSTALL_CLI=1
TARGETS=()

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --remove) REMOVE=1 ;;
    --pip) DO_PIP=1 ;;
    --no-cli) INSTALL_CLI=0 ;;
    --claude) TARGETS+=("$HOME/.claude/skills") ;;
    --codex) TARGETS+=("$HOME/.agents/skills") ;;
    --antigravity) TARGETS+=("$HOME/.gemini/config/skills") ;;
    --all) ;;
    -h|--help)
      sed -n '2,13p' "$0"
      exit 0
      ;;
  esac
done

if [ ${#TARGETS[@]} -eq 0 ]; then
  TARGETS=(
    "$HOME/.claude/skills"
    "$HOME/.agents/skills"
    "$HOME/.gemini/config/skills"
  )
fi

if [ "$DO_PIP" -eq 1 ]; then
  echo "Installing Python dependencies..."
  python3 -m pip install -r "$REPO/requirements.txt"
fi

if [ ! -f "$REPO/.env" ] && [ -f "$REPO/.env.example" ] && [ "$DRY_RUN" -eq 0 ] && [ "$REMOVE" -eq 0 ]; then
  cp "$REPO/.env.example" "$REPO/.env"
  echo "Created $REPO/.env from .env.example (edit optional API keys/defaults anytime)."
fi

echo "=== CSBL Skills Installer v2.4 (repo=$REPO, dry_run=$DRY_RUN, remove=$REMOVE) ==="
COUNT=0
for skill_dir in "$SKILLS_DIR"/csbl-*; do
  [ -d "$skill_dir" ] || continue
  [ -f "$skill_dir/SKILL.md" ] || continue
  name="$(basename "$skill_dir")"
  COUNT=$((COUNT + 1))
  for tdir in "${TARGETS[@]}"; do
    dest="$tdir/$name"
    if [ "$REMOVE" -eq 1 ]; then
      if [ -L "$dest" ]; then
        echo "  UNLINK $dest"
        [ "$DRY_RUN" -eq 0 ] && rm "$dest"
      fi
      continue
    fi
    if [ -e "$dest" ] && [ ! -L "$dest" ]; then
      backup="$tdir/.csbl_backup_$(date +%Y%m%d_%H%M%S)"
      echo "  BACKUP+LINK $dest -> $skill_dir (backup: $backup/$name)"
      if [ "$DRY_RUN" -eq 0 ]; then
        mkdir -p "$backup"
        mv "$dest" "$backup/$name"
        ln -sfn "$skill_dir" "$dest"
      fi
    else
      echo "  LINK   $dest -> $skill_dir"
      if [ "$DRY_RUN" -eq 0 ]; then
        mkdir -p "$tdir"
        ln -sfn "$skill_dir" "$dest"
      fi
    fi
  done
done

# Prune broken repo-owned csbl-* symlinks left behind after skill renames
if [ "$REMOVE" -eq 0 ]; then
  for tdir in "${TARGETS[@]}"; do
    [ -d "$tdir" ] || continue
    for existing in "$tdir"/csbl-*; do
      [ -L "$existing" ] || continue
      if [ ! -e "$existing" ]; then
        link_target="$(readlink "$existing" || true)"
        case "$link_target" in
          "$SKILLS_DIR"/*|*/csbl_skills/skills/*)
            echo "  PRUNE  $existing (broken link -> $link_target)"
            [ "$DRY_RUN" -eq 0 ] && rm -f "$existing"
            ;;
        esac
      fi
    done
  done
fi

if [ "$INSTALL_CLI" -eq 1 ] && [ -f "$REPO/bin/csbl" ]; then
  cli_dest="$HOME/.local/bin/csbl"
  if [ "$REMOVE" -eq 1 ]; then
    if [ -L "$cli_dest" ]; then
      echo "  UNLINK $cli_dest"
      [ "$DRY_RUN" -eq 0 ] && rm "$cli_dest"
    fi
  else
    echo "  CLI    $cli_dest -> $REPO/bin/csbl"
    if [ "$DRY_RUN" -eq 0 ]; then
      chmod +x "$REPO/bin/csbl"
      mkdir -p "$HOME/.local/bin"
      ln -sfn "$REPO/bin/csbl" "$cli_dest"
    fi
  fi
fi

# Symlink slash commands (`commands/csbl-*.md`) into `~/.claude/commands` when Claude target is enabled
for tdir in "${TARGETS[@]}"; do
  if [ "$tdir" = "$HOME/.claude/skills" ] && [ -d "$REPO/commands" ]; then
    cmd_dir="$HOME/.claude/commands"
    for cmd_file in "$REPO/commands"/csbl-*.md; do
      [ -f "$cmd_file" ] || continue
      cname="$(basename "$cmd_file")"
      cdest="$cmd_dir/$cname"
      if [ "$REMOVE" -eq 1 ]; then
        if [ -L "$cdest" ]; then
          echo "  UNLINK $cdest"
          [ "$DRY_RUN" -eq 0 ] && rm "$cdest"
        fi
      else
        echo "  CMD    $cdest -> $cmd_file"
        if [ "$DRY_RUN" -eq 0 ]; then
          mkdir -p "$cmd_dir"
          ln -sfn "$cmd_file" "$cdest"
        fi
      fi
    done
  fi
done

echo ""
echo "Processed $COUNT csbl-* skills across ${#TARGETS[@]} tool target(s)."
if [ "$DRY_RUN" -eq 0 ] && [ "$REMOVE" -eq 0 ]; then
  if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo "Tip: Add ~/.local/bin to your PATH to invoke \`csbl\` directly:"
    echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
  fi
  echo ""
  python3 "$REPO/scripts/doctor.py" || true
fi
