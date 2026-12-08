# full getTransaction scan of DoAsx's ok txs for given days; compact jsonl per tx (resumable)
from lib import *
import sys
for d in sys.argv[1].split(','):
    fn = D + f'tx_DoAsx_{d}.jsonl'
    done = set()
    if os.path.exists(fn):
        for l in open(fn): done.add(json.loads(l)['sig'])
    S = [x for x in load(f'sigs_DoAsxP_{d}.json') if x['err'] is None and x['signature'] not in done]
    with open(fn, 'a') as f:
        for x in S:
            t = tx(x['signature'])
            ins, progs = ixs(t)
            sd = sol_deltas(t)
            r = {'sig': x['signature'], 't': t['blockTime'], 'slot': t['slot'], 'signers': signers(t), 'd': sd.get(DX, 0), 'jd': sd.get(J, 0),
                 'pre': bal(t, DX, 'pre'), 'post': bal(t, DX, 'post'), 'ins': ins[:8], 'progs': list(dict.fromkeys(progs)),
                 'big': {k: v for k, v in sd.items() if abs(v) > 10**8}, 'n_keys': len(keys(t))}
            f.write(json.dumps(r) + '\n')
    print(d, 'done', len(S))
