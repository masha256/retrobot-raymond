"""Final-review fix pass: one test per Important finding (RET-284 review)."""
import http.client, io, json, tempfile, time, unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from seval import anthropic_client, canon, judge, metrics, report, store, sweep, timers, transport
from seval.arms import ARMS, parallel
from seval.queries import Query
from tests import fixture_db
from tests.fakes import ENV, FakeSend, fixture_bytes

NOW = datetime.fromisoformat("2026-12-13T15:30:00+00:00")
ARMS6 = ["parallel_fast", "parallel_advanced", "exa", "tavily", "brave", "anthropic"]


class SweepBase(unittest.TestCase):
    def setUp(self):
        anthropic_client._VERSION = "2.1.238"
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)
        (self.root / "config.json").write_text(json.dumps({"start_date": "2026-12-13", "days": 7, "arms": ARMS6}))

    def tearDown(self):
        anthropic_client._VERSION = None
        self.d.cleanup()

    def run_(self, send, limit=6, arms=None):
        with redirect_stdout(io.StringIO()):
            return sweep.run("news", now=NOW, limit=limit, send=send, env=ENV, root=self.root,
                             sleep=lambda s: None, arms=arms)

    def db(self):
        return store.connect(self.root / "data/seval.db")


# I1: a malformed URL must not abort the sweep
class BadUrlTest(SweepBase):
    def test_canon_never_raises(self):
        for u in ("https://a.com:80a/", "https://a.com:99999/x", "http://[bad", "", "::::"):
            self.assertIsInstance(canon.canon(u), str)
        self.assertEqual(canon.canon("https://a.com:80a/"), "https://a.com:80a/")

    def test_bad_url_sweep_completes(self):
        st, body, h = fixture_bytes("brave")
        d = json.loads(body)
        d["web"]["results"][0]["url"] = "https://a.com:80a/"

        def brave(req):
            return 200, json.dumps(d).encode(), {}, None
        rc = self.run_(FakeSend({"api.search.brave.com": brave}))
        self.assertEqual(rc, 0)
        c = self.db()
        self.assertEqual(c.execute("select count(*) from calls").fetchone()[0], 36)
        self.assertIsNotNone(c.execute("select ended_at from sweeps").fetchone()[0])

    def test_store_failure_is_recorded_not_fatal(self):
        orig = store.insert_call
        n = {"i": 0}

        def flaky(conn, sid, arm, q, *a, **k):
            if arm == "exa" and n["i"] == 0:
                n["i"] += 1
                raise ValueError("boom")
            return orig(conn, sid, arm, q, *a, **k)
        store.insert_call = flaky
        try:
            rc = self.run_(FakeSend())
        finally:
            store.insert_call = orig
        c = self.db()
        self.assertEqual(rc, 0)
        self.assertIsNotNone(c.execute("select ended_at from sweeps").fetchone()[0])
        self.assertEqual(c.execute("select count(*) from calls where arm='exa' and status='store_error'").fetchone()[0], 1)
        self.assertEqual(c.execute("select count(*) from calls").fetchone()[0], 36)


# I2: unexpected exceptions in send/parse must become recorded calls
class ThreadExceptionTest(SweepBase):
    def test_send_catches_http_client_errors(self):
        import urllib.request
        orig = urllib.request.urlopen

        def boom(*a, **k):
            raise http.client.IncompleteRead(b"x")
        urllib.request.urlopen = boom
        try:
            st, body, h, err = transport.send(ARMS["brave"].build_request("q", ENV))
        finally:
            urllib.request.urlopen = orig
        self.assertIsNone(st)
        self.assertIn("IncompleteRead", err)

    def test_parse_exception_is_parse_error(self):
        body = json.dumps({"results": [{"url": "https://a.com", "excerpts": [None, "x"]}]}).encode()
        r = parallel.FAST.parse(200, body, {})
        self.assertIn(r.status, ("ok", "parse_error"))
        res, attempts, *_ = transport.call_with_retry(
            type("M", (), {"build_request": staticmethod(lambda q, e: ARMS["brave"].build_request(q, ENV)),
                           "parse": staticmethod(lambda s, b, h: 1 / 0)})(),
            "q", ENV, send=lambda req, timeout=30: (200, b"{}", {}, None), sleep=lambda s: None)
        self.assertEqual(res.status, "parse_error")
        self.assertIn("ZeroDivisionError", res.error)

    def test_warmup_exception_still_records_all_calls(self):
        n = {"i": 0}

        def brave(req):
            n["i"] += 1
            if n["i"] == 1:
                raise http.client.IncompleteRead(b"x")
            st, b, h = fixture_bytes("brave")
            return st, b, h, None
        self.run_(FakeSend({"api.search.brave.com": brave}))
        c = self.db()
        self.assertEqual(c.execute("select count(*) from calls where arm='brave'").fetchone()[0], 6)


