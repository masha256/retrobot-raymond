"""R6 investigate helpers. Reads ORION_SOL_RPC_URL from .env; never prints it. <=8 req/s, finalized, read-only."""
import os, sys, json, time, re, urllib.request, threading, fcntl
from datetime import datetime, timezone
D = os.path.dirname(os.path.abspath(__file__)) + '/'
def _url():
    for line in open('/home/hermes/git/orion/.env'):
        line = line.strip()
        if line.startswith('ORION_SOL_RPC_URL='):
            return line.split('=', 1)[1].strip().strip('"').strip("'")
    raise RuntimeError('no url')
_URL = _url(); _last = [0.0]; _lock = threading.Lock(); MIN = 0.13
CALLS = D + 'rpc_calls.json'
_cnt = {}
def _flush():
    try: c = json.load(open(CALLS))
    except Exception: c = {}
    for k, v in _cnt.items(): c[k] = c.get(k, 0) + v
    json.dump(c, open(CALLS, 'w')); _cnt.clear()
import atexit; atexit.register(_flush)
def rpc(method, params, retries=5):
    for a in range(retries):
        with _lock:
            # cross-process throttle: one shared timestamp file under an flock, so all scripts together stay <= ~7.7 req/s
            with open(D + '.rate.lock', 'a+') as fh:
                fcntl.flock(fh, fcntl.LOCK_EX)
                fh.seek(0); s = fh.read().strip()
                last = float(s) if s else 0.0
                w = MIN - (time.time() - last)
                if w > 0: time.sleep(w)
                fh.seek(0); fh.truncate(); fh.write(repr(time.time())); fh.flush()
                fcntl.flock(fh, fcntl.LOCK_UN)
            _cnt[method] = _cnt.get(method, 0) + 1
        body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode()
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(_URL, body, {'Content-Type': 'application/json'}), timeout=60))
        except Exception as e:
            msg = re.sub(r'https?://\S+', '<url>', str(e))
            if a == retries - 1: raise RuntimeError(msg)
            time.sleep(1 + 2 * a); continue
        if 'error' in r:
            if a < retries - 1 and r['error'].get('code') in (429, -32429, -32005, -32004, -32007):
                time.sleep(1 + 2 * a); continue
            raise RuntimeError(json.dumps(r['error']))
        return r['result']
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if t else None
def tx(sig):
    return rpc('getTransaction', [sig, {'encoding': 'jsonParsed', 'maxSupportedTransactionVersion': 1, 'commitment': 'finalized'}])
def sigs(addr, limit=1000, before=None, until=None):
    o = {'limit': limit, 'commitment': 'finalized'}
    if before: o['before'] = before
    if until: o['until'] = until
    return rpc('getSignaturesForAddress', [addr, o])
def keys(t): return [k['pubkey'] if isinstance(k, dict) else k for k in t['transaction']['message']['accountKeys']]
def signers(t): return [k['pubkey'] for k in t['transaction']['message']['accountKeys'] if isinstance(k, dict) and k.get('signer')]
def sol_deltas(t):
    ks = keys(t); m = t['meta']
    return {k: m['postBalances'][i] - m['preBalances'][i] for i, k in enumerate(ks) if m['postBalances'][i] != m['preBalances'][i]}
def bal(t, addr, side='post'):
    ks = keys(t); i = ks.index(addr); return t['meta'][side + 'Balances'][i]
def tok_deltas(t):
    out = {}
    ks = keys(t)
    for side, s in (('preTokenBalances', -1), ('postTokenBalances', 1)):
        for b in t['meta'].get(side) or []:
            k = (ks[b['accountIndex']], b.get('owner'), b['mint'])
            out[k] = out.get(k, 0) + s * int(b['uiTokenAmount']['amount'])
    return {k: v for k, v in out.items() if v}
def ixs(t):
    out = [l[len('Program log: Instruction: '):] for l in (t['meta'].get('logMessages') or []) if l.startswith('Program log: Instruction: ')]
    progs = []
    for i in t['transaction']['message']['instructions']:
        progs.append(i.get('programId'))
    return out, progs
def block_first_sig(slot):
    for k in range(40):
        try:
            b = rpc('getBlock', [slot + k, {'transactionDetails': 'signatures', 'maxSupportedTransactionVersion': 1, 'rewards': False, 'commitment': 'finalized'}])
        except RuntimeError as e:
            if 'skipped' in str(e) or '-32007' in str(e) or '-32009' in str(e): continue
            raise
        if b and b.get('signatures'): return b['signatures'][0], slot + k, b.get('blockTime')
    raise RuntimeError('noblock')
def block_time(slot):
    for k in range(40):
        try:
            t = rpc('getBlockTime', [slot + k])
            if t: return t, slot + k
        except RuntimeError as e:
            continue
    raise RuntimeError('no bt')
def slot_at(ts, lo, hi):
    """first slot with blockTime >= ts"""
    while hi - lo > 1:
        mid = (lo + hi) // 2
        t, s = block_time(mid)
        if t >= ts: hi = mid
        else: lo = mid
    return hi
def save(name, obj): json.dump(obj, open(D + name, 'w'), indent=1)
def load(name): return json.load(open(D + name))
J = 'J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5'
DX = 'DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb'
GK = 'GKFwoagcyRMbgTurc11uSkzrh79AgrL72bF6M7JJaMvu'
BB = '78hoB7emUo7zF5kdNf9TFxzpLRKCy8Jgft5cu69Byuax'
USDC = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
