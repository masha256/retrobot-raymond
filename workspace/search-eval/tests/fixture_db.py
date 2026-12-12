"""Hand-built DB shared by test_metrics and test_report. Expected values are derived in test_metrics.

Sweeps (sweep_day): S1 full 2026-12-11T15:30Z (12-11), S2 news 2026-12-11T21:30Z = 13:30 PT (12-12),
S3 full 2026-12-12T15:30Z (12-12).
Events: E1 BTC mag5 10:00Z hour (u1); E2 ETH mag4 12:00Z minute (u2); E3 SOL mag2 (u3); E4 DOGE mag6 day 00:00Z (u4);
E5 HYPE mag5 2026-12-11T20:00Z hour (u8).
"""
from seval import store
from seval.queries import Query

S1, S2, S3 = "2026-12-11T15:30:00Z", "2026-12-11T21:30:00Z", "2026-12-12T15:30:00Z"
U = {f"u{i}": f"https://site{i}.com/u{i}" for i in range(1, 9)}


def _res(urls, status="ok", lat_chars=0, cost=0.001, http=200, tin=None, tout=None, dates=None):
    dates = dates or {}
    hits = [store.Hit(i + 1, U[u], f"title {u}", dates.get(u), "s") for i, u in enumerate(urls)]
    return store.CallResult(status, http, len(hits), hits, lat_chars, tin, tout, cost, None, None)


def build(conn):
    sweeps = {}
    for name, kind, ts, day in (("S1", "full", S1, "2026-12-11"), ("S2", "news", S2, "2026-12-11"), ("S3", "full", S3, "2026-12-12")):
        sweeps[name] = store.insert_sweep(conn, kind, ts, day, 0, 0)
        store.finish_sweep(conn, sweeps[name], ts.replace(":30:00", ":45:00"))

    def call(sw, arm, qid, urls, lat=100, chars=1000, status="ok", http=200, attempts=1, cost=0.001, dates=None, tin=None, tout=None):
        sym, tpl = qid.split(":")
        q = Query(qid, sym, tpl, qid)
        store.insert_queries(conn, sweeps[sw], [q])
        store.insert_call(conn, sweeps[sw], arm, q, {"S1": S1, "S2": S2, "S3": S3}[sw], lat, attempts,
                          _res(urls, status=status, lat_chars=chars, cost=cost, http=http, dates=dates, tin=tin, tout=tout), None)

    # S1 (day 12-11)
    for (qid, u), lat, ch in zip((("BTC:news", "u1"), ("ETH:news", "u2"), ("SOL:news", "u3"), ("DOGE:news", "u4"), ("BTC:ann", "u5")),
                                 (100, 200, 300, 400, 1000), (1000, 2000, 3000, 4000, 5000)):
        call("S1", "A", qid, [u], lat=lat, chars=ch, dates={"u5": "2026-12-10"})
    call("S1", "B", "SOL:news", ["u3"], cost=0.005)
    call("S1", "B", "BTC:news", ["u6"], cost=0.005)
    call("S1", "B", "ETH:news", [], status="rate_limited", http=429, attempts=2, lat=50, cost=0.005)
    # S2 (news, day 12-12)
    call("S2", "A", "BTC:news", ["u1"])
    call("S2", "B", "BTC:news", ["u1"], cost=0.005)
    call("S2", "B", "ETH:news", ["u7"], cost=0.005, dates={"u7": "2026-12-11T20:00:00Z"})
    call("S2", "B", "HYPE:news", ["u8"], cost=0.005)
    # S3 (full, day 12-12)
    call("S3", "A", "BTC:news", ["u1"])
    call("S3", "A", "HYPE:news", ["u8"])
    call("S3", "B", "ETH:news", ["u2"], cost=0.005)

    ev = {}
    for key, sym, head, t, prec, mag in (("E1", "BTC", "e1", "2026-12-11T10:00:00Z", "hour", 5),
                                          ("E2", "ETH", "e2", "2026-12-11T12:00:00Z", "minute", 4),
                                          ("E3", "SOL", "e3", "2026-12-10T00:00:00Z", "day", 2),
                                          ("E4", "DOGE", "e4", "2026-12-11T00:00:00Z", "day", 6),
                                          ("E5", "HYPE", "e5", "2026-12-11T20:00:00Z", "hour", 5)):
        ev[key] = conn.execute("INSERT INTO events(symbol, headline, event_time, time_precision, magnitude, created_day)"
                               " VALUES(?,?,?,?,?,?)", (sym, head, t, prec, mag, "2026-12-12")).lastrowid
    labels = {  # (url key, symbol): (label, true_published, event)
        ("u1", "BTC"): ("material", "2026-12-11", "E1"), ("u2", "ETH"): ("material", "2026-12-11", "E2"),
        ("u3", "SOL"): ("relevant", "2026-12-10", "E3"), ("u4", "DOGE"): ("material", "2026-12-11", "E4"),
        ("u5", "BTC"): ("relevant", "2026-12-05", None), ("u6", "BTC"): ("seo_filler", None, None),
        ("u7", "ETH"): ("relevant", "2026-11-01", None), ("u8", "HYPE"): ("material", "2026-12-11T19:00Z", "E5"),
    }
    for (u, sym), (label, tp, e) in labels.items():
        conn.execute("UPDATE items SET judged_at=?, label=?, true_published=?, event_id=? WHERE canon_url=? AND symbol=?",
                     ("2026-12-12T16:30:00Z", label, tp, ev[e] if e else None, U[u], sym))
    conn.execute("INSERT INTO judge_runs(day, symbol, started_at, model, n_items, input_tokens, output_tokens, status)"
                 " VALUES('2026-12-12','BTC','2026-12-12T16:30:00Z','m',3,5000,700,'ok')")
    conn.execute("INSERT INTO judge_runs(day, symbol, started_at, model, n_items, input_tokens, output_tokens, status)"
                 " VALUES('2026-12-12','ETH','2026-12-12T16:31:00Z','m',2,3000,300,'invalid')")
    conn.commit()
    return sweeps, ev
