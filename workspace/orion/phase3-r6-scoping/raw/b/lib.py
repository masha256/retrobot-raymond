import json, re, time, struct, base64, hashlib, urllib.request
env = dict(l.strip().split('=', 1) for l in open('/home/hermes/git/orion/.env') if '=' in l and not l.startswith('#'))
URL = env['ORION_SOL_RPC_URL'].strip().strip('"').strip("'")
RAW = '/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/b/'
DEV = RAW + 'devref/'
CALLS = {'n': 0}
_last = [0.0]
AMM = 'pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA'
PUMP = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P'
PFEE = 'pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ'
WSOL = 'So11111111111111111111111111111111111111112'
USDC = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
TOK = 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'
TOK22 = 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'


def mask(s):
    return re.sub(r'/v2/[A-Za-z0-9_-]+', '/v2/<key>', str(s))


def rpc(method, params, save=None, timeout=60):
    dt = time.time() - _last[0]
    if dt < 0.12:
        time.sleep(0.12 - dt)
    _last[0] = time.time()
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    j = {}
    for attempt in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(URL, body, {'Content-Type': 'application/json'}), timeout=timeout)
            j = json.loads(r.read()); CALLS['n'] += 1; break
        except Exception as e:
            print('err', mask(e)); time.sleep(2 + attempt * 3)
    if 'error' in j:
        print('rpc error', method, j['error'])
    if save:
        json.dump(j, open(RAW + save, 'w'))
    return j.get('result')


B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'


def b58e(b):
    n = int.from_bytes(b, 'big'); s = ''
    while n:
        n, r = divmod(n, 58); s = B58[r] + s
    return '1' * (len(b) - len(b.lstrip(b'\0'))) + s


def b58d(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    b = n.to_bytes((n.bit_length() + 7) // 8, 'big') if n else b''
    return b'\0' * (len(s) - len(s.lstrip('1'))) + b


_p = 2 ** 255 - 19
_d = (-121665 * pow(121666, _p - 2, _p)) % _p


def on_curve(b):
    y = int.from_bytes(b, 'little') & ((1 << 255) - 1)
    if y >= _p: return False
    y2 = y * y % _p; u = (y2 - 1) % _p; v = (_d * y2 + 1) % _p
    x2 = u * pow(v, _p - 2, _p) % _p
    return x2 == 0 or pow(x2, (_p - 1) // 2, _p) == 1


def pda(seeds, prog):
    pb = b58d(prog)
    for bump in range(255, -1, -1):
        h = hashlib.sha256(b''.join(seeds) + bytes([bump]) + pb + b'ProgramDerivedAddress').digest()
        if not on_curve(h): return b58e(h)


def ata(owner, mint, prog=TOK):
    return pda([b58d(owner), b58d(prog), b58d(mint)], 'ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL')


def mk_decoder(idl):
    T = {t['name']: t for t in idl['types']}
    sz = {'u8': 1, 'bool': 1, 'u16': 2, 'u32': 4, 'u64': 8, 'i64': 8, 'u128': 16, 'i128': 16}

    def dec(typ, b, o):
        if isinstance(typ, str):
            if typ == 'pubkey': return b58e(b[o:o + 32]), o + 32
            if typ == 'string':
                n = struct.unpack_from('<I', b, o)[0]; return b[o + 4:o + 4 + n].decode(errors='replace'), o + 4 + n
            n = sz[typ]; v = int.from_bytes(b[o:o + n], 'little', signed=typ[0] == 'i')
            return (bool(v) if typ == 'bool' else v), o + n
        if 'array' in typ:
            t, n = typ['array']; out = []
            for _ in range(n): v, o = dec(t, b, o); out.append(v)
            return out, o
        if 'vec' in typ:
            n = struct.unpack_from('<I', b, o)[0]; o += 4; out = []
            for _ in range(n): v, o = dec(typ['vec'], b, o); out.append(v)
            return out, o
        if 'option' in typ:
            if b[o] == 0: return None, o + 1
            return dec(typ['option'], b, o + 1)
        if 'defined' in typ:
            t = T[typ['defined']['name']]['type']; out = {}
            for f in t['fields']:
                if o >= len(b): out[f['name']] = None; continue
                v, o = dec(f['type'], b, o); out[f['name']] = v
            return out, o
        raise Exception(typ)

    return lambda name, b, skip=8: dec({'defined': {'name': name}}, b, skip)


amm = json.load(open(DEV + 'pump_amm.json'))
damm = mk_decoder(amm)
EV = {hashlib.sha256(f"event:{e['name']}".encode()).digest()[:8]: e['name'] for e in amm['events']}
IXD = {hashlib.sha256(f"global:{i['name']}".encode()).digest()[:8]: i['name'] for i in amm['instructions']}
EVTAG = bytes.fromhex('e445a52e51cb9a1d')


def amm_events(tx):
    """Decode PumpSwap anchor emit_cpi events from a getTransaction(json) result."""
    keys = tx['transaction']['message']['accountKeys']
    la = tx['meta'].get('loadedAddresses') or {}
    keys = keys + la.get('writable', []) + la.get('readonly', [])
    out = []
    for grp in tx['meta'].get('innerInstructions') or []:
        for ix in grp['instructions']:
            if keys[ix['programIdIndex']] != AMM: continue
            b = b58d(ix['data'])
            if b[:8] == EVTAG and b[8:16] in EV:
                name = EV[b[8:16]]
                v, _ = damm(name, b, 16); v['_event'] = name; out.append(v)
    return out


def amm_ixs(tx):
    keys = tx['transaction']['message']['accountKeys']
    la = tx['meta'].get('loadedAddresses') or {}
    keys = keys + la.get('writable', []) + la.get('readonly', [])
    names = []
    for ix in tx['transaction']['message']['instructions']:
        if keys[ix['programIdIndex']] == AMM: names.append(IXD.get(b58d(ix['data'])[:8], '?'))
    for grp in tx['meta'].get('innerInstructions') or []:
        for ix in grp['instructions']:
            if keys[ix['programIdIndex']] == AMM:
                n = IXD.get(b58d(ix['data'])[:8])
                if n: names.append(n)
    return names, keys


def gtx(sig, save=None):
    return rpc('getTransaction', [sig, {'encoding': 'json', 'maxSupportedTransactionVersion': 1, 'commitment': 'confirmed'}], save=save)


def sigs(addr, limit=1000, before=None, until=None):
    o = {'limit': limit, 'commitment': 'confirmed'}
    if before: o['before'] = before
    if until: o['until'] = until
    return rpc('getSignaturesForAddress', [addr, o]) or []
