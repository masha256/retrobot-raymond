"""Daily report and final scorecard (spec 9)."""
from datetime import date, timedelta
from pathlib import Path

from . import config, metrics

FAIL_OK_RATE = 0.95


def f2(x):
    return "—" if x is None else f"{x:.2f}"


def fp(x):
    return "—" if x is None else f"{100 * x:.0f}%"


def fi(x):
    return "—" if x is None else f"{x:,.0f}"


def fh(x):
    return "—" if x is None else f"{x:.1f}"


def fc(x, nd=4):
    return "—" if x is None else f"${x:.{nd}f}"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def _sweep_ok_rates(conn):
    """[(sweep_id, started, day, {arm: ok_rate})] ordered by start. The denominator is the queries the sweep SENT
    (sweeps.n_queries), so missing calls count as failures. Arms: every arm ever seen plus the configured arms."""
    sw = metrics._sweeps(conn)
    nq = {r["id"]: r["n_queries"] or 0 for r in conn.execute("SELECT id, n_queries FROM sweeps")}
    arms = {r[0] for r in conn.execute("SELECT DISTINCT arm FROM calls")}  # an arm seen in any sweep is expected in all
    oks, calls = {}, {}
    for r in conn.execute("SELECT sweep_id, arm, COUNT(*) n, SUM(status IN ('ok','no_results')) ok FROM calls"
                          " GROUP BY sweep_id, arm"):
        oks[(r["sweep_id"], r["arm"])] = r["ok"] or 0
        calls[(r["sweep_id"], r["arm"])] = r["n"]
    out = []
    for sid, s in sorted(sw.items(), key=lambda kv: kv[1]["started"]):
        n = nq.get(sid) or max([1] + [v for (i, _), v in calls.items() if i == sid])
        out.append((sid, s["started"], s["day"], {a: oks.get((sid, a), 0) / n for a in sorted(arms)}))
    return out


def completeness(conn, day) -> dict:
    """{arm: (complete sweeps, sweeps)} for the day; complete = >= 95% of the sweep's queries ended ok/no_results."""
    out = {}
    for _, _, d, rates in _sweep_ok_rates(conn):
        if d != day:
            continue
        for a, r in rates.items():
            c, n = out.get(a, (0, 0))
            out[a] = (c + (r >= FAIL_OK_RATE), n + 1)
    return out


def flags(conn, day, start_date=None, days=None):
    out = []
    seq = _sweep_ok_rates(conn)
    arms = sorted({a for _, _, _, r in seq for a in r})
    for a in arms:
        mine = [(sid, d, r[a]) for sid, _, d, r in seq if a in r]
        for (s1, d1, r1), (s2, d2, r2) in zip(mine, mine[1:]):
            if d2 == day and r1 < FAIL_OK_RATE and r2 < FAIL_OK_RATE:
                out.append(f"{a} failed 2 sweeps in a row (#{s1} ok {fp(r1)}, #{s2} ok {fp(r2)})")
    if start_date is None or days is None:
        cfg = config.load()
        if start_date is None:
            start_date = cfg.start_date.isoformat() if cfg.start_date else None
        days = days if days is not None else cfg.days
    if start_date:
        last_full = (date.fromisoformat(start_date) + timedelta(days=days - 1)).isoformat()
        last_news = (date.fromisoformat(start_date) + timedelta(days=days)).isoformat()
        kinds = [k for k in conn.execute("SELECT kind, started_at FROM sweeps").fetchall()
                 if metrics.sweep_day(k["kind"], k["started_at"]) == day]
        n_full = sum(k["kind"] == "full" for k in kinds)
        n_news = sum(k["kind"] == "news" for k in kinds)
        want_full = 1 if start_date <= day <= last_full else 0
        want_news = 3 if start_date < day <= last_news else 0
        if n_full < want_full:
            out.append(f"missing full sweeps: {n_full} of {want_full}")
        if n_news < want_news:
            out.append(f"missing news sweeps: {n_news} of {want_news}")
    return out


