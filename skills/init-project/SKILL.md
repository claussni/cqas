---
name: init-project
description: Set up a repository for the cQAS multi-agent workflow — a new project, or an existing codebase being adopted — or upgrade a cQAS project's files to the installed cQAS version. Creates STATUS.md, docs/architecture.md, docs/glossary.md, docs/helpers.md, docs/quality-appendix.md, contracts/ and adr/ from templates (docs/spec/ only if the user wants a specification; plus adoption/backlog sections for existing projects; folders can be mapped in .cqas/config.json) and adds a cQAS section to CLAUDE.md. Use when the user asks to set up, initialize, adopt or upgrade cQAS in a project.
disable-model-invocation: true
---

# Initialize a project for cQAS

Templates are in `templates/` next to this file. Never overwrite an existing file.

## 1. Pick the mode
- **new**: the project has little or no code yet. Next step afterwards: architect design mode.
- **adopt**: the project already has a codebase. Next step afterwards: architect adopt mode (`references/existing-project-adoption.md` in the `agent-process` skill).

- **upgrade**: the project already has a cQAS block in `CLAUDE.md`, from an older cQAS version. Skip steps 2–5 and follow **Upgrade mode** below.

If the user's request doesn't say: a cQAS block in `CLAUDE.md` with an older or no stamp means **upgrade**; otherwise, substantial source code means **adopt**. Say which you picked.

## 1a. Folder layout
cQAS puts its files in `adr/`, `contracts/` and `docs/` by default. A project may keep any of these elsewhere, declared in `.cqas/config.json`:
```json
{"folders": {"adr": "docs/adr"}}
```
Keys: `adr`, `contracts`, `docs`; values: folders inside the project. Every path below that starts with one of the keys means the mapped folder.
- If `.cqas/config.json` exists, use it as it is.
- Otherwise look for folders the project already uses for the same purpose: ADRs in `docs/adr/`, `doc/adr/`, `docs/decisions/`, `architecture/decisions/` and the like (numbered decision records); contracts or interface specs in an existing folder. If you find one and the default folder doesn't exist, **stop**: propose the mapping, with the evidence (a few file names), and the alternative of moving the files to the default folder. On a yes to the mapping, write `.cqas/config.json` before any other file. The ownership hook lets the main session create it once; after that only the user edits it.
- Nothing found → default layout, no config file.


## 2. Create the files
Check which of these already exist in the project root, in the project's layout (step 1a). List the ones you skip.

Both modes:
- `templates/STATUS.md` → `STATUS.md`
- `templates/docs/architecture.md` → `docs/architecture.md`
- `templates/docs/glossary.md` → `docs/glossary.md`
- `templates/docs/helpers.md` → `docs/helpers.md`
- `templates/docs/quality-appendix.md` → `docs/quality-appendix.md`
- `templates/contracts/_template.md` → `contracts/_template.md`, plus an empty `contracts/core/` with a `.gitkeep`
- `templates/adr/0000-template.md` → `adr/0000-template.md`
- `templates/docs/learnings/_index.md` → `docs/learnings/_index.md`, and `templates/docs/learnings/_template.md` → `docs/learnings/_template.md`

Adopt mode only:
- `STATUS.md` gets `templates/STATUS.adoption.md` inserted before `## Open issues`
- `docs/architecture.md` keeps the "Known violations" section; in new mode, leave it out
- No `docs/quality-baseline.md`: the project's generator writes it from the gates before Phase 2 (format in `shared-files-spec.md`). Until then the startup check warns "baseline pending"; an empty copy of the template would only stand in the generator's way

Specification (both modes, ask first): no spec files by default. Ask whether the project has a specification, or wants one, that agents should build against (`references/large-spec-handling.md` in the `agent-process` skill). On a yes, create `templates/docs/spec/_cross-cutting.md` → `docs/spec/_cross-cutting.md`; the architect brings an existing spec in, or adds clauses, in spec mode. On a no, create nothing.

Write each file once, in its final form. `STATUS.md`, `docs/architecture.md`, `docs/glossary.md`, `docs/learnings/` and the templates in `contracts/` and `adr/` are owned files: the ownership hook lets the main session create them when they are missing, but not change them afterwards.

