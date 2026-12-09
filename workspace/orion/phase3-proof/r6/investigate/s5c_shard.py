# sharded DoAsx scan: day, shard k of n, own output file
from lib import *
import sys
d, k, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
fn = D + f'tx_DoAsx_{d}.shard{k}.jsonl'
done = set()
if os.path.exists(fn):
    for l in open(fn): done.add(json.loads(l)['sig'])
S = [x for i, x in enumerate(load(f'sigs_DoAsxP_{d}.json')) if x['err'] is None and i % n == k and x['signature'] not in done]
with open(fn, 'a') as f:
    for x in S:
        t = tx(x['signature']); ins, progs = ixs(t); sd = sol_deltas(t)
        f.write(json.dumps({'sig': x['signature'], 't': t['blockTime'], 'slot': t['slot'], 'signers': signers(t), 'd': sd.get(DX, 0), 'jd': sd.get(J, 0),
                            'pre': bal(t, DX, 'pre'), 'post': bal(t, DX, 'post'), 'ins': ins[:8], 'progs': list(dict.fromkeys(progs)),
                            'big': {a: v for a, v in sd.items() if abs(v) > 10**8}, 'n_keys': len(keys(t))}) + '\n')
print(d, k, 'done', len(S))
