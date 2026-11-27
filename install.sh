#!/usr/bin/env bash
# Install cQAS without the plugin system, by copying agents and skills into a .claude folder.
#   ./install.sh --global              -> ~/.claude            (all projects)
#   ./install.sh --project [DIR]       -> DIR/.claude          (DIR defaults to the current directory)
#   add --force to overwrite existing files
# Prefer the plugin install (see README); use this when plugins aren't available.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="" ; PROJECT_DIR="$PWD" ; FORCE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --global)  MODE=global ;;
    --project) MODE=project
               if [[ $# -gt 1 && "$2" != --* ]]; then PROJECT_DIR="$2"; shift; fi ;;
    --force)   FORCE=1 ;;
    -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

case "$MODE" in
  global)  TARGET="$HOME/.claude"; ROOT_REF="$HOME/.claude" ;;
  project) TARGET="$PROJECT_DIR/.claude"; ROOT_REF=".claude" ;;
  *) echo "Choose --global or --project [DIR]" >&2; exit 2 ;;
esac

# Agent and skill files refer to ${CLAUDE_PLUGIN_ROOT}, which only the plugin system substitutes.
# Here it is rewritten to the install location instead.
install_file() {
  local rel="$1" dest="$TARGET/$1"
  if [[ -e "$dest" && $FORCE -eq 0 ]]; then
    echo "skip (exists): $dest"; return
  fi
  mkdir -p "$(dirname "$dest")"
  sed "s|\${CLAUDE_PLUGIN_ROOT}|$ROOT_REF|g" "$SRC/$rel" > "$dest"
  echo "installed: $dest"
}

cd "$SRC"
while IFS= read -r -d '' f; do
  install_file "${f#./}"
done < <(find ./agents ./skills -type f -print0)

echo
echo "cQAS installed to $TARGET (agents are named without the cqas: prefix)."
echo "First design or adoption run:  claude --agent architect"
echo "Afterwards, from any session:  @agent-orchestrator <task>"
