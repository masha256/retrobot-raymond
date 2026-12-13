import json, tempfile, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from seval import judge, store
from seval.queries import Query

NOW = datetime(2026, 12, 12, 16, 30, tzinfo=timezone.utc)  # 08:30 PT
DAY = "2026-12-12"


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def res(hits):
    return store.CallResult("ok", 200, len(hits), hits, 5, None, None, 0.0, None, None)


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)
        self.conn = store.connect(self.root / "data/seval.db")
        self.sid = store.insert_sweep(self.conn, "full", iso(NOW - timedelta(hours=1)), DAY, 1, 0)

    def tearDown(self):
        self.conn.close()
        self.d.cleanup()

    def add(self, symbol, urls, started=None, arm="exa", dates=None):
        q = Query(f"{symbol}:news", symbol, "news", "t")
        store.insert_queries(self.conn, self.sid, [q])
        dates = dates or [None] * len(urls)
        hits = [store.Hit(i + 1, u, f"title {u}", dates[i], f"snippet {u}") for i, u in enumerate(urls)]
        store.insert_call(self.conn, self.sid, arm, q, started or iso(NOW - timedelta(hours=1)), 10, 1, res(hits), None)

    def ids(self, symbol=None):
        q = "select id from items" + (" where symbol=?" if symbol else "") + " order by id"
        return [r[0] for r in self.conn.execute(q, (symbol,) if symbol else ())]


def good_output(ids, new_event=True):
    items = []
    for i, x in enumerate(ids):
        items.append({"id": x, "label": "material" if i == 0 else "relevant", "true_published": "2026-12-11T10:00Z",
                      "event": "new:1" if (i == 0 and new_event) else "none", "note": "n"})
    out = {"items": items, "new_events": []}
    if new_event:
        out["new_events"] = [{"key": "new:1", "headline": "Big thing", "event_time": "2026-12-11T12:00:00Z",
                              "time_precision": "hour", "magnitude": 5}]
    return out


def fence(d):
    return "Here you go:\n```json\n" + json.dumps(d) + "\n```\n"


class PromptTest(Base):
    def test_build_prompt(self):
        self.add("BTC", ["https://a.com/1", "https://b.com/2"])
        self.conn.execute("insert into events(symbol, headline, event_time, time_precision, magnitude, created_day) values('BTC','Old event','2026-12-10T00:00:00Z','day',4,'2026-12-10')")
        items = judge.load_items(self.conn, "BTC", NOW)
        events = judge.load_events(self.conn, "BTC", NOW)
        p = judge.build_prompt("BTC", {"symbol": "BTC", "name": "Bitcoin (BTC)", "class": "crypto"}, NOW, events, items)
        rubric = (Path(judge.__file__).parent / "rubric.md").read_text()
        self.assertIn(rubric.strip()[:200], p)
        self.assertIn("Bitcoin (BTC)", p)
        for it in items:
            self.assertIn(f'"id": {it["id"]}', p)
            self.assertIn(it["url"], p)
        self.assertIn("Old event", p)
        self.assertIn('"new_events"', p)
        self.assertEqual(items[0]["arms"], ["exa"])
        self.assertEqual(items[0]["snippet"], "snippet https://a.com/1")


class ValidateTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(judge.validate(good_output([1, 2]), {1, 2}, set()), [])

    def test_errors(self):
        def errs(mut, ids={1, 2}, ev=set()):
            o = good_output([1, 2]); mut(o)
            return judge.validate(o, ids, ev)
        e = errs(lambda o: o["items"].pop(1)); self.assertTrue(any("2" in x and "missing" in x for x in e), e)
        e = errs(lambda o: o["items"].append(dict(o["items"][0]))); self.assertTrue(any("duplicate" in x for x in e), e)
        e = errs(lambda o: o["items"].append({**o["items"][1], "id": 9})); self.assertTrue(any("unknown" in x and "9" in x for x in e), e)
        e = errs(lambda o: o["items"][0].update(label="great")); self.assertTrue(any("label" in x for x in e), e)
        e = errs(lambda o: o["items"][1].update(event="new:2")); self.assertTrue(any("new:2" in x for x in e), e)
        e = errs(lambda o: o["items"][1].update(event=99)); self.assertTrue(any("99" in x for x in e), e)
        self.assertEqual(errs(lambda o: o["items"][1].update(event=99), ev={99}), [])
        self.assertEqual(errs(lambda o: o["items"][1].update(event="99"), ev={99}), [])
        e = errs(lambda o: o["new_events"][0].update(magnitude=11)); self.assertTrue(any("magnitude" in x for x in e), e)
        e = errs(lambda o: o["items"][0].update(true_published="last week")); self.assertTrue(any("true_published" in x for x in e), e)
        self.assertEqual(errs(lambda o: o["items"][0].update(true_published=None)), [])
        self.assertEqual(errs(lambda o: o["items"][0].update(true_published="2026-12-01")), [])
        e = errs(lambda o: o["new_events"][0].update(time_precision="week")); self.assertTrue(any("time_precision" in x for x in e), e)
        e = errs(lambda o: o["new_events"][0].update(event_time="soon")); self.assertTrue(any("event_time" in x for x in e), e)
        self.assertTrue(judge.validate({"items": "x"}, {1}, set()))
        self.assertTrue(judge.validate(None, {1}, set()))

    def test_extract_json(self):
        self.assertEqual(judge.extract_json(fence({"a": 1})), {"a": 1})
        self.assertEqual(judge.extract_json('blah {"a": {"b": 2}} tail'), {"a": {"b": 2}})
        self.assertIsNone(judge.extract_json("no json here"))


