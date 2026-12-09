#!/usr/bin/env python3
"""Side-by-side of Gordon's reads (exported JSON) vs Pluto's in-process reads (scratch DB).

usage: compare.py <scratch dir> <N> <date>
"""
import json, sqlite3, sys

S, N, D = sys.argv[1], sys.argv[2], sys.argv[3]
g = json.load(open(f"{S}/venus-{N}.json"))
db = sqlite3.connect(f"{S}/pluto.sqlite"); db.row_factory = sqlite3.Row
q = lambda s, *a: [dict(r) for r in db.execute(s, a)]

p_reg = q("select * from regime_reads where date=? and superseded_at is null", D)
p_assets = {r["symbol"]: r for r in q(
    "select m.symbol,a.* from asset_reads a join markets m using(market_id) where a.date=? and a.superseded_at is null", D)}
p_inertia = {r["symbol"]: r for r in q(
    "select m.symbol,s.inertia from inertia_snapshots s join markets m using(market_id) where s.date=?", D)}
g_assets = {r["symbol"]: r for r in g["assets"]}
g_inertia = {r["symbol"]: r for r in g["inertia"]}
daily = q("select * from daily_runs where day=? order by id", D)
runs = q("select m.symbol, r.* from agent_runs r left join markets m using(market_id) "
         "where r.daily_run_id=? order by r.id", daily[-1]["id"]) if daily else []

sgn = lambda x: (x > 0) - (x < 0)
out = []
P = out.append
gr = g["regime"][0] if g["regime"] else {}
pr = p_reg[0] if p_reg else {}
P(f"## Shadow day {N}: {D}\n")
P("| | venus (Anthropic tools) | branch (Parallel) |\n|---|---|---|")
P(f"| Regime | {gr.get('regime')} {gr.get('confidence')} | {pr.get('regime')} {pr.get('confidence')} |")
if pr.get("headline"):
    P(f"| Pluto headline | | {pr['headline']} |")
P("")

rows, agree = [], {"catalyst": 0, "technical": 0, "macro_alignment": 0}
exact = dict(agree); within2 = dict(agree); n = 0
big = []
inertia_sign = 0; inertia_n = 0
for sym in sorted(set(g_assets) | set(p_assets)):
    a, b = g_assets.get(sym), p_assets.get(sym)
    if not a or not b:
        rows.append(f"| {sym} | {'missing' if not a else ''} | {'missing' if not b else ''} |||||")
        continue
    n += 1
    cells = []
    for k in agree:
        same = sgn(a[k]) == sgn(b[k])
        agree[k] += same; exact[k] += a[k] == b[k]; within2[k] += abs(a[k] - b[k]) <= 2
        cells.append(f"{a[k]:+d} / {b[k]:+d}{'' if same else ' ⚠'}")
    gi, pi = g_inertia.get(sym, {}).get("inertia"), p_inertia.get(sym, {}).get("inertia")
    if gi is not None and pi is not None:
        inertia_n += 1; inertia_sign += sgn(round(gi, 6)) == sgn(round(pi, 6))
    rows.append(f"| {sym} | {' | '.join(cells)} | {gi if gi is None else round(gi,2)} / {pi if pi is None else round(pi,2)} |")
    for who, r in (("venus", a), ("branch", b)):
        if abs(r["catalyst"]) >= 7:
            big.append(f"- **{sym}**, {who} {r['catalyst']:+d}: {r['catalyst_rationale'][:300]}")

P(f"**Sign agreement over {n} markets:** catalyst {agree['catalyst']}/{n}, technical {agree['technical']}/{n}, "
  f"macro {agree['macro_alignment']}/{n}; inertia sign {inertia_sign}/{inertia_n}.")
P(f"**Exact match:** catalyst {exact['catalyst']}, technical {exact['technical']}, macro {exact['macro_alignment']}. "
  f"**Within ±2:** catalyst {within2['catalyst']}, technical {within2['technical']}, macro {within2['macro_alignment']}.\n")

if daily:
    d = daily[-1]
    P(f"**Run:** outcome `{d.get('outcome')}` (failed step {d.get('failed_step')}), started {d.get('started_at')}, ended {d.get('ended_at')}.")
if runs:
    tot = lambda k: sum((r.get(k) or 0) for r in runs)
    outcomes = {}
    for r in runs: outcomes[r["outcome"]] = outcomes.get(r["outcome"], 0) + 1
    keys = [k for k in runs[0] if any(t in k for t in ("token", "search", "fetch", "request"))]
    P("**Agent runs:** " + ", ".join(f"{k}={v}" for k, v in outcomes.items()) + f" (total {len(runs)}).")
    P("**Totals:** " + ", ".join(f"{k} {tot(k):,}" for k in keys) + ".")
    bad = [r for r in runs if r["outcome"] != "completed"]
    for r in bad:
        P(f"- non-completed: {r['kind']} {r.get('symbol') or ''} attempt {r['attempt']}: {r['outcome']}: {str(r.get('detail') or '')[:200]}")
    # per-run distribution, to judge budgets
    a = sorted(r["requests"] for r in runs if r["kind"] == "asset")
    if a:
        P(f"**Asset run requests:** min {a[0]}, median {a[len(a)//2]}, max {a[-1]}.")
P("")
P("| Market | Catalyst V / B | Technical V / B | Macro V / B | Inertia V / B |\n|---|---|---|---|---|")
out += rows
P("\n### Big catalysts (|score| ≥ 7)\n")
out += big or ["none"]
print("\n".join(out))