def daily(conn, day, root=None) -> str:
    rc, pr, vo, op = metrics.recall(conn, day), metrics.precision(conn, day), metrics.volume(conn, day), metrics.ops(conn, day)
    arms = sorted(set(op) | set(rc))
    fl = flags(conn, day)
    lines = [f"# search-eval daily report {day}", ""]
    lines += ["**Flags:**"] + [f"- {x}" for x in fl] if fl else ["Flags: none"]
    lines += ["", f"Day unit: {metrics.day_bounds(day)[0]} → {metrics.day_bounds(day)[1]} (UTC).", ""]
    comp = completeness(conn, day)
    arms = sorted(set(arms) | set(comp))
    rows = []
    for a in arms:
        r, p, v, o = rc.get(a, {}), pr.get(a, {}), vo.get(a, {}), op.get(a, {})
        vol = fi(v.get("chars_per_call_p50")) if a != "anthropic" else f"{fi(v.get('tokens_per_call_p50'))} tok"
        c, n = comp.get(a, (0, 0))
        rows.append([a, f"{c}/{n}", f2(r.get("recall_full")), f2(r.get("recall_any")), f2(p.get("precision")), vol,
                     fi(o.get("latency_p50")), fi(o.get("latency_p95")), fp(o.get("error_rate")), o.get("calls", 0),
                     o.get("n_429", 0), fc(o.get("cost_usd"), 2)])
    lines.append(table(["arm", "complete sweeps", "recall full", "recall any", "precision", "chars/call p50",
                        "lat p50 ms", "lat p95 ms", "errors", "calls", "429s", "cost"], rows))
    ev = next(iter(rc.values()), {}).get("events_any", 0) if rc else 0
    sw = [s for s in metrics._sweeps(conn).values() if s["day"] == day]
    items = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    ju = metrics.judge_usage(conn, day)
    lines += ["", f"Material events (ground truth) for the day: {ev}. Sweeps: {len(sw)}"
              f" ({sum(s['kind'] == 'full' for s in sw)} full, {sum(s['kind'] == 'news' for s in sw)} news)."
              f" Items in DB: {items}.",
              f"Judge: {ju['runs']} runs, {fi(ju['input_tokens'])} in / {fi(ju['output_tokens'])} out tokens,"
              f" {ju['invalid']} invalid, {ju['error']} errors."]
    return "\n".join(lines) + "\n"


def spot_check_disagreements(root) -> tuple[int, int]:
    marked = total = 0
    d = Path(root) / "spot-check"
    if not d.exists():
        return 0, 0
    for p in sorted(d.glob("*.md")):
        for line in p.read_text().splitlines():
            s = line.strip().lower()
            if s.startswith("- [x]"):
                marked += 1; total += 1
            elif s.startswith("- [ ]"):
                total += 1
    return marked, total


def _spread_events(conn, limit=10):
    hits, _ = metrics._hits(conn)
    arms = metrics._arms(conn)
    evs = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM events WHERE magnitude>=?", (metrics.MATERIAL_MIN,))}
    first = {}
    for h in hits:
        if h["event_id"] in evs:
            k = (h["event_id"], h["arm"])
            if k not in first or h["sweep_started"] < first[k]:
                first[k] = h["sweep_started"]
    rows = []
    for e, ev in evs.items():
        found = {a: first.get((e, a)) for a in arms}
        got = [v for v in found.values() if v]
        if not got:
            continue
        missing = sum(v is None for v in found.values())
        spread = (metrics._ts(max(got)) - metrics._ts(min(got))).total_seconds() / 3600
        rows.append((missing, spread, ev, found))
    rows.sort(key=lambda r: (-r[0], -r[1]))

    def pt(s):
        return metrics._ts(s).astimezone(config.PT).strftime("%m-%d %H:%M") if s else "—"
    return arms, [[ev["symbol"], ev["headline"][:60], ev["magnitude"], pt(ev["event_time"])] + [pt(found[a]) for a in arms]
                  for _, _, ev, found in rows[:limit]]


