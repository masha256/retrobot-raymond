"""Fetch every ok tx in a saved sigs file; store compact per-tx record (resumable). usage: txscan.py sigsfile outfile"""
from lib import *
import json, sys, os
sf, of = sys.argv[1], sys.argv[2]
S = [x for x in json.load(open(sf)) if x['err'] is None]
done = {}
if os.path.exists(of):
    for l in open(of):
        r = json.loads(l); done[r['sig']] = 1
f = open(of, 'a')
n = 0
for i, x in enumerate(S):
    if x['signature'] in done:
        continue
    try:
        t = tx(x['signature'])
    except Exception as e:
        f.write(json.dumps({'sig': x['signature'], 'error': str(e)[:200]}) + '\n'); continue
    n += 1
    ks = keys(t)
    sol = [[k, po - pr] for k, pr, po in zip(ks, t['meta']['preBalances'], t['meta']['postBalances']) if po != pr]
    tok = [[k[0], k[1], ks[k[2]], v] for k, v in tok_deltas(t).items() if v]
    progs = sorted(set(ks[ix['programIdIndex']] if 'programIdIndex' in ix else ix.get('programId') for ix in t['transaction']['message']['instructions']))
    ins = [l[len('Program log: Instruction: '):] for l in t['meta']['logMessages'] if l.startswith('Program log: Instruction: ')][:12]
    f.write(json.dumps({'sig': x['signature'], 'bt': t['blockTime'], 'slot': t['slot'], 'signers': signer(t), 'sol': sol, 'tok': tok, 'progs': progs, 'ins': ins, 'fee': t['meta']['fee']}) + '\n'); f.flush()
    if i % 500 == 0:
        print(i, len(S), flush=True)
print('done', len(S), 'fetched', n, flush=True)
