# aggregate per-day Terminal reconciliation 12-01..12-07
import json, os, re
J='J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5'; DX='DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb'
GK='GKFwoagcyRMbgTurc11uSkzrh79AgrL72bF6M7JJaMvu'; BB='78hoB7emUo7zF5kdNf9TFxzpLRKCy8Jgft5cu69Byuax'; HD='HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
rows = {r['day']: r for r in json.load(open('../rows.json')) if r['metric_key'] == 'flow_usd.terminal_fees'}
DL = {}
for l in open('../acceptance.txt'):
    m = re.search(r'(2026-12-0\d): .*Terminal (-?[\d,]+) vs (-?[\d,]+)', l)
    if m: DL[m.group(1)] = float(m.group(3).replace(',', ''))
y112 = json.load(open('s11_y112.json')); b899 = json.load(open('s16_899.json'))
out = {}
print('day | backfill SOL | swaps n/SOL | other J5 out | corrected SOL | price | corrected USD | DL USD | diff | topups | sweeps | J5 gross in | USDC: swap in, ->899bw, ->Y112, dHD, direct USDC fee')
for i in range(1, 8):
    d = '2026-12-0%d' % i
    if not os.path.exists(f's6_j5_{d}.json'): continue
    o = json.load(open(f's6_j5_{d}.json'))
    bf = float(rows[d]['amount']); price = rows[d]['value'] / bf
    top = swaps = sweeps = other = 0; nsw = 0; swusdc = 0; others = []
    for r in o['found']:
        a = -r['j5_delta'] / 1e9; cp = r['sol_counterparties']
        if DX in cp: top += a
        elif 'BuyExactQuoteInV2' in r['ins']:
            swaps += a; nsw += 1; swusdc += sum(v for k, v in r['tok'].items() if k.startswith(HD)) / 1e6
        elif GK in cp or BB in cp: sweeps += a
        else: other += a; others.append([r['time'], r['sig'], a, list(cp)])
    net = (o['post_end'] - o['pre0']) / 1e9
    gross = net + top + swaps + sweeps + other
    corr = bf + swaps + other
    u = json.load(open(f's9_usdc_{d}.json'))
    dhd = (u['post_end'] - u['pre0']) / 1e6
    to899 = sum(r['from_hd'] for r in b899[d] if r['from_hd'] > 0) / 1e6
    toy = sum(-r['from_hd'] for r in y112[d] if r['from_hd'] < 0) / 1e6
    direct = dhd - swusdc + to899 + toy
    usd = corr * price
    rec = dict(backfill_sol=bf, swaps_n=nsw, swaps_sol=swaps, swaps_usdc=swusdc, other_j5_out_sol=other, other_j5_out=others, corrected_sol=corr, price=price,
               corrected_usd=usd, dl_usd=DL.get(d), diff_pct=(usd / DL[d] - 1) * 100 if d in DL else None, topups_sol=top, sweeps_sol=sweeps, j5_net=net, j5_gross_in=gross,
               usdc_to_899bw=to899, usdc_to_Y112=toy, usdc_hd_delta=dhd, usdc_direct_fee=direct,
               alt_usd_backfill_plus_usdc_out=bf * price + to899 + toy + dhd, n_found=len(o['found']), drill_tx_calls=o['calls_tx'])
    out[d] = rec
    print(f"{d} | {bf:.2f} | {nsw}/{swaps:.2f} | {other:.2f} | {corr:.2f} | {price:.2f} | {usd:,.0f} | {DL.get(d):,.0f} | {rec['diff_pct']:+.1f}% | {top:.2f} | {sweeps:.2f} | {gross:.1f} | {swusdc:,.0f}, {to899:,.0f}, {toy:,.0f}, {dhd:,.0f}, {direct:,.0f} | alt {rec['alt_usd_backfill_plus_usdc_out']:,.0f}")
json.dump(out, open('s18_terminal_reconciliation.json', 'w'), indent=1)
