# for each J5 SOL->USDC swap, fetch HDyBe6's txs in the next 120 s and list large USDC moves
from lib import *
import sys
HD = 'HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
res = []
for d in sys.argv[1].split(','):
    o = load(f's6_j5_{d}.json')
    hs = [x for x in load(f'sigs_HDyBe6_{d}.json') if x['err'] is None]
    nd = d[:-2] + '%02d' % (int(d[-2:]) + 1)
    try: hs += [x for x in load(f'sigs_HDyBe6_{nd}.json') if x['err'] is None]
    except Exception: pass
    for r in o['found']:
        if 'BuyExactQuoteInV2' not in r['ins']: continue
        t0 = [x for x in hs if x['signature'] == r['sig']]
        win = [x for x in hs if x['blockTime'] and r['slot'] <= x['slot'] <= r['slot'] + 400 and x['signature'] != r['sig']]
        for x in sorted(win, key=lambda z: z['slot']):
            t = tx(x['signature']); td = tok_deltas(t)
            hd = sum(v for k, v in td.items() if k[0] == HD)
            if abs(hd) >= 10 * 10**6:
                rec = {'day': d, 'swap_sig': r['sig'], 'sig': x['signature'], 'time': iso(t['blockTime']), 'signers': signers(t), 'hd_delta': hd, 'ins': ixs(t)[0][:5],
                       'cp': {f'{k[0]}|{k[1]}|{k[2]}': v for k, v in td.items() if k[0] != HD}}
                res.append(rec)
                print(d, rec['time'], round(hd / 1e6, 2), [s[:8] for s in rec['signers']], rec['ins'], {k.split('|')[0][:8] + '/' + (k.split('|')[1] or '')[:8] + '/' + k.split('|')[2][:4]: round(v / 1e6, 2) for k, v in rec['cp'].items()}, flush=True)
save(f's13_after_swap_{sys.argv[1].replace(",", "_")}.json', res)
