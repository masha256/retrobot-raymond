import json, sys, time
sys.path.insert(0, '/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/c')
from probe_lib import *

day = sys.argv[1]
atas = sys.argv[2].split(',')
t0 = time.time()
seek = seek_sig((datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat())[0]
res = {'day': day, 'atas': [], 'burned_tokens': 0.0, 'burn_txs': 0, 'tx_read': 0}
for a in atas:
    sigs, pages = day_sigs(a, day, seek=seek)
    ok = [s for s in sigs if s['err'] is None]
    b = 0.0
    nb = 0
    for s in ok:
        x, _ = burned_in(s['signature'])
        res['tx_read'] += 1
        if x:
            b += x
            nb += 1
    res['atas'].append({'ata': a, 'sigs': len(sigs), 'ok': len(ok), 'pages': pages, 'burned': b, 'burn_txs': nb})
    res['burned_tokens'] += b
    res['burn_txs'] += nb
    print(json.dumps(res['atas'][-1]), flush=True)
res['calls'] = CALLS['sol']
res['secs'] = round(time.time() - t0)
json.dump(res, open(f'/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/c/burns-by-ata-{day}.json', 'w'), indent=1)
print(json.dumps(res))
