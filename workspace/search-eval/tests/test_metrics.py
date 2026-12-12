import tempfile, unittest
from pathlib import Path

from seval import metrics, store
from tests import fixture_db

D1, D2 = "2026-12-11", "2026-12-12"


class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.conn = store.connect(Path(self.d.name) / "t.db")
        fixture_db.build(self.conn)

    def tearDown(self):
        self.conn.close()
        self.d.cleanup()

    def test_sweep_day(self):
        self.assertEqual(metrics.sweep_day("full", "2026-12-11T15:30:00Z"), D1)
        self.assertEqual(metrics.sweep_day("full", "2026-12-11T15:31:40Z"), D1)
        self.assertEqual(metrics.sweep_day("news", "2026-12-11T21:30:00Z"), D2)  # 13:30 PT
        self.assertEqual(metrics.sweep_day("news", "2026-12-12T03:30:00Z"), D2)  # 19:30 PT
        self.assertEqual(metrics.sweep_day("news", "2026-12-12T09:30:00Z"), D2)  # 01:30 PT
        self.assertEqual(metrics.day_bounds(D2), ("2026-12-11T15:30:00Z", "2026-12-12T15:30:00Z"))

    def test_percentile(self):
        self.assertEqual(metrics.pct([100, 200, 300, 400, 1000], 0.5), 300)
        self.assertEqual(metrics.pct([100, 200, 300, 400, 1000], 0.95), 1000)
        self.assertEqual(metrics.pct([1000, 2000, 3000, 4000, 5000], 0.1), 1000)
        self.assertIsNone(metrics.pct([], 0.5))

    def test_recall(self):
        r1 = metrics.recall(self.conn, D1)
        self.assertEqual(r1["A"]["events"], 3)  # E1 E2 E4; E3 magnitude 2 excluded
        self.assertEqual((r1["A"]["recall_full"], r1["A"]["recall_any"]), (1.0, 1.0))
        self.assertEqual((r1["B"]["recall_full"], r1["B"]["recall_any"]), (0.0, 0.0))
        r2 = metrics.recall(self.conn, D2)
        self.assertEqual(r2["A"]["events"], 1)  # E5, first seen by B in S2
        self.assertEqual((r2["A"]["recall_full"], r2["A"]["recall_any"]), (1.0, 1.0))
        self.assertEqual((r2["B"]["recall_full"], r2["B"]["recall_any"]), (0.0, 1.0))
        w = metrics.recall(self.conn)
        self.assertEqual((w["A"]["events"], w["A"]["found_full"], w["A"]["recall_full"]), (4, 4, 1.0))
        self.assertEqual((w["B"]["found_full"], w["B"]["found_any"], w["B"]["recall_any"]), (0, 1, 0.25))
        self.assertEqual(r1["A"]["by_template"]["news"], 1.0)
        self.assertEqual(r1["A"]["by_template"]["ann"], 0.0)

    def test_seeds(self):
        s = metrics.seeds(self.conn, [{"id": "s1", "symbol": "BTC", "must_match": "(?i)site1\\.com/u1"},
                                      {"id": "s2", "symbol": "ETH", "must_match": "(?i)site1\\.com/u1"}])
        self.assertEqual(s["s1"], {"A": [D1, D2], "B": []})
        self.assertEqual(s["s2"], {"A": [], "B": []})

    def test_precision(self):
        p1 = metrics.precision(self.conn, D1)
        self.assertEqual((p1["A"]["hits"], p1["A"]["precision"], p1["A"]["misdated"], p1["A"]["dated"]), (5, 0.8, 1.0, 0.2))
        self.assertEqual((p1["B"]["precision"], p1["B"]["seo_filler"]), (0.5, 0.5))
        p2 = metrics.precision(self.conn, D2)
        self.assertEqual(p2["A"]["precision"], 1.0)
        b = p2["B"]
        self.assertEqual((b["hits"], b["precision"], b["stale_as_new"], b["misdated"], b["stale_coverage"], b["unjudged"]),
                         (4, 0.75, 1.0, 1.0, 0.25, 0.0))  # rates over the 1 dated hit
        w = metrics.precision(self.conn)
        self.assertEqual(w["A"]["hits"], 8)
        self.assertAlmostEqual(w["A"]["precision"], 7 / 8)

    def test_liveness(self):
        lv = metrics.liveness(self.conn, window_start="2026-12-11T00:00:00Z")
        a, b = lv["A"], lv["B"]
        self.assertEqual((a["n"], a["median_h"], a["p75_h"], a["never_share"]), (3, 5.5, 19.5, 0.0))
        self.assertAlmostEqual(a["first_sweep_share"], 2 / 3)
        self.assertEqual((b["median_h"], b["p75_h"]), (11.5, 27.5))
        self.assertAlmostEqual(b["first_sweep_share"], 1 / 3)
        dp = lv["_day_precision"]
        self.assertEqual(dp["A"]["n"], 1)
        self.assertAlmostEqual(dp["A"]["median_d"], 15.5 / 24)
        self.assertEqual(dp["B"]["never_share"], 1.0)
        later = metrics.liveness(self.conn, window_start="2026-12-11T15:30:00Z")
        self.assertEqual(later["A"]["n"], 1)  # only E5

    def test_volume(self):
        v = metrics.volume(self.conn, D1)
        self.assertEqual((v["A"]["chars_per_call_p50"], v["A"]["chars_per_call_p10"], v["A"]["chars_per_hit_p50"]), (3000, 1000, 3000))

    def test_ops(self):
        o = metrics.ops(self.conn, D1)
        a, b = o["A"], o["B"]
        self.assertEqual((a["calls"], a["latency_p50"], a["latency_p95"], a["error_rate"]), (5, 300, 1000, 0.0))
        self.assertAlmostEqual(a["cost_per_query"], 0.001)
        self.assertAlmostEqual(a["cost_per_pluto_day"], 0.2)
        self.assertEqual((b["calls"], b["n_429"], b["retries"]), (3, 1, 1))
        self.assertAlmostEqual(b["error_rate"], 1 / 3)
        self.assertIsNone(a["metered_equiv_per_query"])

    def test_ops_anthropic_metered(self):
        from seval.queries import Query
        sid = store.insert_sweep(self.conn, "full", "2026-12-12T15:30:00Z", D2, 1, 0)
        q = Query("BTC:news", "BTC", "news", "t")
        store.insert_queries(self.conn, sid, [q])
        for tin, tout in ((10000, 100), (20000, 300)):
            store.insert_call(self.conn, sid, "anthropic", q, "2026-12-12T15:30:00Z", 5000, 1,
                              store.CallResult("ok", 200, 0, [], 0, tin, tout, 0.0, "q", None), None)
        o = metrics.ops(self.conn, D2)["anthropic"]
        self.assertAlmostEqual(o["metered_equiv_per_query"], ((0.01 + 0.01 + 0.0005) + (0.01 + 0.02 + 0.0015)) / 2)
        self.assertEqual(metrics.volume(self.conn, D2)["anthropic"]["tokens_per_call_p50"], 10000)

    def test_judge_usage(self):
        j = metrics.judge_usage(self.conn)
        self.assertEqual((j["runs"], j["input_tokens"], j["output_tokens"], j["invalid"]), (2, 8000, 1000, 1))
        self.assertEqual(metrics.judge_usage(self.conn, D1)["runs"], 0)
