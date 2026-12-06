"""Mike's sampled ratio estimator: random full blocks over UTC 2026-12-05, attribute fee flows by balance deltas.
Per block we store per-line sums (lamports / USDC raw) so the bootstrap can resample blocks.  usage: p11_blocksample.py N seed"""
from lib import *
import random, sys, time, json, os
N = int(sys.argv[1]); seed = int(sys.argv[2])
S0, S1 = 477567109, 477971213
PUMP = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P'; AMM = 'pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA'
WSOL = 'So11111111111111111111111111111111111111112'; USDC = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
VAULTS = set("5YxQFdt3Tr9zJLvkFccqXVUwhdTWJQc1fFg2YPbxvxeD 9M4giFFMxmFGXtc3feFzRai56WbBqehoSeRE5GK7gf7 GXPFM2caqTtQYC2cJ5yJRi9VDkpsYZXzYdwYpGnLmtDL 3BpXnfJaUTiwXnJNe7Ej1rcbzqTTQUvLShZaWazebsVR 5cjcW9wExnJJiqgLjq7DEG75Pm6JBgE1hNv4B2vHXUW6 EHAAiTxcdDwQ3U4bU6YcMsQGaekdzLS3B5SmYo46kJtL 5eHhjP8JaYkz83CWwvGU2uMUXefd3AazWGx4gpcuEEYD A7hAgCzFw14fejgCp387JUJRMNyz4j89JKnhtKU8piqW".split())
PFR = set("2aSWZ3QXsNLVVBr1UB1HxSw7sqMRR2pv2qa5ohsTi5Gp 3Mqk6qHEj7r3TFNFYjCP85a5venbp2mefYQTSKVVchBC A3cm36KqisUXVTSRCK6VQ7kvXLene4gsbQedhcd5MujQ BWNNnhN6id5j71h5wfkzmXjnV2fgF9zA61FqGJJjnakw DrcDxWxLi3i7Yd7cTyCyd44DE7pwS9BvFxSsPx1c7XTv EAN7utdjyxhKVaqA69DRyxW5ffBhnidRZfifmfhwUgPm Eh7hTLi6iMbT55jAEYVgtN5QaSb6z9Ytzwxs2LGG5qg4 Fso3Ggq2Um1pQT6Uzq8wDicgRh62vANYZUT8uqJd2fXh".split())
MAY = set("GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS 4budycTjhs9fD6xw62VBducVTNgMgJJ5BgtKq7mAZwn6 8SBKzEQU4nLSzcwF4a74F2iaUDQyTfjGndn6qUWBnrpR 4UQeTP1T39KZ9Sfxzo3WR5skgsaP6NZa87BAkuazLEKH 8sNeir4QsLsJdYpc9RZacohhK1Y5FLU3nC5LXgYB4aa6 Fh9HmeLNUMVCvejxCtCL2DbYaRyBFVJ5xrWkLnMH6fdk 463MEnMeGyJekNZFQSTUABBEbLnvMTALbT6ZmsxAbAdq 6AUH3WEHucYZyC61hqpqYUWVto5qA5hjHuNQ32GNnNxA".split())
APP = 'KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ'; APPPROG = '6Vo3245eszAb5wuqEMw8mGdbfRUdKbHhDHP5LcaGuTAB'
TERM = 'J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5'
OUT = D + 'p11_blocks.jsonl'
done = set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)['slot_req'])
random.seed(seed)
slots = sorted(random.sample(range(S0, S1), N))
f = open(OUT, 'a')
for sr in slots:
    if sr in done: continue
    b = None; s = sr
    for k in range(5):
        t0 = time.time()
        try:
            body = rpc('getBlock', [s, {'encoding': 'json', 'transactionDetails': 'full', 'maxSupportedTransactionVersion': 1, 'rewards': False, 'commitment': 'finalized'}])
            b = body; break
        except RuntimeError as e:
            s += 1
    if b is None: continue
    lat = time.time() - t0; size = len(json.dumps(b))
    L = {k: 0 for k in ['curve_sol_bb', 'curve_sol_pfr', 'curve_usdc_bb', 'curve_other_bb', 'mayhem_sol', 'mayhem_wsol', 'app_sol_web', 'app_usdc_web', 'app_sol_mob', 'app_usdc_mob', 'amm_wsol_bb', 'amm_usdc_bb', 'term_sol']}
    ntr = {'pump': 0, 'amm': 0, 'app': 0, 'may': 0}
    for t in b['transactions']:
        m = t['meta']
        if m is None or m['err'] is not None: continue
        msg = t['transaction']['message']
        ks = msg['accountKeys'] + (m.get('loadedAddresses') or {}).get('writable', []) + (m.get('loadedAddresses') or {}).get('readonly', [])
        ksset = set(ks)
        is_pump = PUMP in ksset; is_amm = AMM in ksset
        if not (is_pump or is_amm or APP in ksset or TERM in ksset or (MAY & ksset)): continue
        signers = set(msg['accountKeys'][:msg['header']['numRequiredSignatures']])
        dl = {k: po - pr for k, pr, po in zip(ks, m['preBalances'], m['postBalances']) if po != pr}
        tk = {}
        for side, sg in (('preTokenBalances', -1), ('postTokenBalances', 1)):
            for x in m.get(side) or []:
                key = (x.get('owner'), x['mint']); tk[key] = tk.get(key, 0) + sg * int(x['uiTokenAmount']['amount'])
        mobile = APPPROG in ksset
        if is_pump: ntr['pump'] += 1
        if is_amm: ntr['amm'] += 1
        if is_pump:
            L['curve_sol_bb'] += sum(v for k, v in dl.items() if k in VAULTS and v > 0)
            L['curve_sol_pfr'] += sum(v for k, v in dl.items() if k in PFR and v > 0)
        for (o, mt), v in tk.items():
            if v <= 0: continue
            if o in VAULTS:
                if is_pump and not is_amm:
                    if mt == USDC: L['curve_usdc_bb'] += v
                    elif mt != WSOL: L['curve_other_bb'] += 1
                if is_amm:
                    if mt == WSOL: L['amm_wsol_bb'] += v
                    elif mt == USDC: L['amm_usdc_bb'] += v
            if o in MAY and mt == WSOL: L['mayhem_wsol'] += v
            if o == APP and APP not in signers and mt == USDC:
                L['app_usdc_mob' if mobile else 'app_usdc_web'] += v; ntr['app'] += 1
        ms = sum(v for k, v in dl.items() if k in MAY and v > 0 and k not in signers)
        if ms: L['mayhem_sol'] += ms; ntr['may'] += 1
        if APP in dl and dl[APP] > 0 and APP not in signers:
            L['app_sol_mob' if mobile else 'app_sol_web'] += dl[APP]; ntr['app'] += 1
        if TERM in dl and dl[TERM] > 0 and TERM not in signers: L['term_sol'] += dl[TERM]
    f.write(json.dumps({'slot_req': sr, 'slot': s, 'bt': b.get('blockTime'), 'ntx': len(b['transactions']), 'bytes': size, 'lat': round(lat, 2), 'L': L, 'n': ntr}) + '\n'); f.flush()
    print(s, len(b['transactions']), size, round(lat, 2), ntr, flush=True)
print('done', calls())
