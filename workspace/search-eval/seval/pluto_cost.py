"""What it would cost to run Pluto on each provider in normal operation (Mike, RET-284).

Volume: Pluto's own daily search/fetch counts for today's watchlist, read from agent_runs:
  - "venus": production (Anthropic native web_search/web_fetch).
  - "seam":  the RET-248 shadow running through the provider seam (Parallel), where the agent searches less
             because each search returns more text.
For a seam provider the central case is the seam volume and the high case the venus volume. Anthropic's only
measured volume is venus. Search price is this run's measured cash per query; fetch is the provider's extract API
(Pluto's seam calls provider.fetch). Prices checked 2026-12-13 on each provider's pricing page.
"""
DAYS_PER_MONTH = 30.4

LIST_SEARCH = {"parallel_fast": 0.001, "parallel_advanced": 0.005, "exa": 0.007, "tavily": 0.016, "brave": 0.005,
               "anthropic": 0.0}
FETCH = {"parallel_fast": 0.001, "parallel_advanced": 0.001,  # Parallel Extract $1/1k URLs
         "exa": 0.001,                                          # Exa Contents $1/1k pages
         "tavily": 0.0016,                                      # basic extract 1 credit / 5 URLs at $0.008
         "brave": 0.001,                                        # no extract API: assume Parallel Extract
         "anthropic": 0.0}                                      # web_fetch: tokens only
FREE_MONTH = {"parallel_fast": 5.0, "parallel_advanced": 5.0, "exa": 10.0, "brave": 5.0}
NOTES = {
    "parallel_fast": "Build plan, pay-as-you-go; $5/mo free with a card on file.",
    "parallel_advanced": "Build plan, pay-as-you-go; $5/mo free with a card on file.",
    "exa": "Pay-as-you-go; $10/mo free credits.",
    "tavily": "Credits: search advanced = 2, extract basic = 0.2/URL; cheapest plan picked.",
    "brave": "Search plan $5/1k, $5/mo free. Brave has no extract API, so fetch assumes Parallel Extract.",
    "anthropic": "On the Claude subscription: no cash, uses quota. Metered API equivalent shown ($10/1k searches; "
                 "result tokens extra).",
}
TAVILY_PLANS = [  # (name, monthly $, included credits); overage at pay-as-you-go $0.008/credit
    ("Researcher + pay-as-you-go", 0.0, 1000),
    ("Project", 30.0, 4000),
    ("Bootstrap", 100.0, 15000),
    ("Startup", 220.0, 38000),
    ("Growth", 500.0, 100000),
]
TAVILY_PAYGO = 0.008
METERED_SEARCH = 0.01


def _case(arm, s, f, search_price):
    per_day = s * search_price + f * FETCH[arm]
    out = {"searches_per_day": s, "fetches_per_day": f, "per_day": per_day, "gross_month": per_day * DAYS_PER_MONTH}
    if arm == "tavily":
        credits = (s * 2 + f * 0.2) * DAYS_PER_MONTH
        best = min(((name, fee + max(0.0, credits - inc) * TAVILY_PAYGO) for name, fee, inc in TAVILY_PLANS),
                   key=lambda x: x[1])
        out.update(credits_month=credits, plan=best[0], net_month=best[1])
    elif arm == "anthropic":
        out.update(net_month=0.0, metered_month=s * METERED_SEARCH * DAYS_PER_MONTH)
    else:
        out["net_month"] = max(0.0, out["gross_month"] - FREE_MONTH.get(arm, 0.0))
    return out


def estimate(arm: str, measured_cost_per_query, volume: dict) -> dict:
    price = measured_cost_per_query if measured_cost_per_query else LIST_SEARCH[arm]
    v, sm = volume["venus"], volume["seam"]
    if arm == "anthropic":
        central, high = _case(arm, v["searches_per_day"], v["fetches_per_day"], price), None
    else:
        central = _case(arm, sm["searches_per_day"], sm["fetches_per_day"], price)
        high = _case(arm, v["searches_per_day"], v["fetches_per_day"], price)
    return {"arm": arm, "search_price": price, "central": central, "high": high, "note": NOTES[arm]}


def aggregate(rows, min_assets: int = 45) -> dict | None:
    """rows: (day, completed_runs, assets, searches, fetches) per day. Keeps full days only (>= min_assets assets)."""
    full = [r for r in rows if r[2] >= min_assets]
    if not full:
        return None
    n = len(full)
    return {"searches_per_day": round(sum(r[3] for r in full) / n, 1), "fetches_per_day": round(sum(r[4] for r in full) / n, 1),
            "days": n, "assets": round(sum(r[2] for r in full) / n), "through": max(r[0] for r in full),
            "min_searches": min(r[3] for r in full), "max_searches": max(r[3] for r in full)}


VOLUME_SQL = ("select d.day, count(*), count(a.market_id), sum(a.web_searches), sum(a.web_fetches) from agent_runs a "
              "join daily_runs d on d.id=a.daily_run_id where a.outcome=char(99,111,109,112,108,101,116,101,100) "
              "group by d.day order by d.day desc limit 14")


def load_volume(root) -> dict | None:
    import json
    from pathlib import Path
    try:
        return json.loads((Path(root) / "config.json").read_text()).get("pluto_volume")
    except (OSError, ValueError):
        return None