# I10: per-arm minimum spacing between call starts
class RateTest(unittest.TestCase):
    def test_min_interval(self):
        self.assertGreaterEqual(sweep.MIN_INTERVAL["exa"], 0.1)
        starts = []
        gate = sweep._Pacer(0.05)
        import threading
        def go():
            gate.wait(); starts.append(time.monotonic())
        ts = [threading.Thread(target=go) for _ in range(5)]
        [t.start() for t in ts]; [t.join() for t in ts]
        starts.sort()
        self.assertTrue(all(b - a >= 0.045 for a, b in zip(starts, starts[1:])), starts)


# I3: completeness against queries sent
class CompletenessTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.conn = store.connect(Path(self.d.name) / "t.db")

    def tearDown(self):
        self.conn.close(); self.d.cleanup()

    def test_missing_calls_count_as_failures(self):
        ok = store.CallResult("ok", 200, 0, [], 0, None, None, 0, None, None)
        for ts in ("2026-12-13T15:30:00Z", "2026-12-13T21:30:00Z"):
            sid = store.insert_sweep(self.conn, "full" if ts.endswith("15:30:00Z") else "news", ts, "2026-12-13", 10, 0)
            q = Query("BTC:news", "BTC", "news", "t")
            store.insert_queries(self.conn, sid, [q])
            for i in range(10):
                store.insert_call(self.conn, sid, "exa", q, ts, 1, 1, ok, None)
            for i in range(3):  # brave: only 3 of 10 recorded
                store.insert_call(self.conn, sid, "brave", q, ts, 1, 1, ok, None)
        f = "\n".join(report.flags(self.conn, "2026-12-14", start_date="2026-12-13"))
        self.assertIn("brave failed 2 sweeps in a row", f)
        self.assertNotIn("exa failed", f)
        comp = report.completeness(self.conn, "2026-12-14")
        self.assertEqual(comp["exa"], (1, 1))
        self.assertEqual(comp["brave"], (0, 1))
        self.assertIn("complete", report.daily(self.conn, "2026-12-14"))


# I4 + I5: recall ground truth = event-days; days with no full sweep excluded from recall_full
class RecallSpecTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.conn = store.connect(Path(self.d.name) / "t.db")
        fixture_db.build(self.conn)

    def tearDown(self):
        self.conn.close(); self.d.cleanup()

    def test_event_counts_on_each_day_it_gets_new_coverage(self):
        # new item u9 for E1 first seen in S3 (day 12-12): E1 is ground truth on 12-11 AND 12-12
        sid = self.conn.execute("select id from sweeps where started_at=?", (fixture_db.S3,)).fetchone()[0]
        q = Query("BTC:ann", "BTC", "ann", "t")
        store.insert_queries(self.conn, sid, [q])
        store.insert_call(self.conn, sid, "B", q, fixture_db.S3, 1, 1,
                          store.CallResult("ok", 200, 1, [store.Hit(1, "https://n.com/u9", "t", None, "s")], 1, None, None, 0, None, None), None)
        e1 = self.conn.execute("select id from events where headline='e1'").fetchone()[0]
        self.conn.execute("update items set event_id=?, label='material' where canon_url='https://n.com/u9'", (e1,))
        r2 = metrics.recall(self.conn, "2026-12-12")
        self.assertEqual(r2["A"]["events"], 2)  # E5 + E1
        self.assertEqual(r2["A"]["found_full"], 2)  # A's S3 has u1 (E1) and u8 (E5)
        self.assertEqual(r2["B"]["found_full"], 1)  # B's S3 has u9 (E1)

    def test_news_only_day_not_in_recall_full(self):
        # a news sweep at 13:30 PT on 12-12 -> day 12-13, which has no full sweep
        sid = store.insert_sweep(self.conn, "news", "2026-12-12T21:30:00Z", "2026-12-12", 1, 0)
        q = Query("SUI:news", "SUI", "news", "t")
        store.insert_queries(self.conn, sid, [q])
        store.insert_call(self.conn, sid, "A", q, "2026-12-12T21:30:00Z", 1, 1,
                          store.CallResult("ok", 200, 1, [store.Hit(1, "https://sui.com/x", "t", None, "s")], 1, None, None, 0, None, None), None)
        cur = self.conn.execute("insert into events(symbol, headline, event_time, time_precision, magnitude, created_day) values('SUI','e6','2026-12-12T20:00:00Z','hour',5,'x')")
        self.conn.execute("update items set event_id=?, label='material' where canon_url='https://sui.com/x'", (cur.lastrowid,))
        w = metrics.recall(self.conn)
        self.assertEqual(w["A"]["events"], 4)          # recall_full denominator unchanged
        self.assertEqual(w["A"]["recall_full"], 1.0)
        self.assertEqual(w["A"]["events_any"], 5)      # recall_any counts the news-only day
        self.assertEqual(w["A"]["found_any"], 5)

    def test_no_full_sweep_flag_after_window(self):
        f = report.flags(self.conn, "2026-12-20", start_date="2026-12-13", days=7)
        self.assertFalse(any("full sweeps" in x for x in f), f)
        f = report.flags(self.conn, "2026-12-19", start_date="2026-12-13", days=7)
        self.assertTrue(any("full sweeps: 0 of 1" in x for x in f), f)


