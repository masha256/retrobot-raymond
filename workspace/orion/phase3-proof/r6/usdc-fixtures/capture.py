"""Capture read-only RPC fixtures for PUMP Terminal's USDC leg (R31): fee days 2026-12-02 and 2026-12-05.
Reads ORION_SOL_RPC_URL from .env inside Python; never prints or writes it. Finalized, <= ~7.7 req/s, read-only."""
import os, sys, json, time, re, urllib.request

OUT = '/home/hermes/git/orion/.worktrees/ret-22-pump-revenue/tests/fixtures/pump/terminal/usdc/'
LOG = os.path.dirname(os.path.abspath(__file__)) + '/'
os.makedirs(OUT, exist_ok=True)


def _url():
    for line in open('/home/hermes/git/orion/.env'):
        line = line.strip()
        if line.startswith('ORION_SOL_RPC_URL='):
            return line.split('=', 1)[1].strip().strip('"').strip("'")
    raise RuntimeError('no url')


_URL = _url()
_last = [0.0]
CALLS = {}
MIN = 0.13


def rpc(method, params, retries=5):
    for a in range(retries):
        w = MIN - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        _last[0] = time.time()
        CALLS[method] = CALLS.get(method, 0) + 1
        body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode()
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(_URL, body, {'Content-Type': 'application/json'}), timeout=60))
        except Exception as e:
            msg = re.sub(r'https?://\S+', '<url>', str(e))
            if a == retries - 1: raise RuntimeError(msg)
            time.sleep(1 + 2 * a); continue
        if 'error' in r:
            if a < retries - 1 and r['error'].get('code') in (429, -32429, -32005, -32004):
                time.sleep(1 + 2 * a); continue
            raise RuntimeError(json.dumps(r['error']))
        return r['result']


HD = 'HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
F899 = '899bwzifM2yhweQcM7hvPAFRv3ju2wGdhPuycBnS4aVW'
Y112 = 'Y112HnGYngcMG6NX6wLSUUzKKJeqzKaGRz8V6fSu198'
J5 = 'J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5'
POOL = 'Gf7sXMoP8iRw4iiXmJ1nq4vxcRycbGXy5RL8a8LnTd3v'
USDC = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
SHORT = {HD: 'HDyBe6', F899: '899bwz', Y112: 'Y112Hn'}
BOUNDS = json.load(open('/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-proof/r6/investigate/bounds.json'))
DAYS = {'2026-12-02': '2026-12-03', '2026-12-05': '2026-12-06'}
TXV = {}  # sig -> maxSupportedTransactionVersion used


def boundary(day):
    """B(day): first produced block with a tx at/after day 00:00Z (bounds.json slot, verified) + its first signature."""
    s = BOUNDS[day]
    b = rpc('getBlock', [s, {'transactionDetails': 'signatures', 'maxSupportedTransactionVersion': 1, 'rewards': False, 'commitment': 'finalized'}])
    assert b and b.get('signatures'), day
    prev_t = None
    return {'slot': s, 'signature': b['signatures'][0], 'blockTime': b['blockTime']}


def get_tx(sig):
    try:
        t = rpc('getTransaction', [sig, {'encoding': 'json', 'maxSupportedTransactionVersion': 0, 'commitment': 'finalized'}])
        TXV[sig] = 0
    except RuntimeError as e:
        if 'version' not in str(e).lower(): raise
        t = rpc('getTransaction', [sig, {'encoding': 'json', 'maxSupportedTransactionVersion': 1, 'commitment': 'finalized'}])
        TXV[sig] = 1
    assert t is not None, sig
    return t


def keys(t):
    ks = list(t['transaction']['message']['accountKeys'])
    la = t['meta'].get('loadedAddresses') or {}
    return ks + list(la.get('writable') or []) + list(la.get('readonly') or [])


def signers(t):
    return keys(t)[:t['transaction']['message']['header']['numRequiredSignatures']]


def tok(t, addr, side):
    ks = keys(t)
    if addr not in ks: return None
    i = ks.index(addr)
    for b in t['meta'].get(side + 'TokenBalances') or []:
        if b['accountIndex'] == i:
            assert b['mint'] == USDC, (addr, b['mint'])
            return int(b['uiTokenAmount']['amount'])
    return 0


