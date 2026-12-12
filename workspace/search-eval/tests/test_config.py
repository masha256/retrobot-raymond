import unittest
from datetime import date, datetime, timezone
from seval import config


def U(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class WindowTest(unittest.TestCase):
    def cfg(self, start):
        return config.Config(start_date=start, days=7, arms=[])

    def test_window(self):
        c = self.cfg(date(2026, 12, 11))
        self.assertEqual(config.window(c), (U("2026-12-11T15:30:00Z"), U("2026-12-18T15:30:00Z")))
        self.assertTrue(config.in_window(c, U("2026-12-11T15:30:00Z")))
        self.assertFalse(config.in_window(c, U("2026-12-11T15:29:59Z")))
        self.assertTrue(config.in_window(c, U("2026-12-18T09:30:00Z")))
        self.assertFalse(config.in_window(c, U("2026-12-18T15:30:00Z")))

    def test_null_start(self):
        c = self.cfg(None)
        self.assertIsNone(config.window(c))
        self.assertFalse(config.in_window(c, U("2026-12-11T16:00:00Z")))

    def test_pt_date(self):
        self.assertEqual(config.pt_date(U("2026-12-12T09:30:00Z")), "2026-12-12")
        self.assertEqual(config.pt_date(U("2026-12-12T07:00:00Z")), "2026-12-11")

    def test_load_real_config(self):
        c = config.load()
        self.assertEqual(c.days, 7)
        self.assertEqual(c.arms, ["parallel_fast", "parallel_advanced", "exa", "tavily", "brave", "anthropic"])
