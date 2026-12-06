"""Exact per-UTC-day bonding-curve protocol fee scan (scoping probe, read-only).
For day D: inflow(acct set) = sum(lamports(B1)-lamports(B0)) + sum(outflows in [B0,B1)).
Outflows enumerated from sweeper signers 4zmJQ6 (SweepBuyback, buyback vaults) and C1oVom (ClaimProtocolFees, PFRs).
"""
import sys, json, os, time, datetime, collections
sys.path.insert(0, os.path.dirname(__file__))
from solrpc import rpc, save, RAW, b58d

PFR = ['2aSWZ3QXsNLVVBr1UB1HxSw7sqMRR2pv2qa5ohsTi5Gp', '3Mqk6qHEj7r3TFNFYjCP85a5venbp2mefYQTSKVVchBC',
       'A3cm36KqisUXVTSRCK6VQ7kvXLene4gsbQedhcd5MujQ', 'BWNNnhN6id5j71h5wfkzmXjnV2fgF9zA61FqGJJjnakw',
       'DrcDxWxLi3i7Yd7cTyCyd44DE7pwS9BvFxSsPx1c7XTv', 'EAN7utdjyxhKVaqA69DRyxW5ffBhnidRZfifmfhwUgPm',
       'Eh7hTLi6iMbT55jAEYVgtN5QaSb6z9Ytzwxs2LGG5qg4', 'Fso3Ggq2Um1pQT6Uzq8wDicgRh62vANYZUT8uqJd2fXh']
BBV = ['5YxQFdt3Tr9zJLvkFccqXVUwhdTWJQc1fFg2YPbxvxeD', '9M4giFFMxmFGXtc3feFzRai56WbBqehoSeRE5GK7gf7',
       'GXPFM2caqTtQYC2cJ5yJRi9VDkpsYZXzYdwYpGnLmtDL', '3BpXnfJaUTiwXnJNe7Ej1rcbzqTTQUvLShZaWazebsVR',
       '5cjcW9wExnJJiqgLjq7DEG75Pm6JBgE1hNv4B2vHXUW6', 'EHAAiTxcdDwQ3U4bU6YcMsQGaekdzLS3B5SmYo46kJtL',
       '5eHhjP8JaYkz83CWwvGU2uMUXefd3AazWGx4gpcuEEYD', 'A7hAgCzFw14fejgCp387JUJRMNyz4j89JKnhtKU8piqW']
SWEEPERS = {'bb': '4zmJQ6KQXftutXjLAHJFmgANchhPD98Tm9vpNe3zogGP', 'pfr': 'C1oVomP6h1TbAyP9KETVFFhgVYXw2KrUsnLvwDQSC5r9'}
STATE = RAW + 'dayscan_state.json'

