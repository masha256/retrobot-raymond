import gzip, io, json, tempfile, unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

from seval import anthropic_client, sweep
from tests.fakes import ENV, FakeSend

NOW = datetime.fromisoformat("2026-12-11T15:30:00+00:00")
ARMS6 = ["parallel_fast", "parallel_advanced", "exa", "tavily", "brave", "anthropic"]


class SweepTest(unittest.TestCase):
    def setUp(self):
        anthropic_client._VERSION = "2.1.238"
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)
        self.set_start("2026-12-11")

    def tearDown(self):
        anthropic_client._VERSION = None
        self.d.cleanup()

    def set_start(self, sd):
        (self.root / "config.json").write_text(json.dumps({"start_date": sd, "days": 7, "arms": ARMS6}))

    def run_(self, **kw):
        kw.setdefault("now", NOW)
        kw.setdefault("env", ENV)
        kw.setdefault("root", self.root)
        kw.setdefault("sleep", lambda s: None)
        out = io.StringIO()
        with redirect_stdout(out):
            rc = sweep.run(kw.pop("kind", "news"), **kw)
        return rc, out.getvalue()

    def db(self):
        from seval import store
        return store.connect(self.root / "data/seval.db")

    def test_storage_and_no_secret_leak(self):
        send = FakeSend()
        rc, _ = self.run_(limit=2, send=send)
        self.assertEqual(rc, 0)
        c = self.db()
        self.assertEqual(c.execute("select count(*) from calls").fetchone()[0], 12)
        self.assertEqual(c.execute("select count(*) from calls where status='ok'").fetchone()[0], 12)
        self.assertIsNotNone(c.execute("select ended_at from sweeps").fetchone()[0])
        self.assertEqual(c.execute("select pt_date, kind, n_queries from sweeps").fetchone()[:], ("2026-12-11", "news", 2))
        paths = [r[0] for r in c.execute("select raw_path from calls")]
        blobs = []
        for p in paths:
            raw = gzip.decompress((self.root / p).read_bytes())
            d = json.loads(raw)
            self.assertEqual(set(d), {"status", "headers", "body"})
            blobs.append(raw.decode())
        self.assertTrue(all(p.startswith("data/raw/2026-12-11/") for p in paths))
        dump = "\n".join(c.iterdump()) + "\n".join(blobs)
        for v in ENV.values():
            self.assertNotIn(v, dump)
        self.assertGreater(c.execute("select count(*) from items").fetchone()[0], 0)

    def test_auth_cutoff(self):
        send = FakeSend({"api.search.brave.com": lambda r: (401, b"bad key", {}, None)})
        rc, _ = self.run_(limit=10, send=send)
        self.assertEqual(rc, 0)
        c = self.db()
        st = dict(c.execute("select status, count(*) from calls where arm='brave' group by status").fetchall())
        self.assertEqual(st, {"auth": 3, "skipped_auth": 7})
        self.assertEqual(send.calls["api.search.brave.com"], 3)
        self.assertEqual(c.execute("select count(*) from calls where arm='exa' and status='ok'").fetchone()[0], 10)

    def test_auth_then_recovers_no_cutoff(self):
        n = {"i": 0}

        def flaky(req):
            n["i"] += 1
            from tests.fakes import fixture_bytes
            if n["i"] <= 2:
                return 401, b"no", {}, None
            st, b, h = fixture_bytes("brave")
            return st, b, h, None
        rc, _ = self.run_(limit=6, send=FakeSend({"api.search.brave.com": flaky}))
        st = dict(self.db().execute("select status, count(*) from calls where arm='brave' group by status").fetchall())
        self.assertEqual(st, {"auth": 2, "ok": 4})

    def test_all_fail(self):
        bad = lambda r: (500, b"down", {}, None)
        send = FakeSend({h: bad for h in ("api.parallel.ai", "api.exa.ai", "api.tavily.com", "api.search.brave.com", "api.anthropic.com")})
        rc, _ = self.run_(limit=2, send=send)
        self.assertEqual(rc, 1)

    def test_one_arm_fails(self):
        rc, _ = self.run_(limit=2, send=FakeSend({"api.exa.ai": lambda r: (500, b"down", {}, None)}))
        self.assertEqual(rc, 0)

    def test_window(self):
        self.set_start(None)
        send = FakeSend()
        rc, out = self.run_(send=send)
        self.assertEqual(rc, 0)
        self.assertIn("OUTSIDE_WINDOW", out)
        self.assertEqual(send.calls, {})
        self.assertFalse((self.root / "data/seval.db").exists())
        rc, out = self.run_(send=send, limit=1, ignore_window=True)
        self.assertEqual(sum(send.calls.values()), 6)

    def test_limit_and_arms(self):
        send = FakeSend()
        self.run_(limit=3, send=send, arms=["exa", "brave"])
        self.assertEqual(send.calls, {"api.exa.ai": 3, "api.search.brave.com": 3})

    def test_dry_run(self):
        self.set_start(None)  # dry-run ignores the window
        send = FakeSend()
        rc, out = self.run_(kind="full", dry_run=True, send=send)
        self.assertEqual(rc, 0)
        self.assertEqual(send.calls, {})
        self.assertFalse((self.root / "data/seval.db").exists())
        self.assertIn("queries: 151", out)
        est = 151 * (0.001 + 0.005 + 0.007 + 0.016 + 0.005)
        self.assertIn(f"est_cost: ${est:.2f}", out)
