import unittest
from datetime import datetime
from seval import queries

SYMS = "AAPL AAVE ADA AMD AMZN APT ARB AVAX BTC CRO CRV DOGE DOT ETH FARTCOIN FIL GMX GOOGL HOOD HYPE ICP INTC LDO LINK LIT META MSTR NEAR NVDA OP PLTR POL PUMP PYTH SEI SKY SNDK SOL STRC STRK SUI TRUMP TRX TSLA UNI USELESS VIRTUAL VVV ZEC".split()
EQ = set("AAPL AMD AMZN GOOGL HOOD INTC META MSTR NVDA PLTR SNDK STRC TSLA".split())


def U(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class QueriesTest(unittest.TestCase):
    def setUp(self):
        self.m = queries.load_markets()
        self.s = queries.load_seeds()

    def test_markets(self):
        self.assertEqual(len(self.m), 49)
        self.assertEqual(sorted(x["symbol"] for x in self.m), sorted(SYMS))
        self.assertEqual({x["symbol"] for x in self.m if x["class"] == "equity"}, EQ)
        self.assertTrue(all(x["class"] in ("crypto", "equity") for x in self.m))

    def test_seeds_shape(self):
        self.assertGreaterEqual(len(self.s), 4)
        for s in self.s:
            for k in ("id", "symbol", "query", "event_time", "must_match", "note"):
                self.assertIn(k, s)

    def test_full_and_news(self):
        now = U("2026-12-10T16:00:00Z")
        full = queries.build("full", now, self.m, self.s)
        self.assertEqual(len(full), 147 + len(self.s))
        self.assertEqual(len({q.id for q in full}), len(full))
        news = queries.build("news", now, self.m, self.s)
        self.assertEqual(len(news), 49)
        self.assertTrue(all(q.template == "news" for q in news))

    def test_texts(self):
        now = U("2026-12-10T16:00:00Z")
        by = {q.id: q for q in queries.build("full", now, self.m, self.s)}
        self.assertEqual(by["AAPL:news"].text, "Apple (AAPL) stock news December 2026")
        self.assertEqual(by["BTC:reg"].text, "Bitcoin (BTC) exchange listing delisting regulatory")
        self.assertEqual(by["BTC:news"].text, "Bitcoin (BTC) crypto news December 2026")
        self.assertEqual(by["NVDA:ann"].text, "Nvidia (NVDA) announcement product earnings guidance")
        self.assertEqual(by["NVDA:reg"].text, "Nvidia (NVDA) SEC filing analyst price target")
        self.assertEqual(by["ETH:ann"].text, "Ethereum (ETH) announcement governance upgrade")
        seed = [q for q in by.values() if q.template == "seed"]
        self.assertEqual(len(seed), len(self.s))
        self.assertTrue(all(q.id.startswith("seed:") for q in seed))

    def test_month_boundary_pt(self):
        now = U("2027-01-01T09:30:00Z")
        news = {q.id: q for q in queries.build("news", now, self.m, self.s)}
        self.assertEqual(news["BTC:news"].text, "Bitcoin (BTC) crypto news January 2027")
        before = U("2027-01-01T07:30:00Z")  # 23:30 PT Dec 31
        news = {q.id: q for q in queries.build("news", before, self.m, self.s)}
        self.assertEqual(news["BTC:news"].text, "Bitcoin (BTC) crypto news December 2026")
