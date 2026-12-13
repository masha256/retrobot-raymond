"""Daily judge: grades unjudged items per symbol on the subscription token (spec 8)."""
import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import anthropic_client as ac
from . import config, transport
from .queries import load_markets

MODEL = "claude-sonnet-5"
MAX_TOKENS = 16000
BATCH = 80
MIN_SPLIT = 10  # a batch that stays invalid after its retry is halved until it is this small
LOOKBACK_DAYS = 7
EVENT_DAYS = 14
LOWER_WINDOW_H = 48
LABELS = ("material", "relevant", "off_topic", "seo_filler")
PRECISIONS = ("minute", "hour", "day")
RUBRIC = (Path(__file__).parent / "rubric.md").read_text()

SYSTEM = """You grade web search results for a crypto and equity momentum tracker. For one asset you get a list of
items (search hits, deduplicated by URL) and the recent known events for that asset. For each item decide:

- label:
  - material: the item reports an event about this asset with magnitude >= 3 on the rubric.
  - relevant: about the asset, but below 3, or background.
  - off_topic: not about this asset.
  - seo_filler: a price-prediction, aggregator or auto-generated page with no new facts.
- true_published: when the item's content was actually first published, as "YYYY-MM-DD" or "YYYY-MM-DDTHH:MMZ"
  (UTC), or null if you cannot tell. Judge from the content, not from the provider's date, which may be wrong.
- event: the event the item reports. Use an existing event id when the item covers a known event, "new:<n>" for a
  new event you define in new_events, or "none" (always "none" for off_topic and seo_filler).
- note: at most 120 characters on why.

Group items that cover the same story under one event. For each new event give a short headline, event_time (the
earliest credible publication time of the story, ISO UTC), time_precision (minute, hour or day: how precisely you
know event_time) and magnitude (0-10) on the rubric. Score magnitude from the event's nature, not the price move;
when unsure between two levels choose the lower.

Answer with exactly one JSON object in a ```json fenced block and nothing else of substance."""

OUTPUT_SHAPE = """OUTPUT: one JSON object in a ```json fence:
{"items": [{"id": <item id>, "label": "material|relevant|off_topic|seo_filler",
            "true_published": "YYYY-MM-DD[THH:MMZ]" or null, "event": <existing event id> | "new:<n>" | "none",
            "note": "<= 120 chars"}],
 "new_events": [{"key": "new:<n>", "headline": "...", "event_time": "ISO UTC", "time_precision": "minute|hour|day",
                 "magnitude": 0-10}]}
Every item id above must appear exactly once."""


class JudgeError(Exception):
    pass


def _iso(dt: datetime) -> str:
    return config.iso(dt)


def _parse_ts(s: str) -> datetime | None:
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, AttributeError, TypeError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def load_items(conn, symbol: str, now: datetime, ids: list[int] | None = None) -> list[dict]:
    cutoff = _iso(now - timedelta(days=LOOKBACK_DAYS))
    rows = conn.execute("SELECT * FROM items WHERE symbol=? AND judged_at IS NULL AND first_seen_at>=? AND first_seen_at<=?"
                        " ORDER BY id", (symbol, cutoff, _iso(now))).fetchall()
    out = []
    for r in rows:
        if ids is not None and r["id"] not in ids:
            continue
        meta = conn.execute(
            "SELECT DISTINCT c.arm, h.provider_date_raw FROM hits h JOIN calls c ON c.id=h.call_id"
            " JOIN queries q ON q.sweep_id=c.sweep_id AND q.id=c.query_id WHERE h.canon_url=? AND q.symbol=?",
            (r["canon_url"], symbol)).fetchall()
        out.append({"id": r["id"], "url": r["canon_url"], "title": r["best_title"] or "",
                    "provider_dates": sorted({m["provider_date_raw"] for m in meta if m["provider_date_raw"]}),
                    "first_seen": r["first_seen_at"], "snippet": r["best_snippet"] or "",
                    "arms": sorted({m["arm"] for m in meta})})
    return out


def load_events(conn, symbol: str, now: datetime) -> list[dict]:
    cutoff = _iso(now - timedelta(days=EVENT_DAYS))
    return [dict(r) for r in conn.execute(
        "SELECT id, headline, event_time, magnitude FROM events WHERE symbol=? AND (event_time>=? OR event_time IS NULL)"
        " ORDER BY id", (symbol, cutoff))]


