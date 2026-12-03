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


class TestPhase4(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = lambda n: os.path.join(self.tmp.name, n)

    def tearDown(self):
        self.tmp.cleanup()

    def w(self, name, content):
        with open(self.p(name), "w") as f:
            f.write(content)

    def test_lrm_diagnose(self):
        self.w("lrm.txt", "From a foundational standpoint, remote work changed. "
                          "Upon closer examination, the evidence is clear.")
        r = run("lrm_strip.py", "diagnose", self.p("lrm.txt"))
        d = json.loads(r.stdout)
        self.assertEqual(d["verdict"], "lrm-like")
        self.assertGreaterEqual(d["marker_count"], 2)

    def test_lrm_strip_removes_markers_and_capitalizes(self):
        self.w("lrm.txt", "From a foundational standpoint, remote work changed. "
                          "Taken together, the evidence is clear.")
        r = run("lrm_strip.py", "strip", self.p("lrm.txt"))
        self.assertNotIn("foundational standpoint", r.stdout)
        self.assertNotIn("Taken together", r.stdout)
        self.assertTrue(r.stdout[0].isupper())
        self.assertIn("The evidence is clear.", r.stdout)

    def test_context_blend(self):
        doc = "Alpha beta gamma delta epsilon. TARGET. Zeta eta theta iota kappa."
        self.w("doc.txt", doc)
        start = doc.index("TARGET")
        end = start + len("TARGET")
        r = run("context_blend.py", "--doc", self.p("doc.txt"),
                "--start", str(start), "--end", str(end))
        d = json.loads(r.stdout)
        self.assertIn("Alpha", d["lead"])
        self.assertEqual(d["target"], "TARGET")
        self.assertIn("Zeta", d["tail"])


class TestPhase5(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = lambda n: os.path.join(self.tmp.name, n)

    def tearDown(self):
        self.tmp.cleanup()

    def w(self, name, content):
        with open(self.p(name), "w") as f:
            f.write(content)

    def test_evaluate_fidelity_and_length(self):
        self.w("draft.txt", "Amazon has 10 stores. [1]")
        self.w("out.txt", "Amazon has 10 stores. [1]")
        r = run("claim_gate.py", "extract", self.p("draft.txt"))
        self.w("claims.json", r.stdout)
        r2 = run("evaluate.py", "--draft", self.p("draft.txt"),
                 "--output", self.p("out.txt"), "--claims", self.p("claims.json"))
        d = json.loads(r2.stdout)
        self.assertEqual(d["fidelity"], 1.0)
        self.assertEqual(r2.returncode, 0)

    def test_evaluate_copy_rate(self):
        self.w("draft.txt", "draft")
        self.w("out.txt", "out")
        self.w("claims.json", json.dumps({"word_count": 1, "numbers": [],
                                          "citations": [], "quotes": [],
                                          "hedges": [], "entities": []}))
        self.w("user.txt", "The quick brown fox jumps over the lazy dog.")
        self.w("base.json", json.dumps({"candidates": [
            {"id": "c1.2", "text": "B b b b b b b b b b."}]}))
        self.w("manifest.json", json.dumps({"spans": [
            {"src": "user"}, {"src": "glue", "text": " "},
            {"src": "base", "id": "c1.2"}]}))
        r = run("evaluate.py", "--draft", self.p("draft.txt"),
                "--output", self.p("out.txt"), "--claims", self.p("claims.json"),
                "--manifest", self.p("manifest.json"), "--base", self.p("base.json"),
                "--user", self.p("user.txt"))
        d = json.loads(r.stdout)
        self.assertIsNotNone(d["copy_rate"])
        self.assertEqual(d["copy_rate"]["copied_tokens"],
                         d["copy_rate"]["total_tokens"])  # no glue tokens


if __name__ == "__main__":
    unittest.main()
