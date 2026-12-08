# signature lists per address over UTC days
from lib import *
import sys
B = load('bounds.json')
def window(addr, s0, s1):
    before, _, _ = block_first_sig(s1)
    out = []
    while True:
        r = sigs(addr, 1000, before=before)
        for x in r:
            if x['slot'] < s0: return out
            out.append(x)
        if len(r) < 1000: return out
        before = r[-1]['signature']
days = sys.argv[2].split(',')
addr = sys.argv[1]
for d in days:
    nd = {'2026-12-01': '2026-12-02', '2026-12-02': '2026-12-03', '2026-12-03': '2026-12-04', '2026-12-04': '2026-12-05', '2026-12-05': '2026-12-06', '2026-12-06': '2026-12-07', '2026-12-07': '2026-12-08'}[d]
    w = window(addr, B[d], B[nd])
    save(f'sigs_{addr[:6]}_{d}.json', w)
    print(addr[:6], d, len(w), 'ok', sum(1 for x in w if x['err'] is None))
