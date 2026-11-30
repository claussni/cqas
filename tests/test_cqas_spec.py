"""Tests for scripts/cqas-spec.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "scripts", "cqas-spec.py")

BILLING = """# Billing

Billing issues invoices. It never ships anything.

## Invoices
How invoices are issued.

[SPEC-billing-1] An Invoice is issued only for a paid Order.
It carries the order number.
[SPEC-billing-2] Invoice lines keep the order's item order.

```
[SPEC-billing-99] an example in a fence, not a clause
```
"""
CROSS = "# Cross-cutting\n\n[SPEC-cross-cutting-1] All amounts are in EUR.\n"
TESTS = ("def test_SPEC_billing_1_unpaid_rejected():\n    pass\n\n"
         "def test_lines():  # SPEC-billing-2\n    pass\n\n"
         "def test_eur():  # SPEC-cross-cutting-1\n    pass\n")


class SpecTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = os.path.realpath(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.project, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, rel):
        with open(os.path.join(self.project, rel), encoding="utf-8") as f:
            return f.read()

    def run_spec(self, *args):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.project)
        return subprocess.run([sys.executable, SCRIPT, *args], env=env, cwd=self.project,
                              capture_output=True, text=True, timeout=20)

    def spec(self, docs="docs", tests=TESTS):
        self.write(f"{docs}/spec/billing.md", BILLING)
        self.write(f"{docs}/spec/_cross-cutting.md", CROSS)
        if tests is not None:
            self.write("tests/test_billing.py", tests)

    def check(self):
        r = self.run_spec("--check")
        return r.returncode, r.stdout.splitlines()

    def assertFinding(self, needle):
        code, lines = self.check()
        self.assertEqual(code, 1, lines)
        self.assertTrue(any(needle in line for line in lines), f"{needle!r} not in {lines}")

    # generation ---------------------------------------------------------------------
    def test_no_spec_folder_exits_silently(self):
        for args in ((), ("--check",), ("--hash", "SPEC-x-1")):
            r = self.run_spec(*args)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""), args)
        self.assertFalse(os.path.exists(os.path.join(self.project, "docs")))

    def test_generates_index_and_table(self):
        self.spec()
        r = self.run_spec()
        self.assertEqual(r.returncode, 0, r.stderr)
        index = self.read("docs/spec-index.md")
        self.assertTrue(index.startswith("---\nnext-id:\n  billing: 3\n  cross-cutting: 2\n---\n"))
        self.assertIn("| Invoices | docs/spec/billing.md:5 | SPEC-billing-1..2 | "
                      "How invoices are issued. | billing |", index)
        self.assertIn("| Billing | docs/spec/billing.md:1 | — | Billing issues invoices. | billing |",
                      index)
        self.assertIn("| cross-cutting |", index)
        self.assertNotIn("99", index)
        rows = [r.split("\t") for r in self.read("docs/spec-clauses.tsv").splitlines()]
        self.assertEqual(rows[0], ["id", "file", "line", "hash", "tests"])
        self.assertEqual([r[0] for r in rows[1:]],
                         ["SPEC-billing-1", "SPEC-billing-2", "SPEC-cross-cutting-1"])
        self.assertEqual(rows[1][1:3], ["docs/spec/billing.md", "8"])
        self.assertEqual(rows[1][4], "tests/test_billing.py")
        self.assertEqual(len(rows[1][3]), 12)
        self.assertEqual(self.check(), (0, []))

    def test_running_twice_changes_nothing(self):
        self.spec()
        self.run_spec()
        first = (self.read("docs/spec-index.md"), self.read("docs/spec-clauses.tsv"))
        r = self.run_spec()
        self.assertIn("up to date", r.stdout)
        self.assertEqual(first, (self.read("docs/spec-index.md"), self.read("docs/spec-clauses.tsv")))

    def test_hash_stable_under_whitespace(self):
        self.spec()
        before = self.run_spec("--hash", "SPEC-billing-1").stdout
        self.write("docs/spec/billing.md", BILLING.replace(
            "[SPEC-billing-1] An Invoice is issued only for a paid Order.\nIt carries",
            "[SPEC-billing-1]   An Invoice  is issued only\nfor a paid Order.   It carries"))
        self.assertEqual(before, self.run_spec("--hash", "SPEC-billing-1").stdout)
        self.write("docs/spec/billing.md", BILLING.replace("paid Order", "paid or free Order"))
        self.assertNotEqual(before, self.run_spec("--hash", "SPEC-billing-1").stdout)

    def test_hash_reports_retired_and_unknown(self):
        self.spec()
        self.write("docs/spec/archive/billing.md", "[SPEC-billing-3] Old rule.\nretired: 2026-11-30\n")
        r = self.run_spec("--hash", "SPEC-billing-2", "SPEC-billing-3", "SPEC-orders-1")
        self.assertEqual(r.returncode, 1)
        lines = r.stdout.splitlines()
        self.assertRegex(lines[0], r"^SPEC-billing-2 [0-9a-f]{12}$")
        self.assertEqual(lines[1:], ["SPEC-billing-3 retired", "SPEC-orders-1 unknown"])

    def test_next_id_never_decreases(self):
        self.spec()
        self.run_spec()
        self.write("docs/spec/billing.md", BILLING.replace(
            "[SPEC-billing-2] Invoice lines keep the order's item order.\n", ""))
        r = self.run_spec()
        self.assertEqual(r.returncode, 1)
        self.assertIn("SPEC-billing-2 deleted without archiving", r.stderr)
        self.assertFinding("SPEC-billing-2 deleted without archiving")
        self.write("docs/spec/archive/billing.md", "[SPEC-billing-2] Old.\nretired: 2026-11-30\n")
        self.assertEqual(self.run_spec().returncode, 0)
        self.assertIn("  billing: 3\n", self.read("docs/spec-index.md"))

    def test_gaps_in_numbering_are_fine(self):
        self.write("docs/spec/billing.md", "# Billing\n\n[SPEC-billing-8] Rule.\n")
        self.write("tests/test_b.py", "# SPEC-billing-8\n")
        self.run_spec()
        self.assertEqual(self.check(), (0, []))

    def test_mapped_docs_folder(self):
        self.write(".cqas/config.json", json.dumps({"folders": {"docs": "documentation"}}))
        self.spec(docs="documentation")
        self.assertEqual(self.run_spec().returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(self.project, "documentation/spec-index.md")))
        self.assertFalse(os.path.exists(os.path.join(self.project, "docs")))
        self.assertIn("documentation/spec/billing.md:5",
                      self.read("documentation/spec-index.md"))
        self.assertEqual(self.check(), (0, []))

    def test_spec_config_globs_and_cap(self):
        self.spec(tests=None)
        self.write("checks/billing_check.py", TESTS)
        self.write(".cqas/config.json", json.dumps({"spec": {"tests": ["checks/**"], "cap": 5}}))
        self.run_spec()
        code, lines = self.check()
        self.assertEqual(code, 1)
        self.assertFalse(any("no test citing" in line for line in lines), lines)
        self.assertTrue(any('section "Invoices" has 10 lines (cap 5)' in line for line in lines))

    def test_invalid_spec_config(self):
        self.spec()
        for bad in ({"spec": []}, {"spec": {"cap": 0}}, {"spec": {"cap": "150"}},
                    {"spec": {"cap": True}}, {"spec": {"tests": []}},
                    {"spec": {"tests": ["../x/**"]}}, {"spec": {"tests": ["/abs/**"]}},
                    {"spec": {"size": 3}}):
            self.write(".cqas/config.json", json.dumps(bad))
            r = self.run_spec("--check")
            self.assertEqual(r.returncode, 2, bad)
            self.assertIn(".cqas/config.json", r.stderr, bad)

    # --check findings -----------------------------------------------------------------
    def test_duplicate_ids(self):
        self.spec()
        self.write("docs/spec/orders.md", "# Orders\n\n[SPEC-billing-1] Duplicate.\n")
        self.run_spec()
        self.assertFinding("duplicate ID SPEC-billing-1")

    def test_live_and_archived(self):
        self.spec()
        self.write("docs/spec/archive/billing.md", "[SPEC-billing-2] Old text.\n")
        self.run_spec()
        self.assertFinding("SPEC-billing-2 is live and archived")

    def test_id_at_or_above_next_id(self):
        self.spec()
        self.run_spec()
        self.write("docs/spec/billing.md", BILLING + "\n[SPEC-billing-7] New clause.\n")
        self.write("tests/test_new.py", "# SPEC-billing-7\n")
        self.assertFinding("SPEC-billing-7 is at or above next-id 3")
        self.assertFinding("docs/spec-index.md: out of date")
        self.run_spec()
        code, lines = self.check()
        self.assertFalse(any("next-id" in line for line in lines), lines)

    def test_clause_without_tests(self):
        self.spec(tests="# SPEC-billing-1 and SPEC-billing-2\n")
        self.run_spec()
        self.assertFinding("docs/spec/_cross-cutting.md:3: SPEC-cross-cutting-1 has no test citing it")

    def test_tests_citing_unknown_or_retired_ids(self):
        self.spec(tests=TESTS + "# SPEC-billing-3\ndef test_SPEC_billing_4_x(): pass\n")
        self.write("docs/spec/archive/billing.md", "[SPEC-billing-3] Old rule.\n")
        self.run_spec()
        self.assertFinding("tests/test_billing.py:9: test cites retired ID SPEC-billing-3")
        self.assertFinding("tests/test_billing.py:10: test cites unknown ID SPEC-billing-4")

    def test_section_over_default_cap(self):
        self.spec()
        self.write("docs/spec/orders.md", "# Orders\n\n" + "filler line\n" * 160)
        self.run_spec()
        self.assertFinding('section "Orders" has 162 lines (cap 150)')

    def test_generated_files_missing_or_out_of_date(self):
        self.spec()
        self.assertFinding("docs/spec-index.md: missing")
        self.run_spec()
        self.write("docs/spec-clauses.tsv", "id\tfile\tline\thash\ttests\n")
        self.assertFinding("docs/spec-clauses.tsv: out of date")

    def test_html_comments_are_not_clauses(self):
        template = os.path.join(REPO, "skills/init-project/templates/docs/spec/_cross-cutting.md")
        with open(template, encoding="utf-8") as f:
            text = f.read()
        self.write("docs/spec/_cross-cutting.md",
                   text + "\n[SPEC-cross-cutting-1] All amounts are in EUR.\n"
                   "<!-- one-line note [SPEC-cross-cutting-9] -->\n")
        self.write("tests/test_x.py", "# SPEC-cross-cutting-1\n")
        self.run_spec()
        self.assertEqual(self.check(), (0, []))
        self.assertIn("  cross-cutting: 2\n", self.read("docs/spec-index.md"))

    def test_citation_forms(self):
        self.write("docs/spec/billing-2-api.md", "# API\n\n[SPEC-billing-2-api-3] Rule.\n")
        self.spec(tests="def testSpecBilling1(): pass  # not a citation form\n"
                        "void testSPEC_billing_1() {}\n"
                        "def test_spec_billing_2_lower(): pass\n"
                        "# SPEC-billing-2-api-3 and SPEC-cross-cutting-1\n"
                        "# JSON_SPEC_v1_2, RFC_SPEC_section_3, https://x/SPEC-draft-2\n")
        self.run_spec()
        self.assertEqual(self.check(), (0, []))

    def test_bom_unclosed_fence_and_subheadings(self):
        self.write("docs/spec/billing.md", "\ufeff[SPEC-billing-1] Rule one.\n### Details\n"
                   "more\n\n```\n[SPEC-billing-2] hidden\n")
        self.write("tests/t_test.py", "# SPEC-billing-1\n")
        self.run_spec()
        before = self.run_spec("--hash", "SPEC-billing-1").stdout
        self.write("docs/spec/billing.md", "[SPEC-billing-1] Rule one.\n")
        self.assertEqual(before, self.run_spec("--hash", "SPEC-billing-1").stdout)
        self.write("docs/spec/billing.md", "\ufeff[SPEC-billing-1] Rule one.\n\n```\nx\n")
        self.assertFinding("docs/spec/billing.md: unclosed code fence")

    def test_runs_from_a_subfolder_and_skips_the_plugin_checkout(self):
        self.write("CLAUDE.md", "# P\n")
        self.spec()
        os.symlink(REPO, os.path.join(self.project, ".cqas-plugin"))
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        sub = os.path.join(self.project, "tests")
        r = subprocess.run([sys.executable, SCRIPT], env=env, cwd=sub,
                           capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run([sys.executable, SCRIPT, "--check"], env=env, cwd=sub,
                           capture_output=True, text=True, timeout=20)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_malformed_marker(self):
        self.spec()
        self.write("docs/spec/orders.md", "# Orders\n\n[SPEC-Orders-1] Capitals.\n")
        self.run_spec()
        self.assertFinding("docs/spec/orders.md:3: malformed clause marker")

    def test_spec_files_are_not_test_files(self):
        self.write("spec/notes.md", "SPEC-billing-1\n")  # rspec-style folder, matched by default
        self.spec()
        self.run_spec()
        rows = [r.split("\t") for r in self.read("docs/spec-clauses.tsv").splitlines()[1:]]
        tests = {t for r in rows for t in r[4].split(",") if t}
        self.assertEqual(tests, {"spec/notes.md", "tests/test_billing.py"})


if __name__ == "__main__":
    unittest.main()
