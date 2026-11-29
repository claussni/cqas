#!/usr/bin/env python3
"""cQAS subagent status line: shows the mode of each running cQAS agent.

Reads the subagentStatusLine JSON from stdin and writes one override line per
cQAS row. Other agents keep Claude Code's default row. The mode comes from the
dispatch description, which cQAS leads start with a tag such as "stress-test: ...".
"""
import json
import re
import sys

CQAS_AGENTS = {"architect", "orchestrator", "module-owner", "test-agent",
               "reviewer", "doc-agent", "survey-agent", "learner"}
MODE_WORDS = ("design", "revise", "adopt", "code-review", "stress-test",
              "codebase-review", "docs", "code", "spec", "characterization",
              "teach", "edit", "retire")
TAG = re.compile(r"^\s*(" + "|".join(MODE_WORDS) + r")\s*[:\-–]\s*", re.I)


def row(task):
    agent = task.get("agentType") or ""
    if agent.startswith("cqas:"):
        agent = agent[len("cqas:"):]
    elif agent not in CQAS_AGENTS:
        return None  # not a cQAS agent: keep the default row

    text = task.get("description") or task.get("label") or ""
    mode = ""
    m = TAG.match(text)
    if m:
        mode = m.group(1).lower()
        text = text[m.end():]

    tokens = task.get("tokenCount") or 0
    parts = ["cQAS " + agent]
    if mode:
        parts.append("\033[1m" + mode + "\033[0m")
    if text:
        parts.append(text)
    parts.append(f"{tokens / 1000:.0f}k tok" if tokens >= 1000 else f"{tokens} tok")
    return " · ".join(parts)


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    width = data.get("columns") or 0
    for task in data.get("tasks", []):
        content = row(task)
        if content is None:
            continue
        extra = len(content) - len(re.sub(r"\033\[[0-9;]*m", "", content))
        if width and len(content) - extra > width:
            content = content[: width + extra - 1] + "…"
        print(json.dumps({"id": task["id"], "content": content}))


if __name__ == "__main__":
    main()
