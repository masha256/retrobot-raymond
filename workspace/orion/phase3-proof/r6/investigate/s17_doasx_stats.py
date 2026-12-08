# classify DoAsx txs of a day: top-ups from J5, payouts (DoAsx-signed outflows), trade cashback legs, other
import json, sys, collections, statistics
J='J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5'; DX='DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb'
out = {}
for d in sys.argv[1].split(','):
    rows = [json.loads(l) for l in open(f'tx_DoAsx_{d}.jsonl')]
    rows.sort(key=lambda r: (r['slot'], r['t']))
    c = collections.defaultdict(lambda: [0, 0])
    big = []; payouts = []; payees = collections.Counter(); ins_ctr = collections.Counter()
    for r in rows:
        dsign = DX in r['signers']; jsign = J in r['signers']
        if r['d'] > 0 and jsign and r['jd'] < 0: k = 'topup_from_J5'
        elif r['d'] < 0 and dsign: k = 'payout_DoAsx_signed'
        elif r['d'] > 0: k = 'inflow_other(trade_leg)'
        elif r['d'] < 0: k = 'outflow_not_DoAsx_signed'
        else: k = 'zero'
        c[k][0] += 1; c[k][1] += r['d']
        if k == 'payout_DoAsx_signed':
            payouts.append(-r['d'])
            for a, v in r['big'].items():
                if a != DX and v > 0: payees[a] += 1
            ins_ctr[tuple(r['ins'][:2])] += 1
        if abs(r['d']) > 10**9: big.append([r['t'], r['sig'], r['d'] / 1e9, [s[:8] for s in r['signers']], k, r['ins'][:3], {a[:8]: round(v / 1e9, 3) for a, v in r['big'].items()}])
    first, last = rows[0], rows[-1]
    net = last['post'] - first['pre']
    ps = sorted(payouts)
    res = {'n': len(rows), 'by_kind': {k: [v[0], v[1] / 1e9] for k, v in c.items()}, 'net_first_pre_to_last_post': net / 1e9,
           'payout_n': len(ps), 'payout_sum': sum(ps) / 1e9, 'payout_median': statistics.median(ps) / 1e9 if ps else 0,
           'payout_p90': ps[int(.9 * len(ps))] / 1e9 if ps else 0, 'payout_max': ps[-1] / 1e9 if ps else 0,
           'payout_gt1': sum(1 for p in ps if p > 1e9), 'distinct_payees_gt0.1': len(payees), 'payout_ins': ins_ctr.most_common(4), 'big': big}
    out[d] = res
    print(d, json.dumps({k: v for k, v in res.items() if k != 'big'}, default=str))
    for b in big: print('   ', b)
json.dump(out, open('s17_doasx_stats_' + sys.argv[1].replace(',', '_') + '.json', 'w'), indent=1, default=str)
