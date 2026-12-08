# Mayhem second SweepFees txs: token deltas per mint/owner
from lib import *
S = {'2026-12-01': 'QGfpb13nNyPeMoeyWC2exz5WNDuurYFZdZufBLTKfiMLvt3w6Gi8EZGTTpiSZCxRFYMyKUtYySJyzuYnkEgEat4',
 '2026-12-02': '2nQqYndFKmrhYEcoXtxoRU2AyPwm6Avszy7fW859FX2Czpvd2b7G5XtYHfvqRzhY1QJ1zHkh7AtnutVZ2ePNi88y',
 '2026-12-03': '4exVwnbaGJdtaYbbkExA5WHe84LfDoq7QWmRXGgjuwUoh1Gic3TNoA92B245zfBB54Teip6v95BpHQX9a2PsTqCL',
 '2026-12-04': '4nEP98GZNz1VkeQw5wD24QzucoGutVVYPuFisPXnuRxSk51xNT56rhVFvnFW4visYbKpBrRjb2tmqrqGRGNtMNg7',
 '2026-12-05': '4BxBev6Aw3Gq5AifpobNZsPU2BGVU5aCLbnFNyqSUPmh5LbEm4kk6Uzcirx6sLSJtxct329cLmvcMQRrig6Khtzt',
 '2026-12-06': 'fkieWgJn2mcYD1ZkKkVsjxUnsmS1ULNbrjQftafSLxC1QYhotYEVGBMAope8BQXZFYDc73xitLTcfKu8UyzN3p1',
 '2026-12-07': '59QjRES3U4MUjWAGbvwHi32voE92qLGassEEUry39WDfzM5RD2gy1y6yNR9eqzV1VsawbCebVCnJ8yZEHHNR2PU3'}
SOLUSD = {'2026-12-01': 57296, '2026-12-02': 50854, '2026-12-03': 49044, '2026-12-04': 58202, '2026-12-05': 42655, '2026-12-06': 36896, '2026-12-07': 51398}
AGENT = 'Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA'
res = {}
for d, s in S.items():
    t = tx(s)
    td = tok_deltas(t)
    ins, progs = ixs(t)
    mints = {}
    drops = {}; gains = {}
    for (acct, owner, mint), v in td.items():
        mints.setdefault(mint, 0)
        if v < 0: drops.setdefault(mint, []).append([acct, owner, v])
        else: gains.setdefault(mint, []).append([acct, owner, v])
    usdc_drop = -sum(v for a, o, v in drops.get(USDC, []))
    usdc_gain = sum(v for a, o, v in gains.get(USDC, []))
    sd = {k: v for k, v in sol_deltas(t).items()}
    r = {'sig': s, 'time': iso(t['blockTime']), 'slot': t['slot'], 'err': t['meta']['err'], 'signers': signers(t), 'ins': ins, 'progs': progs,
         'usdc_swept_raw': usdc_drop, 'usdc_to_agent_raw': usdc_gain, 'usdc_drops': drops.get(USDC, []), 'usdc_gains': gains.get(USDC, []),
         'other_mints': {m: [drops.get(m, []), gains.get(m, [])] for m in set(drops) | set(gains) if m != USDC},
         'sol_deltas': sd, 'n_token_balances_pre': len(t['meta'].get('preTokenBalances') or [])}
    res[d] = r
    print(d, r['time'], r['err'], [x[:6] for x in r['signers']], ins, 'USDC swept', usdc_drop / 1e6, 'to', [(a[:6], (o or '')[:6], v / 1e6) for a, o, v in gains.get(USDC, [])],
          'n_drops', len(drops.get(USDC, [])), 'other mints', list(r['other_mints'])[:5], 'sol', {k[:6]: v for k, v in sd.items()},
          'SOL-Mayhem USD', SOLUSD[d], 'ratio', round(usdc_drop / 1e6 / SOLUSD[d], 4))
save('s4_mayhem_usdc.json', res)
