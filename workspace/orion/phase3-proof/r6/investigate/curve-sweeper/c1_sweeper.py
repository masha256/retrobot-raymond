"""Sweeper 4zmJ txs around slots 479680900..479692707: list, decode SweepBuyback events."""
import sys, os, json, base64, struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import rpc, sigs, iso
import base58_local as b58
D = os.path.dirname(os.path.abspath(__file__)) + '/'
SW = '4zmJQ6KQXftutXjLAHJFmgANchhPD98Tm9vpNe3zogGP'
LO, HI = int(sys.argv[1]), int(sys.argv[2])
DISC = bytes.fromhex('2b382ad69939a689')

def txj(sig):
    return rpc('getTransaction', [sig, {'encoding': 'json', 'maxSupportedTransactionVersion': 1, 'commitment': 'finalized'}])

def keys(t):
    k = list(t['transaction']['message']['accountKeys'])
    la = t['meta'].get('loadedAddresses') or {}
    return k + la.get('writable', []) + la.get('readonly', [])

def events(t):
    out = []
    for l in t['meta'].get('logMessages') or []:
        if l.startswith('Program data: '):
            d = base64.b64decode(l[14:].strip())
            if d[:8] == DISC:
                idx = d[8]; sol, tok = struct.unpack_from('<QQ', d, 9)
                dest = b58.enc(d[25:57]); vault = b58.enc(d[57:89]); mint = b58.enc(d[89:121])
                out.append(dict(index=idx, sol=sol, token=tok, dest=dest, vault=vault, mint=mint))
    return out

def summarize(sig, t):
    ks = keys(t); m = t['meta']
    n = t['transaction']['message']['header']['numRequiredSignatures']
    ins = [l[len('Program log: Instruction: '):] for l in m.get('logMessages') or [] if l.startswith('Program log: Instruction: ')]
    deltas = {k: m['postBalances'][i] - m['preBalances'][i] for i, k in enumerate(ks) if m['postBalances'][i] != m['preBalances'][i]}
    return dict(sig=sig, slot=t['slot'], time=iso(t.get('blockTime')), err=m['err'], signers=ks[:n], ins=ins,
                programs=sorted({ks[i['programIdIndex']] for i in t['transaction']['message']['instructions']}),
                events=events(t), deltas=deltas)

if __name__ == '__main__':
    rows, before = [], None
    while True:
        page = sigs(SW, 1000, before)
        rows += [r for r in page if LO <= r['slot'] <= HI]
        if not page or len(page) < 1000 or page[-1]['slot'] < LO: break
        before = page[-1]['signature']
    print(len(rows), 'rows')
    out = []
    for r in rows:
        out.append(summarize(r['signature'], txj(r['signature'])))
    json.dump(out, open(D + f'c1_sweeper_{LO}_{HI}.json', 'w'), indent=1)
    tot = sum(e['sol'] for o in out if o['err'] is None for e in o['events'])
    print('sweeps sol total', tot, 'txs', len(out), 'with events', sum(1 for o in out if o['events']))
