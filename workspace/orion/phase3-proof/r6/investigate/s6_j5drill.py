# J5XGH: balance grid over ok sigs + adaptive bisection to isolate every tx with a large own delta
from lib import *
import sys, statistics
d = sys.argv[1]; NSEG = int(sys.argv[2]) if len(sys.argv) > 2 else 96
ok = load(f'okJ5_{d}.json')  # ascending [sig, slot, bt]
cache = {}
TXS = {}
def post(i):
    if i not in cache:
        t = tx(ok[i][0]); cache[i] = bal(t, J, 'post'); TXS[i] = t
    return cache[i]
t0 = tx(ok[0][0]); pre0 = bal(t0, J, 'pre'); cache[0] = bal(t0, J, 'post'); TXS[0] = t0
n = len(ok)
grid = sorted(set([0] + [int(n * k / NSEG) for k in range(1, NSEG)] + [n - 1]))
for g in grid: post(g)
segs = [(grid[k], grid[k + 1]) for k in range(len(grid) - 1)]
rates = sorted((post(b) - post(a)) / (b - a) for a, b in segs)
r = statistics.median(rates)
print(d, 'n', n, 'start', pre0 / 1e9, 'end', post(n - 1) / 1e9, 'median rate lamports/tx', r, flush=True)
found = []
calls = [0]
def drill(a, b):
    dl = post(b) - post(a); m = b - a; exp = r * m
    if m == 1:
        if abs(dl) > 10**8: found.append(b)  # leaf, >0.1 SOL own delta
        return
    if dl < 0.3 * exp - 2 * 10**8 or dl > 3 * exp + 5 * 10**8:
        c = (a + b) // 2
        drill(a, c); drill(c, b)
for a, b in segs: drill(a, b)
# first tx itself
if abs(cache[0] - pre0) > 10**8: found.insert(0, 0)
out = {'day': d, 'n_ok': n, 'pre0': pre0, 'post_end': post(n - 1), 'median_rate': r, 'grid': {str(g): [ok[g][2], cache[g]] for g in grid}, 'calls_tx': len(cache), 'found': []}
for i in sorted(set(found)):
    t = TXS[i]; ins, progs = ixs(t); sd = sol_deltas(t)
    rec = {'i': i, 'sig': ok[i][0], 'time': iso(t['blockTime']), 'slot': t['slot'], 'signers': signers(t), 'j5_delta': sd.get(J, 0), 'ins': ins[:8],
           'progs': list(dict.fromkeys(progs)), 'sol_counterparties': {k: v for k, v in sd.items() if abs(v) > 10**7 and k != J},
           'tok': {f'{k[0]}|{k[1]}|{k[2]}': v for k, v in tok_deltas(t).items()}}
    out['found'].append(rec)
    print(rec['time'], round(rec['j5_delta'] / 1e9, 4), [s[:8] for s in rec['signers']], ins[:4], {k[:8]: round(v / 1e9, 4) for k, v in rec['sol_counterparties'].items()}, flush=True)
# residual check: sum of grid deltas = found + small flows
save(f's6_j5_{d}.json', out)
print('tx calls', len(cache), 'found', len(out['found']))
