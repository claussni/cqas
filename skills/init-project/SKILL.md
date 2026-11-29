---
name: init-project
description: Set up a repository for the cQAS multi-agent workflow — a new project, or an existing codebase being adopted — or upgrade a cQAS project's files to the installed cQAS version. Creates STATUS.md, docs/architecture.md, docs/glossary.md, docs/helpers.md, docs/quality-appendix.md, contracts/ and adr/ from templates (plus a quality-baseline template and adoption/backlog sections for existing projects) and adds a cQAS section to CLAUDE.md. Use when the user asks to set up, initialize, adopt or upgrade cQAS in a project.
disable-model-invocation: true
---

# Initialize a project for cQAS

Templates are in `templates/` next to this file. Never overwrite an existing file.

## 1. Pick the mode
- **new**: the project has little or no code yet. Next step afterwards: architect design mode.
- **adopt**: the project already has a codebase. Next step afterwards: architect adopt mode (`references/existing-project-adoption.md` in the `agent-process` skill).

- **upgrade**: the project already has a cQAS block in `CLAUDE.md`, from an older cQAS version. Skip steps 2–5 and follow **Upgrade mode** below.

If the user's request doesn't say: a cQAS block in `CLAUDE.md` with an older or no stamp means **upgrade**; otherwise, substantial source code means **adopt**. Say which you picked.

## 2. Create the files
Check which of these already exist in the project root. List the ones you skip.

Both modes:
- `templates/STATUS.md` → `STATUS.md`
- `templates/docs/architecture.md` → `docs/architecture.md`
- `templates/docs/glossary.md` → `docs/glossary.md`
- `templates/docs/helpers.md` → `docs/helpers.md`
- `templates/docs/quality-appendix.md` → `docs/quality-appendix.md`
- `templates/contracts/_template.md` → `contracts/_template.md`, plus an empty `contracts/core/` with a `.gitkeep`
- `templates/adr/0000-template.md` → `adr/0000-template.md`

Adopt mode only:
- `templates/docs/quality-baseline.md` → `docs/quality-baseline.md`
- append `templates/STATUS.adoption.md` to `STATUS.md`, before `## Open issues`
- keep the "Known violations" section in `docs/architecture.md`; in new mode, delete it

## 3. CLAUDE.md
Append `templates/CLAUDE.md.snippet` to the project's `CLAUDE.md` (create it if missing), unless it already has a cQAS block: a `<!-- cqas:begin` marker or a `## cQAS` heading. If it has one, leave it and say so (the `upgrade` mode replaces it).

The snippet's first line, `<!-- cqas:begin X.Y.Z -->`, is the project's version stamp. Write it with the current plugin version (`cqas-version` in the `agent-process` skill). Everything between the markers belongs to cQAS; everything outside them belongs to the project.

## 4. Fill in only what you can detect
- The language and the test, lint and type-check commands in `docs/quality-appendix.md`.
- In adopt mode: existing specs, ADRs, design docs and READMEs, listed in `STATUS.md` under Open issues as input for the document survey; whether a dependency-graph tool is available for the language.

Leave everything else as placeholders. Module cuts, contracts and the glossary come from the architect phase, and the baseline from a generator script run over the gates, never from guessing.

## 5. Tell the user what's next
- **new**: ask `@agent-cqas:architect design this project`. It works in stops and returns questions for the user at each. Afterwards, `@agent-cqas:orchestrator` runs the implementation.
- **adopt**: ask `@agent-cqas:architect adopt this project`. It works in stops and returns questions for the user at each. Afterwards, `@agent-cqas:orchestrator` runs Phases 1–3. Before Phase 2, set up a script that runs the gates and writes `docs/quality-baseline.md`.

## Upgrade mode
Brings an existing cQAS project to the installed version. The design is `references/upgrade-path.md` in the `agent-process` skill (Step 1); this is the procedure. It works in stops: nothing is written before the user says yes.

Never touched: code, tests, characterization tests, and files owned by the architect (`docs/architecture.md` except the `## Architect pass` section's mode names, `contracts/`, `adr/`, `docs/glossary.md`) or by the human (requirements). Changes to those are listed for an architect pass or for the user. Every step is idempotent: a second run changes nothing.

1. **Versions.** The project version is the stamp in `<!-- cqas:begin X.Y.Z -->`. The plugin version is `cqas-version` in the `agent-process` skill. Same version → run step 7 and stop. Project newer → stop: the user must update the plugin. No stamp → infer it:

   | fingerprint | means |
   |---|---|
   | the cQAS block tells users to start the architect with `--agent` | ≤ 1.0.3 |
   | no `## Architect pass` section in `docs/architecture.md` | ≤ 1.0.3 |
   | open architect pass, or the block, with lettered modes or stops (`Mode C`, `C2`) | 1.0.4 |
   | plain mode names, no stamp | 1.0.5 |

   **Stop**: show the guess and its evidence, and get it confirmed before going on.
2. **Collect changes.** From `${CLAUDE_PLUGIN_ROOT}/CHANGELOG.md` take every entry after the project version up to the plugin version, oldest first, with their `### Project changes` and `### Rule changes`. `${CLAUDE_PLUGIN_ROOT}/upgrade/manifest-<version>.json` holds the same in machine form, plus the expected files and sections.
3. **Dry run (stop).** Show one line per change: file, kind (replace block, add file, add section, rename term, for the architect, for the human), what changes. If the project edited text inside the cQAS markers, show the diff between its block and the new snippet. Write nothing; wait for a yes.
4. **Apply** after the yes:
   - replace everything between the cQAS markers with `templates/CLAUDE.md.snippet` (a block without markers: replace from `## cQAS` to the next `## ` heading, and add the markers); keep everything outside the markers
   - add missing files from the templates, and missing sections from the template file at the end of the existing file, without changing existing content
   - rename lettered modes and stops in an open `## Architect pass` (`A`, `B`, `C` → `design`, `revise`, `adopt`; `A1` → `design-1`, `C2` → `adopt-2`), only in that section
5. **Re-baseline** for gate-checked rule changes: run the gates and add the new violations to `docs/quality-baseline.md`, tagged with rule and version (`R16 (1.0.6)`); create the file from the template if the project had finished adoption. Remove entries a relaxed rule no longer flags. No gate-checked rule changes → skip.
6. **Architect pass.** Dispatch `cqas:architect` in `revise` mode with the upgrade report (versions from → to, rule changes, baseline entries added per rule and module, items for the architect). It writes the upgrade ADR and plans any contract-format changes. Relay its questions to the user unchanged, as for any architect stop.
7. **Stamp and check.** Write the plugin version into the begin marker. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/cqas-check.py"` from the project root; it must report no findings. Commit all of it as one upgrade commit, separate from any code change.
8. **Report**: files changed, baseline growth per rule, items left for the architect and the user. Always end by recommending the review against the new rules (Step 2 of `upgrade-path.md`) for rules marked `judgement`: one `cqas:reviewer` `codebase-review` run per module, with the changed rules as filter. Give the cost as the number of modules (one fresh reviewer run each, about one module's code in context per run), and say it is recommended, not required, until an overhaul trigger fires.