## 3. CLAUDE.md
Append `templates/CLAUDE.md.snippet` to the project's `CLAUDE.md` (create it if missing), unless it already has a cQAS block: a `<!-- cqas:begin` marker or a `## cQAS` heading. If it has one, leave it and say so (the `upgrade` mode replaces it).

The snippet's first line, `<!-- cqas:begin X.Y.Z -->`, is the project's version stamp. Write it with the current plugin version (`cqas-version` in the `agent-process` skill). Everything between the markers belongs to cQAS; everything outside them belongs to the project.

## 3a. Offer the sandbox settings
Owned files (contracts, ADRs, the subsystem map, the glossary, `STATUS.md`, the learnings) are protected from the file tools by the plugin's ownership hook, but not from shell commands. Offer the user this block for the project's `.claude/settings.json`. Show it, and let the user add it by hand: in a cQAS project the hook doesn't let Claude write under `.claude/`.
```json
{
  "sandbox": {
    "enabled": true,
    "allowUnsandboxedCommands": false,
    "failIfUnavailable": true,
    "filesystem": {
      "denyWrite": ["./contracts/**", "./adr/**", "./docs/architecture.md", "./docs/glossary.md", "./STATUS.md", "./docs/learnings/**", "./docs/spec/**", "./.cqas/**"]
    }
  },
  "permissions": {
    "ask": ["Edit(/docs/learnings/**)", "Write(/docs/learnings/**)"]
  }
}
```
With mapped folders, replace the default paths by the mapped ones (`./docs/adr/**`, and for a mapped `docs`, its `architecture.md`, `glossary.md`, `learnings/**` and `spec/**`, also in the `ask` rules). The generated `docs/spec-index.md` and `docs/spec-clauses.tsv` stay writable. Say that the two escape-hatch flags hold firmly only in managed settings (README, File ownership), and that `failIfUnavailable` stops Claude Code from starting where the sandbox can't run. The `ask` rule makes the user confirm every learning the learner writes. Skip this step if the user declines or the block is already there.

## 4. Fill in only what you can detect
- The language and the test, lint and type-check commands in `docs/quality-appendix.md`.
- In adopt mode: existing specs, ADRs, design docs and READMEs, listed in `STATUS.md` under Open issues as input for the document survey; whether a dependency-graph tool is available for the language. Find these before step 2, so `STATUS.md` is written once with them; if it already existed, tell the user instead.

If the project has a specification (`docs/spec/`, or a yes in step 2), offer a CI step for the spec check, for the user to add:
```yaml
- name: cQAS spec check
  run: python3 <plugin>/scripts/cqas-spec.py --check
```
`<plugin>` is where cQAS is installed in CI (a checkout of the cQAS repository, or `.claude` for a project install).

Leave everything else as placeholders. Module cuts, contracts and the glossary come from the architect phase, and the baseline from a generator script run over the gates, never from guessing.

## 5. Tell the user what's next
- **new**: run `/cqas:architect design this project`. It works in stops and returns questions for the user at each; answer with `/cqas:architect <answers>`. Afterwards, `/cqas:orchestrator` runs the implementation.
- **adopt**: run `/cqas:architect adopt this project`. It works in stops and returns questions for the user at each; answer with `/cqas:architect <answers>`. Afterwards, `/cqas:orchestrator` runs Phases 1–3. Before Phase 2, set up a script that runs the gates and writes `docs/quality-baseline.md`.
- with a specification: after the cut is confirmed, `/cqas:architect spec` brings it into `docs/spec/` (or adds the first clauses).

## Upgrade mode
Brings an existing cQAS project to the installed version. The design is `references/upgrade-path.md` in the `agent-process` skill (Step 1); this is the procedure. It works in stops: nothing is written before the user says yes.

Never touched: code, tests, characterization tests, and files owned by an agent or by the human (`docs/architecture.md`, `contracts/`, `adr/`, `docs/glossary.md`, `STATUS.md`, requirements). The ownership hook denies such writes from the main session anyway. Changes to those files go to their owner: the architect pass in step 6, the orchestrator on its next run, or the user. Every step is idempotent: a second run changes nothing.

