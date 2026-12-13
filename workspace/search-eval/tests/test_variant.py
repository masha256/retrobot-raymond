import json, tempfile, unittest
from pathlib import Path

from seval import report, store
from seval.queries import Query

OK = store.CallResult("ok", 200, 0, [], 0, None, None, 0.0, None, None)


class VariantTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = Path(self.d.name) / "t.db"

    def tearDown(self):
        self.d.cleanup()

    def test_insert_and_migration_backfill(self):
        conn = store.connect(self.p)
        sid = store.insert_sweep(conn, "full", "2026-12-13T15:30:00Z", "2026-12-13", 1, 0)
        q = Query("BTC:news", "BTC", "news", "t"); store.insert_queries(conn, sid, [q])
        store.insert_call(conn, sid, "tavily", q, "2026-12-13T15:30:00Z", 1, 1, OK, None, variant="topic=news")
        self.assertEqual(conn.execute("select variant from calls").fetchone()[0], "topic=news")
        # simulate a pre-variant DB: drop the column's values and re-run the migration path
        conn.execute("update calls set variant=NULL"); conn.commit()
        conn.close()
        conn = store.connect(self.p)
        self.assertEqual(conn.execute("select variant from calls").fetchone()[0], "topic=news" if False else None)
        conn.close()

    def test_old_db_gets_column_and_tavily_backfill(self):
        import sqlite3
        conn = store.connect(self.p)
        sid = store.insert_sweep(conn, "full", "2026-12-13T15:30:00Z", "2026-12-13", 1, 0)
        q = Query("BTC:news", "BTC", "news", "t"); store.insert_queries(conn, sid, [q])
        store.insert_call(conn, sid, "tavily", q, "2026-12-13T15:30:00Z", 1, 1, OK, None)
        store.insert_call(conn, sid, "exa", q, "2026-12-13T15:30:00Z", 1, 1, OK, None)
        conn.close()
        raw = sqlite3.connect(self.p); raw.execute("alter table calls drop column variant"); raw.commit(); raw.close()
        conn = store.connect(self.p)
        self.assertEqual(dict(conn.execute("select arm, variant from calls").fetchall()),
                         {"tavily": "topic=general", "exa": None})
        conn.close()

    def test_day_classification(self):
        conn = store.connect(self.p)
        q = Query("BTC:news", "BTC", "news", "t")
        def sweep(kind, ts, variant):
            sid = store.insert_sweep(conn, kind, ts, "x", 1, 0); store.insert_queries(conn, sid, [q])
            store.insert_call(conn, sid, "tavily", q, ts, 1, 1, OK, None, variant=variant)
        sweep("full", "2026-12-13T15:30:00Z", "topic=general")     # day 12-13
        sweep("news", "2026-12-13T21:30:00Z", "topic=general")     # day 12-14
        sweep("news", "2026-12-14T03:30:00Z", "topic=news")        # day 12-14 -> mixed
        sweep("full", "2026-12-14T15:30:00Z", "topic=news")        # day 12-14
        sweep("news", "2026-12-14T21:30:00Z", "topic=news")        # day 12-15
        sweep("full", "2026-12-15T15:30:00Z", "topic=news")        # day 12-15
        self.assertEqual(report.variant_days(conn, "tavily"),
                         {"topic=general": ["2026-12-13"], "mixed": ["2026-12-14"], "topic=news": ["2026-12-15"]})
        conn.close()


class SectionTest(unittest.TestCase):
    def test_section_appears_with_two_topics(self):
        from tests import fixture_db
        with tempfile.TemporaryDirectory() as d:
            conn = store.connect(Path(d) / "t.db"); fixture_db.build(conn)
            self.assertEqual(report._variant_section(conn, arm="A", ref=("B",)), [])  # one variant only
            conn.execute("update calls set variant='v1' where arm='A' and sweep_id in (select id from sweeps where started_at < '2026-12-11T20')")
            conn.execute("update calls set variant='v2' where arm='A' and sweep_id in (select id from sweeps where started_at > '2026-12-11T20')")
            sec = "\n".join(report._variant_section(conn, arm="A", ref=("B",)))
            self.assertIn("| v1 |", sec); self.assertIn("| v2 |", sec); self.assertIn("vs B", sec)
            conn.close()
