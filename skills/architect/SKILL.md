---
name: architect
description: Start or continue the cQAS architect — design a new project, revise a border after an escalation, adopt an existing codebase, bring a large specification into addressable form or update it (spec), or answer the questions it returned at its last stop.
argument-hint: "[design|revise|adopt|spec|continue] <request, or your answers>"
disable-model-invocation: true
---

# /cqas:architect

Run the cQAS architect for the user. You only dispatch and relay; the architect does the work.

Request: $ARGUMENTS

1. **Answers to an open stop.** If an architect from this session returned a `FOR THE HUMAN` list and the request answers it, resume that architect with the answers (SendMessage). If it can't be resumed, dispatch a fresh one as in step 2, with the answers and "continue from the Architect pass in docs/architecture.md".
2. **Otherwise dispatch** `cqas:architect` (bare `architect` in a copied install) with the Agent tool. The brief is the request as written; with no request, "continue the open Architect pass in docs/architecture.md, or pick the mode from the repo state and say which". Start the dispatch's short description with the mode if the request names one (`adopt: …`).
3. **Relay.** Show the user the returned `FOR THE HUMAN` items as written, numbered, and wait. Never answer the architect's questions or confirm a hand-off yourself. Pass on `NEXT`: the user answers with `/cqas:architect <answers>`.

Only the main session starts the architect; a plugin hook denies it from inside a subagent.
