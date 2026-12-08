# every Y112Hn (USDC ATA of EkEoy) tx 12-01..12-07: classify inflow source
from lib import *
Y = 'Y112HnGYngcMG6NX6wLSUUzKKJeqzKaGRz8V6fSu198'
HD = 'HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
out = {}
for d in ['2026-12-0%d' % i for i in range(1, 8)]:
    rows = []
    for x in load(f'sigs_Y112Hn_{d}.json'):
        if x['err'] is not None: continue
        t = tx(x['signature']); td = tok_deltas(t)
        yd = sum(v for k, v in td.items() if k[0] == Y)
        src = {f'{k[0]}|{k[1]}|{k[2]}': v for k, v in td.items() if v < 0}
        rows.append({'sig': x['signature'], 'time': iso(t['blockTime']), 'signers': signers(t), 'y_delta': yd, 'src': src, 'ins': ixs(t)[0][:5],
                     'from_hd': td.get((HD, J, USDC), 0)})
    out[d] = rows
    fromhd = sum(-r['from_hd'] for r in rows if r['from_hd'] < 0)
    sg = {}
    for r in rows: sg[r['signers'][0][:8]] = sg.get(r['signers'][0][:8], 0) + r['y_delta']
    print(d, len(rows), 'from HDyBe6', fromhd / 1e6, 'net Y', sum(r['y_delta'] for r in rows) / 1e6, 'by first signer', {k: round(v / 1e6, 1) for k, v in sorted(sg.items(), key=lambda z: -abs(z[1]))[:8]}, flush=True)
save('s11_y112.json', out)
