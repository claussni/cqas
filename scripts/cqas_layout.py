"""cQAS project layout: where a project keeps the folders cQAS names.

cQAS docs, templates, manifests and the ownership map use the default layout:
adr/, contracts/ and docs/. A project may keep any of them elsewhere, declared in
.cqas/config.json (written by the human; no agent may change it):

    {"folders": {"adr": "docs/adr"}, "spec": {"tests": ["tests/**"], "cap": 150}}

to_project() maps a default-layout path to the project's path; spec() returns the
settings cqas-spec.py uses. Used by cqas-check.py, cqas-ownership.py and cqas-spec.py.
Standard library only.
"""
import json
import os
import posixpath

CONFIG = ".cqas/config.json"
FOLDERS = ("adr", "contracts", "docs")
RESERVED = (".claude", ".cqas", ".git")
SPEC_DEFAULTS = {
    "cap": 150,
    "tests": ["tests/**", "test/**", "spec/**", "**/__tests__/**", "**/test_*.*",
              "**/*_test.*", "**/*.test.*", "**/*.spec.*", "**/*Test.*", "**/*Tests.*"],
}


def _clean(value):
    """Normalized project-relative folder, or None if the value can't be one."""
    if not isinstance(value, str) or not value.strip():
        return None
    p = value.strip().replace("\\", "/")
    if p.startswith("./"):
        p = p[2:]
    if p.startswith("/") or ":" in p:
        return None
    p = posixpath.normpath(p)
    if p in (".", "") or p == ".." or p.startswith("../"):
        return None
    if p.split("/")[0].lower() in RESERVED:
        return None
    return p


def _read(project):
    """(config dict, [problems]); {} when the file is absent."""
    path = os.path.join(project, CONFIG)
    if not os.path.exists(path):
        return {}, []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, UnicodeDecodeError):
        return {}, [f"{CONFIG} is not valid JSON"]
    if not isinstance(data, dict):
        return {}, [f"{CONFIG} must be a JSON object"]
    return data, []


def _glob_ok(value):
    return (isinstance(value, str) and value.strip() and not value.startswith("/")
            and "\\" not in value and ".." not in value.split("/"))


def spec(project):
    """Return ({"cap": int, "tests": [globs]}, [problems]) for cqas-spec.py."""
    data, problems = _read(project)
    out = dict(SPEC_DEFAULTS)
    if problems or "spec" not in data:
        return out, problems
    cfg = data["spec"]
    if not isinstance(cfg, dict):
        return out, [f'{CONFIG}: "spec" must be an object']
    for key, value in cfg.items():
        if key == "cap":
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                problems.append(f'{CONFIG}: "spec.cap" must be a positive integer')
            else:
                out["cap"] = value
        elif key == "tests":
            if (not isinstance(value, list) or not value
                    or not all(_glob_ok(v) for v in value)):
                problems.append(f'{CONFIG}: "spec.tests" must be a non-empty list of '
                                "relative globs inside the project")
            else:
                out["tests"] = [v.strip() for v in value]
        else:
            problems.append(f"{CONFIG}: unknown spec key {key!r} (known: cap, tests)")
    return out, problems


def load(project):
    """Return ({default: project folder} for folders that differ, [problems]).

    The "spec" settings are checked by spec(), not here: they never block a session."""
    data, problems = _read(project)
    if problems:
        return {}, problems
    folders = data.get("folders", {})
    if not isinstance(folders, dict):
        return {}, [f'{CONFIG}: "folders" must be an object']
    out, problems = {}, []
    for key, value in folders.items():
        if key not in FOLDERS:
            problems.append(f"{CONFIG}: unknown folder {key!r} (known: {', '.join(FOLDERS)})")
            continue
        clean = _clean(value)
        if clean is None:
            problems.append(f"{CONFIG}: folder {key!r} → {value!r} is not a relative path "
                            "inside the project")
        elif clean != key:
            out[key] = clean
    targets = list(out.values())
    if len(set(targets)) != len(targets):
        problems.append(f"{CONFIG}: two folders map to the same path")
    return out, problems


def to_project(path, folders):
    """Map a default-layout path (or glob) to the project's layout."""
    for key, target in folders.items():
        if path == key:
            return target
        if path.startswith(key + "/"):
            return target + path[len(key):]
    return path


def describe(folders):
    """'adr → docs/adr, …' for messages, or '' for the default layout."""
    return ", ".join(f"{k}/ → {v}/" for k, v in sorted(folders.items()))
