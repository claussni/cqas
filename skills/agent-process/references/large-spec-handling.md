# Large specifications: guarding against context rot

## Problem
Long contexts lose the middle ("lost in the middle", Liu et al. 2023; also called context rot): recall is strong at the start and end of a context and weak in between, and overall quality drops as the context grows. A large specification that is referenced and updated over the life of a project will, if read whole, crowd out code and rules and get slowly ignored or contradicted.

## Principle
Treat the spec like a codebase: no agent reads it whole. Agents see small, addressed, quoted pieces; the full document serves the architect and the human. Tests, not prose, keep code and spec in step.

## Files (default layout; follow the `docs` mapping in `.cqas/config.json`)
| Path | Writer | Content |
|---|---|---|
| `docs/spec/<module>.md` | architect | clauses of one module or bounded context |
| `docs/spec/_cross-cutting.md` | architect | the few rules that truly span modules |
| `docs/spec/archive/<module>.md` | architect | retired clauses with date, reason, ADR link |
| `docs/spec-index.md` | `scripts/cqas-spec.py` | generated; one line per section, `next-id` per module |
| `docs/spec-clauses.tsv` | `scripts/cqas-spec.py` | generated; id, file, line, hash, citing tests |

The generated files sit outside `docs/spec/` on purpose: they stay unowned, so a sandbox `denyWrite` on owned paths doesn't block the generator, and `cqas-spec.py --check` fails if they are out of date (as for `docs/helpers.md`).

Clause format: one clause per marker, at the start of its own line.
```
[SPEC-billing-12] An Invoice is issued only for a paid Order.
```

## Rules

1. **Split and address.** One file per module; every clause carries a stable ID `SPEC-<module>-<n>`. The generated index is the only always-available part, like the topic index for learnings.

2. **Quote, don't reference.** The orchestrator copies the needed clauses verbatim into the one-page task brief, with ID and hash, at the top; the acceptance criteria are repeated at the end. It names no spec file to read. Module owners and the doc agent never open `docs/spec/`.

3. **One writer.** Only the architect edits the spec (mode `spec`, `/cqas:architect spec`), as for glossary and contracts; the ownership hook enforces it. The content stays the human's (requirements, `agent-process-and-escalation.md`): the architect records what the human decided and never invents or settles a requirement. Other agents escalate spec issues as `spec-gap` (spec loop, to the human), citing clause IDs.

4. **Executable traceability.** Every clause maps to at least one acceptance or contract test; tests cite the clause ID in their name or a comment. The test agent writes these from the quoted clause and the interface only. `cqas-spec.py --check` fails on clauses without tests and on tests citing unknown or retired IDs.

5. **Retire superseded text.** Replaced or removed clauses move to the archive with date, reason and ADR link. IDs are never reused. The live spec states only what is true now.

6. **Size caps as gates.** Maximum lines per section (default 150, `"spec": {"cap": …}` in `.cqas/config.json`). A section over its cap signals a module that should be split, like a glossary that outgrows one screen.

7. **Clause hashes.** A brief records the hash of each clause it quotes. Before accepting a return, the orchestrator re-checks them with `cqas-spec.py --hash`; a changed clause goes back as an escalation instead of mixing versions.

## Checks
- `cqas-spec.py --check` in CI and in the reviewer's code-review.
- The startup check reports a one-line summary when `docs/spec/` exists: a warning, never a stop.

## Why it works
Agents see a few hundred tokens of spec, placed where recall is strongest; the spec grows with the system, the brief does not. Drift between spec and code shows up as failing tests or a failing check, not as something an agent must notice in a long document.
