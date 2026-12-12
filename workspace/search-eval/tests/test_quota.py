import json, tempfile, unittest
from pathlib import Path

from seval import anthropic_client, quota, timers

H = {"anthropic-ratelimit-unified-5h-utilization": "0.31", "anthropic-ratelimit-unified-5h-reset": "1797093600",
     "anthropic-ratelimit-unified-7d-utilization": "0.23", "anthropic-ratelimit-unified-7d-reset": "1797415200",
     "anthropic-ratelimit-unified-status": "allowed"}
ENV = {"CLAUDE_CODE_OAUTH_TOKEN": "tok", "SLACK_BOT_TOKEN": "xoxb", "SLACK_HOME_CHANNEL": "D1"}


class QuotaTest(unittest.TestCase):
    def setUp(self):
        anthropic_client._VERSION = "2.1.238"
        self.d = tempfile.TemporaryDirectory()
        self.state = Path(self.d.name) / "quota.json"
        self.posts = []

    def tearDown(self):
        anthropic_client._VERSION = None
        self.d.cleanup()

    def check(self, h, status=200):
        def send(req, timeout=30):
            if "slack.com" in req.url:
                self.posts.append(json.loads(req.body))
                return 200, b'{"ok": true}', {}, None
            self.assertIn("/v1/messages", req.url)
            self.assertEqual(json.loads(req.body)["max_tokens"], 1)
            return status, b"{}", h, None
        return quota.check(ENV, state_path=self.state, send=send)

    def test_parse(self):
        u = quota.parse(H)
        self.assertEqual((u["5h"]["util"], u["7d"]["util"], u["7d"]["reset"]), (0.31, 0.23, 1797415200))

    def test_below_threshold_silent(self):
        self.assertEqual(self.check(H), 0)
        self.assertEqual(self.posts, [])

    def test_alert_once_per_window_and_threshold(self):
        h = dict(H, **{"anthropic-ratelimit-unified-7d-utilization": "0.82"})
        self.check(h); self.check(h)
        self.assertEqual(len(self.posts), 1)
        p = self.posts[0]
        self.assertEqual(p["channel"], "D1")
        self.assertIn("<@U0CBKGZFU9E>", p["text"]); self.assertIn("82%", p["text"]); self.assertIn("7-day", p["text"])
        self.check(dict(h, **{"anthropic-ratelimit-unified-7d-utilization": "0.91"}))
        self.assertEqual(len(self.posts), 2)  # 90% is a second step
        self.check(dict(h, **{"anthropic-ratelimit-unified-7d-utilization": "0.85",
                              "anthropic-ratelimit-unified-7d-reset": "1798000000"}))
        self.assertEqual(len(self.posts), 3)  # new window (after a reset) alerts again

    def test_5h_window_alerts_too(self):
        self.check(dict(H, **{"anthropic-ratelimit-unified-5h-utilization": "0.80"}))
        self.assertEqual(len(self.posts), 1)
        self.assertIn("5-hour", self.posts[0]["text"])

    def test_rejected_on_429(self):
        h = dict(H, **{"anthropic-ratelimit-unified-status": "rejected",
                       "anthropic-ratelimit-unified-7d-utilization": "1.0"})
        self.check(h, status=429)
        self.assertEqual(len(self.posts), 1)
        self.assertIn("exhausted", self.posts[0]["text"])

    def test_test_flag_sends_once_and_is_consumed(self):
        flag = self.state.parent / "quota-test-request"
        flag.write_text("x")
        self.check(H)
        self.assertEqual(len(self.posts), 1)
        self.assertIn("TEST", self.posts[0]["text"]); self.assertIn("31%", self.posts[0]["text"])
        self.assertFalse(flag.exists())
        self.check(H)
        self.assertEqual(len(self.posts), 1)

    def test_no_headers_is_error_not_alert(self):
        self.assertEqual(self.check({}, status=500), 1)
        self.assertEqual(self.posts, [])


class QuotaTimerTest(unittest.TestCase):
    def test_unit(self):
        u = timers.units(Path("/srv/se"), "/usr/bin/python3")
        self.assertIn("seval-quota.timer", timers.TIMERS)
        self.assertIn("-m seval quota", u["seval-quota.service"])
        self.assertIn("OnCalendar=*-*-* *:00:00 America/Los_Angeles", u["seval-quota.timer"])
        self.assertIn("OnCalendar=*-*-* *:30:00 America/Los_Angeles", u["seval-quota.timer"])
