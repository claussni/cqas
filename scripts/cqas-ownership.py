#!/usr/bin/env python3
"""cQAS ownership hook (PreToolUse): one writer per file, enforced.

Edit|Write|NotebookEdit: a write to a path in the ownership map is denied unless the
caller's agent_type is the owner. No agent_type means the main session, which owns
nothing; the human edits owned files by hand or through the owner agent.
Agent: starting an agent listed under "spawn" (the architect, the learner) from
inside a subagent is denied; only the main session starts them.

Map: <plugin root>/hooks/ownership.json, plus optional entries from the project's
.cqas/ownership.json, which may only ADD restrictions. The plugin map is written in the
default layout; when .cqas/config.json moves a folder (cqas_layout), the moved path is
protected as well as the default one. Design:
skills/agent-process/references/file-ownership-enforcement.md.

No decision -> exit 0 with no output, and the normal permission flow applies.
Standard library only; never writes anything.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cqas_layout  # noqa: E402

CQAS_BLOCK = re.compile(r"<!--\s*cqas:begin|^## cQAS\s*$", re.M)
FILE_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}
SPAWN_TOOLS = {"Agent", "Task"}


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def bare(name):
    """cQAS agent name without the plugin namespace; other plugins' agents keep theirs."""
    name = name or ""
    return name[len("cqas:"):] if name.startswith("cqas:") else name


def glob_regex(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


def ownership(root, project):
    plugin = load(os.path.join(root, "hooks", "ownership.json")) or {}
    layout, _ = cqas_layout.load(project)  # problems are reported by the startup check
    entries = list(plugin.get("paths", {}).items())
    entries += [(cqas_layout.to_project(g, layout), o) for g, o in entries
                if cqas_layout.to_project(g, layout) != g]
    extra = load(os.path.join(project, ".cqas", "ownership.json")) or {}
    plugin_globs = {g for g, _ in entries}
    entries += [(g, o) for g, o in extra.get("paths", {}).items() if g not in plugin_globs]
    create = {cqas_layout.to_project(c, layout) for c in plugin.get("create", [])}
    return entries, create, {bare(a) for a in plugin.get("spawn", [])}


def inside(path, base):
    rel = os.path.relpath(path, base)
    return not (rel == ".." or rel.startswith(".." + os.sep))


def project_relative(path, project, cwd):
    """Path relative to the checkout it is in: the project, or a git worktree of it
    (e.g. an agent with isolation: worktree), so the map applies there too.
    Matching ignores case (see owners_of), so case-insensitive file systems can't be
    used to slip past it."""
    if not path:
        return None, None
    full = os.path.realpath(os.path.join(cwd or project, path))
    project = os.path.realpath(project)
    cwd = os.path.realpath(cwd) if cwd else project
    base, d = None, os.path.dirname(full)
    while True:
        if os.path.exists(os.path.join(d, ".git")) and (inside(d, project) or d == cwd):
            base = d
            break
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    if base is None:
        base = project if inside(full, project) else (cwd if inside(full, cwd) else None)
    if base is None:
        return None, full
    return os.path.relpath(full, base).replace(os.sep, "/"), full


def owners_of(rel, entries):
    """Owners per matching entry; every matching entry must allow the caller."""
    return [o if isinstance(o, list) else [o] for g, o in entries if glob_regex(g.lower()).match(rel)]


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    return 0


def check_write(hook, project, entries, create):
    tool_input = hook.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("notebook_path")
    rel, full = project_relative(path, project, hook.get("cwd"))
    if rel is None:
        return 0
    matches = owners_of(rel.lower(), entries)
    if not matches:
        return 0
    agent = bare(hook.get("agent_type"))
    if agent and all(agent in {bare(o) for o in owners if o} for owners in matches):
        return 0
    if not agent and rel.lower() in {c.lower() for c in create} and not os.path.exists(full):
        return 0  # init-project creating a missing template file from the main session
    named = sorted({bare(o) for owners in matches for o in owners if o})
    caller = f"the {agent} agent" if agent else "the main session"
    if named:
        how = (f"{rel} is owned by the {' and '.join(named)} agent (cQAS: one writer per file). "
               f"{caller[0].upper() + caller[1:]} may not write it. Report the change you need in your "
               "return or an escalation; the human runs the owner or edits the file by hand.")
    else:
        how = (f"{rel} is protected by cQAS: no agent writes it. Ask the human to edit it by hand.")
    return deny(how)


def check_spawn(hook, spawn_only):
    target = bare((hook.get("tool_input") or {}).get("subagent_type"))
    # agent_id is set only inside a subagent; a main session started with --agent has
    # agent_type but no agent_id, and is the human's own session.
    if hook.get("agent_id") and target in spawn_only:
        return deny(f"cQAS: only the human's main session starts the {target}. Return the request "
                    f"(an escalation or a suggestion) to the human instead of dispatching it.")
    return 0


def main():
    raw = sys.stdin.read()
    log = os.environ.get("CQAS_HOOK_LOG")
    if log:  # manual testing only (TESTING.md)
        with open(log, "a", encoding="utf-8") as f:
            f.write(raw.strip() + "\n")
    try:
        hook = json.loads(raw)
    except ValueError:
        return 0
    project = os.environ.get("CLAUDE_PROJECT_DIR") or hook.get("cwd") or os.getcwd()
    try:
        with open(os.path.join(project, "CLAUDE.md"), encoding="utf-8") as f:
            if not CQAS_BLOCK.search(f.read()):
                return 0
    except (OSError, UnicodeDecodeError):
        return 0
    root = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))
    entries, create, spawn_only = ownership(root, project)
    tool = hook.get("tool_name")
    if tool in FILE_TOOLS:
        return check_write(hook, project, entries, create)
    if tool in SPAWN_TOOLS:
        return check_spawn(hook, spawn_only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
