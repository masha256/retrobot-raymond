# J5's USDC ATA HDyBe6: day start/end balances + adaptive bisection for large own deltas (>= 50 USDC)
from lib import *
import sys, statistics
A = 'HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
def tbal(t, side):
    ks = keys(t); i = ks.index(A)
    for b in t['meta'].get(side + 'TokenBalances') or []:
        if b['accountIndex'] == i:
            assert b['mint'] == USDC; return int(b['uiTokenAmount']['amount'])
    return 0
for d in sys.argv[1].split(','):
    ok = [x for x in load(f'sigs_HDyBe6_{d}.json') if x['err'] is None][::-1]
    cache = {}; TX = {}
    def post(i):
        if i not in cache:
            t = tx(ok[i]['signature']); cache[i] = tbal(t, 'post'); TX[i] = t
        return cache[i]
    t0 = tx(ok[0]['signature']); pre0 = tbal(t0, 'pre'); cache[0] = tbal(t0, 'post'); TX[0] = t0
    n = len(ok); NSEG = 48
    grid = sorted(set([0] + [int(n * k / NSEG) for k in range(1, NSEG)] + [n - 1]))
    for g in grid: post(g)
    segs = [(grid[k], grid[k + 1]) for k in range(len(grid) - 1)]
    r = statistics.median([(post(b) - post(a)) / (b - a) for a, b in segs])
    found = []
    def drill(a, b):
        dl = post(b) - post(a); m = b - a; exp = r * m
        if m == 1:
            if abs(dl) >= 50 * 10**6: found.append(b)
            return
        if dl < 0.3 * exp - 20 * 10**6 or dl > 3 * exp + 50 * 10**6:
            c = (a + b) // 2; drill(a, c); drill(c, b)
    for a, b in segs: drill(a, b)
    if abs(cache[0] - pre0) >= 50 * 10**6: found.insert(0, 0)
    out = {'day': d, 'n_ok': n, 'pre0': pre0, 'post_end': post(n - 1), 'median_rate': r, 'found': []}
    print(d, 'n', n, 'start', pre0 / 1e6, 'end', post(n - 1) / 1e6, 'rate', r / 1e6, flush=True)
    for i in sorted(set(found)):
        t = TX[i]; ins, progs = ixs(t); sd = sol_deltas(t)
        dl = tbal(t, 'post') - tbal(t, 'pre')
        rec = {'sig': ok[i]['signature'], 'time': iso(t['blockTime']), 'signers': signers(t), 'usdc_delta': dl, 'ins': ins[:8], 'progs': list(dict.fromkeys(progs)),
               'sol': {k: v for k, v in sd.items() if abs(v) > 10**7}, 'tok': {f'{k[0]}|{k[1]}|{k[2]}': v for k, v in tok_deltas(t).items()}}
        out['found'].append(rec)
        usdc_cp = {k.split('|')[1][:8] + '/' + k.split('|')[0][:6]: v / 1e6 for k, v in rec['tok'].items() if k.endswith(USDC) and not k.startswith(A)}
        print(' ', rec['time'], round(dl / 1e6, 2), [s[:8] for s in rec['signers']], ins[:3], 'sol', {k[:8]: round(v / 1e9, 3) for k, v in rec['sol'].items()}, 'usdc cp', usdc_cp, flush=True)
    out['calls'] = len(cache)
    save(f's9_usdc_{d}.json', out)
