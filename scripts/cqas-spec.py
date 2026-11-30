#!/usr/bin/env python3
"""cQAS spec index: keep a large specification addressable (large-spec-handling.md).

    python3 cqas-spec.py              regenerate docs/spec-index.md and docs/spec-clauses.tsv
    python3 cqas-spec.py --check      report findings, one per line; exit 1 if any
    python3 cqas-spec.py --hash ID…   print each clause's current hash; exit 1 if one isn't live

Run from the project root (or set CLAUDE_PROJECT_DIR). Paths follow the `docs` mapping in
.cqas/config.json (cqas_layout); test globs and the section cap come from its optional
"spec" key. No docs/spec/ folder: exit 0 silently. Standard library only, no network;
writes only the two generated files, and only when their content changes.

Spec files: docs/spec/<module>.md and docs/spec/_cross-cutting.md, archive in
docs/spec/archive/<module>.md. A clause is a line starting with `[SPEC-<module>-<n>]`,
continued by the following lines up to a blank line, a heading or the next clause.
A section runs from a `#` or `##` heading to the next one. Tests cite a clause as
SPEC-<module>-<n>, or with underscores (test_SPEC_billing_12_…).
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cqas_layout  # noqa: E402

SPEC_DIR = "docs/spec"
INDEX = "docs/spec-index.md"
TABLE = "docs/spec-clauses.tsv"
MODULE = r"[a-z0-9]+(?:-[a-z0-9]+)*"
MARKER = re.compile(r"^\[SPEC-(" + MODULE + r")-([1-9][0-9]*)\]\s*(.*)$")
LOOSE = re.compile(r"^\[SPEC[-_]")
CITE = re.compile(r"(?<![A-Za-z0-9])SPEC[-_]([a-z0-9]+(?:[-_][a-z0-9]+)*?)[-_]([1-9][0-9]*)"
                  r"(?![A-Za-z0-9])")
HEADING = re.compile(r"^(#{1,2})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
NEXT_ID = re.compile(r"^  (" + MODULE + r"):\s*([0-9]+)\s*$")
SKIP_DIRS = {".git", ".hg", ".svn", ".claude", ".cqas", "node_modules", ".venv", "venv",
             "__pycache__", "build", "dist", "target", ".tox", ".mypy_cache", ".pytest_cache"}


def clause_id(module, n):
    return f"SPEC-{module}-{n}"


def norm_hash(text):
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()[:12]


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def module_of(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    return stem.lstrip("_")


def parse(path, rel):
    """(sections, clauses, malformed) of one spec file. rel: project-relative path."""
    lines = (read(path) or "").splitlines()
    sections, clauses, malformed = [], [], []
    sec = clause = None
    fenced = False
    for i, line in enumerate(lines, 1):
        if FENCE.match(line):
            fenced = not fenced
            clause = None
            continue
        h = None if fenced else HEADING.match(line)
        if h:
            sec = {"title": h.group(2), "file": rel, "start": i, "ids": [], "intro": []}
            sections.append(sec)
            clause = None
            continue
        if sec is None and line.strip():
            sec = {"title": "(top)", "file": rel, "start": i, "ids": [], "intro": []}
            sections.append(sec)
        m = None if fenced else MARKER.match(line)
        if m:
            clause = {"id": clause_id(m.group(1), int(m.group(2))), "module": m.group(1),
                      "n": int(m.group(2)), "file": rel, "line": i, "text": [m.group(3)]}
            clauses.append(clause)
            sec["ids"].append(clause["id"])
        elif not fenced and LOOSE.match(line):
            malformed.append(f"{rel}:{i}: malformed clause marker (want [SPEC-<module>-<n>], "
                             "module in lower case)")
            clause = None
        elif not line.strip():
            clause = None
        elif clause is not None:
            clause["text"].append(line)
        elif sec is not None and not sec["ids"]:
            sec["intro"].append(line)
    for k, s in enumerate(sections):
        end = sections[k + 1]["start"] - 1 if k + 1 < len(sections) else len(lines)
        while end > s["start"] and not lines[end - 1].strip():
            end -= 1
        s["end"] = end
    for c in clauses:
        c["hash"] = norm_hash("\n".join(c["text"]))
    return sections, clauses, malformed


def glob_regex(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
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


class Spec:
    def __init__(self, project):
        self.project = project
        self.layout, problems = cqas_layout.load(project)
        self.settings, _ = cqas_layout.spec(project)
        self.problems = problems
        rel = lambda p: cqas_layout.to_project(p, self.layout)  # noqa: E731
        self.spec_rel, self.index_rel, self.table_rel = rel(SPEC_DIR), rel(INDEX), rel(TABLE)
        self.spec_dir = os.path.join(project, self.spec_rel)

    def exists(self):
        return os.path.isdir(self.spec_dir)

    def _files(self, folder):
        d = os.path.join(self.spec_dir, *([folder] if folder else []))
        if not os.path.isdir(d):
            return []
        return sorted(f for f in os.listdir(d)
                      if f.endswith(".md") and os.path.isfile(os.path.join(d, f)))

    def load(self):
        self.sections, self.clauses, self.archived, self.malformed = [], [], [], []
        for name in self._files(None):
            rel = f"{self.spec_rel}/{name}"
            s, c, m = parse(os.path.join(self.spec_dir, name), rel)
            self.sections += s
            self.clauses += c
            self.malformed += m
        for name in self._files("archive"):
            rel = f"{self.spec_rel}/archive/{name}"
            _, c, m = parse(os.path.join(self.spec_dir, "archive", name), rel)
            self.archived += c
            self.malformed += m
        self.live_ids = {c["id"] for c in self.clauses}
        self.archived_ids = {c["id"] for c in self.archived}
        self.old_next = self._old_next_ids()
        self.citations = self._citations()
        return self

    def _old_next_ids(self):
        text = read(os.path.join(self.project, self.index_rel))
        if text is None:
            return None
        out = {}
        for line in text.split("\n---", 1)[0].splitlines():
            m = NEXT_ID.match(line)
            if m:
                out[m.group(1)] = int(m.group(2))
        return out

    def next_ids(self):
        out = dict(self.old_next or {})
        for c in self.clauses + self.archived:
            out[c["module"]] = max(out.get(c["module"], 1), c["n"] + 1)
        return dict(sorted(out.items()))

    def _test_files(self):
        pats = [glob_regex(p) for p in self.settings["tests"]]
        skip = {self.spec_rel, self.index_rel, self.table_rel}
        for d, dirs, files in os.walk(self.project):
            rel_d = os.path.relpath(d, self.project).replace(os.sep, "/")
            rel_d = "" if rel_d == "." else rel_d + "/"
            dirs[:] = sorted(x for x in dirs
                             if x not in SKIP_DIRS and rel_d + x not in skip)
            for f in sorted(files):
                rel = rel_d + f
                if rel not in skip and any(p.match(rel) for p in pats):
                    yield rel

    def _citations(self):
        """{clause id: [(test path, line)]} for every ID a test file cites."""
        out = {}
        for rel in self._test_files():
            try:
                with open(os.path.join(self.project, rel), encoding="utf-8",
                          errors="ignore") as f:
                    lines = f.read().splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                for m in CITE.finditer(line):
                    cid = clause_id(m.group(1).replace("_", "-"), int(m.group(2)))
                    out.setdefault(cid, []).append((rel, i))
        return out

    # generated files -------------------------------------------------------------
    def index_text(self):
        out = ["---", "next-id:"]
        out += [f"  {m}: {n}" for m, n in self.next_ids().items()]
        out += ["---", "# Spec index", "",
                "Generated by cqas-spec.py; do not edit by hand. Read one section at a time, "
                "by file and lines; never the whole spec.", "",
                "| section | file | ids | intro | owner | lines |",
                "|---|---|---|---|---|---|"]
        for s in self.sections:
            owner = module_of(s["file"])
            out.append(f"| {cell(s['title'])} | {s['file']}:{s['start']} | "
                       f"{id_ranges(s['ids'])} | {cell(first_sentence(s['intro']))} | "
                       f"{owner} | {s['end'] - s['start'] + 1} ({s['start']}–{s['end']}) |")
        return "\n".join(out) + "\n"

    def table_text(self):
        out = ["id\tfile\tline\thash\ttests"]
        for c in sorted(self.clauses, key=lambda c: (c["module"], c["n"], c["file"], c["line"])):
            tests = sorted({p for p, _ in self.citations.get(c["id"], [])})
            out.append(f"{c['id']}\t{c['file']}\t{c['line']}\t{c['hash']}\t{','.join(tests)}")
        return "\n".join(out) + "\n"

    def generate(self):
        changed = []
        for rel, text in ((self.index_rel, self.index_text()), (self.table_rel, self.table_text())):
            path = os.path.join(self.project, rel)
            if read(path) != text:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
                changed.append(rel)
        return changed

    # check -----------------------------------------------------------------------
    def findings(self):
        """[(kind, line)] in a fixed order."""
        out = [("malformed", m) for m in self.malformed]
        seen = {}
        for c in self.clauses:
            if c["id"] in seen:
                out.append(("duplicate", f"{c['file']}:{c['line']}: duplicate ID {c['id']} "
                                         f"(also {seen[c['id']]})"))
            else:
                seen[c["id"]] = f"{c['file']}:{c['line']}"
        aseen = {}
        for c in self.archived:
            if c["id"] in aseen:
                out.append(("duplicate", f"{c['file']}:{c['line']}: duplicate ID {c['id']} "
                                         f"in the archive (also {aseen[c['id']]})"))
            else:
                aseen[c["id"]] = f"{c['file']}:{c['line']}"
            if c["id"] in seen:
                out.append(("live and archived", f"{seen[c['id']]}: {c['id']} is live and "
                                                 f"archived ({c['file']}:{c['line']})"))
        if self.old_next is not None:
            for c in self.clauses + self.archived:
                limit = self.old_next.get(c["module"], 1)
                if c["n"] >= limit:
                    out.append(("at or above next-id",
                                f"{c['file']}:{c['line']}: {c['id']} is at or above next-id "
                                f"{limit} for {c['module']} (regenerate the index)"))
            known = self.live_ids | self.archived_ids
            for module, limit in sorted(self.old_next.items()):
                gone = [clause_id(module, n) for n in range(1, limit)
                        if clause_id(module, n) not in known]
                if gone:
                    out.append(("deleted", f"{self.spec_rel}: {', '.join(gone)} deleted without "
                                           "archiving (IDs are never reused)"))
        for c in sorted(self.clauses, key=lambda c: (c["file"], c["line"])):
            if c["id"] not in self.citations:
                out.append(("without tests", f"{c['file']}:{c['line']}: {c['id']} has no test "
                                             "citing it"))
        for cid in sorted(self.citations):
            if cid in self.live_ids:
                continue
            kind = "retired" if cid in self.archived_ids else "unknown"
            for path, line in self.citations[cid]:
                out.append((f"cites {kind}", f"{path}:{line}: test cites {kind} ID {cid}"))
        cap = self.settings["cap"]
        for s in self.sections:
            n = s["end"] - s["start"] + 1
            if n > cap:
                out.append(("over cap", f"{s['file']}:{s['start']}: section "
                                        f"\"{s['title']}\" has {n} lines (cap {cap}): split "
                                        "the module"))
        for rel, text in ((self.index_rel, self.index_text()), (self.table_rel, self.table_text())):
            cur = read(os.path.join(self.project, rel))
            if cur != text:
                state = "missing" if cur is None else "out of date"
                out.append(("generated files", f"{rel}: {state} (run cqas-spec.py)"))
        return out


def cell(text):
    return text.replace("|", "\\|").strip() or "—"


def first_sentence(lines):
    text = " ".join(" ".join(lines).split())
    text = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
    return text if len(text) <= 120 else text[:117].rstrip() + "…"


def id_ranges(ids):
    by_module = {}
    for cid in ids:
        module, n = cid[len("SPEC-"):].rsplit("-", 1)
        by_module.setdefault(module, set()).add(int(n))
    parts = []
    for module in sorted(by_module):
        nums, runs = sorted(by_module[module]), []
        for n in nums:
            if runs and n == runs[-1][1] + 1:
                runs[-1][1] = n
            else:
                runs.append([n, n])
        parts.append(f"SPEC-{module}-" + ", ".join(
            str(a) if a == b else f"{a}..{b}" for a, b in runs))
    return "; ".join(parts) or "—"


def summary(project):
    """One-line summary for the startup check, or None (no spec folder, or no findings)."""
    spec = Spec(project)
    if spec.problems or not spec.exists():
        return None
    found = spec.load().findings()
    if not found:
        return None
    counts = {}
    for kind, _ in found:
        counts[kind] = counts.get(kind, 0) + 1
    return "spec: " + ", ".join(f"{n} {k}" for k, n in counts.items())


def main(argv):
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    spec = Spec(project)
    if not spec.exists():
        return 0
    if spec.problems:
        for p in spec.problems:
            print(p, file=sys.stderr)
        return 2
    spec.load()
    if argv[:1] == ["--check"]:
        found = spec.findings()
        for _, line in found:
            print(line)
        return 1 if found else 0
    if argv[:1] == ["--hash"]:
        hashes = {c["id"]: c["hash"] for c in spec.clauses}
        bad = 0
        for cid in argv[1:]:
            if cid in hashes:
                print(f"{cid} {hashes[cid]}")
            else:
                print(f"{cid} {'retired' if cid in spec.archived_ids else 'unknown'}")
                bad = 1
        return bad
    if argv:
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    changed = spec.generate()
    print(f"cqas-spec: {len(spec.clauses)} clauses; "
          + (f"wrote {', '.join(changed)}" if changed else "generated files up to date"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
