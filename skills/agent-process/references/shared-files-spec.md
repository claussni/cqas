# Shared files: CLAUDE.md block, STATUS.md, glossary, helper index, layer map, contracts, ADRs, quality baseline, topic learnings, specification

These files carry state between short-lived agents. Ownership is defined in `agent-process-and-escalation.md` (File ownership). Keep each one small: they are read into many contexts, so every line costs. Starter versions are in the `init-project` skill's `templates/` folder.

---

## cQAS block in CLAUDE.md
**Writer**: the `init-project` skill (new, adopt, upgrade). **Readers**: the main session, the startup check, the orchestrator and architect (version check).
**Purpose**: tell the main session how to work with cQAS, and record which cQAS version the project files follow.

```markdown
<!-- cqas:begin 1.0.6 -->
## cQAS
...
<!-- cqas:end -->
```

Rules:
- The version in the begin marker is the project's **stamp**. `init-project` writes it, and only an upgrade changes it.
- The markers delimit what an upgrade may replace. Everything outside them belongs to the project and is never touched.
- A block without markers (a `## cQAS` heading only) is from before 1.0.6; its version is inferred (`upgrade-path.md`, Projects without a stamp).
- Project text inside the markers is lost on the next upgrade; the upgrade moves it to a `## Project notes` section after the end marker.

---

## Folder layout (`.cqas/config.json`, optional)
**Writer**: the human (the `init-project` skill may create it once, after the human agrees). **Readers**: the startup check, the ownership hook, every agent.
**Purpose**: let a project keep the cQAS folders where it already keeps such files.

```json
{"folders": {"adr": "docs/adr"}, "spec": {"tests": ["tests/**"], "cap": 150}}
```

Rules:
- `folders` keys: `adr`, `contracts`, `docs`. Values: a folder inside the project (relative, no `..`, not under `.claude/`, `.cqas/` or `.git/`). Two keys may not map to the same folder.
- Every path in this spec, in the templates and in the agents' prompts is written in the default layout. With a mapping, a path that starts with a key means the mapped folder: `adr/0007-x.md` → `docs/adr/0007-x.md`; `docs/learnings/` → `<docs folder>/learnings/`. `STATUS.md` and `CLAUDE.md` stay at the project root.
- The startup check names a non-default layout in its context line (`folders: adr/ → docs/adr/`) and stops on an invalid file. The ownership hook protects the mapped and the default paths.
- `spec` (optional, read by `cqas-spec.py`): `tests`, a non-empty list of globs for the files searched for clause citations (default: common test folders and file names: `tests/**`, `test/**`, `spec/**`, `**/__tests__/**`, `**/test_*.*`, `**/*_test.*`, `**/*.test.*`, `**/*.spec.*`, `**/*Test.*`, `**/*Tests.*`); `cap`, the maximum lines per spec section (default 150). Other keys or bad values are reported by the startup check as a warning (spec problems never stop a session), and `cqas-spec.py` refuses to run with them (exit 2).
- No agent writes the file once it exists. Moving a folder means: move the files, update the mapping and the sandbox `denyWrite` paths, in one commit by the human.

---

## STATUS.md
**Writer**: orchestrator only. **Readers**: orchestrator, human.
**Purpose**: the plan and its current state — everything the orchestrator would otherwise have to remember.

```markdown
# Status — <feature / milestone>
updated: <date>   phase: plan | architect | code | test | done

## Acceptance criteria
| id | criterion (short) | state | evidence |
|----|-------------------|-------|----------|
| AC-1 | ... | open / met / blocked | test names or gate run |

## Tasks
| id | module | type | state | agent run | gates | notes |
|----|--------|------|-------|-----------|-------|-------|
| T-14 | billing | implement | done / in progress / paused / failed | run ref | pass / fail | ≤ 1 line |

## Escalations
| id | type | border/spec ref | state | resolution (link to ADR / contract change) |
|----|------|-----------------|-------|------------------------------------------|
| T-14-E1 | border | contracts/orders.md#OrderTotal | open / resolved | ... |

## Border health
| border | escalations | last | note |
|--------|-------------|------|------|
| billing ↔ orders | 2 | T-14-E1 | 3+ → recommend redraw |

## Adoption (existing projects only)
| module | char. tests | observed / documented clauses left | baseline entries | state |
|--------|-------------|-------------------------------------|------------------|-------|
| billing | yes | 3 / 5 | 12 (was 20) | adopting / adopted |

Baseline trend: <violations per rule, R16 ratio, core surface size; current vs. at adoption>

## Backlog (existing projects only)
| rank | module | finding (≤ 1 line) | source | proposed task |
|------|--------|--------------------|--------|---------------|
| 1 | orders | two responsibilities: pricing and fulfilment | reviewer codebase-review | consolidation / border |

## Upgrade 1.0.6 (after an upgrade, until its review is done)
| module | changed-rule findings | escalations citing changed rules | tasks since upgrade / baseline shrunk | budget exceptions | trigger |
|--------|-----------------------|----------------------------------|---------------------------------------|-------------------|---------|
| billing | 2 (R11) | 0 | 3 / yes | 0 | — |

## Open issues
- <one line each; things that are neither tasks nor escalations yet>
```

