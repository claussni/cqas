"""cQAS project layout: where a project keeps the folders cQAS names.

cQAS docs, templates, manifests and the ownership map use the default layout:
adr/, contracts/ and docs/. A project may keep any of them elsewhere, declared in
.cqas/config.json (written by the human; no agent may change it):

    {"folders": {"adr": "docs/adr"}}

to_project() maps a default-layout path to the project's path. Used by
cqas-check.py and cqas-ownership.py. Standard library only.
"""
import json
import os
import posixpath

CONFIG = ".cqas/config.json"
FOLDERS = ("adr", "contracts", "docs")
RESERVED = (".claude", ".cqas", ".git")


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


def load(project):
    """Return ({default: project folder} for folders that differ, [problems])."""
    path = os.path.join(project, CONFIG)
    if not os.path.exists(path):
        return {}, []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, UnicodeDecodeError):
        return {}, [f"{CONFIG} is not valid JSON"]
    folders = data.get("folders", {}) if isinstance(data, dict) else None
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
