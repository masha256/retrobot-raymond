import json, time, urllib.request, os, base64, struct, re

ENV = '/home/hermes/git/orion/.env'
RAW = os.path.expanduser('~/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/a/')
CALLS_FILE = os.path.expanduser('~/.hermes/profiles/raymond/cache/scratch/calls.json')

def _url():
    for line in open(ENV):
        line = line.strip()
        if line.startswith('ORION_SOL_RPC_URL='):
            return line.split('=', 1)[1].strip().strip('"').strip("'")
    raise RuntimeError('no url')

URL = _url()
_last = [0.0]
import threading
_lock = threading.Lock()
MIN_INTERVAL = float(os.environ.get('RPC_MIN_INTERVAL', '0.12'))

def _count(method):
    try:
        c = json.load(open(CALLS_FILE))
    except Exception:
        c = {}
    c[method] = c.get(method, 0) + 1
    json.dump(c, open(CALLS_FILE, 'w'))

def rpc(method, params, retries=4):
    for attempt in range(retries):
        with _lock:
            wait = MIN_INTERVAL - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
            _count(method)
        body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode()
        req = urllib.request.Request(URL, body, {'Content-Type': 'application/json'})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e:
            msg = re.sub(r'/v2/[^/\s"]+', '/v2/<key>', str(e))
            if attempt == retries - 1:
                raise RuntimeError(msg)
            time.sleep(1 + attempt * 2)
            continue
        if 'error' in r:
            if attempt < retries - 1 and r['error'].get('code') in (429, -32429, -32005):
                time.sleep(1 + attempt * 2)
                continue
            raise RuntimeError(json.dumps(r['error']))
        return r['result']

def save(name, obj):
    os.makedirs(RAW, exist_ok=True)
    json.dump(obj, open(RAW + name, 'w'), indent=1)

A = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def b58e(b):
    n = int.from_bytes(b, 'big'); s = ''
    while n:
        n, r = divmod(n, 58); s = A[r] + s
    return '1' * (len(b) - len(b.lstrip(b'\0'))) + s
def b58d(s):
    n = 0
    for ch in s:
        n = n * 58 + A.index(ch)
    b = n.to_bytes((n.bit_length() + 7) // 8, 'big')
    return b'\0' * (len(s) - len(s.lstrip('1'))) + b

def account_data(addr):
    r = rpc('getAccountInfo', [addr, {'encoding': 'base64'}])
    return r, base64.b64decode(r['value']['data'][0])

class Reader:
    def __init__(self, b, o=0): self.b = b; self.o = o
    def take(self, n): v = self.b[self.o:self.o + n]; self.o += n; return v
    def u8(self): return self.take(1)[0]
    def bool(self): return bool(self.u8())
    def u16(self): return struct.unpack('<H', self.take(2))[0]
    def u32(self): return struct.unpack('<I', self.take(4))[0]
    def u64(self): return struct.unpack('<Q', self.take(8))[0]
    def i64(self): return struct.unpack('<q', self.take(8))[0]
    def u128(self): return int.from_bytes(self.take(16), 'little')
    def pk(self): return b58e(self.take(32))
    def string(self): n = self.u32(); return self.take(n).decode(errors='replace')

def decode_type(idl, tname, r):
    types = {t['name']: t for t in idl['types']}
    def dec(t):
        if isinstance(t, str):
            return {'bool': r.bool, 'u8': r.u8, 'u16': r.u16, 'u32': r.u32, 'u64': r.u64, 'i64': r.i64,
                    'u128': r.u128, 'pubkey': r.pk, 'string': r.string}[t]()
        if 'array' in t:
            et, n = t['array']; return [dec(et) for _ in range(n)]
        if 'vec' in t:
            n = r.u32(); return [dec(t['vec']) for _ in range(n)]
        if 'option' in t:
            return dec(t['option']) if r.u8() else None
        if 'defined' in t:
            td = types[t['defined']['name']]['type']
            if td['kind'] == 'struct':
                return {f['name']: dec(f['type']) for f in td['fields']}
            if td['kind'] == 'enum':
                i = r.u8(); v = td['variants'][i]
                return v['name'] if not v.get('fields') else {v['name']: [dec(x['type'] if isinstance(x, dict) and 'type' in x else x) for x in v['fields']]}
        raise ValueError(t)
    return dec({'defined': {'name': tname}})
