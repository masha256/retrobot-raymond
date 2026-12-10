# page an address's signatures back from a boundary block to its start; save
import sys, json
from lib import sigs, iso, block_first_sig
addr, out, startslot = sys.argv[1], sys.argv[2], int(sys.argv[3])
maxpages = int(sys.argv[4]) if len(sys.argv) > 4 else 60
before, s, t = block_first_sig(startslot)
print('start', s, iso(t), flush=True)
allr = []
for p in range(maxpages):
    r = sigs(addr, 1000, before)
    if not r: break
    allr += [{'sig': x['signature'], 'slot': x['slot'], 't': x.get('blockTime'), 'err': x['err'] is not None} for x in r]
    before = r[-1]['signature']
    print(p, len(allr), iso(r[-1].get('blockTime')), flush=True)
    json.dump(allr, open(out, 'w'))
    if len(r) < 1000: break
json.dump(allr, open(out, 'w'))
print('done', len(allr), iso(allr[-1]['t']) if allr else None)
