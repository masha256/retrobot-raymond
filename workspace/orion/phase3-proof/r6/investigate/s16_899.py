# every 899bw (USDC ATA of E6HyA4) tx 12-01..12-07
from lib import *
A = '899bwzifM2yhweQcM7hvPAFRv3ju2wGdhPuycBnS4aVW'; HD = 'HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
out = {}
for d in ['2026-12-0%d' % i for i in range(1, 8)]:
    rows = []
    for x in load(f'sigs_899bwz_{d}.json'):
        if x['err'] is not None: continue
        t = tx(x['signature']); td = tok_deltas(t)
        rows.append({'sig': x['signature'], 'time': iso(t['blockTime']), 'signers': signers(t), 'a_delta': sum(v for k, v in td.items() if k[0] == A),
                     'from_hd': -td.get((HD, J, USDC), 0), 'ins': ixs(t)[0][:5], 'cp': {f'{k[0]}|{k[1]}|{k[2]}': v for k, v in td.items() if k[0] != A}})
    out[d] = rows
    fh = sum(r['from_hd'] for r in rows if r['from_hd'] > 0)
    oth_in = [(r['time'], [s[:8] for s in r['signers']], r['a_delta'] / 1e6) for r in rows if r['a_delta'] > 0 and r['from_hd'] <= 0]
    outs = [(r['time'], [s[:8] for s in r['signers']], r['a_delta'] / 1e6, {k.split('|')[1][:8]: v / 1e6 for k, v in r['cp'].items() if v > 0}) for r in rows if r['a_delta'] < 0]
    print(d, len(rows), 'from HDyBe6', round(fh / 1e6, 2), 'n', sum(1 for r in rows if r['from_hd'] > 0), '| other inflows', oth_in[:5], '| outflows', outs[:6], flush=True)
save('s16_899.json', out)
