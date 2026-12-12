import unittest
from datetime import datetime
from seval.dates import parse_provider_date

C = datetime.fromisoformat("2026-12-10T15:30:00+00:00")


class DatesTest(unittest.TestCase):
    def test_cases(self):
        f = lambda s: parse_provider_date(s, C)
        self.assertEqual(f("2026-12-09"), "2026-12-09T00:00:00Z")
        self.assertEqual(f("2026-12-09T14:00:00.000Z"), "2026-12-09T14:00:00Z")
        self.assertEqual(f("Wed, 09 Dec 2026 14:31:51 GMT"), "2026-12-09T14:31:51Z")
        self.assertEqual(f("2026-12-09T18:16:15"), "2026-12-09T18:16:15Z")
        self.assertEqual(f("2026-12-09T10:00:00-08:00"), "2026-12-09T18:00:00Z")
        self.assertEqual(f("3 days ago"), "2026-12-07T15:30:00Z")
        self.assertEqual(f("0 days ago"), "2026-12-10T15:30:00Z")
        self.assertEqual(f("5 hours ago"), "2026-12-10T10:30:00Z")
        self.assertEqual(f("1 day ago"), "2026-12-09T15:30:00Z")
        self.assertEqual(f("2 weeks ago"), "2026-11-26T15:30:00Z")
        self.assertEqual(f("December 9, 2026"), "2026-12-09T00:00:00Z")
        self.assertIsNone(f(None))
        self.assertIsNone(f(""))
        self.assertIsNone(f("garbage"))