class RunTest(Base):
    def fake(self, *outputs):
        prompts = []
        it = iter(outputs)

        def call(prompt):
            prompts.append(prompt)
            o = next(it)
            return (o if isinstance(o, str) else fence(o)), 1000, 200
        call.prompts = prompts
        return call

    def test_valid(self):
        self.add("BTC", ["https://a.com/1", "https://b.com/2"])
        ids = self.ids()
        call = self.fake(good_output(ids))
        rc = judge.run(DAY, now=NOW, model_call=call, conn=self.conn, root=self.root)
        self.assertEqual(rc, 0)
        rows = self.conn.execute("select label, event_id, judged_at, true_published from items order by id").fetchall()
        self.assertEqual(rows[0]["label"], "material")
        self.assertIsNotNone(rows[0]["event_id"])
        self.assertIsNone(rows[1]["event_id"])
        self.assertTrue(all(r["judged_at"] for r in rows))
        self.assertEqual(rows[0]["true_published"], "2026-12-11T10:00Z")
        ev = self.conn.execute("select * from events").fetchone()
        self.assertEqual((ev["symbol"], ev["headline"], ev["magnitude"], ev["created_day"]), ("BTC", "Big thing", 5, DAY))
        jr = self.conn.execute("select * from judge_runs").fetchone()
        self.assertEqual((jr["status"], jr["n_items"], jr["input_tokens"], jr["output_tokens"], jr["symbol"]), ("ok", 2, 1000, 200, "BTC"))
        self.assertTrue((self.root / f"spot-check/{DAY}.md").exists())

    def test_retry_then_ok(self):
        self.add("BTC", ["https://a.com/1", "https://b.com/2"])
        ids = self.ids()
        bad = good_output(ids); bad["items"].pop(1)
        call = self.fake(bad, good_output(ids))
        self.assertEqual(judge.run(DAY, now=NOW, model_call=call, conn=self.conn, root=self.root), 0)
        self.assertEqual(len(call.prompts), 2)
        self.assertIn(f"missing id {ids[1]}", call.prompts[1])
        jr = self.conn.execute("select * from judge_runs").fetchone()
        self.assertEqual((jr["status"], jr["input_tokens"]), ("ok", 2000))

    def test_invalid_twice(self):
        self.add("BTC", ["https://a.com/1"])
        call = self.fake("no json at all", '{"items": []}')
        self.assertEqual(judge.run(DAY, now=NOW, model_call=call, conn=self.conn, root=self.root), 1)
        self.assertEqual(self.conn.execute("select status from judge_runs").fetchone()[0], "invalid")
        self.assertEqual(self.conn.execute("select count(*) from items where judged_at is null").fetchone()[0], 1)

    def test_model_error_other_symbols_continue(self):
        self.add("BTC", ["https://a.com/1"])
        self.add("ETH", ["https://e.com/1"])
        eth_ids = self.ids("ETH")

        def call(prompt):
            if "Bitcoin" in prompt or "BTC" in prompt.split("\n")[0]:
                raise judge.JudgeError("HTTP 529 overloaded")
            return fence(good_output(eth_ids, new_event=False)), 10, 5
        self.assertEqual(judge.run(DAY, now=NOW, model_call=call, conn=self.conn, root=self.root), 1)
        st = dict(self.conn.execute("select symbol, status from judge_runs").fetchall())
        self.assertEqual(st, {"BTC": "error", "ETH": "ok"})

    def test_batches_of_80(self):
        self.add("BTC", [f"https://a.com/{i}" for i in range(85)])
        sizes = []

        def call(prompt):
            blk = prompt.split("ITEMS:\n", 1)[1]
            items = json.loads(blk.split("\n\n", 1)[0])
            sizes.append(len(items))
            return fence(good_output([i["id"] for i in items], new_event=False)), 1, 1
        judge.run(DAY, now=NOW, model_call=call, conn=self.conn, root=self.root)
        self.assertEqual(sizes, [80, 5])
        self.assertEqual(self.conn.execute("select count(*) from judge_runs").fetchone()[0], 2)

    def test_old_items_skipped(self):
        self.add("BTC", ["https://old.com/1"], started=iso(NOW - timedelta(days=8)))
        call = self.fake()
        self.assertEqual(judge.run(DAY, now=NOW, model_call=call, conn=self.conn, root=self.root), 0)
        self.assertEqual(call.prompts, [])

    def test_event_time_lowering(self):
        self.add("BTC", ["https://a.com/1", "https://b.com/2"], dates=["2026-12-11T09:00:00Z", "2026-12-11"])
        ids = self.ids()
        out = good_output(ids)
        out["items"][1]["event"] = "new:1"
        judge.run(DAY, now=NOW, model_call=self.fake(out), conn=self.conn, root=self.root)
        ev = self.conn.execute("select event_time, time_precision from events").fetchone()
        # date-only "2026-12-11" (00:00Z) is not a timestamp and must not lower the time
        self.assertEqual((ev["event_time"], ev["time_precision"]), ("2026-12-11T09:00:00Z", "minute"))

    def test_event_time_not_lowered_beyond_48h(self):
        self.add("BTC", ["https://a.com/1"], dates=["2026-12-08T09:00:00Z"])
        judge.run(DAY, now=NOW, model_call=self.fake(good_output(self.ids())), conn=self.conn, root=self.root)
        ev = self.conn.execute("select event_time, time_precision from events").fetchone()
        self.assertEqual((ev["event_time"], ev["time_precision"]), ("2026-12-11T12:00:00Z", "hour"))


class SpotCheckTest(Base):
    def test_sample(self):
        self.add("BTC", [f"https://a.com/{i}" for i in range(30)])
        ids = self.ids()
        for i, x in enumerate(ids):
            self.conn.execute("update items set judged_at=?, label=? where id=?",
                              (iso(NOW), "material" if i < 12 else "relevant", x))
        p = judge.write_spot_check(self.conn, DAY, root=self.root)
        lines = [l for l in p.read_text().splitlines() if l.startswith("- [ ]")]
        self.assertEqual(len(lines), 25)
        self.assertEqual(sum(" material " in l for l in lines), 10)
        first = p.read_text()
        p2 = judge.write_spot_check(self.conn, DAY, root=self.root)
        self.assertEqual(first, p2.read_text())


