"""Tests for scripts/cqas-check.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "scripts", "cqas-check.py")
FILES = ["STATUS.md", "docs/architecture.md", "docs/glossary.md", "docs/helpers.md",
         "docs/quality-appendix.md"]


def write(base, rel, text):
    path = os.path.join(base, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def text(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


def manifest(version, project=False, rules=(), sections=None):
    return {"version": version, "files": FILES, "dirs": ["contracts", "adr"],
            "sections": sections if sections is not None
            else {"docs/architecture.md": ["## Architect pass"]},
            "adoption": {"files": ["docs/quality-baseline.md"],
                         "sections": {"STATUS.md": ["## Adoption", "## Backlog"]}},
            "changes": {"project": project, "rules": list(rules)}}


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "plugin")
        self.project = os.path.join(self.tmp.name, "project")
        os.makedirs(self.project)
        self.plugin("1.0.6", [manifest("1.0.4", project=True), manifest("1.0.5", project=True),
                              manifest("1.0.6", project=True)])

    def tearDown(self):
        self.tmp.cleanup()

    def plugin(self, version, manifests):
        write(self.root, ".claude-plugin/plugin.json", json.dumps({"version": version}))
        for m in manifests:
            write(self.root, f"upgrade/manifest-{m['version']}.json", json.dumps(m))

    def project_files(self, stamp="1.0.6", block="- agents: cqas:architect\n", arch_pass="none"):
        head = f"<!-- cqas:begin {stamp} -->\n" if stamp else ""
        tail = "<!-- cqas:end -->\n" if stamp else ""
        write(self.project, "CLAUDE.md", "# Project\n\n" + head + "## cQAS\n" + block + tail)
        for f in FILES:
            write(self.project, f, "# x\n")
        write(self.project, "docs/architecture.md",
              f"# Subsystem map\n\n## Architect pass\n<!-- note -->\n{arch_pass}\n\n## Modules\n")
        for d in ("contracts", "adr"):
            os.makedirs(os.path.join(self.project, d), exist_ok=True)

    def run_check(self, event="SessionStart", args=()):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.project, CLAUDE_PLUGIN_ROOT=self.root)
        stdin = json.dumps({"hook_event_name": event, "cwd": self.project}) if event else ""
        return subprocess.run([sys.executable, SCRIPT, *args], input=stdin, env=env,
                              capture_output=True, text=True, timeout=10)

    def context(self, result):
        return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_no_claude_md_is_silent(self):
        r = self.run_check()
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_claude_md_without_block_is_silent(self):
        write(self.project, "CLAUDE.md", "# Project\nno cqas here\n")
        r = self.run_check()
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_current_and_complete(self):
        self.project_files()
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.context(r), "cQAS: project 1.0.6 = plugin 1.0.6, files complete")

    def test_context_entry_silent_when_complete(self):
        self.project_files()
        r = self.run_check(args=["--context"])
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_older_stamp_with_project_changes_stops(self):
        self.project_files(stamp="1.0.4")
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("project 1.0.4, plugin 1.0.6", r.stderr)
        self.assertIn("init-project upgrade", r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)

    def test_context_entry_reports_the_stop(self):
        self.project_files(stamp="1.0.4")
        r = self.run_check(args=["--context"])
        self.assertEqual(r.returncode, 0)
        self.assertIn("project 1.0.4, plugin 1.0.6", self.context(r))

    def test_older_stamp_without_changes_warns(self):
        self.plugin("1.0.6", [manifest("1.0.5", project=True), manifest("1.0.6")])
        self.project_files(stamp="1.0.5")
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertIn("no project or rule changes", out["systemMessage"])
        self.assertIn("project 1.0.5, plugin 1.0.6", out["hookSpecificOutput"]["additionalContext"])

    def test_rule_changes_alone_stop(self):
        self.plugin("1.0.6", [manifest("1.0.5"), manifest("1.0.6", rules=["R17"])])
        self.project_files(stamp="1.0.5")
        self.assertEqual(self.run_check().returncode, 2)

    def test_newer_stamp_stops(self):
        self.project_files(stamp="1.0.9")
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("update the plugin", r.stderr)

    def test_no_stamp_with_103_fingerprints(self):
        self.project_files(stamp=None, block="- start `claude --agent cqas:architect`\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("≤ 1.0.3 (guessed, no stamp)", r.stderr)

    def test_no_stamp_plain_names_guesses_105(self):
        self.project_files(stamp=None)
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("project 1.0.5 (guessed, no stamp)", r.stderr)

    def test_missing_architect_pass(self):
        self.project_files()
        write(self.project, "docs/architecture.md", "# Subsystem map\n\n## Modules\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("missing: docs/architecture.md ## Architect pass", r.stderr)

    def test_missing_file_and_dir(self):
        self.project_files()
        os.remove(os.path.join(self.project, "docs/glossary.md"))
        os.rmdir(os.path.join(self.project, "adr"))
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("docs/glossary.md", r.stderr)
        self.assertIn("adr/", r.stderr)

    def test_open_pass_with_lettered_modes(self):
        self.project_files(arch_pass="mode: C\nstop: C2 reached\nwaiting for: answers")
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("lettered modes", r.stderr)

    def test_c2_in_an_open_pass_is_not_a_lettered_mode(self):
        self.project_files(arch_pass="mode:        adopt\nstop:        adopt-2 reached\n"
                                     "waiting for: decision on the C2 billing border")
        self.assertEqual(self.run_check().returncode, 0)

    def test_adopted_with_a_date_counts_as_adopted(self):
        self.project_files()
        write(self.project, "adr/0001-adoption.md", "# ADR 0001: adoption\n")
        write(self.project, "STATUS.md", "# Status\n\n## Adoption\n"
              "| module | char. tests | clauses | baseline | state |\n|---|---|---|---|---|\n"
              "| module-x | yes | 0 / 0 | 0 | adopted (2026-11-29) |\n")
        self.assertEqual(self.run_check().returncode, 0)
        with open(os.path.join(self.project, "STATUS.md"), "a") as f:
            f.write("| modules | yes | 1 / 0 | 2 | adopting |\n")
        self.assertEqual(self.run_check().returncode, 2)

    def test_incomplete_copied_install_stops(self):
        os.remove(os.path.join(self.root, ".claude-plugin/plugin.json"))
        write(self.root, "skills/agent-process/SKILL.md", "# old skill without a version\n")
        self.project_files()
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("install.sh with --upgrade", r.stderr)

    def test_context_entry_silent_on_warnings(self):
        self.plugin("1.0.6", [manifest("1.0.5", project=True), manifest("1.0.6")])
        self.project_files(stamp="1.0.5")
        self.assertEqual(self.run_check(args=["--context"]).stdout, "")

    def test_adoption_files_checked_only_while_adopting(self):
        self.project_files()
        write(self.project, "adr/0001-adoption.md", "# ADR 0001: adoption of the codebase\n")
        self.assertEqual(self.run_check().returncode, 0)  # no Adoption section: finished
        write(self.project, "STATUS.md", "# Status\n\n## Adoption (existing projects only)\n"
              "| module | char. tests | clauses | baseline | state |\n|---|---|---|---|---|\n"
              "| billing | yes | 0 / 0 | 3 | adopting |\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("docs/quality-baseline.md", r.stderr)
        self.assertIn("STATUS.md ## Backlog", r.stderr)

    def adopting_project(self):
        self.project_files()
        write(self.project, "adr/0001-adoption.md", "# ADR 0001: adoption of the codebase\n")
        write(self.project, "STATUS.md", "# Status\n\n## Adoption\n"
              "| module | char. tests | clauses | baseline | state |\n|---|---|---|---|---|\n"
              "| billing | yes | 0 / 0 | — | adopting |\n\n## Backlog\n")

    def test_missing_baseline_while_adopting_warns(self):
        self.adopting_project()
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertIn("baseline pending: docs/quality-baseline.md not generated yet",
                      out["systemMessage"])
        self.assertIn("before Phase 2", out["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.run_check(event=None).returncode, 0)

    def test_unfilled_baseline_template_warns(self):
        self.adopting_project()
        write(self.project, "docs/quality-baseline.md", text("skills/init-project/templates/docs/quality-baseline.md"))
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("docs/quality-baseline.md is the unfilled template",
                      json.loads(r.stdout)["systemMessage"])

    def test_generated_baseline_is_complete(self):
        self.adopting_project()
        write(self.project, "docs/quality-baseline.json", '{"generated": "2026-11-30", "entries": []}\n')
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("files complete", self.context(r))

    def test_no_spec_folder_adds_nothing(self):
        self.project_files()
        r = self.run_check()
        self.assertEqual(self.context(r), "cQAS: project 1.0.6 = plugin 1.0.6, files complete")

    def test_spec_findings_warn_not_stop(self):
        self.project_files()
        write(self.project, "docs/spec/billing.md", "# Billing\n\n[SPEC-billing-1] Rule.\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertIn("spec: 1 without tests, 2 generated files — run cqas-spec.py --check",
                      out["systemMessage"])
        self.assertEqual(self.run_check(event=None).returncode, 0)
        r = self.run_check(args=["--context"])
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_clean_spec_is_complete(self):
        self.project_files()
        write(self.project, "docs/spec/billing.md", "# Billing\n\n[SPEC-billing-1] Rule.\n")
        write(self.project, "tests/test_billing.py", "# SPEC-billing-1\n")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.project)
        subprocess.run([sys.executable, os.path.join(REPO, "scripts", "cqas-spec.py")],
                       env=env, check=True, capture_output=True)
        r = self.run_check()
        self.assertEqual(self.context(r), "cQAS: project 1.0.6 = plugin 1.0.6, files complete")

    def test_spec_in_moved_docs_folder_warns(self):
        self.project_files()
        write(self.project, ".cqas/config.json", json.dumps({"folders": {"docs": "documentation"}}))
        for f in FILES:
            if f.startswith("docs/"):
                write(self.project, "documentation/" + f[5:], "# x\n")
        write(self.project, "documentation/architecture.md", "# Map\n\n## Architect pass\nnone\n")
        write(self.project, "documentation/spec/billing.md", "# Billing\n\n[SPEC-billing-1] Rule.\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("spec: 1 without tests", json.loads(r.stdout)["systemMessage"])

    def test_invalid_spec_config_warns(self):
        self.project_files()
        write(self.project, ".cqas/config.json", json.dumps({"spec": {"cap": -1}}))
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("spec.cap", json.loads(r.stdout)["systemMessage"])

    def test_foreign_spec_folder_is_quiet(self):
        self.project_files()
        write(self.project, "docs/spec/openapi.yaml", "openapi: 3.0.0\n")
        write(self.project, "docs/spec/notes.md", "# Notes\n\nNo clauses here.\n")
        r = self.run_check()
        self.assertEqual(self.context(r), "cQAS: project 1.0.6 = plugin 1.0.6, files complete")

    def test_moved_adr_folder(self):
        self.project_files()
        os.rename(os.path.join(self.project, "adr"), os.path.join(self.project, "docs/adr"))
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("missing: adr/", r.stderr)
        write(self.project, ".cqas/config.json", json.dumps({"folders": {"adr": "./docs/adr/"}}))
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.context(r), "cQAS: project 1.0.6 = plugin 1.0.6, files complete; "
                                          "folders: adr/ → docs/adr/")

    def test_moved_folders_are_named_in_findings(self):
        self.project_files()
        write(self.project, ".cqas/config.json",
              json.dumps({"folders": {"adr": "docs/adr", "docs": "documentation"}}))
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("missing: documentation/architecture.md", r.stderr)
        self.assertIn("docs/adr/", r.stderr)
        self.assertNotIn(" adr/,", r.stderr)

    def test_adoption_detected_in_moved_adr_folder(self):
        self.project_files()
        write(self.project, ".cqas/config.json", json.dumps({"folders": {"adr": "docs/adr"}}))
        write(self.project, "docs/adr/0003-adopt-the-codebase.md", "# ADR 0003\n")
        write(self.project, "STATUS.md", "# Status\n\n## Adoption\n"
              "| module | char. tests | clauses | baseline | state |\n|---|---|---|---|---|\n"
              "| sequencer | yes | 0 / 0 | 3 | adopted |\n| map | no | 0 / 0 | 9 | adopting |\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("docs/quality-baseline.md", r.stderr)

    def test_invalid_layout_config_stops(self):
        self.project_files()
        for bad in ('{"folders": {"adr": "../elsewhere"}}', '{"folders": {"adrs": "x"}}',
                    '{"folders": {"adr": "/abs"}}', '{"folders": {"adr": ".claude/adr"}}',
                    '{"folders": {"adr": "x", "contracts": "x"}}', "not json"):
            write(self.project, ".cqas/config.json", bad)
            r = self.run_check()
            self.assertEqual(r.returncode, 2, bad)
            self.assertIn(".cqas/config.json", r.stderr, bad)

    def test_default_layout_in_config_is_the_default(self):
        self.project_files()
        write(self.project, ".cqas/config.json", json.dumps({"folders": {"adr": "adr"}}))
        r = self.run_check()
        self.assertEqual(self.context(r), "cQAS: project 1.0.6 = plugin 1.0.6, files complete")

    def test_subagent_start_json(self):
        self.project_files(stamp="1.0.4")
        r = self.run_check(event="SubagentStart")
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout)
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SubagentStart")
        self.assertIn("project 1.0.4, plugin 1.0.6", out["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn("systemMessage", out)

    def test_by_hand_exit_code(self):
        self.project_files(stamp="1.0.4")
        r = self.run_check(event=None)
        self.assertEqual(r.returncode, 1)
        self.assertTrue(r.stdout.startswith("cQAS: project 1.0.4"))

    def test_real_manifest_expects_learnings_index(self):
        version = json.loads(text(".claude-plugin/plugin.json"))["version"]
        self.root = REPO
        self.project_files(stamp=version)
        r = self.run_check()
        self.assertEqual(r.returncode, 2)
        self.assertIn("docs/learnings/_index.md", r.stderr)
        self.assertIn("docs/learnings/", r.stderr)
        write(self.project, "docs/learnings/_index.md", "# Learnings index\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("files complete", self.context(r))

    def test_real_manifests_are_consistent(self):
        plugin = json.loads(text(".claude-plugin/plugin.json"))["version"]
        snippet = text("skills/init-project/templates/CLAUDE.md.snippet")
        skill = text("skills/agent-process/SKILL.md")
        self.assertIn(f"<!-- cqas:begin {plugin} -->", snippet)
        self.assertIn(f"cqas-version: {plugin}", skill)
        self.assertTrue(os.path.exists(os.path.join(REPO, "upgrade", f"manifest-{plugin}.json")))
        changelog = text("CHANGELOG.md")
        self.assertIn(f"## {plugin} ", changelog)

    def test_version_from_skill_for_copied_installs(self):
        os.remove(os.path.join(self.root, ".claude-plugin/plugin.json"))
        write(self.root, "skills/agent-process/SKILL.md", "# x\n\ncqas-version: 1.0.6\n")
        self.project_files()
        self.assertEqual(self.run_check().returncode, 0)
        self.project_files(stamp="1.0.4")
        self.assertIn("(/init-project upgrade)", self.run_check().stderr)


if __name__ == "__main__":
    unittest.main()
