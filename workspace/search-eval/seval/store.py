"""SQLite store (spec 7)."""
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .canon import canon
from .config import ROOT
from .dates import parse_provider_date

SCHEMA = """
CREATE TABLE IF NOT EXISTS sweeps(id INTEGER PRIMARY KEY, kind TEXT, started_at TEXT, ended_at TEXT,
  pt_date TEXT, n_queries INTEGER, est_cost REAL);
CREATE TABLE IF NOT EXISTS queries(id TEXT, sweep_id INTEGER, symbol TEXT, template TEXT, text TEXT,
  PRIMARY KEY(sweep_id, id));
CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, sweep_id INTEGER, arm TEXT, query_id TEXT,
  started_at TEXT, latency_ms INTEGER, attempts INTEGER, http_status INTEGER, status TEXT, n_hits INTEGER,
  text_chars INTEGER, input_tokens INTEGER, output_tokens INTEGER, cost_usd REAL, issued_query TEXT,
  raw_path TEXT, error TEXT, variant TEXT);
CREATE INDEX IF NOT EXISTS calls_sweep ON calls(sweep_id, arm);
CREATE TABLE IF NOT EXISTS hits(id INTEGER PRIMARY KEY, call_id INTEGER, rank INTEGER, url TEXT,
  canon_url TEXT, title TEXT, provider_date_raw TEXT, provider_ts TEXT, snippet TEXT);
CREATE INDEX IF NOT EXISTS hits_call ON hits(call_id);
CREATE INDEX IF NOT EXISTS hits_canon ON hits(canon_url);
CREATE TABLE IF NOT EXISTS items(id INTEGER UNIQUE, canon_url TEXT, symbol TEXT, first_seen_at TEXT,
  best_title TEXT, best_snippet TEXT, judged_at TEXT, label TEXT, true_published TEXT, event_id INTEGER,
  judge_note TEXT, PRIMARY KEY(canon_url, symbol));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, symbol TEXT, headline TEXT, event_time TEXT,
  time_precision TEXT, magnitude INTEGER, created_day TEXT, judge_event_time TEXT);
CREATE TABLE IF NOT EXISTS judge_runs(id INTEGER PRIMARY KEY, day TEXT, symbol TEXT, started_at TEXT,
  model TEXT, n_items INTEGER, input_tokens INTEGER, output_tokens INTEGER, status TEXT, error TEXT);
"""


@dataclass
class Hit:
    rank: int
    url: str
    title: str
    provider_date_raw: str | None
    snippet: str


@dataclass
class CallResult:
    status: str
    http_status: int | None
    n_hits: int
    hits: list[Hit]
    text_chars: int
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: float
    issued_query: str | None
    error: str | None
    web_search_requests: int | None = None


def connect(path: Path | None = None) -> sqlite3.Connection:
    path = Path(path or ROOT / "data/seval.db")
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=60, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(events)")}
    if "judge_event_time" not in cols:  # DBs created before the review fix pass
        conn.execute("ALTER TABLE events ADD COLUMN judge_event_time TEXT")
        conn.execute("UPDATE events SET judge_event_time=event_time WHERE judge_event_time IS NULL")
        conn.commit()
    ccols = {r[1] for r in conn.execute("PRAGMA table_info(calls)")}
    if "variant" not in ccols:  # DBs created before the Tavily topic switch: every earlier Tavily call was topic=general
        conn.execute("ALTER TABLE calls ADD COLUMN variant TEXT")
        conn.execute("UPDATE calls SET variant='topic=general' WHERE arm='tavily'")
        conn.commit()
    return conn


def insert_sweep(conn, kind, started_at, pt_date, n_queries, est_cost) -> int:
    cur = conn.execute("INSERT INTO sweeps(kind, started_at, pt_date, n_queries, est_cost) VALUES(?,?,?,?,?)",
                       (kind, started_at, pt_date, n_queries, est_cost))
    conn.commit()
    return cur.lastrowid


def finish_sweep(conn, sweep_id, ended_at):
    conn.execute("UPDATE sweeps SET ended_at=? WHERE id=?", (ended_at, sweep_id))
    conn.commit()


def insert_queries(conn, sweep_id, queries):
    conn.executemany("INSERT OR REPLACE INTO queries(id, sweep_id, symbol, template, text) VALUES(?,?,?,?,?)",
                     [(q.id, sweep_id, q.symbol, q.template, q.text) for q in queries])
    conn.commit()


def insert_call(conn, sweep_id, arm, query, started_at, latency_ms, attempts, result: CallResult, raw_path,
                variant: str | None = None) -> int:
    cur = conn.execute(
        "INSERT INTO calls(sweep_id, arm, query_id, started_at, latency_ms, attempts, http_status, status, n_hits,"
        " text_chars, input_tokens, output_tokens, cost_usd, issued_query, raw_path, error, variant)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sweep_id, arm, query.id, started_at, latency_ms, attempts, result.http_status, result.status, result.n_hits,
         result.text_chars, result.input_tokens, result.output_tokens, result.cost_usd, result.issued_query,
         raw_path, result.error, variant))
    call_id = cur.lastrowid
    call_ts = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
    for h in result.hits:
        cu = canon(h.url)
        conn.execute("INSERT INTO hits(call_id, rank, url, canon_url, title, provider_date_raw, provider_ts, snippet)"
                     " VALUES(?,?,?,?,?,?,?,?)",
                     (call_id, h.rank, h.url, cu, h.title, h.provider_date_raw,
                      parse_provider_date(h.provider_date_raw, call_ts), h.snippet))
        row = conn.execute("SELECT first_seen_at, best_title, best_snippet FROM items WHERE canon_url=? AND symbol=?",
                           (cu, query.symbol)).fetchone()
        if row is None:
            nid = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM items").fetchone()[0]
            conn.execute("INSERT INTO items(id, canon_url, symbol, first_seen_at, best_title, best_snippet) VALUES(?,?,?,?,?,?)",
                         (nid, cu, query.symbol, started_at, h.title or "", h.snippet or ""))
        else:
            conn.execute("UPDATE items SET first_seen_at=?, best_title=?, best_snippet=? WHERE canon_url=? AND symbol=?",
                         (min(row["first_seen_at"], started_at),
                          row["best_title"] or h.title or "",
                          h.snippet if len(h.snippet or "") > len(row["best_snippet"] or "") else row["best_snippet"],
                          cu, query.symbol))
    conn.commit()
    return call_id
