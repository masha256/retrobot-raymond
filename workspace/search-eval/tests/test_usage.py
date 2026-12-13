import json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path

from seval import store, usage
from seval.queries import Query

TAV = {"key": {"usage": 312, "limit": None},
       "account": {"current_plan": "Researcher", "plan_usage": 312, "plan_limit": 1000, "paygo_usage": 0, "paygo_limit": 2000.0}}
ENV = {"TAVILY_API_KEY": "t", "SLACK_BOT_TOKEN": "x", "SLACK_HOME_CHANNEL": "D1"}


class ForecastTest(unittest.TestCase):
    def test_remaining_sweeps(self):
        # 2026-12-13 12:47 PT -> window end 2026-12-20 07:30 PT
        now = datetime(2026, 12, 13, 20, 47, tzinfo=timezone.utc)
        full, news = usage.remaining_sweeps(now, "2026-12-13", 7)
        self.assertEqual(full, 6)    # Dec 14..19 07:30
        self.assertEqual(news, 21)   # 13:30, 19:30 today; 3 a day Dec 14-19; 01:30 Dec 20

    def test_after_window(self):
        self.assertEqual(usage.remaining_sweeps(datetime(2026, 12, 21, tzinfo=timezone.utc), "2026-12-13", 7), (0, 0))


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)
        self.conn = store.connect(self.root / "seval.db")
        self.posts = []
        self.now = datetime(2026, 12, 13, 20, 47, tzinfo=timezone.utc)

    def tearDown(self):
        self.conn.close(); self.d.cleanup()

    def send_for(self, tav):
        def send(req, timeout=30):
            if "slack.com" in req.url:
                self.posts.append(json.loads(req.body)["text"]); return 200, b'{"ok": true}', {}, None
            self.assertTrue(req.url.endswith("/usage"))
            return 200, json.dumps(tav).encode(), {}, None
        return send

    def run_(self, tav, cfg=None):
        return usage.check(ENV, self.conn, cfg or {"start_date": "2026-12-13", "days": 7}, now=self.now,
                           state_path=self.root / "s.json", send=self.send_for(tav))

    def test_shortfall_alert_once(self):
        r = self.run_(TAV)
        self.assertEqual(r["tavily"]["need"], (6 * 151 + 21 * 49) * 2)
        self.assertEqual(r["tavily"]["available"], 1000 + 2000 - 312)
        self.assertEqual(len(self.posts), 1)
        self.assertIn("<@U0CBKGZFU9E>", self.posts[0]); self.assertIn("Tavily", self.posts[0]); self.assertIn("short", self.posts[0])
        self.run_(TAV)
        self.assertEqual(len(self.posts), 1)

    def test_threshold_alerts(self):
        t = json.loads(json.dumps(TAV)); t["account"]["paygo_limit"] = 100000
        t["account"]["plan_usage"] = 820
        self.run_(t)
        self.assertEqual(len(self.posts), 1); self.assertIn("82%", self.posts[0])
        self.run_(t); self.assertEqual(len(self.posts), 1)
        t["account"]["plan_usage"] = 1000; t["account"]["paygo_usage"] = 90000
        self.run_(t)
        self.assertTrue(any("paygo" in p.lower() or "pay-as-you-go" in p.lower() for p in self.posts[1:]))

    def test_exa_budget(self):
        sid = store.insert_sweep(self.conn, "full", "2026-12-13T15:30:00Z", "2026-12-13", 1, 0)
        q = Query("BTC:news", "BTC", "news", "t"); store.insert_queries(self.conn, sid, [q])
        for _ in range(100):
            store.insert_call(self.conn, sid, "exa", q, "2026-12-13T15:30:00Z", 1, 1,
                              store.CallResult("ok", 200, 0, [], 0, None, None, 0.007, None, None), None)
        t = json.loads(json.dumps(TAV)); t["account"]["paygo_limit"] = 100000
        r = self.run_(t, {"start_date": "2026-12-13", "days": 7,
                          "exa_balance_usd": 10.0, "exa_balance_at": "2026-12-13T00:00:00Z"})
        self.assertAlmostEqual(r["exa"]["spent"], 0.7)
        self.assertAlmostEqual(r["exa"]["need"], (6 * 151 + 21 * 49) * 0.007, places=3)
        self.assertTrue(any("Exa" in p for p in self.posts))  # 9.30 left < ~13.5 needed

    def test_exa_unknown_budget_no_alert(self):
        t = json.loads(json.dumps(TAV)); t["account"]["paygo_limit"] = 100000
        r = self.run_(t)
        self.assertIsNone(r["exa"]["available"])
        self.assertEqual(self.posts, [])
