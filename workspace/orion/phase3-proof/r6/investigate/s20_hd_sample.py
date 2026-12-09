# sample 8 ok HDyBe6 txs on 12-05: what credits USDC to J5's USDC ATA?
from lib import *
import random
HD = 'HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
S = [x for x in load('sigs_HDyBe6_2026-12-05.json') if x['err'] is None]
random.seed(7); res = []
for x in random.sample(S, 8):
    t = tx(x['signature']); td = tok_deltas(t); ins, progs = ixs(t)
    hd = sum(v for k, v in td.items() if k[0] == HD)
    usdc_moves = sorted(((v, k[1]) for k, v in td.items() if k[2] == USDC), key=lambda z: z[0])
    r = {'sig': x['signature'], 'time': iso(t['blockTime']), 'hd_usdc': hd / 1e6, 'signers': signers(t), 'ins': ins[:6], 'progs': list(dict.fromkeys(progs)), 'usdc_moves': [[v / 1e6, o] for v, o in usdc_moves]}
    res.append(r); print(r['time'], r['hd_usdc'], [s[:6] for s in r['signers']], ins[:5], [p[:6] for p in r['progs']], [[round(v, 3), (o or '')[:6]] for v, o in r['usdc_moves']][:5])
save('s20_hd_sample.json', res)
