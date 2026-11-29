---
name: review
description: Run the cQAS adversarial reviewer — code-review a diff or commit (default), stress-test a module map or border, or codebase-review one module as it stands, optionally filtered to rules.
argument-hint: "[code-review|stress-test|codebase-review] <target: commit, range, border or module>"
disable-model-invocation: true
---

# /cqas:review

Run the cQAS reviewer for the user. You only dispatch and relay.

Request: $ARGUMENTS

1. Pick the mode: the one the request names; otherwise `code-review` of the request's target, or of the uncommitted changes and the last commit when it names none.
2. Dispatch `cqas:reviewer` (bare `reviewer` in a copied install) with the Agent tool, fresh, with the mode, the target and the user's words. Start the short description with the mode (`code-review: HEAD~1..HEAD`). Don't give it your own opinion of the code: it reviews from the contract, the gates and the rules.
3. Show the findings as returned, ranked, with their `path:line` evidence. Don't fix anything; fixes go through the orchestrator (`/cqas:orchestrator`).