def build_prompt(symbol, market: dict, judge_ts: datetime, events: list, items: list[dict]) -> str:
    ev = [{"id": e["id"], "headline": e["headline"], "event_time": e["event_time"], "magnitude": e["magnitude"]} for e in events]
    return (f"ASSET: {symbol} - {market.get('name', symbol)} ({market.get('class', '?')})\n"
            f"JUDGE TIME: {_iso(judge_ts)}\n\n"
            f"CATALYST MAGNITUDE RUBRIC:\n{RUBRIC.strip()}\n\n"
            f"KNOWN EVENTS (last {EVENT_DAYS} days):\n{json.dumps(ev)}\n\n"
            f"ITEMS:\n{json.dumps(items)}\n\n"
            f"{OUTPUT_SHAPE}\n")


def extract_json(text: str) -> dict | None:
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text or "", re.S)
    cands = [m.group(1)] if m else []
    if text and "{" in text and "}" in text:
        cands.append(text[text.index("{"): text.rindex("}") + 1])
    for c in cands:
        try:
            d = json.loads(c)
            if isinstance(d, dict):
                return d
        except ValueError:
            continue
    return None


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?(\.\d+)?(Z|[+-]\d{2}:\d{2})?)?$")


def _event_ref(v, keys: set, event_ids: set):
    """-> ('none'|'new'|'id', value) or None if invalid."""
    if v in (None, "none"):
        return ("none", None)
    if isinstance(v, str) and v.startswith("new:"):
        return ("new", v) if v in keys else None
    try:
        i = int(v)
    except (TypeError, ValueError):
        return None
    return ("id", i) if i in event_ids else None


def normalise(output):
    """Coerce harmless format slips before validation: month- or year-only true_published -> first day."""
    if isinstance(output, dict) and isinstance(output.get("items"), list):
        for it in output["items"]:
            tp = it.get("true_published") if isinstance(it, dict) else None
            if isinstance(tp, str):
                if re.fullmatch(r"\d{4}-\d{2}", tp):
                    it["true_published"] = tp + "-01"
                elif re.fullmatch(r"\d{4}", tp):
                    it["true_published"] = tp + "-01-01"
    return output


def validate(output, item_ids: set, event_ids: set) -> list[str]:
    if not isinstance(output, dict):
        return ["output is not a JSON object"]
    items, new = output.get("items"), output.get("new_events", [])
    if not isinstance(items, list):
        return ["`items` must be a list"]
    if not isinstance(new, list):
        return ["`new_events` must be a list"]
    errs, keys = [], set()
    for e in new:
        if not isinstance(e, dict):
            errs.append("new_events entry is not an object"); continue
        k = e.get("key")
        if not (isinstance(k, str) and re.fullmatch(r"new:\d+", k)):
            errs.append(f"new_events key {k!r} must look like new:<n>")
        elif k in keys:
            errs.append(f"duplicate new_events key {k}")
        keys.add(k)
        if not (isinstance(e.get("headline"), str) and e["headline"].strip()):
            errs.append(f"new_events {k}: headline missing")
        if not (isinstance(e.get("event_time"), str) and DATE_RE.match(e["event_time"]) and _parse_ts(e["event_time"])):
            errs.append(f"new_events {k}: event_time {e.get('event_time')!r} is not ISO")
        if e.get("time_precision") not in PRECISIONS:
            errs.append(f"new_events {k}: time_precision {e.get('time_precision')!r} not one of {PRECISIONS}")
        m = e.get("magnitude")
        if not (isinstance(m, int) and not isinstance(m, bool) and 0 <= m <= 10):
            errs.append(f"new_events {k}: magnitude {m!r} must be an integer 0-10")
    seen = set()
    for it in items:
        if not isinstance(it, dict):
            errs.append("items entry is not an object"); continue
        i = it.get("id")
        if i in seen:
            errs.append(f"duplicate id {i}")
        seen.add(i)
        if i not in item_ids:
            errs.append(f"unknown id {i}")
        if it.get("label") not in LABELS:
            errs.append(f"id {i}: label {it.get('label')!r} not one of {LABELS}")
        tp = it.get("true_published")
        if tp is not None and not (isinstance(tp, str) and DATE_RE.match(tp)):
            errs.append(f"id {i}: true_published {tp!r} must be YYYY-MM-DD[THH:MMZ] or null")
        if _event_ref(it.get("event"), keys, event_ids) is None:
            errs.append(f"id {i}: event {it.get('event')!r} is not a known event id, a defined new:<n> key, or none")
    for i in sorted(item_ids - seen):
        errs.append(f"missing id {i}")
    return errs


