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

    def hook(self, tool, agent=None, **tool_input):
        data = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
                "cwd": self.project}
        if agent:
            data["agent_type"] = agent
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

    def test_other_tools_pass(self):
        self.assertIsNone(self.hook("Bash", "module-owner", command="echo x > STATUS.md"))


if __name__ == "__main__":
    unittest.main()
