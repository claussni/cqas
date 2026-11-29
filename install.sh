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
done < <(find ./agents ./skills ./scripts ./upgrade -type f -print0)

# Hooks and the agent-panel row: merged into TARGET/settings.json. Only missing entries
# are added; nothing already there is changed or removed.
case "$MODE" in
  global)  HOOK_ROOT="$HOME/.claude" ;;
  project) HOOK_ROOT='$CLAUDE_PROJECT_DIR/.claude' ;;
esac
python3 - "$SRC/settings.json" "$TARGET/settings.json" "$HOOK_ROOT" <<'PY'
import json, os, sys
src, dest, root = sys.argv[1:4]
def rewrite(x):
    if isinstance(x, dict): return {k: rewrite(v) for k, v in x.items()}
    if isinstance(x, list): return [rewrite(v) for v in x]
    return x.replace("${CLAUDE_PLUGIN_ROOT}", root) if isinstance(x, str) else x
new = rewrite(json.load(open(src)))
cur = json.load(open(dest)) if os.path.exists(dest) else {}
added = []
for key, val in new.items():
    if key == "hooks":
        hooks = cur.setdefault("hooks", {})
        for event, groups in val.items():
            have = hooks.setdefault(event, [])
            for g in groups:
                if g not in have:
                    have.append(g); added.append("hooks." + event)
    elif key not in cur:
        cur[key] = val; added.append(key)
if added:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w") as f:
        json.dump(cur, f, indent=2); f.write("\n")
    print("settings: added " + ", ".join(sorted(set(added))) + " to " + dest)
else:
    print("settings: nothing to add in " + dest)
PY

echo
echo "cQAS installed to $TARGET (agents are named without the cqas: prefix)."
echo "Start from any session, e.g.:  @agent-architect adopt this project"
