# resume paging an address's sigs from the oldest sig in an existing file
import sys, json
from lib import sigs, iso
addr, f, maxpages = sys.argv[1], sys.argv[2], int(sys.argv[3])
allr = json.load(open(f)); before = allr[-1]['sig']
for p in range(maxpages):
    r = sigs(addr, 1000, before)
    if not r: break
    allr += [{'sig': x['signature'], 'slot': x['slot'], 't': x.get('blockTime'), 'err': x['err'] is not None} for x in r]
    before = r[-1]['signature']
    print(p, len(allr), iso(r[-1].get('blockTime')), flush=True)
    if p % 10 == 0: json.dump(allr, open(f, 'w'))
    if len(r) < 1000: break
json.dump(allr, open(f, 'w'))
print('done', len(allr), iso(allr[-1]['t']))
