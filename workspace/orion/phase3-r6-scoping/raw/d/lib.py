"""R6 scoping (d) probe helpers: reuse raw/a/solrpc.py, count calls into raw/d/rpc_calls_used.json. Never prints the RPC URL."""
import os, sys, json
D = os.path.expanduser('~/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/d/')
sys.path.insert(0, os.path.expanduser('~/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/a'))
os.environ.setdefault('RPC_MIN_INTERVAL', '0.13')
import solrpc
solrpc.RAW = D
solrpc.CALLS_FILE = D + 'rpc_calls_used.json'
from solrpc import rpc, save, b58e, b58d, Reader
from datetime import datetime, timezone
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def tx(sig):
    return rpc('getTransaction', [sig, {'encoding': 'jsonParsed', 'maxSupportedTransactionVersion': 1, 'commitment': 'finalized'}])
def sigs(addr, limit=1000, before=None, until=None):
    o = {'limit': limit, 'commitment': 'finalized'}
    if before: o['before'] = before
    if until: o['until'] = until
    return rpc('getSignaturesForAddress', [addr, o])
def keys(t):
    return [k['pubkey'] if isinstance(k, dict) else k for k in t['transaction']['message']['accountKeys']]
def sol_delta(t, addr):
    ks = keys(t)
    if addr not in ks: return 0
    i = ks.index(addr); return t['meta']['postBalances'][i] - t['meta']['preBalances'][i]
def tok_deltas(t):
    """{(owner,mint): delta raw} from pre/post token balances"""
    out = {}
    for side, sgn in (('preTokenBalances', -1), ('postTokenBalances', 1)):
        for b in t['meta'].get(side) or []:
            k = (b.get('owner'), b['mint'], b['accountIndex'])
            out[k] = out.get(k, 0) + sgn * int(b['uiTokenAmount']['amount'])
    return out
def signer(t):
    return [k['pubkey'] for k in t['transaction']['message']['accountKeys'] if isinstance(k, dict) and k.get('signer')]
def calls():
    try: return json.load(open(solrpc.CALLS_FILE))
    except Exception: return {}
