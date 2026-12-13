import unittest

from seval import pluto_cost

VOL = {"venus": {"searches_per_day": 186.0, "fetches_per_day": 24.0, "days": 9, "through": "2026-12-13"},
       "seam": {"searches_per_day": 101.0, "fetches_per_day": 24.0, "days": 1, "through": "2026-12-10"}}


class CostTest(unittest.TestCase):
    def test_exa_central_and_high(self):
        r = pluto_cost.estimate("exa", 0.007, VOL)
        # central: seam volume, 30.4 days: 101*0.007 + 24*0.001 = 0.731/day -> 22.22/mo gross, minus $10 free
        self.assertAlmostEqual(r["central"]["per_day"], 0.731, places=3)
        self.assertAlmostEqual(r["central"]["gross_month"], 0.731 * 30.4, places=2)
        self.assertAlmostEqual(r["central"]["net_month"], 0.731 * 30.4 - 10, places=2)
        self.assertAlmostEqual(r["high"]["per_day"], 186 * 0.007 + 24 * 0.001, places=3)

    def test_free_allowance_floors_at_zero(self):
        r = pluto_cost.estimate("parallel_fast", 0.001, VOL)
        self.assertAlmostEqual(r["central"]["gross_month"], (101 * 0.001 + 24 * 0.001) * 30.4, places=3)
        self.assertEqual(r["central"]["net_month"], 0.0)   # 3.80 < $5 free

    def test_tavily_cheapest_plan(self):
        r = pluto_cost.estimate("tavily", 0.016, VOL)
        c = r["central"]
        credits = (101 * 2 + 24 * 0.2) * 30.4               # 6,286.7 credits/mo
        self.assertAlmostEqual(c["credits_month"], credits, places=1)
        # Project $30 + (credits-4000)*0.008 = 48.29 beats paygo (credits-1000)*0.008 = 42.29? no: paygo cheaper
        self.assertEqual(c["plan"], "Researcher + pay-as-you-go")
        self.assertAlmostEqual(c["net_month"], (credits - 1000) * 0.008, places=2)
        h = r["high"]                                          # (372+4.8)*30.4 = 11,454.7 credits
        self.assertEqual(h["plan"], "Researcher + pay-as-you-go")  # 83.64 < Project 89.64 < Bootstrap 100
        self.assertAlmostEqual(h["net_month"], (11454.72 - 1000) * 0.008, places=2)
        r2 = pluto_cost.estimate("tavily", 0.016, {"venus": {"searches_per_day": 600, "fetches_per_day": 0},
                                                   "seam": {"searches_per_day": 600, "fetches_per_day": 0}})
        self.assertEqual(r2["central"]["plan"], "Startup")     # 36,480 credits: Startup $220 beats paygo $283.8

    def test_brave_uses_parallel_extract_for_fetch(self):
        r = pluto_cost.estimate("brave", 0.005, VOL)
        self.assertIn("no extract API", r["note"])
        self.assertAlmostEqual(r["central"]["per_day"], 101 * 0.005 + 24 * 0.001, places=4)

    def test_anthropic_subscription(self):
        r = pluto_cost.estimate("anthropic", 0.0, VOL)
        self.assertEqual(r["central"]["net_month"], 0.0)
        self.assertAlmostEqual(r["central"]["metered_month"], 186 * 0.01 * 30.4, places=2)
        self.assertEqual(r["central"]["searches_per_day"], 186.0)  # native tools: venus volume is the measured one
        self.assertIsNone(r["high"])

    def test_measured_cost_missing_uses_list(self):
        r = pluto_cost.estimate("parallel_advanced", None, VOL)
        self.assertAlmostEqual(r["search_price"], 0.005)


class AggregateTest(unittest.TestCase):
    def test_full_days_only(self):
        rows = [("2026-12-13", 50, 49, 173, 16), ("2026-12-12", 50, 49, 194, 20), ("2026-12-01", 10, 9, 40, 2)]
        a = pluto_cost.aggregate(rows)
        self.assertEqual((a["searches_per_day"], a["fetches_per_day"], a["days"], a["through"]), (183.5, 18.0, 2, "2026-12-13"))
        self.assertIsNone(pluto_cost.aggregate([("d", 5, 4, 10, 1)]))


class ReportSectionTest(unittest.TestCase):
    def test_section(self):
        import json, tempfile
        from pathlib import Path
        from seval import report, store
        from tests import fixture_db
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "config.json").write_text(json.dumps({"start_date": "2026-12-11", "days": 7, "pluto_volume": VOL}))
            conn = store.connect(Path(d) / "t.db"); fixture_db.build(conn)
            txt = report.final(conn, root=d)
            self.assertIn("## Cost to run Pluto", txt)
            self.assertIn("186", txt); self.assertIn("101", txt)
            conn.close()
