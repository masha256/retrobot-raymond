import json, os
seen = {}
for fn in ['tx_DoAsx_2026-12-03.jsonl'] + [f'tx_DoAsx_2026-12-03.shard{k}.jsonl' for k in range(3)]:
    for l in open(fn):
        r = json.loads(l); seen[r['sig']] = l if l.endswith('\n') else l + '\n'
ok = [x['signature'] for x in json.load(open('sigs_DoAsxP_2026-12-03.json')) if x['err'] is None]
print('merged', len(seen), 'expected', len(ok), 'missing', len(set(ok) - set(seen)))
open('tx_DoAsx_2026-12-03.jsonl', 'w').write(''.join(seen[s] for s in ok if s in seen))
for k in range(3): os.remove(f'tx_DoAsx_2026-12-03.shard{k}.jsonl')