# I6 + I7: lowering rule
class LoweringTest(unittest.TestCase):
    def test_midnight_is_date_only(self):
        self.assertFalse(judge._has_time("2026-12-04T00:00:00.000Z"))
        self.assertFalse(judge._has_time("2026-12-04T00:00:00"))
        self.assertFalse(judge._has_time("2026-12-04T00:00:00Z"))
        self.assertTrue(judge._has_time("2026-12-04T00:00:01Z"))
        self.assertTrue(judge._has_time("Wed, 09 Dec 2026 14:31:51 GMT"))
        self.assertFalse(judge._has_time("Wed, 09 Dec 2026 00:00:00 GMT"))

    def test_no_ratchet(self):
        d = tempfile.TemporaryDirectory()
        try:
            conn = store.connect(Path(d.name) / "t.db")
            sid = store.insert_sweep(conn, "full", "2026-12-13T15:30:00Z", "2026-12-13", 1, 0)
            q = Query("BTC:news", "BTC", "news", "t"); store.insert_queries(conn, sid, [q])
            def add(url, date):
                store.insert_call(conn, sid, "exa", q, "2026-12-13T15:30:00Z", 1, 1,
                                  store.CallResult("ok", 200, 1, [store.Hit(1, url, "t", date, "s")], 1, None, None, 0, None, None), None)
            add("https://a.com/1", "2026-12-11T20:00:00Z")   # T-40h
            add("https://a.com/2", "2026-12-10T08:00:00Z")   # T-76h (judge T = 2026-12-13T12:00Z)
            ids = [r[0] for r in conn.execute("select id from items order by id")]
            out = {"items": [{"id": ids[0], "label": "material", "true_published": None, "event": "new:1", "note": ""}],
                   "new_events": [{"key": "new:1", "headline": "h", "event_time": "2026-12-13T12:00:00Z", "time_precision": "hour", "magnitude": 5}]}
            judge.apply(conn, "BTC", out, "2026-12-13", NOW)
            self.assertEqual(conn.execute("select event_time from events").fetchone()[0], "2026-12-11T20:00:00Z")
            eid = conn.execute("select id from events").fetchone()[0]
            judge.apply(conn, "BTC", {"items": [{"id": ids[1], "label": "material", "true_published": None, "event": eid, "note": ""}],
                                      "new_events": []}, "2026-12-14", NOW)
            ev = conn.execute("select event_time, judge_event_time from events").fetchone()
            self.assertEqual(tuple(ev), ("2026-12-11T20:00:00Z", "2026-12-13T12:00:00Z"))
            conn.close()
        finally:
            d.cleanup()


# I8: dated-hit share; stale/misdated over dated hits
class DatedTest(unittest.TestCase):
    def test_dated_share(self):
        d = tempfile.TemporaryDirectory()
        try:
            conn = store.connect(Path(d.name) / "t.db")
            fixture_db.build(conn)
            p = metrics.precision(conn, "2026-12-11")
            self.assertEqual(p["A"]["dated"], 0.2)           # only u5 carries a provider date
            self.assertEqual(p["A"]["misdated"], 1.0)        # 1 of 1 dated hits
            self.assertIsNone(p["B"]["misdated"])            # B has no dated hits on 12-11
            self.assertIn("dated hits", report.final(conn, root=d.name))
            conn.close()
        finally:
            d.cleanup()


# I9: judge unit timeout and report survives a judge timeout
class UnitTest(unittest.TestCase):
    def test_judge_unit(self):
        u = timers.units(Path("/srv/se"), "/usr/bin/python3")["seval-judge.service"]
        self.assertIn("TimeoutStartSec=5h", u)
        self.assertRegex(u, r"\nExecStopPost=/bin/sh -c '.*-m seval report")
        self.assertNotIn("seval judge; ", u)