def _has_time(raw: str | None) -> bool:
    """True only for provider dates that carry a real clock time. Date-only values, relative values and
    placeholder midnights (Exa returns 'YYYY-MM-DDT00:00:00.000Z' for date-only pages) are not timestamps."""
    if not raw or ":" not in raw or raw.strip().endswith("ago"):
        return False
    from .dates import parse_provider_date
    iso = parse_provider_date(raw, datetime.now(timezone.utc))
    return bool(iso) and not iso.endswith("T00:00:00Z")


def _lower_event_time(conn, event_id: int, symbol: str):
    ev = conn.execute("SELECT event_time, judge_event_time FROM events WHERE id=?", (event_id,)).fetchone()
    base = (ev["judge_event_time"] or ev["event_time"]) if ev else None
    et = _parse_ts(base) if base else None
    if not et:
        return
    rows = conn.execute(
        "SELECT h.provider_ts, h.provider_date_raw FROM hits h JOIN calls c ON c.id=h.call_id"
        " JOIN queries q ON q.sweep_id=c.sweep_id AND q.id=c.query_id"
        " JOIN items i ON i.canon_url=h.canon_url AND i.symbol=q.symbol"
        " WHERE i.event_id=? AND q.symbol=? AND h.provider_ts IS NOT NULL", (event_id, symbol)).fetchall()
    # Measured against the judge's own time, so repeated judge runs can never ratchet past the 48 h window.
    ts = [t for t in (_parse_ts(r["provider_ts"]) for r in rows if _has_time(r["provider_date_raw"]))
          if t and t < et and et - t <= timedelta(hours=LOWER_WINDOW_H)]
    if ts:
        conn.execute("UPDATE events SET event_time=?, time_precision='minute' WHERE id=?", (_iso(min(ts)), event_id))


def apply(conn, symbol: str, output: dict, day: str, now: datetime):
    keymap = {}
    for e in output.get("new_events", []):
        et = _parse_ts(e["event_time"])
        cur = conn.execute("INSERT INTO events(symbol, headline, event_time, time_precision, magnitude, created_day,"
                           " judge_event_time) VALUES(?,?,?,?,?,?,?)",
                           (symbol, e["headline"], _iso(et), e["time_precision"], e["magnitude"], day, _iso(et)))
        keymap[e["key"]] = cur.lastrowid
    touched = set(keymap.values())
    for it in output["items"]:
        ev = it.get("event")
        if isinstance(ev, str) and ev.startswith("new:"):
            eid = keymap[ev]
        elif ev in (None, "none"):
            eid = None
        else:
            eid = int(ev)
            touched.add(eid)
        conn.execute("UPDATE items SET judged_at=?, label=?, true_published=?, event_id=?, judge_note=? WHERE id=?",
                     (_iso(now), it["label"], it.get("true_published"), eid, (it.get("note") or "")[:200], it["id"]))
    for eid in touched:
        _lower_event_time(conn, eid, symbol)
    conn.commit()


def judge_request(token: str, prompt: str):
    return ac.messages_request(token, {
        "model": MODEL, "max_tokens": MAX_TOKENS, "thinking": {"type": "disabled"},
        "system": [{"type": "text", "text": ac.IDENTITY}, {"type": "text", "text": SYSTEM}],
        "messages": [{"role": "user", "content": prompt}]})


def default_model_call(prompt: str):
    from .env import load_env
    req = judge_request(load_env()["CLAUDE_CODE_OAUTH_TOKEN"], prompt)
    for attempt in range(2):
        status, body, headers, err = transport.send(req, timeout=600)
        if err is None and status == 200:
            break
        if attempt == 0 and (err or status in (429, 500, 502, 503, 529)) and not (status and ac.is_auth_rejection(status, body)):
            import time
            time.sleep(10)
            continue
        raise JudgeError(err or f"HTTP {status}: {body[:300].decode('utf-8', 'replace')}")
    d = json.loads(body)
    text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
    u = d.get("usage") or {}
    return text, int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0), int(u.get("output_tokens") or 0)


