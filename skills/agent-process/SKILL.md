---
name: agent-process
description: cQAS multi-agent process — plan/architect/code/test flow, the fix, border and spec loops, the escalation template, file ownership, agent context boundaries, core vs. helper modules, adopting an existing project (recover, characterize, baseline, ratchet), and the formats of STATUS.md, glossary, helper index, layer map, contracts, ADRs and quality baseline. Use when running or planning a cQAS task, writing an escalation, running an architect phase, adopting an existing codebase, or editing one of the shared files.
user-invocable: false
---

# cQAS agent process

cqas-version: 1.0.11

## In one screen
- **Flow**: plan (human) → architect (human + architect agent: module cuts, contracts, ADRs) → code (module owners) → test and review (test agent, reviewer, doc agent, gates) → done.
- **Three loops, routed by cause**: bug → fix loop (module owner); contract/border problem → border loop (architect); unclear requirement → spec loop (human). Nothing is fixed by silently widening scope.
- **Agent borders = module borders.** One agent per module; others visible only through contracts. Aspect agents (test, review, docs) only when they see strictly less. Read-only survey agents are the one exception, during adoption.
- **Context hygiene**: contract-first dispatch, one-page briefs, fresh short-lived agents, compressed returns, handoffs through files.
- **One writer per file**: human → requirements; architect phase → map, contracts, ADRs, glossary, specification (recording the human's decisions); orchestrator → STATUS.md; learner → learnings; scripts → helper index and quality baseline. Enforced by the ownership hook.
- **Redraw signal**: 3+ border escalations on one interface.
- **Large specs**: no agent reads the spec whole. Clauses carry IDs (`SPEC-<module>-<n>`), briefs quote them with hash, tests cite them, `cqas-spec.py --check` keeps spec and tests in step.
- **Skills are static; learnings are layer 2.** The cQAS skills change only through releases. What the human teaches goes into topic learnings (`docs/learnings/`), written only by the learner after an interview. Learnings add or tighten rules, never weaken them; a conflict with a rule needs an ADR.
- **Existing projects**: recover the documents (architect adopt mode + survey agents, every clause marked by source), pin behaviour with characterization tests, baseline the gates, then refactor by ratchet: never worse, shrink on every touch.

## References — read the one you need
| Need | File |
|---|---|
| Phases, loops, file ownership, running the architect phase | `references/agent-process-and-escalation.md` |
| Where to draw agent borders, roles, core vs. helpers | `references/agent-context-boundaries.md` |
| Formats of STATUS.md, glossary, helper index, layer map, contracts, ADRs, baseline, specification; folder layout (`.cqas/config.json`) | `references/shared-files-spec.md` |
| Writing an escalation | `references/escalation-template.md` |
| Adopting cQAS on an existing codebase | `references/existing-project-adoption.md` |
| Version stamp, startup check, upgrading a project to a newer cQAS, overhaul triggers | `references/upgrade-path.md` |
| How file ownership is enforced (ownership hook, sandbox), and what is still untested | `references/file-ownership-enforcement.md` |
| Static skills vs. topic learnings, the learner role and its interview | `references/skill-layering-and-feedback.md` |
| Why and how a large spec is split, quoted and checked: before writing a brief from spec clauses, editing `docs/spec/` or reviewing spec traceability | `references/large-spec-handling.md` |

To create the shared files in a project, new or existing, use the `init-project` skill.