1. **Versions.** The project version is the stamp in `<!-- cqas:begin X.Y.Z -->`. The plugin version is `cqas-version` in the `agent-process` skill. Same version → run step 7 and stop. Project newer → stop: the user must update the plugin. No stamp → infer it:

   | fingerprint | means |
   |---|---|
   | the cQAS block tells users to start the architect with `--agent` | ≤ 1.0.3 |
   | no `## Architect pass` section in `docs/architecture.md` | ≤ 1.0.3 |
   | open architect pass, or the block, with lettered modes or stops (`Mode C`, `C2`) | 1.0.4 |
   | plain mode names, no stamp | 1.0.5 |

   **Stop**: show the guess and its evidence, and get it confirmed before going on.
2. **Collect changes.** From `${CLAUDE_PLUGIN_ROOT}/CHANGELOG.md` take every entry after the project version up to the plugin version, oldest first, with their `### Project changes` and `### Rule changes`. `${CLAUDE_PLUGIN_ROOT}/upgrade/manifest-<version>.json` holds the same in machine form, plus the expected files and sections. Check the folder layout as in step 1a: an expected folder (e.g. `adr/`) that is missing while the project keeps the same files elsewhere (e.g. `docs/adr/`) gets a `.cqas/config.json` mapping in the plan, never a second, empty folder.
3. **Dry run (stop).** Show one line per change: file, kind (replace block, add file, add section, map folder, rename term, for the architect, for the human), what changes. If the project edited text inside the cQAS markers, show the diff between its block and the new snippet, and list the project's own lines (those the old and new snippet don't have): they move to a `## Project notes` section right after `<!-- cqas:end -->` (or into an existing project section the user names), never dropped. A line that duplicates a cQAS file (adoption progress belongs in `STATUS.md`, a folder path in `.cqas/config.json`) is listed with that home, for the user to decide. Write nothing; wait for a yes.
4. **Apply** after the yes:
   - write `.cqas/config.json` if the plan maps a folder (only if it doesn't exist; the user edits an existing one)
   - move the project's own lines out of the block, as confirmed in the dry run; then replace everything between the cQAS markers with `templates/CLAUDE.md.snippet` (a block without markers: replace from `## cQAS` to the next `## ` heading, and add the markers); keep everything outside the markers. Keep the **old** version in the begin marker (no stamp: the confirmed guess) until step 7, so an interrupted upgrade still shows as one
   - add missing files from the templates (creating a missing template file is allowed; the hook denies changing an existing owned file). Never add `docs/spec/` or anything in it unasked: a specification is optional. Never add `docs/quality-baseline.md` from the template: while the project is adopting, the generator writes it ("baseline pending" is a warning, not a gap). If the project has the unfilled template, propose deleting it in the dry run
   - missing sections in `docs/architecture.md`, and lettered modes or stops in an open `## Architect pass` (`A`, `B`, `C` → `design`, `revise`, `adopt`; `A1` → `design-1`, `C2` → `adopt-2`): add them to the architect's brief in step 6
   - missing sections in `STATUS.md`: list them for the orchestrator, which adds them on its next run
   - offer the sandbox settings (step 3a) if the project doesn't have them
5. **Re-baseline** for gate-checked rule changes: run the gates and add the new violations to `docs/quality-baseline.md`, tagged with rule and version (`R16 (1.0.6)`); create the file from the template if the project had finished adoption. Remove entries a relaxed rule no longer flags. No gate-checked rule changes → skip.
6. **Architect pass.** Dispatch `cqas:architect` in `revise` mode with the upgrade report (versions from → to, rule changes, baseline entries added per rule and module, the edits to `docs/architecture.md` from step 4, items for the architect). It makes those edits, writes the upgrade ADR and plans any contract-format changes. If `## Architect pass` already holds an open pass (an adoption or design in progress), say so in the brief: the architect records the upgrade next to it and leaves the open pass as it is. Relay its questions to the user unchanged, as for any architect stop.
7. **Stamp and check.** Write the plugin version into the begin marker. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/cqas-check.py"` from the project root; it must report no findings, except "baseline pending" while the project has no generated baseline yet. Commit all of it as one upgrade commit, separate from any code change.
8. **Report**: files changed, baseline growth per rule, items left for the architect and the user. Always end by recommending the review against the new rules (Step 2 of `upgrade-path.md`) for rules marked `judgement`: one `/cqas:review codebase-review <module>` run per module, with the changed rules as filter. Give the cost as the number of modules (one fresh reviewer run each, about one module's code in context per run), and say it is recommended, not required, until an overhaul trigger fires.