class RequestTest(unittest.TestCase):
    def test_judge_request_thinking_disabled(self):
        from seval import anthropic_client as ac
        ac._VERSION = "2.1.238"
        try:
            r = judge.judge_request("sk-ant-oat-X", "PROMPT")
        finally:
            ac._VERSION = None
        b = json.loads(r.body)
        self.assertEqual(b["model"], "claude-sonnet-5")
        self.assertEqual(b["max_tokens"], 16000)
        self.assertEqual(b["thinking"], {"type": "disabled"})
        self.assertEqual(b["system"][0]["text"], ac.IDENTITY)
        self.assertEqual(b["messages"], [{"role": "user", "content": "PROMPT"}])


class Day1FixTest(RunTest):
    """Day 1 (2026-12-13): 5 of 100 batches invalid -> 331 items unjudged."""

    def test_month_only_true_published_normalised(self):
        self.add("BTC", ["https://a.com/1", "https://b.com/2"])
        ids = self.ids()
        out = good_output(ids); out["items"][0]["true_published"] = "2025-07"; out["items"][1]["true_published"] = "2024"
        self.assertEqual(judge.run(DAY, now=NOW, model_call=self.fake(out), conn=self.conn, root=self.root), 0)
        tps = [r[0] for r in self.conn.execute("select true_published from items order by id")]
        self.assertEqual(tps, ["2025-07-01", "2024-01-01"])

    def _poison_call(self, poison, sizes):
        def call(prompt):
            blk = prompt.split("ITEMS:\n", 1)[1]
            items = json.loads(blk.split("\n\n", 1)[0])
            sizes.append(len(items))
            got = [i["id"] for i in items]
            if poison in got:
                return "sorry, no json", 10, 10
            return fence(good_output(got, new_event=False)), 10, 10
        return call

    def test_failed_batch_is_split_until_bad_items_isolated(self):
        self.add("BTC", [f"https://a.com/{i}" for i in range(80)])
        ids = self.ids()
        sizes = []
        rc = judge.run(DAY, now=NOW, model_call=self._poison_call(ids[37], sizes), conn=self.conn, root=self.root)
        self.assertEqual(rc, 1)  # the leaf holding the poisoned item is still invalid
        unjudged = [r[0] for r in self.conn.execute("select id from items where judged_at is null")]
        self.assertIn(ids[37], unjudged)
        self.assertLessEqual(len(unjudged), judge.MIN_SPLIT)
        st = [r[0] for r in self.conn.execute("select status from judge_runs order by id")]
        self.assertEqual(st[0], "split")
        self.assertEqual(st.count("invalid"), 1)
        self.assertEqual(sizes[:2], [80, 80])  # first batch is tried twice before splitting

    def test_split_all_ok_returns_zero(self):
        self.add("BTC", [f"https://a.com/{i}" for i in range(40)])
        ids = self.ids()
        calls = {"n": 0}

        def call(prompt):
            calls["n"] += 1
            items = json.loads(prompt.split("ITEMS:\n", 1)[1].split("\n\n", 1)[0])
            if len(items) == 40:
                return "truncated {", 10, 10
            return fence(good_output([i["id"] for i in items], new_event=False)), 10, 10
        self.assertEqual(judge.run(DAY, now=NOW, model_call=call, conn=self.conn, root=self.root), 0)
        self.assertEqual(self.conn.execute("select count(*) from items where judged_at is null").fetchone()[0], 0)

    def test_invalid_reply_saved(self):
        self.add("BTC", ["https://a.com/1"])
        judge.run(DAY, now=NOW, model_call=self.fake("no json at all", "still none"), conn=self.conn, root=self.root)
        saved = list((self.root / "data/judge-invalid").glob("*.txt"))
        self.assertEqual(len(saved), 1)
        self.assertIn("still none", saved[0].read_text())
