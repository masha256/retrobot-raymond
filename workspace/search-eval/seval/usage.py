"""Paid-provider quota watch (Mike, RET-284): Tavily credits (read exactly from GET /usage) and Exa spend (summed from
the per-request costDollars we store, against a balance Mike gives in config.json). Slack-DMs Mike at 80% / 90% of
a limit, and when the forecast for the rest of the run exceeds what is left. Alerts once per condition."""
import json
from datetime import date, datetime, time, timedelta
from pathlib import Path

from . import config, transport
from .arms import Request
from .quota import MIKE, _slack

FULL_Q, NEWS_Q = 151, 49           # queries per sweep (dry-run counts)
TAVILY_CREDITS_PER_Q = 2           # search_depth=advanced
EXA_USD_PER_Q = 0.007              # observed costDollars.total
NEWS_TIMES = ((1, 30), (13, 30), (19, 30))
THRESHOLDS = (0.80, 0.90)


def remaining_sweeps(now: datetime, start_date: str, days: int) -> tuple[int, int]:
    """(full, news) sweeps still scheduled after `now` inside the run window."""
    w0 = datetime.combine(date.fromisoformat(start_date), config.FULL_TIME, config.PT)
    end = w0 + timedelta(days=days)
    full = news = 0
    d = max(now, w0).astimezone(config.PT).date()
    while datetime.combine(d, time(0, 0), config.PT) < end:
        for kind, times in (("full", ((7, 30),)), ("news", NEWS_TIMES)):
            for h, m in times:
                t = datetime.combine(d, time(h, m), config.PT)
                if t > now and w0 <= t < end:
                    full += kind == "full"
                    news += kind == "news"
        d += timedelta(days=1)
    return full, news


def tavily_usage(env, send=transport.send) -> dict:
    st, body, _, err = send(Request("GET", "https://api.tavily.com/usage",
                                    {"authorization": f"Bearer {env['TAVILY_API_KEY']}"}, None), timeout=20)
    if st != 200:
        raise RuntimeError(f"tavily /usage status={st} err={err} body={body[:200]!r}")
    return json.loads(body)["account"]


def exa_spent(conn, since: str | None) -> float:
    q = "SELECT COALESCE(SUM(cost_usd),0) FROM calls WHERE arm='exa'" + (" AND started_at>=?" if since else "")
    return float(conn.execute(q, (since,) if since else ()).fetchone()[0])


def check(env, conn, cfg: dict, now=None, state_path: Path | None = None, send=transport.send) -> dict:
    now = now or config.utcnow()
    state_path = Path(state_path or config.ROOT / "data/usage-alerts.json")
    sent = json.loads(state_path.read_text()) if state_path.exists() else {}
    full, news = remaining_sweeps(now, cfg["start_date"], cfg.get("days", 7)) if cfg.get("start_date") else (0, 0)
    qleft = full * FULL_Q + news * NEWS_Q
    msgs = []

    def alert(key, text):
        if key not in sent:
            msgs.append((key, text))

    a = tavily_usage(env, send)
    pu, pl = a.get("plan_usage") or 0, a.get("plan_limit") or 0
    gu, gl = a.get("paygo_usage") or 0, a.get("paygo_limit") or 0
    tav = {"plan_usage": pu, "plan_limit": pl, "paygo_usage": gu, "paygo_limit": gl,
           "need": qleft * TAVILY_CREDITS_PER_Q, "available": (pl - pu) + (gl - gu)}
    month = now.strftime("%Y-%m")
    if pl:
        for t in THRESHOLDS:
            if pu / pl >= t:
                alert(f"tavily-plan-{t}:{month}", f"Tavily plan credits at {pu / pl:.0%} ({pu:,}/{pl:,}, plan {a.get('current_plan')}). "
                      f"After that it draws pay-as-you-go ({gu:,.0f}/{gl:,.0f} used).")
    if gl:
        for t in THRESHOLDS:
            if gu / gl >= t:
                alert(f"tavily-paygo-{t}:{month}", f"Tavily pay-as-you-go credits at {gu / gl:.0%} ({gu:,.0f}/{gl:,.0f}). "
                      "At 100% Tavily calls fail for the rest of the run.")
    if tav["need"] > tav["available"]:
        alert(f"tavily-short:{month}", f"Tavily forecast: the rest of the run needs ~{tav['need']:,} credits "
              f"({qleft:,} queries x {TAVILY_CREDITS_PER_Q}), {tav['available']:,.0f} left (plan + pay-as-you-go) — "
              f"short by ~{tav['need'] - tav['available']:,.0f}. Raise the pay-as-you-go limit or upgrade the plan.")

    bal, at = cfg.get("exa_balance_usd"), cfg.get("exa_balance_at")
    spent = exa_spent(conn, at)
    exa = {"spent": spent, "need": qleft * EXA_USD_PER_Q, "available": None if bal is None else bal - spent}
    if bal:
        for t in THRESHOLDS:
            if spent / bal >= t:
                alert(f"exa-{t}:{at}", f"Exa spend at {spent / bal:.0%} of the ${bal:.2f} balance noted {at}.")
        if exa["need"] > exa["available"]:
            alert(f"exa-short:{at}", f"Exa forecast: the rest of the run needs ~${exa['need']:.2f}, "
                  f"${exa['available']:.2f} left of the ${bal:.2f} balance — short by ~${exa['need'] - exa['available']:.2f}. Top up credits.")

    print(f"usage: tavily plan {pu:,}/{pl:,} paygo {gu:,.0f}/{gl:,.0f}, need {tav['need']:,} credits for {qleft:,} queries left; "
          f"exa spent ${spent:.2f}" + (f" of ${bal:.2f}" if bal else " (balance unknown)") + f", need ${exa['need']:.2f}")
    for key, text in msgs:
        if _slack(env, f"{MIKE} search-eval (RET-284) provider limits: {text}", send):
            sent[key] = config.iso(now)
            print("alerted:", key)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(sent))
    return {"tavily": tav, "exa": exa, "queries_left": qleft}
