import tempfile, unittest
from pathlib import Path
from seval.env import load_env


class LoadEnvTest(unittest.TestCase):
    def test_parsing(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".env"
            p.write_text("A=1\nA=2\nexport B=b\nC=\"quoted\"\nD='single'\n# E=commented\nF=\n\n  \nG=x=y\n")
            e = load_env(p)
        self.assertEqual(e["A"], "2")
        self.assertEqual(e["B"], "b")
        self.assertEqual(e["C"], "quoted")
        self.assertEqual(e["D"], "single")
        self.assertNotIn("E", e)
        self.assertNotIn("F", e)
        self.assertEqual(e["G"], "x=y")

    def test_blank_does_not_override_earlier(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".env"
            p.write_text("K=v\nK=\n")
            self.assertEqual(load_env(p)["K"], "v")
