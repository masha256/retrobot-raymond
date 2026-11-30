#!/usr/bin/env python3
"""Shadow-proof helper for Pluto: strip another agent's day from a scratch copy, then compare.

usage:
  shadow.py prep    <copy dir> <N> <YYYY-MM-DD>   export that day's reads+snapshots to gordon-N.json, then delete them
  shadow.py compare <copy dir> <N> <YYYY-MM-DD>   print a markdown side-by-side (other agent vs pluto run)

Only ever point it at a scratch COPY made with sqlite `.backup`, never at a live pluto.sqlite.
"""
import json, sqlite3, sys

mode, S, N, D = sys.argv[1:5]
db = sqlite3.connect(f"{S}/pluto.sqlite"); db.row_factory = sqlite3.Row
q = lambda s, *a: [dict(r) for r in db.execute(s, a)]

if mode == "prep":
    out = {
        "regime": q("select * from regime_reads where date=? and superseded_at is null", D),
        "assets": q("select m.symbol,a.* from asset_reads a join markets m using(market_id) "
                    "where a.date=? and a.superseded_at is null", D),
        "inertia": q("select m.symbol,s.inertia,s.components_json from inertia_snapshots s "
                     "join markets m using(market_id) where s.date=?", D),
    }
    json.dump(out, open(f"{S}/gordon-{N}.json", "w"), indent=1)
    print("exported", len(out["regime"]), len(out["assets"]), len(out["inertia"]))
    for t in ("inertia_snapshots", "asset_reads", "regime_reads"):  # FK order
        print(t, db.execute(f"delete from {t} where date=?", (D,)).rowcount)
    db.commit()
    print("now check: pluto brief --dir <copy> shows regime_read_today false and every market missing")
    sys.exit(0)

g = json.load(open(f"{S}/gordon-{N}.json"))
p_reg = q("select * from regime_reads where date=? and superseded_at is null", D)
p_assets = {r["symbol"]: r for r in q("select m.symbol,a.* from asset_reads a join markets m using(market_id) "
                                      "where a.date=? and a.superseded_at is null", D)}
p_inertia = {r["symbol"]: r for r in q("select m.symbol,s.inertia from inertia_snapshots s "
                                       "join markets m using(market_id) where s.date=?", D)}
g_assets = {r["symbol"]: r for r in g["assets"]}
g_inertia = {r["symbol"]: r for r in g["inertia"]}
daily = q("select * from daily_runs where day=? order by id", D)
runs = q("select m.symbol, r.* from agent_runs r left join markets m using(market_id) "
         "where r.daily_run_id=? order by r.id", daily[-1]["id"]) if daily else []

sgn = lambda x: (x > 0) - (x < 0)
out = []; P = out.append
gr = g["regime"][0] if g["regime"] else {}
pr = p_reg[0] if p_reg else {}
P(f"## Shadow day {N}: {D}\n")
P("| | Other agent | Pluto (in-process) |\n|---|---|---|")
P(f"| Regime | {gr.get('regime')} {gr.get('confidence')} | {pr.get('regime')} {pr.get('confidence')} |")
if pr.get("headline"):
    P(f"| Pluto headline | | {pr['headline']} |")
P("")
keys = ("catalyst", "technical", "macro_alignment")
agree = dict.fromkeys(keys, 0); exact = dict(agree); within2 = dict(agree)
rows, big, n, isg, inn = [], [], 0, 0, 0
for sym in sorted(set(g_assets) | set(p_assets)):
    a, b = g_assets.get(sym), p_assets.get(sym)
    if not a or not b:
        rows.append(f"| {sym} | {'missing' if not a else ''} | {'missing' if not b else ''} | | |"); continue
    n += 1; cells = []
    for k in keys:
        same = sgn(a[k]) == sgn(b[k])
        agree[k] += same; exact[k] += a[k] == b[k]; within2[k] += abs(a[k] - b[k]) <= 2
        cells.append(f"{a[k]:+d} / {b[k]:+d}{'' if same else ' ⚠'}")
    gi, pi = g_inertia.get(sym, {}).get("inertia"), p_inertia.get(sym, {}).get("inertia")
    if gi is not None and pi is not None:
        inn += 1; isg += sgn(round(gi, 6)) == sgn(round(pi, 6))
    fmt = lambda x: "-" if x is None else round(x, 2)
    rows.append(f"| {sym} | {' | '.join(cells)} | {fmt(gi)} / {fmt(pi)} |")
    for who, r in (("other", a), ("Pluto", b)):
        if abs(r["catalyst"]) >= 7:
            big.append(f"- **{sym}**, {who} {r['catalyst']:+d}: {r['catalyst_rationale'][:300]}")
P(f"**Sign agreement over {n} markets:** catalyst {agree['catalyst']}/{n}, technical {agree['technical']}/{n}, "
  f"macro {agree['macro_alignment']}/{n}; inertia sign {isg}/{inn}.")
P(f"**Exact:** " + ", ".join(f"{k} {exact[k]}" for k in keys) + ". **Within ±2:** " + ", ".join(f"{k} {within2[k]}" for k in keys) + ".\n")
if daily:
    d = daily[-1]
    P(f"**Run:** outcome `{d['outcome']}` (failed step {d['failed_step']}), {d['started_at']} → {d['ended_at']}. {d['error'] or ''}")
if runs:
    oc = {}
    for r in runs: oc[r["outcome"]] = oc.get(r["outcome"], 0) + 1
    P("**Agent runs:** " + ", ".join(f"{k}={v}" for k, v in oc.items()) + f" (total {len(runs)}).")
    tk = ("requests", "input_tokens", "cache_read_tokens", "output_tokens", "web_searches", "web_fetches")
    P("**Totals:** " + ", ".join(f"{k} {sum(r[k] for r in runs):,}" for k in tk) + ".")
    for r in runs:
        if r["outcome"] != "completed":
            P(f"- {r['kind']} {r['symbol'] or ''} attempt {r['attempt']}: {r['outcome']}: {str(r['detail'] or '')[:200]}")
P("\n| Market | Catalyst O / P | Technical O / P | Macro O / P | Inertia O / P |\n|---|---|---|---|---|")
out += rows
P("\n### Big catalysts (|score| ≥ 7)\n")
out += big or ["none"]
print("\n".join(out))
