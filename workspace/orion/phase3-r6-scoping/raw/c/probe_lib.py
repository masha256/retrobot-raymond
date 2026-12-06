"""Read-only Solana RPC probe helpers for R6 scoping (c). Never prints the RPC URL."""
import json, re, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

env = {}
for line in open('/home/hermes/git/orion/.env'):
    m = re.match(r'\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$', line)
    if m:
        env[m.group(1)] = m.group(2).strip().strip('"').strip("'")
SOL = env['ORION_SOL_RPC_URL']
CALLS = {'sol': 0}
_last = [0.0]
MINT = 'pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn'


def srpc(method, params):
    dt = time.time() - _last[0]
    if dt < 0.15:
        time.sleep(0.15 - dt)
    _last[0] = time.time()
    body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode()
    for _ in range(5):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(SOL, body, {'Content-Type': 'application/json'}), timeout=60))
            CALLS['sol'] += 1
            if 'error' in r:
                if r['error'].get('code') in (429, -32429):
                    time.sleep(2)
                    continue
                raise RuntimeError(json.dumps(r['error'])[:300])
            return r['result']
        except urllib.error.HTTPError as e:
            CALLS['sol'] += 1
            if e.code == 429:
                time.sleep(2)
                continue
            raise RuntimeError(f'HTTP {e.code}')
    raise RuntimeError('retries')


iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
ts_of = lambda d: int(datetime.fromisoformat(d + 'T00:00:00+00:00').timestamp())


def btime(s):
    try:
        return srpc('getBlockTime', [s])
    except RuntimeError:
        return None


def slot_at(ts):
    hi = srpc('getSlot', [{'commitment': 'finalized'}])
    hit = btime(hi)
    lo = hi - int((hit - ts) / 0.4) - 200000
    lo_t = btime(lo)
    while lo_t is None or lo_t > ts:
        lo -= 100000
        lo_t = btime(lo)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        t = btime(mid)
        k = 0
        while t is None and k < 20:
            mid += 1
            t = btime(mid)
            k += 1
        if t is None or t >= ts:
            hi = mid
        else:
            lo = mid
    return hi


def seek_sig(d):
    s = slot_at(ts_of(d))
    for k in range(10):
        try:
            b = srpc('getBlock', [s + k, {'transactionDetails': 'signatures', 'maxSupportedTransactionVersion': 0, 'rewards': False, 'commitment': 'finalized'}])
            if b and b.get('signatures'):
                return b['signatures'][0], s + k
        except RuntimeError:
            pass
    raise RuntimeError('no block')


def day_sigs(addr, d, seek=None, maxpages=60):
    nxt = (datetime.fromisoformat(d) + timedelta(days=1)).date().isoformat()
    before = seek or seek_sig(nxt)[0]
    start = ts_of(d)
    out = []
    pages = 0
    while pages < maxpages:
        r = srpc('getSignaturesForAddress', [addr, {'limit': 1000, 'before': before, 'commitment': 'finalized'}])
        pages += 1
        done = False
        for x in r:
            if x['blockTime'] is not None and x['blockTime'] < start:
                done = True
                break
            out.append(x)
        if done or len(r) < 1000:
            break
        before = r[-1]['signature']
    return out, pages


def burned_in(sig):
    tx = srpc('getTransaction', [sig, {'encoding': 'jsonParsed', 'maxSupportedTransactionVersion': 0, 'commitment': 'finalized'}])
    if tx is None or tx['meta']['err'] is not None:
        return 0.0, tx
    ins = list(tx['transaction']['message']['instructions'])
    for g in (tx['meta'].get('innerInstructions') or []):
        ins += g['instructions']
    tot = 0
    for i in ins:
        p = i.get('parsed')
        if isinstance(p, dict) and p.get('type') in ('burn', 'burnChecked') and p['info'].get('mint') == MINT:
            tot += int(p['info'].get('tokenAmount', {}).get('amount') or p['info'].get('amount') or 0)
    return tot / 1e6, tx