def _judge_batch(conn, symbol, market, items, now, day, model_call, root=None) -> list[str]:
    """Judge one batch; returns the leaf statuses. A batch still invalid after its retry is recorded as 'split'
    and halved (down to MIN_SPLIT items), so one bad item or one garbled reply cannot strand the whole batch."""
    started = _iso(config.utcnow())
    events = load_events(conn, symbol, now)
    ids = {i["id"] for i in items}
    eids = {e["id"] for e in events}
    prompt = build_prompt(symbol, market, now, events, items)
    tin = tout = 0
    status, error, texts = "invalid", None, []
    try:
        for attempt in range(2):
            text, i_, o_ = model_call(prompt)
            tin += i_; tout += o_
            texts.append(text or "")
            out = normalise(extract_json(text))
            errs = validate(out, ids, eids) if out is not None else ["no JSON object found in the reply"]
            if not errs:
                apply(conn, symbol, out, day, now)
                status = "ok"
                break
            error = "; ".join(errs)[:2000]
            prompt = (prompt + "\n\nYOUR PREVIOUS ANSWER WAS REJECTED. Fix these errors and answer again in full:\n- "
                      + "\n- ".join(errs[:50]))
    except Exception as e:  # noqa: BLE001 — one symbol's failure must not stop the others
        conn.rollback()
        status, error = "error", f"{type(e).__name__}: {e}"[:2000]
    split = status == "invalid" and len(items) > MIN_SPLIT
    if status == "invalid" and root is not None:
        d = Path(root) / "data/judge-invalid"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{day}-{symbol}-{started.replace(':', '')}-{len(items)}.txt").write_text(
            f"error: {error}\n" + "".join(f"\n===== attempt {k + 1} =====\n{t}" for k, t in enumerate(texts)))
    conn.execute("INSERT INTO judge_runs(day, symbol, started_at, model, n_items, input_tokens, output_tokens, status, error)"
                 " VALUES(?,?,?,?,?,?,?,?,?)", (day, symbol, started, MODEL, len(items), tin, tout,
                                                 "split" if split else status, None if status == "ok" else error))
    conn.commit()
    if not split:
        return [status]
    h = len(items) // 2
    return (_judge_batch(conn, symbol, market, items[:h], now, day, model_call, root)
            + _judge_batch(conn, symbol, market, items[h:], now, day, model_call, root))


def run(day: str | None = None, *, now=None, model_call=None, conn=None, root=None) -> int:
    from . import store
    root = Path(root or config.ROOT)
    now = now or config.utcnow()
    day = day or config.pt_date(now)
    model_call = model_call or default_model_call
    own = conn is None
    conn = conn or store.connect(root / "data/seval.db")
    markets = {m["symbol"]: m for m in load_markets()}
    syms = [r[0] for r in conn.execute(
        "SELECT DISTINCT symbol FROM items WHERE judged_at IS NULL AND first_seen_at>=? AND first_seen_at<=? ORDER BY symbol",
        (_iso(now - timedelta(days=LOOKBACK_DAYS)), _iso(now)))]
    statuses = []
    for s in syms:
        items = load_items(conn, s, now)
        for i in range(0, len(items), BATCH):
            st = _judge_batch(conn, s, markets.get(s, {"symbol": s}), items[i:i + BATCH], now, day, model_call, root)
            statuses += st
            shown = st[0] if len(st) == 1 else f"split -> {', '.join(f'{x} x{st.count(x)}' for x in sorted(set(st)))}"
            print(f"judge {s} batch {i // BATCH + 1}: {len(items[i:i + BATCH])} items -> {shown}")
    path = write_spot_check(conn, day, root=root)
    print(f"spot-check: {path}")
    if own:
        conn.close()
    return 0 if all(s == "ok" for s in statuses) else 1


def write_spot_check(conn, day: str, rng=None, root=None) -> Path:
    root = Path(root or config.ROOT)
    rng = rng or random.Random(day)
    rows = [dict(r) for r in conn.execute(
        "SELECT i.*, e.headline, e.magnitude FROM items i LEFT JOIN events e ON e.id=i.event_id"
        " WHERE i.judged_at IS NOT NULL ORDER BY i.id")]
    rows = [r for r in rows if config.pt_date(_parse_ts(r["judged_at"])) == day]
    mat = [r for r in rows if r["label"] == "material"]
    rest = [r for r in rows if r["label"] != "material"]
    pick = rng.sample(mat, min(10, len(mat))) + rng.sample(rest, min(15, len(rest)))
    lines = [f"# Spot check {day}", "",
             "Mark `[x]` on any line where you disagree with the label, date or event. Counted in the final scorecard.", ""]
    for r in pick:
        ev = f"{r['headline']} (mag {r['magnitude']})" if r.get("headline") else "-"
        lines.append(f"- [ ] #{r['id']} {r['symbol']} {r['label']} | true {r['true_published'] or '?'} | event: {ev}"
                     f" | {(r['best_title'] or '')[:100]} | {r['canon_url']}")
    p = root / "spot-check" / f"{day}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n")
    return p
