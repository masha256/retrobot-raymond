import tempfile, unittest
from pathlib import Path
from seval import store
from seval.queries import Query


def res(hits):
    return store.CallResult(status="ok", http_status=200, n_hits=len(hits), hits=hits, text_chars=10,
                            input_tokens=None, output_tokens=None, cost_usd=0.001, issued_query=None, error=None)


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.conn = store.connect(Path(self.d.name) / "t.db")

    def tearDown(self):
        self.conn.close()
        self.d.cleanup()

    def test_flow(self):
        c = self.conn
        sid = store.insert_sweep(c, "full", "2026-12-10T15:30:00Z", "2026-12-10", 2, 0.1)
        qb = Query("BTC:news", "BTC", "news", "Bitcoin (BTC) crypto news December 2026")
        qe = Query("ETH:news", "ETH", "news", "Ethereum (ETH) crypto news December 2026")
        store.insert_queries(c, sid, [qb, qe])
        h1 = store.Hit(1, "https://www.a.com/x?utm_source=z", "A", "2026-12-09", "short")
        h2 = store.Hit(2, "https://b.com/y", "B", "3 days ago", "s")
        cid = store.insert_call(c, sid, "exa", qb, "2026-12-10T15:30:05Z", 100, 1, res([h1, h2]), "raw/x.json.gz")
        hits = c.execute("select * from hits where call_id=? order by rank", (cid,)).fetchall()
        self.assertEqual(hits[0]["canon_url"], "https://a.com/x")
        self.assertEqual(hits[0]["provider_ts"], "2026-12-09T00:00:00Z")
        self.assertEqual(hits[1]["provider_ts"], "2026-12-07T15:30:05Z")
        self.assertEqual(c.execute("select count(*) from items").fetchone()[0], 2)
        h1b = store.Hit(1, "https://a.com/x", "", None, "a much longer snippet")
        store.insert_call(c, sid, "brave", qb, "2026-12-10T21:30:00Z", 100, 1, res([h1b]), None)
        self.assertEqual(c.execute("select count(*) from items").fetchone()[0], 2)
        it = c.execute("select * from items where canon_url='https://a.com/x' and symbol='BTC'").fetchone()
        self.assertEqual(it["first_seen_at"], "2026-12-10T15:30:05Z")
        self.assertEqual(it["best_snippet"], "a much longer snippet")
        self.assertEqual(it["best_title"], "A")
        store.insert_call(c, sid, "exa", qe, "2026-12-10T15:31:00Z", 100, 1, res([h1]), None)
        rows = c.execute("select id, symbol from items where canon_url='https://a.com/x' order by symbol").fetchall()
        self.assertEqual([r["symbol"] for r in rows], ["BTC", "ETH"])
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        store.finish_sweep(c, sid, "2026-12-10T15:40:00Z")
        self.assertEqual(c.execute("select ended_at from sweeps").fetchone()[0], "2026-12-10T15:40:00Z")
        self.assertEqual(c.execute("select count(*) from calls").fetchone()[0], 3)
        self.assertEqual(c.execute("select count(*) from queries").fetchone()[0], 2)

    def test_earlier_first_seen_wins(self):
        c = self.conn
        sid = store.insert_sweep(c, "news", "2026-12-10T21:30:00Z", "2026-12-10", 1, 0.1)
        q = Query("BTC:news", "BTC", "news", "t")
        h = store.Hit(1, "https://a.com/x", "A", None, "s")
        store.insert_call(c, sid, "exa", q, "2026-12-10T21:31:00Z", 1, 1, res([h]), None)
        store.insert_call(c, sid, "brave", q, "2026-12-10T21:30:30Z", 1, 1, res([h]), None)
        self.assertEqual(c.execute("select first_seen_at from items").fetchone()[0], "2026-12-10T21:30:30Z")
