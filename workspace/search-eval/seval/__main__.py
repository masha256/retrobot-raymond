"""python3 -m seval <verb>"""
import argparse
import sys
import time


def cmd_probe(a) -> int:
    from . import transport
    from .arms import ARMS
    from .config import load
    from .env import load_env
    env = load_env()
    arms = [a.arm] if a.arm else load().arms
    rc = 0
    for name in arms:
        t0 = time.monotonic()
        res, attempts, lat, _, _ = transport.call_with_retry(ARMS[name], "Chainlink S&P Global DataLink", env)
        ms = int((time.monotonic() - t0) * 1000)
        print(f"{name:18s} {res.status:12s} {ms:6d}ms hits={res.n_hits:2d} chars={res.text_chars:6d}"
              + (f" in_tok={res.input_tokens}" if res.input_tokens else "")
              + (f" err={res.error[:120]}" if res.error else ""))
        if res.status != "ok":
            rc = 1
    return rc


def cmd_sweep(a) -> int:
    from . import lock, sweep
    if a.dry_run:
        return sweep.run(a.kind, dry_run=True, limit=a.limit, ignore_window=a.ignore_window)
    try:
        with lock.hold():
            return sweep.run(a.kind, limit=a.limit, ignore_window=a.ignore_window)
    except lock.Locked:
        print("LOCKED")
        return 2


def cmd_status(a) -> int:
    from . import config, store
    p = config.ROOT / "data/seval.db"
    cfg = config.load()
    print(f"start_date={cfg.start_date} window={config.window(cfg)}")
    if not p.exists():
        print("no database yet")
        return 0
    c = store.connect(p)
    for r in c.execute("SELECT pt_date, kind, COUNT(*) n FROM sweeps GROUP BY pt_date, kind ORDER BY pt_date, kind"):
        print(f"  {r['pt_date']} {r['kind']:4s} sweeps={r['n']}")
    last = c.execute("SELECT id, kind, started_at, ended_at FROM sweeps ORDER BY id DESC LIMIT 1").fetchone()
    if last:
        print(f"last sweep #{last['id']} {last['kind']} {last['started_at']} ended={last['ended_at']}")
        for r in c.execute("SELECT arm, COUNT(*) n, SUM(status IN ('ok','no_results')) ok FROM calls WHERE sweep_id=? GROUP BY arm",
                           (last["id"],)):
            print(f"  {r['arm']:18s} ok {r['ok']}/{r['n']}")
    print("unjudged items:", c.execute("SELECT COUNT(*) FROM items WHERE judged_at IS NULL").fetchone()[0])
    return 0


def cmd_judge(a) -> int:
    from . import judge, lock
    try:
        with lock.hold():
            return judge.run(a.day)
    except lock.Locked:
        print("LOCKED")
        return 2


def cmd_report(a) -> int:
    from . import config, report, store
    conn = store.connect(config.ROOT / "data/seval.db")
    if a.final:
        text, path = report.final(conn), config.ROOT / "reports/scorecard.md"
    else:
        day = a.day or config.pt_date(config.utcnow())
        text, path = report.daily(conn, day), config.ROOT / f"reports/daily-{day}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(path)
    return 0


def cmd_quota(a) -> int:
    """Claude subscription windows, then the paid providers' limits (Tavily credits, Exa spend)."""
    import json
    from . import config, quota, store, usage
    from .env import load_env
    env = load_env()
    rc = quota.check(env)
    try:
        conn = store.connect(config.ROOT / "data/seval.db")
        usage.check(env, conn, json.loads((config.ROOT / "config.json").read_text()))
        conn.close()
    except Exception as e:  # noqa: BLE001 — a provider usage outage must not hide the Claude check
        print(f"usage: failed: {type(e).__name__}: {e}")
        rc = rc or 1
    return rc


def cmd_pluto_volume(a) -> int:
    """Refresh Pluto's measured daily search/fetch volume (venus prod over ssh, seam from the RET-248 shadow DB)."""
    import json, sqlite3, subprocess
    from pathlib import Path
    from . import config, pluto_cost
    home = Path.home()
    out = subprocess.run(["ssh", "-i", str(home / ".ssh/pluto-prod_ed25519"), "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
                          "-o", "ConnectTimeout=15", "pluto-prod@192.168.0.12", "sql-ro", f"'{pluto_cost.VOLUME_SQL}'"],
                         capture_output=True, text=True, timeout=60)
    d = json.loads(out.stdout or "{}")
    if not d.get("ok"):
        print(f"venus: failed: {out.stdout[:300]} {out.stderr[:300]}")
        return 1
    venus = pluto_cost.aggregate(d["rows"])
    db = home / ".hermes/profiles/raymond/workspace/pluto/ret248-shadow/pluto.sqlite"
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    seam = pluto_cost.aggregate(c.execute(pluto_cost.VOLUME_SQL).fetchall())
    c.close()
    if not venus or not seam:
        print(f"no full days: venus={venus} seam={seam}")
        return 1
    p = config.ROOT / "config.json"
    cfg = json.loads(p.read_text())
    cfg["pluto_volume"] = {"venus": venus, "seam": seam}
    p.write_text(json.dumps(cfg, indent=1) + "\n")
    print(json.dumps(cfg["pluto_volume"]))
    return 0


def cmd_install_timers(a) -> int:
    from . import config, timers
    timers.install(config.ROOT)
    print("installed: " + ", ".join(timers.TIMERS))
    return 0


def cmd_remove_timers(a) -> int:
    from . import timers
    timers.remove()
    print("removed: " + ", ".join(timers.TIMERS))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="seval")
    sub = p.add_subparsers(dest="verb", required=True)
    pr = sub.add_parser("probe"); pr.add_argument("--arm")
    sw = sub.add_parser("sweep")
    sw.add_argument("--kind", choices=["full", "news"], required=True)
    sw.add_argument("--dry-run", action="store_true")
    sw.add_argument("--limit", type=int)
    sw.add_argument("--ignore-window", action="store_true")
    sub.add_parser("status")
    jd = sub.add_parser("judge"); jd.add_argument("--day")
    rp = sub.add_parser("report"); g = rp.add_mutually_exclusive_group(); g.add_argument("--day"); g.add_argument("--final", action="store_true")
    sub.add_parser("quota"); sub.add_parser("pluto-volume"); sub.add_parser("install-timers"); sub.add_parser("remove-timers")
    a = p.parse_args(argv)
    fn = {"probe": cmd_probe, "sweep": cmd_sweep, "status": cmd_status}.get(a.verb)
    if fn is None:
        fn = globals().get("cmd_" + a.verb.replace("-", "_"))
    if fn is None:
        print(f"{a.verb}: not implemented yet")
        return 2
    return fn(a)


if __name__ == "__main__":
    sys.exit(main())
