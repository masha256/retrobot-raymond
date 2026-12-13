"""Sweep runner (spec 4-6, 11)."""
import gzip
import json
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import config, queries, store, transport
from .arms import ARMS
from .env import load_env

EST_COST = {"parallel_fast": 0.001, "parallel_advanced": 0.005, "exa": 0.007, "tavily": 0.016, "brave": 0.005,
            "anthropic": 0.0}
OK_STATUSES = ("ok", "no_results")
AUTH_CUTOFF = 3
WORKERS = 4
KEEP_HEADERS = ("ratelimit", "cost", "credit", "retry")
# Minimum spacing between call starts per arm (seconds). Exa /search is 10 QPS on default plans and answers in
# ~0.2 s, so 4 workers would reach ~18 QPS; the two Parallel arms share one key (600/min).
MIN_INTERVAL = {"exa": 0.15, "parallel_fast": 0.25, "parallel_advanced": 0.25}


class _Pacer:
    def __init__(self, interval: float):
        self.interval, self.next = interval, 0.0
        self.lock = threading.Lock()

    def wait(self):
        if self.interval <= 0:
            return
        with self.lock:
            now = time.monotonic()
            slot = max(now, self.next)
            self.next = slot + self.interval
        if slot > now:
            time.sleep(slot - now)


def est_cost(n_queries: int, arms: list[str]) -> float:
    return n_queries * sum(EST_COST.get(a, 0.0) for a in arms)


def _raw_doc(status, headers, body: bytes) -> bytes:
    try:
        b = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        b = body.decode("utf-8", "replace")
    h = {k: v for k, v in (headers or {}).items() if any(s in k.lower() for s in KEEP_HEADERS)}
    return json.dumps({"status": status, "headers": h, "body": b}).encode()


def _arm_loop(arm, qs, env, send, sleep, out: queue.Queue):
    mod = ARMS[arm]
    state = {"consec_auth": 0}
    lk = threading.Lock()
    pacer = _Pacer(MIN_INTERVAL.get(arm, 0.0))

    def one(q):
        try:
            _one(q)
        except Exception as e:  # never lose a call: record it
            out.put((arm, q, config.iso(config.utcnow()), 0, 0,
                     store.CallResult("http_error", None, 0, [], 0, None, None, 0.0, None,
                                      f"worker: {type(e).__name__}: {e}"), None, None, None))

    def _one(q):
        with lk:
            if state["consec_auth"] >= AUTH_CUTOFF:
                out.put((arm, q, config.iso(config.utcnow()), 0, 0,
                         store.CallResult("skipped_auth", None, 0, [], 0, None, None, 0.0, None, "auth cutoff"),
                         None, None, None))
                return
        pacer.wait()
        started = config.iso(config.utcnow())
        res, attempts, lat, body, headers = transport.call_with_retry(mod, q.text, env, send=send, sleep=sleep)
        with lk:
            state["consec_auth"] = state["consec_auth"] + 1 if res.status == "auth" else 0
        out.put((arm, q, started, lat, attempts, res, res.http_status, headers, body))

    # Serial warm-up until the arm proves it is not rejecting auth, so a dead key costs exactly AUTH_CUTOFF calls.
    i = 0
    while i < len(qs):
        one(qs[i])
        i += 1
        if state["consec_auth"] == 0 or state["consec_auth"] >= AUTH_CUTOFF:
            break
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(one, qs[i:]))


def run(kind, *, now=None, limit=None, ignore_window=False, dry_run=False, arms=None, send=transport.send,
        conn=None, root=None, env=None, sleep=time.sleep) -> int:
    root = Path(root or config.ROOT)
    now = now or config.utcnow()
    cfg = config.load(root / "config.json")
    if not ignore_window and not dry_run and not config.in_window(cfg, now):
        print(f"OUTSIDE_WINDOW now={config.iso(now)} window={config.window(cfg)}")
        return 0
    arms = list(arms or cfg.arms)
    qs = queries.build(kind, now, queries.load_markets(), queries.load_seeds())
    if limit:
        qs = qs[:limit]
    est = est_cost(len(qs), arms)
    print(f"sweep kind={kind} queries: {len(qs)} arms: {','.join(arms)} est_cost: ${est:.2f}")
    if dry_run:
        for q in qs:
            print(f"  {q.id}\t{q.text}")
        return 0
    env = env if env is not None else load_env()
    own = conn is None
    conn = conn or store.connect(root / "data/seval.db")
    pt = config.pt_date(now)
    sid = store.insert_sweep(conn, kind, config.iso(now), pt, len(qs), est)
    store.insert_queries(conn, sid, qs)
    out: queue.Queue = queue.Queue()
    threads = [threading.Thread(target=_arm_loop, args=(a, qs, env, send, sleep, out), daemon=True) for a in arms]
    for t in threads:
        t.start()
    ok_arms: set[str] = set()
    counts: dict[str, dict[str, int]] = {a: {} for a in arms}

    def drain(block):
        while True:
            try:
                arm, q, started, lat, attempts, res, http, headers, body = out.get(block, 0.2)
            except queue.Empty:
                return
            raw_rel = None
            if body is not None:
                raw_rel = f"data/raw/{pt}/{sid}/{arm}/{q.id.replace(':', '_')}.json.gz"
                p = root / raw_rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(gzip.compress(_raw_doc(http, headers, body)))
            try:
                store.insert_call(conn, sid, arm, q, started, lat, attempts, res, raw_rel,
                                  variant=getattr(ARMS.get(arm), "VARIANT", None))
            except Exception as e:  # a bad row (e.g. a hit that breaks the store) must not abort the sweep
                conn.rollback()
                res = store.CallResult("store_error", http, 0, [], 0, res.input_tokens, res.output_tokens, res.cost_usd,
                                       res.issued_query, f"store: {type(e).__name__}: {e}"[:300])
                store.insert_call(conn, sid, arm, q, started, lat, attempts, res, raw_rel,
                                  variant=getattr(ARMS.get(arm), "VARIANT", None))
            counts[arm][res.status] = counts[arm].get(res.status, 0) + 1
            if res.status in OK_STATUSES:
                ok_arms.add(arm)
            block = False

    while any(t.is_alive() for t in threads):
        drain(True)
    drain(False)
    store.finish_sweep(conn, sid, config.iso(config.utcnow()))
    for a in arms:
        print(f"  {a}: " + " ".join(f"{k}={v}" for k, v in sorted(counts[a].items())))
    if own:
        conn.close()
    return 0 if ok_arms else 1
