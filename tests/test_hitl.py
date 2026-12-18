import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS = os.path.join(os.path.dirname(__file__), "..", "tools")


def run(tool, *args):
    return subprocess.run([sys.executable, os.path.join(TOOLS, tool)] + list(args),
                          capture_output=True, text=True)


DRAFT = "Amazon opened 10 stores in 2024. [1] Sales may rise."


class TestHitlPrepare(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = lambda n: os.path.join(self.tmp.name, n)

    def tearDown(self):
        self.tmp.cleanup()

    def w(self, name, content):
        with open(self.p(name), "w") as f:
            f.write(content)

    def test_prepare_locks_claims_and_embeds_draft(self):
        self.w("draft.txt", DRAFT)
        r = run("hitl.py", "prepare", "--draft", self.p("draft.txt"))
        self.assertEqual(r.returncode, 0)
        self.assertIn("Amazon opened 10 stores", r.stdout)  # draft embedded
        self.assertIn("10", r.stdout)   # locked number
        self.assertIn("2024", r.stdout)  # locked year
        self.assertIn("[1]", r.stdout)   # locked citation

    def test_prepare_writes_file_with_base(self):
        self.w("draft.txt", DRAFT)
        self.w("base.txt", "Amazon launched ten shops in 2024. [1] Sales may climb.")
        r = run("hitl.py", "prepare", "--draft", self.p("draft.txt"),
                "--base", self.p("base.txt"), "--out", self.p("handoff.md"))
        self.assertEqual(r.returncode, 0)
        with open(self.p("handoff.md")) as f:
            text = f.read()
        self.assertIn("ten shops", text)  # base embedded
        self.assertIn("What must survive", text)


class TestHitlCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = lambda n: os.path.join(self.tmp.name, n)

    def tearDown(self):
        self.tmp.cleanup()

    def w(self, name, content):
        with open(self.p(name), "w") as f:
            f.write(content)

    def test_faithful_edit_passes(self):
        self.w("draft.txt", DRAFT)
        self.w("edited.txt", "Amazon opened up 10 stores in 2024. [1] Sales may rise.")
        r = run("hitl.py", "check", "--draft", self.p("draft.txt"),
                "--edited", self.p("edited.txt"))
        d = json.loads(r.stdout)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(d["fidelity"]["fidelity"], 1.0)
        self.assertGreaterEqual(d["edit_trail_stats"]["insert"], 1)

    def test_drifted_edit_fails_and_names_the_missing_claim(self):
        self.w("draft.txt", DRAFT)
        self.w("edited.txt", "Amazon opened stores. [1] Sales may rise.")
        r = run("hitl.py", "check", "--draft", self.p("draft.txt"),
                "--edited", self.p("edited.txt"))
        d = json.loads(r.stdout)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(d["verdict"], "fail")
        self.assertIn("10", d["fidelity"]["missing"].get("numbers", []))

    def test_check_with_base_reports_human_delta(self):
        self.w("draft.txt", DRAFT)
        self.w("base.txt", "Amazon launched 10 stores in 2024. [1] Sales may climb.")
        self.w("edited.txt", "Amazon launched 10 stores in 2024. [1] Sales may climb.")
        r = run("hitl.py", "check", "--draft", self.p("draft.txt"),
                "--edited", self.p("edited.txt"), "--base", self.p("base.txt"))
        d = json.loads(r.stdout)
        self.assertIn("human_delta_from_base", d)
        self.assertEqual(d["human_delta_from_base"]["stats"]["changed_words"], 0)


if __name__ == "__main__":
    unittest.main()