def tdelta(t, addr):
    a, b = tok(t, addr, 'pre'), tok(t, addr, 'post')
    return None if a is None else b - a


def lam_delta(t, addr):
    ks = keys(t)
    if addr not in ks: return 0
    i = ks.index(addr)
    return t['meta']['postBalances'][i] - t['meta']['preBalances'][i]


def window(addr, b0, b1):
    """signaturesBetween: pages before B(d+1)'s first sig, keep b0.slot <= slot < b1.slot, newest first."""
    out, before, pages = [], b1['signature'], 0
    while True:
        r = rpc('getSignaturesForAddress', [addr, {'limit': 1000, 'before': before, 'commitment': 'finalized'}]); pages += 1
        for x in r:
            if b0['slot'] <= x['slot'] < b1['slot']:
                out.append({'signature': x['signature'], 'slot': x['slot'], 'blockTime': x.get('blockTime'), 'err': x['err']})
        if len(r) < 1000 or r[-1]['slot'] < b0['slot']: return out, pages
        before = r[-1]['signature']


def last_success_before(addr, b):
    before = b['signature']
    for _ in range(20):
        r = rpc('getSignaturesForAddress', [addr, {'limit': 100, 'before': before, 'commitment': 'finalized'}])
        for x in r:
            if x['slot'] < b['slot'] and x['err'] is None: return x
        if len(r) < 100: return None
        before = r[-1]['signature']
    raise RuntimeError('no success')


def dump(name, obj, rows=False):
    with open(OUT + name, 'w') as fh:
        if rows:
            fh.write('[\n' + ',\n'.join(json.dumps(x, separators=(',', ':')) for x in obj) + '\n]\n')
        else:
            json.dump(obj, fh, separators=(',', ':'))
    return os.path.getsize(OUT + name)


