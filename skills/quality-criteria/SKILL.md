---
name: quality-criteria
description: cQAS ranked code quality rules R1–R16 (contracts, boundary correctness, hidden errors, gate gaming, layer map, security, simplicity, duplication, cohesion, dependency budget, complexity limits) and levers for keeping agent-written code small. Use when writing, reviewing or planning code under the cQAS setup, or when a finding needs a rule ID.
user-invocable: false
---

# cQAS quality criteria

The rules every cQAS agent works to, ranked by the damage a failure does. Cite rule IDs (`[R3]`) in findings, and `[R-]` when no rule fits.

## Quick reference

**Tier 1 – blockers**
- R1 Code honors its contract (shape, errors, defaults, ordering; surface changes need contract + ADR)
- R2 Correctness at boundaries (parse don't validate, illegal states unrepresentable, fail fast)
- R3 Errors are never hidden (no catch-alls, no swallowed exceptions)
- R4 Tests and gates are not gamed (no weakened assertions, skips or unjustified suppressions)
- R5 Dependencies follow the layer map (no cycles, no reaching into internals)
- R6 Secure by default

**Tier 2 – major**
- R7 Simplest design that works (Beck's four rules, YAGNI)
- R8 Duplication handled with judgment (helper index first, rule of three)
- R9 High cohesion, low coupling
- R16 Dependency budget: domain→domain edges ≤ number of domain modules; fan-out ≤ 5; any increase justified
- R10 Side effects at the edges (functional core, CQS, immutability)
- R11 Function limits: ≤ 60 lines, cognitive ≤ 15, cyclomatic ≤ 10, nesting ≤ 4, params ≤ 4
- R12 Files follow cohesion, no hard cap; review trigger at 1,000 lines
- R13 The module can be explained from its public surface in ≤ 5 lines

**Tier 3 – minor / author guidance**
- R14 Names from the glossary; follow codebase conventions
- R15 Clean diffs (no dead code, refactor and behavior in separate commits, nothing outside the brief)

## Full text
- Rules with checks, rationale and sources: `references/code-quality-criteria.md`. Read it before reviewing, and whenever a rule's exact limit or wording matters.
- Size levers (why agent code bloats and how to stop it): `references/agent-code-size-levers.md`.

**Existing projects**: gates compare against a checked-in quality baseline (`docs/quality-baseline.md`). A change fails only if it adds or worsens a violation; removing one shrinks the baseline in the same commit; growth needs an ADR (R4). Editing a characterization test to pass a refactor is gaming (R4).

Prefer turning a rule into a mechanical gate over relying on prose. If the project has a language appendix at `docs/quality-appendix.md`, read it too.