def T(d):
    return int(datetime.datetime.strptime(d, '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc).timestamp())

def bt(s):
    try:
        return rpc('getBlockTime', [s])
    except RuntimeError:
        return None

def first_slot_at(Tb):
    cur = rpc('getSlot', [{'commitment': 'finalized'}]); curt = bt(cur)
    lo = cur - int((curt - Tb) / 0.4) - 5000; hi = lo + 10000
    while True:
        t = bt(lo)
        if t is not None and t < Tb: break
        lo -= 5000
    while True:
        t = bt(hi)
        if t is not None and t >= Tb: break
        hi += 5000
    while hi - lo > 1:
        mid = (lo + hi) // 2; k = mid; t = bt(k)
        while t is None and k < hi: k += 1; t = bt(k)
        if t is None or t >= Tb: hi = mid
        else: lo = k
    return hi

def boundary(d):
    s = first_slot_at(T(d)); k = s
    while True:
        try:
            b = rpc('getBlock', [k, {'transactionDetails': 'signatures', 'rewards': False,
                                     'maxSupportedTransactionVersion': 1, 'commitment': 'finalized'}])
            return {'date': d, 'slot': k, 'sig': b['signatures'][0], 'blockTime': b['blockTime']}
        except RuntimeError as e:
            if 'skipped' in str(e).lower() or '-32007' in str(e) or '-32009' in str(e):
                k += 1; continue
            raise

def get_tx(sig):
    return rpc('getTransaction', [sig, {'encoding': 'json', 'maxSupportedTransactionVersion': 1, 'commitment': 'finalized'}])

def keys_of(tx):
    m = tx['transaction']['message']; la = tx['meta'].get('loadedAddresses') or {}
    return list(m['accountKeys']) + la.get('writable', []) + la.get('readonly', [])

def bal_at(addr, bsig):
    s = rpc('getSignaturesForAddress', [addr, {'before': bsig, 'limit': 1}])
    if not s: return None
    tx = get_tx(s[0]['signature'])
    k = keys_of(tx); i = k.index(addr)
    return {'sig': s[0]['signature'], 'slot': s[0]['slot'], 'blockTime': s[0]['blockTime'], 'lamports': tx['meta']['postBalances'][i]}

def sigs_between(addr, b0, b1):
    out = []; before = b1['sig']
    while True:
        s = rpc('getSignaturesForAddress', [addr, {'before': before, 'limit': 1000}])
        if not s: break
        out += [x for x in s if x['slot'] >= b0['slot']]
        before = s[-1]['signature']
        if s[-1]['slot'] < b0['slot']: break
    return out

def load():
    try: return json.load(open(STATE))
    except Exception: return {'boundaries': {}, 'balances': {}, 'days': {}}

def dump(st): json.dump(st, open(STATE, 'w'), indent=1)

def scan_signer(kind, addr, b0, b1, day, st):
    sigs = sigs_between(addr, b0, b1)
    watch = set(BBV if kind == 'bb' else PFR)
    agg = {'n_sigs': len(sigs), 'n_err': sum(1 for x in sigs if x['err']), 'outflow': collections.Counter(),
           'n_sweep_tx': 0, 'dest_in': collections.Counter(), 'sweeper_delta_other': 0, 'other_tx_kinds': collections.Counter(),
           'big_outflows_of_signer': []}
    from concurrent.futures import ThreadPoolExecutor
    good = [x for x in sigs if not x['err']]
    with ThreadPoolExecutor(6) as ex:
        txs = list(ex.map(lambda x: (x, get_tx(x['signature'])), good))
    print(day, kind, 'fetched', len(txs), flush=True)
    for i, (x, tx) in enumerate(txs):
        if tx is None: continue
        k = keys_of(tx); pre = tx['meta']['preBalances']; post = tx['meta']['postBalances']
        d = {a: post[j] - pre[j] for j, a in enumerate(k) if post[j] != pre[j]}
        hit = False
        for a, v in d.items():
            if a in watch and v < 0:
                agg['outflow'][a] += -v; hit = True
        if hit:
            agg['n_sweep_tx'] += 1
            for a, v in d.items():
                if a not in watch and v > 0: agg['dest_in'][a] += v
        else:
            logs = tuple(sorted(set(l.split('Instruction: ')[1] for l in tx['meta']['logMessages'] if 'Instruction: ' in l)))[:4]
            agg['other_tx_kinds']['|'.join(logs)] += 1
            dv = d.get(addr, 0)
            if dv < -1_000_000:
                agg['big_outflows_of_signer'].append({'sig': x['signature'], 'blockTime': x['blockTime'], 'delta': dv,
                                                     'gainers': {a: v for a, v in d.items() if v > 0}})
            elif dv > 1_000_000:
                agg['sweeper_delta_other'] += dv
        if i % 200 == 0:
            print(day, kind, i, '/', len(sigs), flush=True)
    agg['outflow'] = dict(agg['outflow']); agg['dest_in'] = dict(agg['dest_in']); agg['other_tx_kinds'] = dict(agg['other_tx_kinds'])
    return agg

def main(days, kinds):
    st = load()
    need = sorted(set(days + [(datetime.date.fromisoformat(d) + datetime.timedelta(days=1)).isoformat() for d in days]))
    for d in need:
        if d not in st['boundaries']:
            st['boundaries'][d] = boundary(d); dump(st); print('boundary', st['boundaries'][d], flush=True)
        if d not in st['balances']:
            st['balances'][d] = {a: bal_at(a, st['boundaries'][d]['sig']) for a in PFR + BBV}; dump(st); print('balances', d, flush=True)
    for day in days:
        nxt = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
        b0, b1 = st['boundaries'][day], st['boundaries'][nxt]
        for kind in kinds:
            key = day + ':' + kind
            if key in st['days']: continue
            agg = scan_signer(kind, SWEEPERS[kind], b0, b1, day, st)
            watch = BBV if kind == 'bb' else PFR
            dbal = {a: st['balances'][nxt][a]['lamports'] - st['balances'][day][a]['lamports'] for a in watch}
            agg['delta_balance'] = dbal
            agg['inflow_per_acct'] = {a: dbal[a] + agg['outflow'].get(a, 0) for a in watch}
            agg['inflow_total_sol'] = sum(agg['inflow_per_acct'].values()) / 1e9
            st['days'][key] = agg; dump(st)
            print('DONE', key, agg['inflow_total_sol'], 'sweep_tx', agg['n_sweep_tx'], 'sigs', agg['n_sigs'], flush=True)

if __name__ == '__main__':
    main(sys.argv[1].split(','), sys.argv[2].split(','))
