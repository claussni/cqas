#!/usr/bin/env python3
"""Write sha256 hashes of the files install.sh copies into a release manifest.

  python3 dev/manifest-hashes.py 1.0.6            # from the working tree
  python3 dev/manifest-hashes.py 1.0.5 7ec3536    # from a git commit

install.sh --upgrade uses them to tell unedited cQAS files from locally edited ones.
Manifests themselves (upgrade/) are not hashed: they are always replaced.
"""
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TREES = ("agents/", "skills/", "scripts/", "hooks/")
SINGLE = ("CHANGELOG.md",)


def wanted(path):
    return path.startswith(TREES) or path in SINGLE


def from_git(rev):
    names = subprocess.run(["git", "-C", ROOT, "ls-tree", "-r", "--name-only", rev],
                           capture_output=True, text=True, check=True).stdout.split()
    return {n: subprocess.run(["git", "-C", ROOT, "show", f"{rev}:{n}"],
                              capture_output=True, check=True).stdout
            for n in names if wanted(n)}


def from_tree():
    out = {}
    for top in TREES + SINGLE:
        base = os.path.join(ROOT, top)
        paths = [base] if os.path.isfile(base) else [
            os.path.join(d, f) for d, _, fs in os.walk(base) for f in fs]
        for p in paths:
            rel = os.path.relpath(p, ROOT)
            if "__pycache__" not in rel:
                with open(p, "rb") as f:
                    out[rel] = f.read()
    return out


def main(version, rev=None):
    files = from_git(rev) if rev else from_tree()
    path = os.path.join(ROOT, "upgrade", f"manifest-{version}.json")
    with open(path, encoding="utf-8") as f:
        manifest = json.load(f)
    manifest["hashes"] = {k: hashlib.sha256(v).hexdigest() for k, v in sorted(files.items())}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(f"{path}: {len(files)} hashes")


if __name__ == "__main__":
    main(*sys.argv[1:3])
