import tempfile, unittest
from pathlib import Path

from seval import report, store
from seval.queries import Query
from tests import fixture_db

HEADINGS = ["## Summary (week)", "## Recall per day", "## Liveness", "## Stale and misdated", "## Evidence volume",
            "## Latency, errors and cost", "## Seeds", "## Events with the widest spread", "## Spot-check disagreements",
            "## Spend", "## Recommendation"]


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)
        self.conn = store.connect(self.root / "t.db")
        self.sweeps, _ = fixture_db.build(self.conn)

    def tearDown(self):
        self.conn.close()
        self.d.cleanup()

    def test_daily(self):
        t = report.daily(self.conn, "2026-12-11", root=self.root)
        self.assertIn("| arm |", t)
        self.assertIn("| A |", t)
        self.assertIn("| B |", t)
        row_a = next(l for l in t.splitlines() if l.startswith("| A |"))
        self.assertIn("1.00", row_a)

    def test_flags(self):
        self.assertEqual([f for f in report.flags(self.conn, "2026-12-12") if "in a row" in f], [])
        q = Query("SOL:news", "SOL", "news", "t")
        store.insert_queries(self.conn, self.sweeps["S2"], [q])
        for _ in range(3):
            store.insert_call(self.conn, self.sweeps["S2"], "B", q, fixture_db.S2, 1, 2,
                              store.CallResult("timeout", None, 0, [], 0, None, None, 0, None, "timeout"), None)
        f = report.flags(self.conn, "2026-12-12")
        self.assertIn("B failed 2 sweeps in a row", "\n".join(f))

    def test_missing_sweeps_flag(self):
        cfg_start = "2026-12-11"
        f = report.flags(self.conn, "2026-12-12", start_date=cfg_start)
        self.assertTrue(any("news sweeps: 1 of 3" in x for x in f), f)
        f = report.flags(self.conn, "2026-12-11", start_date=cfg_start)
        self.assertFalse(any("sweeps:" in x for x in f), f)  # day 1 has no news sweeps by design

    def test_final_sections(self):
        t = report.final(self.conn, root=self.root)
        pos = [t.find(h) for h in HEADINGS]
        self.assertTrue(all(p >= 0 for p in pos), dict(zip(HEADINGS, pos)))
        self.assertEqual(pos, sorted(pos))
        self.assertIn("_To be written from the numbers above._", t)

    def test_spot_check_disagreements(self):
        sc = self.root / "spot-check"
        sc.mkdir()
        (sc / "2026-12-12.md").write_text("# x\n" + "- [x] a\n" * 2 + "- [ ] b\n" * 23)
        self.assertEqual(report.spot_check_disagreements(self.root), (2, 25))
        self.assertEqual(report.spot_check_disagreements(self.root / "nope"), (0, 0))
