"""Scorecard metrics (spec 9). Pure SQL + Python over the store."""
import math
import re
import statistics
from datetime import datetime, timedelta, timezone

from . import config

MATERIAL_MIN = 3
OK = ("ok", "no_results")
PLUTO_SEARCHES_PER_DAY = 200
METERED_SEARCH = 0.01
HAIKU_IN, HAIKU_OUT = 1.0 / 1e6, 5.0 / 1e6


def _ts(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def pct(values, p):
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    return v[max(0, math.ceil(p * len(v)) - 1)]


def sweep_day(kind: str, started_at: str) -> str:
    """Day unit: a full sweep belongs to its PT date; a news sweep at/after 07:30 PT belongs to the next day."""
    t = _ts(started_at).astimezone(config.PT)
    if kind == "full" or (t.hour, t.minute) < (7, 30):
        return t.date().isoformat()
    return (t.date() + timedelta(days=1)).isoformat()


def day_bounds(day: str) -> tuple[str, str]:
    d = datetime.fromisoformat(day).date()
    end = datetime.combine(d, config.FULL_TIME, tzinfo=config.PT)
    return config.iso(end - timedelta(days=1)), config.iso(end)


def _sweeps(conn):
    return {r["id"]: {"kind": r["kind"], "started": r["started_at"], "day": sweep_day(r["kind"], r["started_at"])}
            for r in conn.execute("SELECT id, kind, started_at FROM sweeps")}


def _hits(conn):
    """Denormalised hits with sweep, query and judged item fields."""
    sw = _sweeps(conn)
    rows = conn.execute(
        "SELECT h.id hid, h.canon_url, h.provider_ts, c.id cid, c.arm, c.sweep_id, c.started_at call_started,"
        " q.symbol, q.template, i.label, i.true_published, i.event_id, i.judged_at,"
        " e.magnitude, e.event_time, e.time_precision"
        " FROM hits h JOIN calls c ON c.id=h.call_id"
        " JOIN queries q ON q.sweep_id=c.sweep_id AND q.id=c.query_id"
        " LEFT JOIN items i ON i.canon_url=h.canon_url AND i.symbol=q.symbol"
        " LEFT JOIN events e ON e.id=i.event_id").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        s = sw[d["sweep_id"]]
        d.update(kind=s["kind"], sweep_started=s["started"], day=s["day"])
        out.append(d)
    return out, sw


def _arms(conn):
    return [r[0] for r in conn.execute("SELECT DISTINCT arm FROM calls ORDER BY arm")]


def _first_seen_day(hits):
    """(canon_url, symbol) -> day of the earliest sweep any arm returned it in."""
    first = {}
    for h in hits:
        k = (h["canon_url"], h["symbol"])
        if k not in first or h["sweep_started"] < first[k][0]:
            first[k] = (h["sweep_started"], h["day"])
    return {k: v[1] for k, v in first.items()}


def _ratio(a, b):
    return (a / b) if b else None


def recall(conn, day=None):
    """Spec 9.1: day D's ground truth is the material events with at least one item first seen in D's sweeps
    (an event can be ground truth on several days). recall_full only counts days that have a full sweep."""
    hits, sw = _hits(conn)
    fsd = _first_seen_day(hits)
    ev_days: dict[int, set] = {}
    for h in hits:
        if h["event_id"] is not None and (h["magnitude"] or 0) >= MATERIAL_MIN:
            ev_days.setdefault(h["event_id"], set()).add(fsd[(h["canon_url"], h["symbol"])])
    all_days = sorted({d for ds in ev_days.values() for d in ds})
    days = [day] if day else all_days
    full_days = {s["day"] for s in sw.values() if s["kind"] == "full"}
    templates = sorted({h["template"] for h in hits})
    out = {}
    for arm in _arms(conn):
        tot = {"events": 0, "events_any": 0, "found_full": 0, "found_any": 0, "tpl": {t: 0 for t in templates}}
        for d in days:
            evs = {e for e, ds in ev_days.items() if d in ds}
            mine = [h for h in hits if h["arm"] == arm and h["day"] == d and h["event_id"] in evs]
            tot["events_any"] += len(evs)
            tot["found_any"] += len({h["event_id"] for h in mine})
            if d in full_days:
                tot["events"] += len(evs)
                tot["found_full"] += len({h["event_id"] for h in mine if h["kind"] == "full"})
                for t in templates:
                    tot["tpl"][t] += len({h["event_id"] for h in mine if h["kind"] == "full" and h["template"] == t})
        out[arm] = {"events": tot["events"], "events_any": tot["events_any"], "found_full": tot["found_full"],
                    "found_any": tot["found_any"],
                    "recall_full": _ratio(tot["found_full"], tot["events"]),
                    "recall_any": _ratio(tot["found_any"], tot["events_any"]),
                    "by_template": {t: _ratio(n, tot["events"]) for t, n in tot["tpl"].items()}}
    return out


def seeds(conn, seed_list=None):
    from .queries import load_seeds
    seed_list = seed_list if seed_list is not None else load_seeds()
    sw = _sweeps(conn)
    rows = conn.execute("SELECT h.url, h.title, c.arm, c.sweep_id, q.symbol FROM hits h JOIN calls c ON c.id=h.call_id"
                        " JOIN queries q ON q.sweep_id=c.sweep_id AND q.id=c.query_id").fetchall()
    arms = _arms(conn)
    out = {}
    for s in seed_list:
        rx = re.compile(s["must_match"])
        found = {a: set() for a in arms}
        for r in rows:
            if r["symbol"] == s["symbol"] and sw[r["sweep_id"]]["kind"] == "full" and rx.search(f"{r['url']} {r['title'] or ''}"):
                found[r["arm"]].add(sw[r["sweep_id"]]["day"])
        out[s["id"]] = {a: sorted(v) for a, v in found.items()}
    return out


def _hit_flags(h):
    call = _ts(h["call_started"])
    tp = _ts(h["true_published"]) if h["true_published"] else None
    pts = _ts(h["provider_ts"])
    misdated = bool(pts and tp and abs(pts - tp) > timedelta(days=2))
    stale_new = bool(pts and tp and abs(call - pts) <= timedelta(hours=72) and tp < call - timedelta(days=7))
    stale_cov = bool(h["template"] == "news" and tp and tp < call - timedelta(days=7))
    return misdated, stale_new, stale_cov


def precision(conn, day=None):
    """Precision over judged hits. Misdated and stale-as-new are rates over DATED judged hits (an arm that returns
    no dates cannot be caught misdating, so its share of dated hits is reported beside them)."""
    hits, _ = _hits(conn)
    out = {}
    for arm in _arms(conn):
        mine = [h for h in hits if h["arm"] == arm and (day is None or h["day"] == day)]
        judged = [h for h in mine if h["label"]]
        good = off = seo = mis = stale = news_n = news_stale = dated = 0
        for h in judged:
            m, s, sc = _hit_flags(h)
            dated += h["provider_ts"] is not None
            mis += m; stale += s
            if h["template"] == "news":
                news_n += 1; news_stale += sc
            off += h["label"] == "off_topic"
            seo += h["label"] == "seo_filler"
            good += h["label"] in ("material", "relevant") and not m and not s
        n = len(judged)
        out[arm] = {"hits": len(mine), "precision": _ratio(good, n), "off_topic": _ratio(off, n),
                    "seo_filler": _ratio(seo, n), "dated": _ratio(dated, n), "misdated": _ratio(mis, dated),
                    "stale_as_new": _ratio(stale, dated), "stale_coverage": _ratio(news_stale, news_n),
                    "unjudged": _ratio(len(mine) - n, len(mine))}
    return out


def liveness(conn, window_start=None):
    if window_start is None:
        w = config.window(config.load())
        window_start = config.iso(w[0]) if w else "0000"
    hits, sw = _hits(conn)
    starts = sorted(s["started"] for s in sw.values())
    evs = {r["id"]: dict(r) for r in conn.execute(
        "SELECT * FROM events WHERE magnitude>=? AND event_time>=?", (MATERIAL_MIN, window_start))}
    arms = _arms(conn)
    first = {}  # (arm, event) -> earliest sweep start
    for h in hits:
        if h["event_id"] in evs:
            k = (h["arm"], h["event_id"])
            if k not in first or h["sweep_started"] < first[k]:
                first[k] = h["sweep_started"]

    def summarise(ids, unit_h):
        res = {}
        for a in arms:
            lags, first_hits = [], 0
            for e in ids:
                et = evs[e]["event_time"]
                f = first.get((a, e))
                if f is None:
                    continue
                lags.append(max(0.0, (_ts(f) - _ts(et)).total_seconds() / 3600 / unit_h))
                nxt = next((s for s in starts if s >= et), None)
                first_hits += f == nxt
            n = len(ids)
            key = "h" if unit_h == 1 else "d"
            res[a] = {"n": n, f"median_{key}": pct(lags, 0.5), f"p75_{key}": pct(lags, 0.75),
                      "first_sweep_share": _ratio(first_hits, n), "never_share": _ratio(n - len(lags), n)}
        return res

    fine = [e for e, v in evs.items() if v["time_precision"] in ("minute", "hour")]
    coarse = [e for e, v in evs.items() if v["time_precision"] == "day"]
    out = summarise(fine, 1)
    out["_day_precision"] = summarise(coarse, 24)
    return out


def _calls(conn, day):
    sw = _sweeps(conn)
    return [dict(r) for r in conn.execute("SELECT * FROM calls") if day is None or sw[r["sweep_id"]]["day"] == day]


def volume(conn, day=None):
    calls = _calls(conn, day)
    out = {}
    for arm in sorted({c["arm"] for c in calls}):
        ok = [c for c in calls if c["arm"] == arm and c["status"] in OK]
        out[arm] = {"chars_per_call_p50": pct([c["text_chars"] for c in ok], 0.5),
                    "chars_per_call_p10": pct([c["text_chars"] for c in ok], 0.1),
                    "chars_per_hit_p50": pct([c["text_chars"] / c["n_hits"] for c in ok if c["n_hits"]], 0.5),
                    "tokens_per_call_p50": pct([c["input_tokens"] for c in ok if c["input_tokens"]], 0.5)}
    return out


def ops(conn, day=None):
    calls = _calls(conn, day)
    out = {}
    for arm in sorted({c["arm"] for c in calls}):
        mine = [c for c in calls if c["arm"] == arm]
        ok = [c for c in mine if c["status"] in OK]
        n = len(mine)
        cpq = statistics.fmean(c["cost_usd"] or 0 for c in mine) if mine else None
        tok = [c for c in mine if c["input_tokens"] is not None and c["status"] != "no_search"]
        metered = (statistics.fmean(METERED_SEARCH + c["input_tokens"] * HAIKU_IN + (c["output_tokens"] or 0) * HAIKU_OUT
                                    for c in tok) if tok else None)
        out[arm] = {"calls": n, "latency_p50": pct([c["latency_ms"] for c in ok], 0.5),
                    "latency_p95": pct([c["latency_ms"] for c in ok], 0.95),
                    "error_rate": _ratio(n - len(ok), n), "n_429": sum(c["http_status"] == 429 for c in mine),
                    "retries": sum((c["attempts"] or 0) > 1 for c in mine), "cost_usd": sum(c["cost_usd"] or 0 for c in mine),
                    "cost_per_query": cpq, "cost_per_pluto_day": cpq * PLUTO_SEARCHES_PER_DAY if cpq is not None else None,
                    "metered_equiv_per_query": metered,
                    "input_tokens": sum(c["input_tokens"] or 0 for c in mine),
                    "output_tokens": sum(c["output_tokens"] or 0 for c in mine)}
    return out


def judge_usage(conn, day=None):
    q = "SELECT COUNT(*) runs, COALESCE(SUM(input_tokens),0) i, COALESCE(SUM(output_tokens),0) o," \
        " COALESCE(SUM(status='invalid'),0) inv, COALESCE(SUM(status='error'),0) err FROM judge_runs"
    r = conn.execute(q + (" WHERE day=?" if day else ""), (day,) if day else ()).fetchone()
    return {"runs": r["runs"], "input_tokens": r["i"], "output_tokens": r["o"], "invalid": r["inv"], "error": r["err"]}