Rules:
- Tables, one line per row; detail goes in linked files, never inline.
- Done tasks older than the current milestone move to `status-archive/<milestone>.md`, keeping only a count in STATUS.md.
- Escalations stay until resolved and linked; border-health counts are never reset by hand.
- The adoption and backlog sections disappear once every module is adopted and the backlog is empty.
- `## Upgrade <version>` counts, per module, findings and escalations on rules changed since the upgrade, and fires the overhaul triggers in `upgrade-path.md`. It disappears once the review against the new rules has run for every module.

---

## Glossary (`docs/glossary.md`)
**Writer**: architect phase (human + architect agent). **Readers**: every agent.
**Purpose**: one name per domain concept, and who owns it.

```markdown
# Glossary

| term | definition (one sentence) | owner module | not to be confused with / rejected synonyms |
|------|---------------------------|--------------|---------------------------------------------|
| Order | A customer's confirmed request to buy items. | orders | cart (unconfirmed), purchase |
| Invoice | A billing document issued for one Order. | billing | bill, receipt |

## Invariants
- <domain rule in one line, with the owning module>  e.g. An Order can't ship unpaid. (orders)
```

Rules:
- Every concept has exactly one owner module; a concept with two owners or none is a border problem.
- Rejected synonyms are listed so detectors can flag them in code, contracts and docs.
- Changes only through an architect pass, recorded with a short ADR if a term is renamed or moves owner.
- Target size: one screen. Growth beyond that suggests the system needs a second bounded context with its own glossary section.

---

## Helper index (`docs/helpers.md`)
**Writer**: generator script (preferred) or, as fallback, the module owner adding the helper. **Readers**: module owners, reviewer.
**Purpose**: stop re-implementation by making existing shared helpers findable without reading their code.

```markdown
# Helper index  (generated — do not edit by hand)

| helper | module | signature | does (one line) |
|--------|--------|-----------|-----------------|
| parse_money | shared/money | (str) -> Money | Parses "12.50 EUR" into Money; raises MoneyFormatError. |
```

