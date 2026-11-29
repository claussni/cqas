#!/usr/bin/env bash
# Install cQAS without the plugin system, by copying agents, skills and scripts into a .claude folder.
#   ./install.sh --global              -> ~/.claude            (all projects)
#   ./install.sh --project [DIR]       -> DIR/.claude          (DIR defaults to the current directory)
#   add --upgrade to replace cQAS files left unedited since an earlier release (edited ones are listed)
#   add --force to overwrite existing files, edited or not
# Prefer the plugin install (see README); use this when plugins aren't available.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="" ; PROJECT_DIR="$PWD" ; FORCE=0 ; UPGRADE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --global)  MODE=global ;;
    --project) MODE=project
               if [[ $# -gt 1 && "$2" != --* ]]; then PROJECT_DIR="$2"; shift; fi ;;
    --upgrade) UPGRADE=1 ;;
    --force)   FORCE=1 ;;
    -h|--help) sed -n '2,7p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

case "$MODE" in
  global)  TARGET="$HOME/.claude"; ROOT_REF="$HOME/.claude"; HOOK_ROOT="$HOME/.claude" ;;
  project) TARGET="$PROJECT_DIR/.claude"; ROOT_REF=".claude"; HOOK_ROOT='$CLAUDE_PROJECT_DIR/.claude' ;;
  *) echo "Choose --global or --project [DIR]" >&2; exit 2 ;;
esac

# Files refer to ${CLAUDE_PLUGIN_ROOT}, which only the plugin system substitutes. Here it is
# rewritten to the install location instead (hooks: to an absolute or $CLAUDE_PROJECT_DIR path).
python3 - "$SRC" "$TARGET" "$ROOT_REF" "$HOOK_ROOT" "$FORCE" "$UPGRADE" <<'PY'
import glob, hashlib, json, os, re, sys

src, target, root_ref, hook_root = sys.argv[1:5]
force, upgrade = sys.argv[5] == "1", sys.argv[6] == "1"
TOKEN = "${CLAUDE_PLUGIN_ROOT}"

def sources():
    for top in ("agents", "skills", "scripts", "hooks", "upgrade"):
        for d, _, fs in os.walk(os.path.join(src, top)):
            for f in fs:
                if "__pycache__" not in d:
                    yield os.path.relpath(os.path.join(d, f), src)
    yield "CHANGELOG.md"

def known_hashes():
    """path -> every sha256 that path had in a released version."""
    out = {}
    for m in glob.glob(os.path.join(src, "upgrade", "manifest-*.json")):
        for path, sha in json.load(open(m)).get("hashes", {}).items():
            out.setdefault(path, set()).update(sha if isinstance(sha, list) else [sha])
    return out

def as_source(text):
    """Undo the install-time rewrite, so an installed file hashes like its source."""
    return re.sub(re.escape(root_ref) + r"(?=/(agents|skills|scripts|upgrade|CHANGELOG))", TOKEN, text)

def sha(data):
    return hashlib.sha256(data.encode()).hexdigest()

released = known_hashes() if upgrade else {}
edited, skipped = [], 0
for rel in sources():
    text = open(os.path.join(src, rel), encoding="utf-8").read()
    new = text.replace(TOKEN, root_ref)
    dest = os.path.join(target, rel)
    if os.path.exists(dest):
        cur = open(dest, encoding="utf-8").read()
        if cur == new:
            continue
        if not force:
            unedited = rel.startswith("upgrade/") or sha(as_source(cur)) in released.get(rel, ())
            if not (upgrade and unedited):
                if upgrade:
                    edited.append(dest)
                else:
                    print("skip (exists): " + dest)
                    skipped += 1
                continue
        print("updated: " + dest)
    else:
        print("installed: " + dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        f.write(new)

# Files earlier releases installed and this one no longer ships: removed if unedited.
for rel in ("scripts/subagent-statusline.py",):
    dest = os.path.join(target, rel)
    if upgrade and os.path.exists(dest):
        if sha(as_source(open(dest, encoding="utf-8").read())) in released.get(rel, ()):
            os.remove(dest); print("removed: " + dest)
        else:
            edited.append(dest + " (no longer part of cQAS)")

if skipped:
    print(f"\n{skipped} existing files differ from this release and were skipped. To update an earlier"
          "\ncQAS install, rerun with --upgrade; a partial update leaves old agents with new hooks.")
if edited:
    print("\nLocally edited, left as they are (compare with the new version, or rerun with --force):")
    for d in edited:
        print("  " + d)

# Hooks: merged into TARGET/settings.json. Only missing entries are added; earlier cQAS
# entries are replaced, and the subagentStatusLine of releases before 1.0.9 (a setting
# Claude Code removed) is taken out. Nothing else already there is changed or removed.
def rewrite(x):
    if isinstance(x, dict): return {k: rewrite(v) for k, v in x.items()}
    if isinstance(x, list): return [rewrite(v) for v in x]
    return x.replace(TOKEN, hook_root) if isinstance(x, str) else x

dest = os.path.join(target, "settings.json")
new = rewrite(json.load(open(os.path.join(src, "settings.json"))))
cur = json.load(open(dest)) if os.path.exists(dest) else {}
added = []
old_row = cur.get("subagentStatusLine")
if isinstance(old_row, dict) and "subagent-statusline.py" in old_row.get("command", ""):
    del cur["subagentStatusLine"]; added.append("subagentStatusLine (removed)")
for key, val in new.items():
    if key == "hooks":
        hooks = cur.setdefault("hooks", {})
        for event, groups in val.items():
            ours = lambda g: "cqas-" in json.dumps(g)
            have = hooks.setdefault(event, [])
            stale = [g for g in have if ours(g) and g not in groups]
            if stale:  # an earlier cQAS release's entry: replaced, not kept beside the new one
                have[:] = [g for g in have if g not in stale]
                added.append("hooks." + event + " (replaced)")
            for g in groups:
                if g not in have:
                    have.append(g); added.append("hooks." + event)
    elif key not in cur:
        cur[key] = val; added.append(key)
if added:
    os.makedirs(target, exist_ok=True)
    with open(dest, "w") as f:
        json.dump(cur, f, indent=2); f.write("\n")
    print("settings: updated " + ", ".join(sorted(set(added))) + " in " + dest)
PY

echo
echo "cQAS installed to $TARGET (agents are named without the cqas: prefix)."
echo "Start from any session, e.g.:  /architect adopt this project"
echo "Upgrading a project that already uses cQAS:  /init-project upgrade"
