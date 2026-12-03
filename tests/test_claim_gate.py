import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(__file__), "..", "tools", "claim_gate.py")

SRC = ("Amazon announced in January 2025 that employees must return to the "
       "office five days a week. According to Nick Bloom of Stanford, hybrid "
       "work boosts productivity by about 10%. JPMorgan began tracking badge "
       "swipes [1], which may affect morale. Roughly 40% of workers would "
       "consider leaving.")
FAITHFUL = ("In January 2025 Amazon said staff had to come back five days a "
            "week. Nick Bloom of Stanford notes hybrid work lifts productivity "
            "by roughly 10%. JPMorgan started counting badge swipes [1], which "
            "may hurt morale. About 40% of workers would consider leaving.")
DRIFTED = ("Amazon told staff in early 2025 they must return five days a week. "
           "The company began tracking attendance. Many workers would consider "
           "quitting.")


class TestClaimGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "src.txt")
        self.claims = os.path.join(self.tmp.name, "claims.json")
        with open(self.src, "w") as f:
            f.write(SRC)

    def tearDown(self):
        self.tmp.cleanup()

    def _extract(self):
        r = self._run("extract", self.src)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(self.claims, "w") as f:
            f.write(r.stdout)
        return json.loads(r.stdout)

    def _check(self, text, *extra):
        f = os.path.join(self.tmp.name, "t.txt")
        with open(f, "w") as fh:
            fh.write(text)
        return self._run("check", f, "--claims", self.claims, *extra)

    def _run(self, *args):
        return subprocess.run([sys.executable, TOOL] + list(args),
                              capture_output=True, text=True)

    def test_extract_numbers_and_years(self):
        claims = self._extract()
        self.assertIn("40", claims["numbers"])
        self.assertIn("10", claims["numbers"])
        self.assertIn("2025", claims["years"])

    def test_extract_citations_bracket_only(self):
        claims = self._extract()
        self.assertIn("[1]", claims["citations"])
        # inline "According to ..." must NOT be locked verbatim
        self.assertFalse(any("According" in c for c in claims["citations"]))

    def test_extract_entities(self):
        claims = self._extract()
        self.assertIn("Amazon", claims["entities"])
        self.assertIn("Nick Bloom", claims["entities"])
        self.assertIn("Stanford", claims["entities"])
        self.assertNotIn("According", claims["entities"])

    def test_extract_hedges(self):
        claims = self._extract()
        self.assertIn("about", claims["hedges"])
        self.assertIn("may", claims["hedges"])

    def test_faithful_passes(self):
        self._extract()
        r = self._check(FAITHFUL)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_drifted_fails(self):
        self._extract()
        r = self._check(DRIFTED)
        self.assertEqual(r.returncode, 2, r.stdout)

    def test_strict_requires_all_numbers_and_citations(self):
        self._extract()
        # drops the "10%" and the "[1]" citation but is otherwise close
        drifted = ("In January 2025 Amazon said staff had to return five days "
                   "a week. Nick Bloom of Stanford notes hybrid work lifts "
                   "productivity. JPMorgan began tracking attendance, which "
                   "may hurt morale. About 40% of workers would leave.")
        r = self._check(drifted, "--strict")
        self.assertEqual(r.returncode, 2, r.stdout)


if __name__ == "__main__":
    unittest.main()
