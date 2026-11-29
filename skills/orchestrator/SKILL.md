---
name: orchestrator
description: Run the cQAS orchestrator — implement requirements against the frozen contracts, run adoption phases (characterization tests, baseline, ratchet), or report the project status. It dispatches module owners, test agents, reviewers and doc agents and keeps STATUS.md.
argument-hint: "<what to run, e.g. 'implement requirement 12' or 'Phase 1: characterization tests for billing'>"
disable-model-invocation: true
---

# /cqas:orchestrator

Run the cQAS orchestrator for the user. You only dispatch and relay.

Request: $ARGUMENTS

1. Dispatch `cqas:orchestrator` (bare `orchestrator` in a copied install) with the Agent tool. The brief is the request as written; with no request, "report the state from STATUS.md and propose the next tasks". Don't add implementation detail of your own: the orchestrator plans from the contracts and `STATUS.md`.
2. Relay its report. Escalations and questions for the user go to the user unchanged; never decide them yourself. If it asks for an architect pass, tell the user to run `/cqas:architect` with the escalation.

For a long run that would fill this session's context, suggest starting the orchestrator as the main agent instead: `claude --agent cqas:orchestrator`.