def main():
    B = {}
    for d in sorted(set(list(DAYS) + list(DAYS.values()))):
        B[d] = boundary(d)
    expected = {'mint': USDC, 'decimals': 6, 'accounts': {'HDyBe6': HD, '899bwz': F899, 'Y112Hn': Y112, 'J5XGH': J5, 'pool': POOL},
                'boundaries': B, 'balances_raw': {}, 'boundary_txs': {}, 'days': {}}
    # boundary txs (lastSuccessBefore at each boundary)
    for d, b in B.items():
        row = last_success_before(HD, b)
        t = get_tx(row['signature'])
        assert t['meta']['err'] is None and t['slot'] < b['slot']
        bal = tok(t, HD, 'post')
        assert bal is not None
        dump(f'boundary_HDyBe6_{d}.json', t)
        expected['balances_raw'][f'HDyBe6@{d}'] = bal
        expected['boundary_txs'][d] = {'signature': row['signature'], 'slot': t['slot'], 'blockTime': t['blockTime'], 'tx_version_param': TXV[row['signature']]}
        print('boundary', d, b['slot'], 'last ok', t['slot'], 'bal', bal / 1e6, flush=True)
    for d, nd in DAYS.items():
        lists, pages = {}, {}
        for a in (HD, F899, Y112):
            lists[a], pages[a] = window(a, B[d], B[nd])
            sz = dump(f'sigs_{SHORT[a]}_{d}.json', lists[a], rows=True)
            print(d, SHORT[a], len(lists[a]), 'sigs', pages[a], 'pages', sz, 'bytes', flush=True)
        hd = lists[HD]
        hdset = {x['signature'] for x in hd}
        dest_of = {}
        for a in (F899, Y112):
            for x in lists[a]:
                if x['signature'] in hdset: dest_of.setdefault(x['signature'], []).append(a)
        fwd_rows = sorted([x for x in hd if x['signature'] in dest_of], key=lambda x: x['slot'])
        fwds, fwd_meta = [], []
        out_by = {F899: 0, Y112: 0}
        txcache = {}
        for x in fwd_rows:
            t = get_tx(x['signature']); txcache[x['signature']] = t; fwds.append(t)
            dh = tdelta(t, HD)
            dd = {SHORT[a]: tdelta(t, a) for a in dest_of[x['signature']]}
            ok = t['meta']['err'] is None
            if ok:
                assert J5 in signers(t), x['signature']
                assert dh == -sum(dd.values()), (x['signature'], dh, dd)
                for a in dest_of[x['signature']]: out_by[a] += tdelta(t, a)
            fwd_meta.append({'signature': x['signature'], 'slot': t['slot'], 'blockTime': t['blockTime'], 'ok': ok, 'hd_delta': dh, 'dest_delta': dd, 'tx_version_param': TXV[x['signature']]})
        dump(f'forwards_{d}.json', fwds)
        # the J5-signed swap feeding each forward: newest HDyBe6 success before the forward (<=120 s) that J5 signed,
        # credits HDyBe6 and touches the PumpSwap SOL/USDC pool
        ok_hd = [x for x in hd if x['err'] is None]  # newest first
        swaps, swap_meta, swap_sigs, probes = [], [], set(), 0
        for f in fwd_meta:
            if not f['ok']: continue
            for x in ok_hd:
                if x['slot'] >= f['slot'] or x['signature'] in dest_of: continue
                if x['blockTime'] is not None and x['blockTime'] < f['blockTime'] - 120: break
                if x['signature'] in swap_sigs: break  # already matched to the previous forward
                t = txcache.get(x['signature'])
                if t is None:
                    t = get_tx(x['signature']); txcache[x['signature']] = t; probes += 1
                if t['meta']['err'] is None and J5 in signers(t) and (tdelta(t, HD) or 0) > 0 and POOL in keys(t):
                    swap_sigs.add(x['signature']); swaps.append(t)
                    swap_meta.append({'signature': x['signature'], 'slot': t['slot'], 'blockTime': t['blockTime'], 'usdc_in': tdelta(t, HD),
                                      'j5_lamports': lam_delta(t, J5), 'fee': t['meta']['fee'], 'feeds': f['signature'], 'tx_version_param': TXV[x['signature']]})
                    break
            else:
                print('WARN no swap found before forward', f['signature'], flush=True)
        swaps.sort(key=lambda t: t['slot']); swap_meta.sort(key=lambda m: m['slot'])
        dump(f'swaps_{d}.json', swaps)
        b0, b1 = expected['balances_raw'][f'HDyBe6@{d}'], expected['balances_raw'][f'HDyBe6@{nd}']
        delta = b1 - b0
        swap_in = sum(m['usdc_in'] for m in swap_meta)
        outs = out_by[F899] + out_by[Y112]
        direct = delta - swap_in + outs
        j5 = sum(m['j5_lamports'] for m in swap_meta)
        fees = sum(m['fee'] for m in swap_meta)
        expected['days'][d] = {
            'window': [B[d]['slot'], B[nd]['slot']],
            'sig_counts': {SHORT[a]: len(lists[a]) for a in lists}, 'sig_ok_counts': {SHORT[a]: sum(1 for x in lists[a] if x['err'] is None) for a in lists},
            'sig_pages': {SHORT[a]: pages[a] for a in pages},
            'hdybe6_start_raw': b0, 'hdybe6_end_raw': b1, 'delta_hdybe6_raw': delta,
            'swap_usdc_in_raw': swap_in, 'swap_count': len(swap_meta),
            'swap_sol_j5_lamports': j5, 'swap_sol_j5_lamports_ex_fee': j5 + fees,
            'forwards_out_raw': {'899bwz': out_by[F899], 'Y112Hn': out_by[Y112]}, 'forwards_count': sum(1 for f in fwd_meta if f['ok']),
            'forwards_failed': [f['signature'] for f in fwd_meta if not f['ok']],
            'direct_residual_raw': direct,
            'forwards': fwd_meta, 'swaps': swap_meta, 'swap_search_tx_reads': probes, 'swap_search_discarded': probes - len(swap_meta),
        }
        print(d, json.dumps({k: v for k, v in expected['days'][d].items() if k not in ('forwards', 'swaps')}), flush=True)
    expected['rpc_calls'] = CALLS
    expected['tx_request'] = {'encoding': 'json', 'commitment': 'finalized', 'maxSupportedTransactionVersion': '0, refetched with 1 only where 0 is refused (tx_version_param per tx)'}
    with open(OUT + 'expected_usdc.json', 'w') as fh: json.dump(expected, fh, indent=1)
    print('calls', CALLS, flush=True)


if __name__ == '__main__':
    main()
