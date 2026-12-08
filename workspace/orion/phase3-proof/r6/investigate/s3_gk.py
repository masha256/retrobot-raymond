# fetch every GKFwoa / 78hoB tx 12-01..12-04 and summarise
from lib import *
res = []
for a in (GK, BB):
    for d in ['2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04']:
        for x in load(f'sigs_{a[:6]}_{d}.json'):
            t = tx(x['signature'])
            sd = {k: v / 1e9 for k, v in sol_deltas(t).items() if abs(v) > 1e6}
            td = {f'{k[0][:6]}/{(k[1] or "")[:6]}/{k[2][:6]}': v for k, v in tok_deltas(t).items()}
            ins, progs = ixs(t)
            r = {'addr': a[:6], 'day': d, 'sig': x['signature'], 'time': iso(t['blockTime']), 'err': x['err'] is not None, 'signers': signers(t), 'ins': ins[:6], 'progs': list(dict.fromkeys(progs)), 'sol': sd, 'tok': td}
            res.append(r)
            print(r['addr'], r['time'], r['err'], [s[:6] for s in r['signers']], r['ins'][:4], {k[:6]: round(v, 3) for k, v in sd.items()}, td if len(str(td)) < 300 else str(td)[:300])
save('s3_gk_bb.json', res)