def variant_days(conn, arm) -> dict:
    """{variant: [days]} for an arm; a day whose calls carry more than one variant is 'mixed'."""
    per = {}
    for r in conn.execute("SELECT s.kind, s.started_at, c.variant FROM calls c JOIN sweeps s ON s.id=c.sweep_id WHERE c.arm=?",
                          (arm,)):
        per.setdefault(metrics.sweep_day(r["kind"], r["started_at"]), set()).add(r["variant"] or "none")
    out = {}
    for d in sorted(per):
        out.setdefault(next(iter(per[d])) if len(per[d]) == 1 else "mixed", []).append(d)
    return out


def _variant_section(conn, arm="tavily", ref=("parallel_advanced", "exa")) -> list[str]:
    vd = variant_days(conn, arm)
    if len([k for k in vd if k != "mixed"]) < 2:
        return []
    rows = []
    for v, ds in vd.items():
        if v == "mixed":
            continue
        rec = {d: metrics.recall(conn, d) for d in ds}
        prec = {d: metrics.precision(conn, d) for d in ds}

        def tot(a, k):
            return sum(rec[d].get(a, {}).get(k, 0) for d in ds)

        def rate(a, num, den):
            n, m = tot(a, num), tot(a, den)
            return n / m if m else None
        hits = sum(prec[d].get(arm, {}).get("hits", 0) for d in ds)

        def wavg(k):
            vals = [(prec[d][arm][k], prec[d][arm]["hits"]) for d in ds if prec[d].get(arm, {}).get(k) is not None]
            w = sum(h for _, h in vals)
            return sum(x * h for x, h in vals) / w if w else None
        rf = rate(arm, "found_full", "events"); ra = rate(arm, "found_any", "events_any")
        rel = [f"{f2(rf / rate(r, 'found_full', 'events')) if rf is not None and rate(r, 'found_full', 'events') else '—'}" for r in ref]
        rows.append([v, f"{ds[0]} → {ds[-1]} ({len(ds)})", f2(rf), f2(ra), *rel, f2(wavg("precision")), fp(wavg("seo_filler")),
                     fp(wavg("dated")), fp(wavg("stale_as_new")), hits])
    mixed = vd.get("mixed", [])
    return ["## Tavily: topic general vs news", "",
            "Tavily switched from topic=general to topic=news at the 2026-12-13 19:30 PT sweep (Mike). Days are compared"
            " only where every Tavily call used one topic" + (f"; mixed day(s) {', '.join(mixed)} are excluded" if mixed else "")
            + ". 'vs X' is Tavily's full-sweep recall divided by X's on the same days, which controls for how hard each day was.", "",
            table(["topic", "days", "recall full", "recall any"] + [f"vs {r}" for r in ref]
                  + ["precision", "SEO filler", "dated hits", "stale-as-new (of dated)", "hits"], rows), ""]


def _pluto_cost_section(op, vo, root) -> list[str]:
    from . import pluto_cost
    vol = pluto_cost.load_volume(root or config.ROOT)
    head = ["## Cost to run Pluto (normal operation)", ""]
    if not vol:
        return head + ["No Pluto volume recorded: run `python3 -m seval pluto-volume`.", ""]
    v, s = vol["venus"], vol["seam"]
    head += [f"Volume, from Pluto's agent_runs for today's watchlist: production venus (Anthropic native) "
             f"{v['searches_per_day']} searches + {v['fetches_per_day']} fetches/day over {v['days']} days to {v['through']}; "
             f"through the provider seam (Parallel shadow) {s['searches_per_day']} + {s['fetches_per_day']}/day over "
             f"{s['days']} day(s) to {s['through']}. Seam providers: central = seam volume, high = venus volume. "
             f"Search price = this run's measured cash per query; fetch = the provider's extract API. "
             f"Month = {pluto_cost.DAYS_PER_MONTH} days, net of monthly free allowances.", ""]
    rows = []
    for a in op:
        if a not in pluto_cost.LIST_SEARCH:
            continue
        e = pluto_cost.estimate(a, op[a]["cost_per_query"], vol)
        c, h = e["central"], e["high"]
        chars = vo.get(a, {}).get("chars_per_call_p50")
        load = (f"~{fi(chars / 4 * c['searches_per_day'])} tok" if chars and a != "anthropic"
                else f"~{fi((vo.get(a, {}).get('tokens_per_call_p50') or 0) * c['searches_per_day'])} tok")
        rows.append([a, fc(e["search_price"]), fi(c["searches_per_day"]), fc(c["per_day"], 2), fc(c["gross_month"], 2),
                     fc(c["net_month"], 2), fc(h["net_month"], 2) if h else "—",
                     c.get("plan") or (f"metered equiv {fc(c['metered_month'], 2)}/mo" if a == "anthropic" else ""),
                     load, e["note"]])
    return head + [table(["provider", "search $/query", "searches/day", "$/day", "$/month gross", "$/month net (central)",
                          "$/month net (high)", "plan", "evidence into Pluto/day", "notes"], rows), ""]