Rules:
- Scope: exports of shared/utility modules only, not every public function in the codebase (that's what module contracts are for), and not core modules (see layer map).
- The one-line description comes from the helper's doc comment, so the generator needs no judgment.
- CI fails if the checked-in index differs from a fresh generation.
- The duplicate-code gate (e.g. jscpd) backs this up: the index makes reuse easy, the gate makes duplication fail.
- If the index outgrows one screen, split it by shared module and keep only a top-level table of contents.

---

## Architect pass (section of the subsystem map, `docs/architecture.md`)
Written by the architect while a pass is open, so a resumed or fresh architect can continue. Three lines, cleared to `none` when the pass ends:
```
mode:        adopt
stop:        adopt-1 reached, 2026-11-27
waiting for: decisions on conflicts 1–3 and suspects 4–5
```

## Layer map (section of the subsystem map, `docs/architecture.md`)
**Writer**: architect phase. **Enforced by**: dependency-check gate in CI. **Readers**: every agent (orchestrator includes it in every brief).
**Purpose**: state which modules form the core runtime and which dependency directions are allowed. Core modules get no separate index; their contracts are the index.

```markdown
## Layers
| layer | modules | may depend on |
|-------|---------|---------------|
| core | core/types, core/errors, core/persistence, core/events | — (nothing above) |
| shared | shared/money, shared/time | core |
| domain | orders, billing, shipping | core, shared; other domain modules via contracts only |
| edge | api, cli, jobs | domain, shared, core |

Core contracts: contracts/core/*.md   (included in every task brief)
ADR: adr/0003-core-layer.md

## Known violations (existing projects only)
| from → to | rule broken | baseline id |
|-----------|-------------|-------------|
| orders → billing/internal/rates | internal reach (R5) | L-07 |
```

Rules:
- The table is mirrored 1:1 in the dependency checker config (import-linter, dependency-cruiser, ArchUnit or similar); CI fails on any wrong-direction import and on drift between table and config.
- Known violations are allowed only while they are in the quality baseline; each one is listed by edge.
- Any change to a core contract goes through the border loop and an ADR, never through an ordinary task.
- Track the total size of core contracts; growth is a warning sign, because every task pays for it in context.

---

## Interface contracts (`contracts/<module>.md`, core under `contracts/core/`)
**Writer**: architect phase. **Readers**: orchestrator, module owners, test agent, reviewer, doc agent.
**Purpose**: everything another module may rely on, and nothing more.

```markdown
# Contract: billing

## invoice_for(order: Order) -> Invoice                          [intended]
- Raises OrderNotPaid if order.state != paid.                    [intended]
- Line items keep the order's item order.                        [observed]
- Rounds each line to 2 decimals, half-even.                     [conflict: docs/spec.md#rounding says half-up]
- Returns an empty Invoice for an order with no items.           [suspect]
- Timing of the invoice number sequence.                         [unspecified]
```

Source markers (one per clause):

| marker | meaning | may a spec-mode test cite it? |
|---|---|---|
| `intended` | confirmed by the human | yes |
| `documented` | an existing spec or ADR states it, and the code agrees (adoption only) | not yet: confirm first |
| `observed` | the code does it, and nothing says it should (adoption only) | no |
| `conflict` | a document and the code disagree; both versions and sources recorded (adoption only) | no |
| `suspect` | looks accidental (adoption only) | no |
| `unspecified` | dependents may not rely on it, and tests may not pin it | no |

Rules:
- New projects use only `intended` and `unspecified`.
- Only the human turns a clause into `intended`. The architect agent proposes.
- A module is adopted only when no `documented`, `observed` or `conflict` clauses remain.
- Characterization tests may pin any marker except `unspecified`, and name `suspect` and `conflict` pins visibly.

---

## ADRs (`adr/NNNN-<slug>.md`)
**Writer**: architect phase. **Readers**: every agent, as listed in briefs.
**Purpose**: one decision, its reasons, and what would reopen it.

```markdown
# ADR NNNN: <decision in a few words>
status:       proposed | accepted | superseded by NNNN | imported (<original date>, valid | superseded | contradicted by code)
context:      <what forced the decision, 2–4 lines>
decision:     <what was chosen>
alternatives: <rejected options, one line each, with the reason>
redraw if:    <the evidence that would reopen this decision>
```

Rules:
- One decision per ADR, under a screen.
- `imported` is for ADRs carried over from an existing project during the recover phase.
- Decisions implied by old plans or design docs but never recorded start as `proposed`.
- The architect agent (`agents/architect.md`) repeats this format and the contract markers; keep both in sync.

**Upgrade ADR.** Written by the architect in `revise` mode after an upgrade (`upgrade-path.md`, Step 1). Same format; `context` names the versions (from → to) and the rule changes; `decision` lists the baseline entries added per rule and module, which makes that growth legitimate (R4); `redraw if` holds the open items for the architect and the human.

---

## Quality baseline (`docs/quality-baseline.*`, existing projects only)
**Writer**: generator script, run once at adoption (before Phase 2); afterwards it may only shrink, in the same commit as the fix. Growth needs an ADR. **Readers**: CI, orchestrator, reviewer. Until it is generated, the startup check warns "baseline pending" (also for an unfilled copy of the template); `init-project` never creates it.
**Purpose**: let the gates fail only on new or worsened violations, so an existing codebase can adopt the rules without failing everywhere at once.

```markdown
# Quality baseline  (generated — shrink only; growth needs an ADR)
generated: <date>   at adoption: <count per rule>

| id | rule | location | measure | limit |
|----|------|----------|---------|-------|
| F-031 | R11 length | billing/rates.py:compute_rates | 142 lines | 60 |
| D-004 | R8 duplication | orders/total.py:40–71 ↔ billing/sum.py:12–43 | 32 lines | — |
| L-07 | R5 layer | orders → billing/internal/rates | 1 edge | 0 |
| G-01 | R16 ratio | domain graph | 1.4 | ≤ 1.0 |
| F-112 | R16 (1.0.6) | orders → shipping | 1 edge | 0 |
```

Rules:
- Use a linter's native baseline format where one exists; otherwise a wrapper keeps this table and compares fresh gate output against it.
- A gate passes if every violation is in the baseline and none got worse (a longer function, a higher ratio, a new use of a listed edge).
- An entry whose violation is gone must be removed in the same commit; CI fails if the baseline lists a violation that no longer exists.
- Entries added by an upgrade carry the rule and the version that introduced or tightened it, e.g. `R16 (1.0.6)`, and are covered by the upgrade ADR. A project that finished adoption gets the file back for them.
- The orchestrator reports the trend in STATUS.md; the reviewer doesn't report baseline entries that a diff leaves unchanged.

---

## Topic learnings (`docs/learnings/`)
**Writer**: the learner only, after the human confirmed each entry. **Readers**: agents whose brief names the topic. **Purpose**: rules and preferences the human taught this project (layer 2), organised by topic. Design: `skill-layering-and-feedback.md`.

`docs/learnings/_index.md`, one line per topic, always small enough to put in a brief:
```markdown
| topic | applies when | applies-to | scope | review |
|-------|--------------|------------|-------|--------|
| [java-coding](java-coding.md) | writing or reviewing Java | module-owner, reviewer, test-agent | project | 2027-05-01 |
```

`docs/learnings/<topic>.md`:
```markdown
---
name: Java coding
description: writing or reviewing Java in this project
applies-to: [module-owner, reviewer, test-agent]
scope: project
review: 2027-05-01
---

# Java coding

## Return Optional, never null, from public methods
- kind: rule
- origin: T-31, a null from orders.find() crashed billing
- applies: public methods of domain modules
- not when: generated code; core/persistence (see ADR 0007)
- counter-example: a private helper inside one class may return null
- taught: 2026-11-29   review: 2027-05-01
```

Rules:
- Every entry has its origin, boundaries and a counter-example; what the human didn't answer is left out.
- Layer 2 adds to or tightens the cQAS rules, never weakens them; a conflict with a rule, a contract, an ADR or another learning needs the human, and against a rule an ADR.
- `applies-to` omitted means every role except the test and survey agents. The orchestrator names topics in briefs; agents load only those. Test and survey agents get only topics whose `applies-to` names them explicitly, and such topics hold no implementation details of the project.
- The reviewer flags entries past their review date, and entries that contradict each other or a contract.
- Agents may suggest a learning session in their returns; only the learner writes.

---

## Specification (`docs/spec/`, optional)
**Writer**: the architect, in spec mode, recording what the human decided (`skills/spec-index`). **Generated**: `docs/spec-index.md` and `docs/spec-clauses.tsv`, by `scripts/cqas-spec.py`; unowned, never edited by hand. **Readers**: the architect and the human read the files; the orchestrator reads the index and table and only the sections a task needs; every other agent sees only clauses quoted in its brief. Design: `large-spec-handling.md`.

```
docs/spec/_cross-cutting.md    rules that truly span modules
docs/spec/<module>.md          one per module / bounded context
docs/spec/archive/<module>.md  retired clauses
docs/spec-index.md             generated: next-id per module, one line per section
docs/spec-clauses.tsv          generated: id, file, line, hash, citing tests
```

```markdown
## Invoices
How invoices are issued and numbered.

[SPEC-billing-12] An Invoice is issued only for a paid Order.
[SPEC-billing-13] Invoice numbers are gapless per calendar year.
```

Archive entry:
```markdown
[SPEC-billing-4] Invoices are issued on shipment.
retired: 2026-12-02   reason: replaced by SPEC-billing-12   adr: adr/0009-invoice-on-payment.md
```

Rules:
- A clause starts its own line with `[SPEC-<module>-<n>]` (module in lower case, words joined by `-`; `cross-cutting` for `_cross-cutting.md`) and runs to the next blank line, heading (any level) or clause. Markers inside code fences and HTML comments don't count; an indented, listed or lower-case marker is reported as malformed.
- Only Markdown files are spec files, and only they are owned by the architect; other files in `docs/spec/` (an OpenAPI file, say) are ignored. A `docs/spec/` folder without clauses, archive or index is not reported by the startup check.
- A section runs from a `#` or `##` heading to the next one; the index lists each with file, IDs, the first sentence of its intro (the text before its first clause), owner (the file's module) and lines. A section over the cap fails the check.
- `next-id` per module, in the index frontmatter, only grows. IDs are never renamed or reused; a clause moved to another file keeps its ID.
- Hash: the first 12 hex digits of sha256 over the clause text without its marker, whitespace collapsed. Briefs quote clauses with ID and hash; `cqas-spec.py --hash <id>…` prints the current ones.
- Tests cite a clause as `SPEC-billing-12`, or `SPEC_billing_12` / `spec_billing_12` in a name, in the files matched by the `spec.tests` globs. Only modules the spec knows count, so `JSON_SPEC_v1_2` is no citation; the longest known module wins. Vendored, build and dependency folders and a cQAS checkout inside the project are not searched.
- `cqas-spec.py --check` fails on: malformed markers, duplicate IDs, IDs both live and archived, IDs at or above `next-id`, IDs listed in the last generated clause table that are now in neither the spec nor the archive (deleted without archiving; the generator then writes nothing), clauses without a citing test, tests citing unknown or retired IDs, sections over the cap, generated files missing or out of date. Run it in CI; the reviewer runs it in code-review, and the startup check shows a one-line summary as a warning.

