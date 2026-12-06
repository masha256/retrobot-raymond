import json, sys
sys.path.insert(0, '/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/c')
from probe_lib import *

BASE = '8TqK4PL3x7zWR2dNinr1LMi8Uf4vTRSFE2Ev1yYW9bhC'
QUOTE = '68Vdm7mQJ7RBxWioLVEUXbeTTpTtyiR1CL9vLRxmdr8t'
hour = sys.argv[1]  # e.g. 2026-11-30T06
end_ts = int(datetime.fromisoformat(hour + ':00:00+00:00').timestamp()) + 3600
slot = slot_at(end_ts)
seek = None
for k in range(10):
    b = srpc('getBlock', [slot + k, {'transactionDetails': 'signatures', 'maxSupportedTransactionVersion': 0, 'rewards': False}])
    if b and b.get('signatures'):
        seek = b['signatures'][0]
        break
out = {'hour': hour, 'slot': slot, 'seek': seek, 'pages': [], 'tx': []}
before = seek
reads = 0
verdict = None
for page in range(10):
    sigs = srpc('getSignaturesForAddress', [QUOTE, {'limit': 100, 'before': before}])
    out['pages'].append({'n': len(sigs), 'failed': sum(1 for s in sigs if s['err'] is not None), 'oldest_age_s': end_ts - sigs[-1]['blockTime'] if sigs else None})
    for s in sigs:
        age = end_ts - s['blockTime']
        if age > 6 * 3600:
            verdict = {'reason': 'stale_swap', 'age': age}
            break
        if s['err'] is not None:
            continue
        if reads >= 8:
            verdict = {'reason': 'read_budget_spent', 'reads': reads}
            break
        reads += 1
        tx = srpc('getTransaction', [s['signature'], {'encoding': 'jsonParsed', 'maxSupportedTransactionVersion': 0}])
        keys = [k['pubkey'] if isinstance(k, dict) else k for k in tx['transaction']['message']['accountKeys']]
        la = tx['meta'].get('loadedAddresses') or {}
        keys += la.get('writable', []) + la.get('readonly', [])
        post = tx['meta'].get('postTokenBalances') or []
        has = {v: any(keys[b['accountIndex']] == v for b in post) for v in (BASE, QUOTE)}
        logs = ' '.join(tx['meta'].get('logMessages') or [])
        rec = {'sig': s['signature'], 'age_s': age, 'base_in_post': has[BASE], 'quote_in_post': has[QUOTE], 'progs': sorted({l.split()[1] for l in tx['meta'].get('logMessages') or [] if l.startswith('Program ') and ' invoke' in l})[:8]}
        out['tx'].append(rec)
        if has[BASE] and has[QUOTE]:
            verdict = {'reason': 'ok', 'sig': s['signature'], 'age_s': age}
            break
    if verdict:
        break
    if len(sigs) < 100:
        verdict = {'reason': 'no_swap'}
        break
    before = sigs[-1]['signature']
out['verdict'] = verdict or {'reason': 'read_budget_spent(pages)'}
out['calls'] = CALLS['sol']
json.dump(out, open(f'/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/c/pump-price-hour-{hour}.json', 'w'), indent=1)
print(json.dumps(out)[:4000])
