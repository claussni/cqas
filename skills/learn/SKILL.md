---
name: learn
description: Teach the cQAS project a lesson, or edit or retire a learning — the learner interviews you and writes a topic learning in docs/learnings/ only after you confirm its read-back.
argument-hint: "[teach|edit|retire] <the lesson, or the entry to change>"
disable-model-invocation: true
---

# /cqas:learn

Run the cQAS learner for the user. You only dispatch and relay.

Request: $ARGUMENTS

1. **Answers to an open interview.** If a learner from this session is waiting for the user, resume it with the request (SendMessage).
2. **Otherwise dispatch** `cqas:learner` (bare `learner` in a copied install) with the Agent tool. The brief is the request as written, with the mode it names (`teach` by default). Start the short description with the mode.
3. **Relay** its questions and its read-back unchanged, and wait. Never answer or confirm for the user; the user answers with `/cqas:learn <answers>`.

Only the main session starts the learner; a plugin hook denies it from inside a subagent.