def final(conn, root=None) -> str:
    root = Path(root or config.ROOT)
    rc, pr, vo, op = metrics.recall(conn), metrics.precision(conn), metrics.volume(conn), metrics.ops(conn)
    lv = metrics.liveness(conn)
    arms = sorted(set(op))
    days = sorted({s["day"] for s in metrics._sweeps(conn).values()})
    L = ["# search-eval scorecard (RET-284)", "",
         f"Days: {days[0] if days else '—'} → {days[-1] if days else '—'} ({len(days)}). Arms: {', '.join(arms)}.", ""]
    L += ["## Summary (week)", "", table(
        ["arm", "recall full", "recall any", "precision", "liveness median h", "stale-as-new", "chars/call p50",
         "lat p50 ms", "lat p95 ms", "errors", "cost/query"],
        [[a, f2(rc.get(a, {}).get("recall_full")), f2(rc.get(a, {}).get("recall_any")), f2(pr.get(a, {}).get("precision")),
          fh(lv.get(a, {}).get("median_h")), fp(pr.get(a, {}).get("stale_as_new")),
          fi(vo.get(a, {}).get("chars_per_call_p50")) if a != "anthropic" else f"{fi(vo.get(a, {}).get('tokens_per_call_p50'))} tok",
          fi(op[a]["latency_p50"]), fi(op[a]["latency_p95"]), fp(op[a]["error_rate"]), fc(op[a]["cost_per_query"])]
         for a in arms]), "", "Pluto running cost per provider: see \"Cost to run Pluto\" below.", ""]
    per_day = {d: metrics.recall(conn, d) for d in days}
    L += ["## Recall per day", "", "Recall of material events (magnitude ≥ 3) in the day's full sweep / any sweep.", "",
          table(["day", "events"] + arms,
                [[d, next(iter(per_day[d].values()), {}).get("events", 0)]
                 + [f"{f2(per_day[d].get(a, {}).get('recall_full'))} / {f2(per_day[d].get(a, {}).get('recall_any'))}" for a in arms]
                 for d in days]), ""]
    tpls = sorted({t for a in rc for t in rc[a]["by_template"]})
    L += ["Recall in the full sweep by query template (week):", "",
          table(["arm"] + tpls, [[a] + [f2(rc[a]["by_template"].get(t)) for t in tpls] for a in arms if a in rc]), ""]
    dp = lv.get("_day_precision", {})
    L += ["## Liveness", "", "Hours from event time to the arm's first sweep that returned it (events born in the window,"
          " minute/hour precision). 'first sweep' = found in the first sweep after the event.", "",
          table(["arm", "events", "median h", "p75 h", "first sweep", "never found", "day-precision events", "median days", "never (day)"],
                [[a, lv.get(a, {}).get("n"), fh(lv.get(a, {}).get("median_h")), fh(lv.get(a, {}).get("p75_h")),
                  fp(lv.get(a, {}).get("first_sweep_share")), fp(lv.get(a, {}).get("never_share")),
                  dp.get(a, {}).get("n"), f2(dp.get(a, {}).get("median_d")), fp(dp.get(a, {}).get("never_share"))] for a in arms]), ""]
    L += ["## Stale and misdated", "", table(
        ["arm", "hits", "off-topic", "SEO filler", "dated hits", "misdated (of dated)", "stale-as-new (of dated)",
         "stale coverage (news)", "unjudged"],
        [[a, pr[a]["hits"], fp(pr[a]["off_topic"]), fp(pr[a]["seo_filler"]), fp(pr[a]["dated"]), fp(pr[a]["misdated"]),
          fp(pr[a]["stale_as_new"]),
          fp(pr[a]["stale_coverage"]), fp(pr[a]["unjudged"])] for a in arms if a in pr]), ""]
    L += ["## Evidence volume", "", "Anthropic result text is encrypted: its volume is input tokens per call, not comparable.", "",
          table(["arm", "chars/call p50", "chars/call p10", "chars/hit p50", "tokens/call p50"],
                [[a, fi(vo[a]["chars_per_call_p50"]), fi(vo[a]["chars_per_call_p10"]), fi(vo[a]["chars_per_hit_p50"]),
                  fi(vo[a]["tokens_per_call_p50"])] for a in arms if a in vo]), ""]
    comp_week = {}
    for d in days:
        for a, (c, n) in completeness(conn, d).items():
            cc, nn = comp_week.get(a, (0, 0)); comp_week[a] = (cc + c, nn + n)
    L += ["## Latency, errors and cost", "", "Complete sweeps: sweeps where >= 95% of the queries sent ended ok"
          " (the spec's success test).", "", table(["arm", "complete sweeps"] + [d[5:] for d in days],
          [[a, f"{comp_week.get(a, (0, 0))[0]}/{comp_week.get(a, (0, 0))[1]}"]
           + ["{}/{}".format(*completeness(conn, d).get(a, (0, 0))) for d in days] for a in arms]), "", table(
        ["arm", "calls", "lat p50 ms", "lat p95 ms", "error rate", "429s", "retries", "cash total", "cost/query",
         "metered equiv/query"],
        [[a, op[a]["calls"], fi(op[a]["latency_p50"]), fi(op[a]["latency_p95"]), fp(op[a]["error_rate"]), op[a]["n_429"],
          op[a]["retries"], fc(op[a]["cost_usd"], 2), fc(op[a]["cost_per_query"]), fc(op[a]["metered_equiv_per_query"])] for a in arms]), ""]
    if "anthropic" in op:
        L += [f"Anthropic arm subscription usage: {fi(op['anthropic']['input_tokens'])} input / "
              f"{fi(op['anthropic']['output_tokens'])} output haiku tokens.", ""]
    sd = metrics.seeds(conn)
    L += ["## Seeds", "", "Days on which each arm's full sweep returned the seeded item.", "",
          table(["seed"] + arms, [[s] + [", ".join(d[5:] for d in v.get(a, [])) or "—" for a in arms] for s, v in sd.items()]), ""]
    sp_arms, sp_rows = _spread_events(conn)
    L += ["## Events with the widest spread", "", "Material events, most arms missing first, then the widest gap between"
          " first and last finder. Times are PT of the first sweep that returned it.", "",
          table(["symbol", "event", "mag", "event time"] + sp_arms, sp_rows) if sp_rows else "None.", ""]
    m, t = spot_check_disagreements(root)
    L += ["## Spot-check disagreements", "", f"Mike marked {m} of {t} spot-checked items as wrong.", ""]
    L += _variant_section(conn)
    L += _pluto_cost_section(op, vo, root)
    ju = metrics.judge_usage(conn)
    L += ["## Spend", "", table(["item", "amount"],
          [[f"{a} cash", fc(op[a]["cost_usd"], 2)] for a in arms]
          + [["paid total", fc(sum(op[a]["cost_usd"] for a in arms), 2)],
             ["anthropic arm tokens (subscription)", f"{fi(op.get('anthropic', {}).get('input_tokens'))} in / {fi(op.get('anthropic', {}).get('output_tokens'))} out"],
             ["judge tokens (subscription)", f"{fi(ju['input_tokens'])} in / {fi(ju['output_tokens'])} out over {ju['runs']} runs ({ju['invalid']} invalid, {ju['error']} errors)"]]), ""]
    L += ["## Recommendation", "", "_To be written from the numbers above._", ""]
    return "\n".join(L)
