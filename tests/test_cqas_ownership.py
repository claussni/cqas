"""Tests for scripts/cqas-ownership.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "scripts", "cqas-ownership.py")


class OwnershipTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = os.path.realpath(self.tmp.name)
        self.write("CLAUDE.md", "# P\n<!-- cqas:begin 1.0.7 -->\n## cQAS\n<!-- cqas:end -->\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.project, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def hook(self, tool, agent=None, lead=False, cwd=None, **tool_input):
        """agent: the caller's agent_type; lead: a main session started with --agent (no agent_id)."""
        data = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
                "cwd": cwd or self.project}
        if agent:
            data["agent_type"] = agent
            if not lead:
                data["agent_id"] = "a1b2c3"
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.project, CLAUDE_PLUGIN_ROOT=REPO)
        r = subprocess.run([sys.executable, SCRIPT], input=json.dumps(data), env=env,
                           capture_output=True, text=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None

    def assertDenied(self, out, *words):
        self.assertIsNotNone(out, "expected a deny")
        self.assertEqual(out["permissionDecision"], "deny")
        for w in words:
            self.assertIn(w, out["permissionDecisionReason"])

    def test_owner_allowed_both_name_forms(self):
        self.write("contracts/orders.md", "x")
        for agent in ("architect", "cqas:architect"):
            self.assertIsNone(self.hook("Edit", agent, file_path="contracts/orders.md"))
        self.assertIsNone(self.hook("Write", "cqas:orchestrator", file_path="STATUS.md"))

    def test_non_owner_denied(self):
        out = self.hook("Edit", "cqas:module-owner", file_path=f"{self.project}/contracts/core/types.md")
        self.assertDenied(out, "contracts/core/types.md", "architect", "module-owner")
        self.assertDenied(self.hook("Write", "architect", file_path="STATUS.md"), "orchestrator")

    def test_main_session_denied(self):
        self.write("docs/glossary.md", "x")
        self.assertDenied(self.hook("Edit", None, file_path="docs/glossary.md"), "main session")

    def test_main_session_may_create_missing_template_files(self):
        self.assertIsNone(self.hook("Write", None, file_path="STATUS.md"))
        self.assertIsNone(self.hook("Write", None, file_path="contracts/_template.md"))
        self.assertDenied(self.hook("Write", None, file_path="contracts/orders.md"))
        self.write("STATUS.md", "x")
        self.assertDenied(self.hook("Write", None, file_path="STATUS.md"))

    def test_unowned_path_passes(self):
        self.assertIsNone(self.hook("Edit", "module-owner", file_path="src/orders.py"))
        self.assertIsNone(self.hook("Edit", None, file_path="docs/helpers.md"))

    def test_path_outside_project_passes(self):
        self.assertIsNone(self.hook("Write", "module-owner", file_path="/tmp/contracts/x.md"))

    def test_traversal_is_resolved(self):
        out = self.hook("Edit", "module-owner", file_path="src/../contracts/./orders.md")
        self.assertDenied(out, "contracts/orders.md")
        out = self.hook("Edit", "module-owner", file_path=f"{self.project}/src/../../"
                        f"{os.path.basename(self.project)}/adr/0001-x.md")
        self.assertDenied(out, "adr/0001-x.md")

    def test_symlink_into_owned_path(self):
        os.makedirs(os.path.join(self.project, "contracts"))
        os.symlink(os.path.join(self.project, "contracts"), os.path.join(self.project, "c"))
        self.assertDenied(self.hook("Edit", "module-owner", file_path="c/orders.md"))

    def test_notebook_path(self):
        out = self.hook("NotebookEdit", "module-owner", notebook_path="adr/x.ipynb")
        self.assertDenied(out)

    def test_claude_dir_owned_by_nobody(self):
        out = self.hook("Edit", "architect", file_path=".claude/settings.json")
        self.assertDenied(out, "no agent writes it")
        self.assertDenied(self.hook("Write", None, file_path=".cqas/ownership.json"))

    def test_project_map_adds_but_cannot_loosen(self):
        self.write(".cqas/ownership.json", json.dumps({"paths": {
            "contracts/**": "module-owner",      # tries to hand contracts to someone else
            "docs/api/**": "doc-agent"}}))
        self.assertDenied(self.hook("Edit", "module-owner", file_path="contracts/x.md"))
        self.assertIsNone(self.hook("Edit", "architect", file_path="contracts/x.md"))
        self.assertIsNone(self.hook("Edit", "doc-agent", file_path="docs/api/orders.md"))
        self.assertDenied(self.hook("Edit", "module-owner", file_path="docs/api/orders.md"), "doc-agent")

    def test_project_map_cannot_loosen_with_a_narrower_glob(self):
        self.write(".cqas/ownership.json", json.dumps({"paths": {"contracts/x.md": "module-owner"}}))
        self.assertDenied(self.hook("Edit", "module-owner", file_path="contracts/x.md"))

    def test_spawn_architect_from_subagent_denied(self):
        out = self.hook("Agent", "cqas:orchestrator", subagent_type="cqas:architect", prompt="x")
        self.assertDenied(out, "main session")
        self.assertDenied(self.hook("Task", "orchestrator", subagent_type="architect"))

    def test_spawn_architect_from_main_session_allowed(self):
        self.assertIsNone(self.hook("Agent", None, subagent_type="cqas:architect", prompt="x"))

    def test_lead_session_may_spawn_architect_and_learner(self):
        for target in ("cqas:architect", "cqas:learner"):
            self.assertIsNone(self.hook("Agent", "cqas:orchestrator", lead=True, subagent_type=target))

    def test_lead_session_owner_writes(self):
        self.assertIsNone(self.hook("Write", "cqas:orchestrator", lead=True, file_path="STATUS.md"))

    def test_other_plugins_agent_is_not_the_owner(self):
        self.assertDenied(self.hook("Edit", "otherplugin:architect", file_path="contracts/x.md"))

    def test_case_variants_are_matched(self):
        self.assertDenied(self.hook("Edit", "module-owner", file_path="CONTRACTS/x.md"))
        self.assertDenied(self.hook("Edit", "module-owner", file_path="Status.md"), "Status.md")
        self.write("STATUS.md", "x")
        self.assertDenied(self.hook("Edit", None, file_path="STATUS.md"), "STATUS.md is owned")

    def test_worktree_paths_are_checked(self):
        wt = os.path.join(self.project, ".claude", "worktrees", "agent-1")
        os.makedirs(wt)
        self.write(".claude/worktrees/agent-1/.git", "gitdir: x\n")
        os.makedirs(os.path.join(self.project, ".git"))
        out = self.hook("Edit", "module-owner", cwd=wt, file_path=f"{wt}/contracts/x.md")
        self.assertDenied(out, "contracts/x.md", "architect")
        self.assertIsNone(self.hook("Edit", "module-owner", cwd=wt, file_path=f"{wt}/src/a.py"))
        self.assertIsNone(self.hook("Edit", "architect", cwd=wt, file_path=f"{wt}/adr/0001-x.md"))
        self.assertDenied(self.hook("Edit", "architect", file_path=".claude/settings.json"))

    def test_spawn_other_agents_from_subagent_allowed(self):
        self.assertIsNone(self.hook("Agent", "cqas:architect", subagent_type="cqas:reviewer"))

    def test_learner_owns_learnings(self):
        for agent in ("learner", "cqas:learner"):
            self.assertIsNone(self.hook("Write", agent, file_path="docs/learnings/java-coding.md"))
        self.assertDenied(self.hook("Edit", "cqas:reviewer", file_path="docs/learnings/java-coding.md"),
                          "learner")
        self.assertDenied(self.hook("Edit", "cqas:orchestrator", file_path="docs/learnings/_index.md"))
        self.assertDenied(self.hook("Write", "learner", file_path="contracts/x.md"), "architect")

    def test_main_session_creates_learnings_index_once(self):
        self.assertIsNone(self.hook("Write", None, file_path="docs/learnings/_index.md"))
        self.write("docs/learnings/_index.md", "x")
        self.assertDenied(self.hook("Edit", None, file_path="docs/learnings/_index.md"))
        self.assertDenied(self.hook("Write", None, file_path="docs/learnings/java.md"))

    def test_spawn_learner_from_subagent_denied(self):
        self.assertDenied(self.hook("Agent", "cqas:orchestrator", subagent_type="cqas:learner"), "learner")
        self.assertDenied(self.hook("Agent", "reviewer", subagent_type="learner"))
        self.assertIsNone(self.hook("Agent", None, subagent_type="cqas:learner"))

    def test_non_cqas_project_passes(self):
        self.write("CLAUDE.md", "# no cqas\n")
        self.assertIsNone(self.hook("Edit", "module-owner", file_path="contracts/x.md"))
        os.remove(os.path.join(self.project, "CLAUDE.md"))
        self.assertIsNone(self.hook("Edit", "module-owner", file_path="contracts/x.md"))

    def test_moved_folders_are_owned(self):
        self.write(".cqas/config.json", json.dumps({"folders": {"adr": "docs/adr", "docs": "doc"}}))
        self.assertDenied(self.hook("Edit", "module-owner", file_path="docs/adr/0003-x.md"), "architect")
        self.assertIsNone(self.hook("Edit", "cqas:architect", file_path="docs/adr/0003-x.md"))
        self.assertDenied(self.hook("Edit", "reviewer", file_path="doc/architecture.md"), "architect")
        self.assertDenied(self.hook("Write", "architect", file_path="doc/learnings/x.md"), "learner")
        # the default paths stay protected
        self.assertDenied(self.hook("Edit", "module-owner", file_path="adr/0003-x.md"))
        self.assertDenied(self.hook("Edit", "module-owner", file_path="docs/architecture.md"))

    def test_templates_created_in_moved_folders(self):
        self.write(".cqas/config.json", json.dumps({"folders": {"adr": "docs/adr"}}))
        self.assertIsNone(self.hook("Write", None, file_path="docs/adr/0000-template.md"))
        self.assertDenied(self.hook("Write", None, file_path="adr/0000-template.md"))

    def test_layout_config_written_by_nobody_once_it_exists(self):
        self.assertIsNone(self.hook("Write", None, file_path=".cqas/config.json"))
        self.assertDenied(self.hook("Write", "architect", file_path=".cqas/config.json"))
        self.write(".cqas/config.json", "{}")
        self.assertDenied(self.hook("Edit", None, file_path=".cqas/config.json"), "no agent")

    def test_invalid_layout_config_keeps_defaults(self):
        self.write(".cqas/config.json", '{"folders": {"adr": "../x"}}')
        self.assertDenied(self.hook("Edit", "module-owner", file_path="adr/0001.md"))
        self.assertIsNone(self.hook("Edit", "module-owner", file_path="src/a.py"))

    def test_spec_owned_by_architect(self):
        self.write("docs/spec/billing.md", "x")
        self.assertIsNone(self.hook("Edit", "cqas:architect", file_path="docs/spec/billing.md"))
        self.assertIsNone(self.hook("Write", "architect", file_path="docs/spec/archive/billing.md"))
        for agent in ("cqas:module-owner", "cqas:orchestrator", "cqas:doc-agent", "cqas:test-agent"):
            self.assertDenied(self.hook("Edit", agent, file_path="docs/spec/billing.md"), "architect")
        self.assertDenied(self.hook("Edit", None, file_path="docs/spec/billing.md"), "main session")

    def test_non_markdown_in_spec_folder_unowned(self):
        self.write("docs/spec/openapi.yaml", "x")
        self.assertIsNone(self.hook("Edit", "cqas:module-owner", file_path="docs/spec/openapi.yaml"))

    def test_main_session_creates_cross_cutting_spec_once(self):
        self.assertIsNone(self.hook("Write", None, file_path="docs/spec/_cross-cutting.md"))
        self.assertDenied(self.hook("Write", None, file_path="docs/spec/billing.md"))
        self.write("docs/spec/_cross-cutting.md", "x")
        self.assertDenied(self.hook("Write", None, file_path="docs/spec/_cross-cutting.md"))

    def test_generated_spec_files_unowned(self):
        for rel in ("docs/spec-index.md", "docs/spec-clauses.tsv"):
            self.write(rel, "x")
            for agent in (None, "cqas:test-agent", "cqas:architect"):
                self.assertIsNone(self.hook("Write", agent, file_path=rel), (rel, agent))

    def test_spec_in_moved_docs_folder(self):
        self.write(".cqas/config.json", json.dumps({"folders": {"docs": "documentation"}}))
        self.assertDenied(self.hook("Edit", "cqas:module-owner",
                                    file_path="documentation/spec/billing.md"), "architect")
        self.assertIsNone(self.hook("Write", "cqas:module-owner",
                                    file_path="documentation/spec-index.md"))

    def test_other_tools_pass(self):
        self.assertIsNone(self.hook("Bash", "module-owner", command="echo x > STATUS.md"))


if __name__ == "__main__":
    unittest.main()
