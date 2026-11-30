#!/usr/bin/env python3
"""cQAS startup check: project version and expected files.

Run as a SessionStart or SubagentStart hook (hook JSON on stdin), or by hand
(no stdin): python3 scripts/cqas-check.py [--context]

Read-only, standard library only, no network. If docs/spec/ exists, the spec check
(cqas-spec.py --check) adds a one-line summary as a warning, never a stop. Never fixes anything; fixing is
the job of `init-project upgrade` (skills/agent-process/references/upgrade-path.md).

Output
  SessionStart:  stop-level findings -> one line on stderr, exit 2 (shown to the user).
                 warnings only       -> systemMessage + additionalContext, exit 0.
                 nothing             -> additionalContext "files complete", exit 0.
  --context:     SessionStart entry for the session's context: additionalContext with
                 the findings, exit 0; silent when there are none.
  SubagentStart: additionalContext with the result, exit 0.
  by hand:       report on stdout, exit 1 on stop-level findings.
"""
import glob
import importlib.util
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cqas_layout  # noqa: E402


def _spec_module():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cqas-spec.py")
    loader = importlib.util.spec_from_file_location("cqas_spec", path)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module

BEGIN = re.compile(r"<!--\s*cqas:begin(?:\s+(\d+\.\d+\.\d+))?\s*-->")
END = re.compile(r"<!--\s*cqas:end\s*-->")
HEADING = re.compile(r"(?m)^## cQAS\s*$")
LETTERED = re.compile(r"(?im)^\s*(mode:\s*[ABC]\b|stop:\s*[AC][1-3]\b)|\bMode [ABC]\b")
TEMPLATE = re.compile(r"(?m)^generated:\s*<date>")  # templates/docs/quality-baseline.md, unfilled
UPGRADE_HINT = "run the upgrade ({}init-project upgrade)"


def vtuple(v):
    return tuple(int(x) for x in v.split("."))


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def cqas_block(text):
    """Return (stamp or None, block text) or None if CLAUDE.md has no cQAS block."""
    m = BEGIN.search(text)
    if m:
        end = END.search(text, m.end())
        return m.group(1), text[m.end(): end.start() if end else len(text)]
    h = HEADING.search(text)
    if h:
        nxt = re.search(r"(?m)^## ", text[h.end():])
        return None, text[h.end(): h.end() + nxt.start() if nxt else len(text)]
    return None


def section(text, heading):
    """Body of a `## heading...` section, or None if absent (prefix match on the heading)."""
    m = re.search(r"(?m)^" + re.escape(heading) + r".*$", text or "")
    if not m:
        return None
    nxt = re.search(r"(?m)^## ", text[m.end():])
    return text[m.end(): m.end() + nxt.start() if nxt else len(text)]


def at(project, rel, layout):
    """Project path of a default-layout path (cqas_layout)."""
    return os.path.join(project, cqas_layout.to_project(rel, layout))


def open_pass(project, layout):
    body = section(read(at(project, "docs/architecture.md", layout)), "## Architect pass")
    if body is None:
        return None
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S).strip()
    return None if body in ("", "none") else body


def plugin_version(root):
    data = read(os.path.join(root, ".claude-plugin", "plugin.json"))
    if data:
        try:
            return json.loads(data)["version"]
        except (ValueError, KeyError):
            pass
    m = re.search(r"cqas-version:\s*(\d+\.\d+\.\d+)",
                  read(os.path.join(root, "skills", "agent-process", "SKILL.md")) or "")
    return m.group(1) if m else None


def manifests(root):
    out = {}
    for path in glob.glob(os.path.join(root, "upgrade", "manifest-*.json")):
        try:
            m = json.loads(read(path) or "")
            out[m["version"]] = m
        except (ValueError, KeyError, TypeError):
            continue
    return out


def guess_version(project, block, layout):
    """Fingerprints for projects without a stamp (upgrade-path.md)."""
    arch = read(at(project, "docs/architecture.md", layout)) or ""
    if "--agent" in block or section(arch, "## Architect pass") is None:
        return "1.0.3", "≤ 1.0.3"
    pass_body = open_pass(project, layout)
    if LETTERED.search(block) or (pass_body and LETTERED.search(pass_body)):
        return "1.0.4", "1.0.4"
    return "1.0.5", "1.0.5"


def adopting(project, layout):
    adrs = [p for p in glob.glob(os.path.join(glob.escape(at(project, "adr", layout)), "*.md"))
            if not os.path.basename(p).startswith("0000")]
    def is_adoption_adr(path):
        first = ((read(path) or "").splitlines() or [""])[0]
        return "adopt" in os.path.basename(path).lower() or "adopt" in first.lower()

    if not any(is_adoption_adr(p) for p in adrs):
        return False
    table = section(read(os.path.join(project, "STATUS.md")), "## Adoption")
    if table is None:
        return False  # section removed: adoption finished
    rows = [r for r in table.splitlines() if r.startswith("|")][2:]  # minus header, separator
    return any(not r.rstrip(" |").rsplit("|", 1)[-1].strip().lower().startswith("adopted")
               for r in rows)


def missing(project, manifest, layout):
    """Return (missing, pending), named in the project's layout.

    missing: expected files, folders and sections that are absent (stop-level).
    pending: adoption files (the quality baseline) that are absent or still the unfilled
    template. The project's generator writes them before Phase 2, so they warn, not stop.
    """
    found, pending = [], []
    name = lambda rel: cqas_layout.to_project(rel, layout)  # noqa: E731
    for f in manifest.get("files", []):
        if not os.path.isfile(at(project, f, layout)):
            found.append(name(f))
    for d in manifest.get("dirs", []):
        if not os.path.isdir(at(project, d, layout)):
            found.append(name(d) + "/")
    for f, heads in manifest.get("sections", {}).items():
        text = read(at(project, f, layout))
        if text is None:
            continue
        found += [f"{name(f)} {h}" for h in heads if section(text, h) is None]
    adoption = manifest.get("adoption")
    if adoption and adopting(project, layout):
        for f in adoption.get("files", []):
            stem = os.path.splitext(at(project, f, layout))[0]
            present = glob.glob(glob.escape(stem) + ".*")
            if not present:
                pending.append(f"{name(f)} not generated yet")
            elif any(TEMPLATE.search(read(p) or "") for p in present):
                pending.append(f"{name(f)} is the unfilled template")
        for f, heads in adoption.get("sections", {}).items():
            text = read(at(project, f, layout)) or ""
            found += [f"{name(f)} {h}" for h in heads if section(text, h) is None]
    return found, pending


def check(project, root):
    """Return (stops, warnings, ok_line, folders_note) or None if not a cQAS project."""
    text = read(os.path.join(project, "CLAUDE.md"))
    found = cqas_block(text) if text else None
    if found is None:
        return None
    stamp, block = found
    layout, layout_problems = cqas_layout.load(project)
    plugin = plugin_version(root)
    known = manifests(root)
    stops, warns = [], []
    plugin_install = os.path.isfile(os.path.join(root, ".claude-plugin", "plugin.json"))
    hint = UPGRADE_HINT.format("/cqas:" if plugin_install else "/")

    if stamp:
        project_v, label = stamp, stamp
    else:
        project_v, label = guess_version(project, block, layout)
        label = f"{label} (guessed, no stamp)"

    if plugin is None:
        stops.append("cQAS install incomplete (no plugin version) — rerun install.sh with --upgrade")
    elif vtuple(project_v) > vtuple(plugin):
        stops.append(f"project {label}, plugin {plugin} — update the plugin")
    elif vtuple(project_v) < vtuple(plugin) or not stamp:
        skipped = [m for v, m in known.items() if vtuple(project_v) < vtuple(v) <= vtuple(plugin)]
        changes = any(m.get("changes", {}).get("project") or m.get("changes", {}).get("rules")
                      for m in skipped)
        if changes or not stamp:
            stops.append(f"project {label}, plugin {plugin} — {hint}")
        else:
            warns.append(f"project {label}, plugin {plugin} — no project or rule changes; "
                         "upgrade when convenient")

    manifest = known.get(project_v)
    stops += layout_problems
    gaps, pending = missing(project, manifest, layout) if manifest else ([], [])
    if gaps:
        stops.append("missing: " + ", ".join(gaps))
    if pending:
        warns.append("baseline pending: " + ", ".join(pending)
                     + " — the gates' generator writes it before Phase 2")
    warns += spec_problems(project)
    if not layout_problems:
        try:
            spec = _spec_module().summary(project)
        except Exception as e:  # a broken spec check must never block a session
            spec = f"spec: check failed ({type(e).__name__})"
        if spec:
            warns.append(spec + " — run cqas-spec.py --check")
    pass_body = open_pass(project, layout)
    if pass_body and LETTERED.search(pass_body):
        stops.append("open Architect pass uses lettered modes or stops — " + hint)

    ok = f"cQAS: project {label} = plugin {plugin}, files complete"
    note = "; folders: " + cqas_layout.describe(layout) if layout else ""
    return stops, warns, ok, note


def spec_problems(project):
    """Invalid "spec" settings in .cqas/config.json: a warning, never a stop."""
    return [] if cqas_layout.load(project)[1] else cqas_layout.spec(project)[1]


def emit_json(event, context, message=None):
    out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}
    if message:
        out["systemMessage"] = message
    print(json.dumps(out))


def main(argv):
    raw = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
    try:
        hook = json.loads(raw) if raw.strip() else {}
    except ValueError:
        hook = {}
    event = hook.get("hook_event_name")
    project = os.environ.get("CLAUDE_PROJECT_DIR") or hook.get("cwd") or os.getcwd()
    root = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))

    result = check(project, root)
    if result is None:
        return 0
    stops, warns, ok, note = result
    line = ("cQAS: " + "; ".join(stops + warns) if stops or warns else ok) + note

    if not event:
        print(line)
        return 1 if stops else 0
    if event == "SessionStart" and "--context" in argv:
        if stops:  # warnings reach the context through the first entry
            emit_json(event, line)
        return 0
    if event == "SessionStart" and stops:
        print(line, file=sys.stderr)
        return 2
    emit_json(event, line, line if warns and event == "SessionStart" else None)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
