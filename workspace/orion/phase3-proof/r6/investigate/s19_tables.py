# appendix tables: J5 txs |d|>1 SOL 12-01..03, DoAsx |d|>1 SOL CSV + summary, HDyBe6 USDC transfers
import json, os, csv
from datetime import datetime, timezone
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
J='J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5'; DX='DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb'; HD='HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis'
GK='GKFwoagcyRMbgTurc11uSkzrh79AgrL72bF6M7JJaMvu'; BB='78hoB7emUo7zF5kdNf9TFxzpLRKCy8Jgft5cu69Byuax'
L = []
L.append('| time (UTC) | signature | signer | kind / instruction | J5 Δ SOL | counterparties |')
L.append('|---|---|---|---|---|---|')
for d in ['2026-12-01', '2026-12-02', '2026-12-03']:
    for r in json.load(open(f's6_j5_{d}.json'))['found']:
        cp = r['sol_counterparties']
        if DX in cp: kind = 'top-up of cashback DoAsx (System transfer)'
        elif 'BuyExactQuoteInV2' in r['ins']:
            u = sum(v for k, v in r['tok'].items() if k.startswith(HD)) / 1e6
            kind = f'SOL→USDC swap: term9YPb… Route → PumpSwap BuyExactQuoteInV2 (pool Gf7sXM…), +{u:,.2f} USDC to J5 ATA HDyBe6…'
        elif GK in cp or BB in cp: kind = 'sweep 50/50 GKFwoa/78hoB'
        else: kind = 'other'
        cps = ', '.join(f"{k[:6]}… {v/1e9:+.3f}" for k, v in cp.items())
        L.append(f"| {r['time']} | `{r['sig']}` | {', '.join(s[:6] + '…' for s in r['signers'])} | {kind} | {r['j5_delta']/1e9:+.4f} | {cps} |")
open('appendix_j5_txs_1201_1203.md', 'w').write('\n'.join(L) + '\n')
# DoAsx |d|>1 CSV
with open('doasx_gt1sol.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['day', 'time', 'signature', 'signers', 'doasx_delta_sol', 'kind', 'counterparties_gt_0.1'])
    for d in ['2026-12-01', '2026-12-02', '2026-12-03', '2026-12-05']:
        fn = f'tx_DoAsx_{d}.jsonl'
        if not os.path.exists(fn): continue
        for l in open(fn):
            r = json.loads(l)
            if abs(r['d']) <= 10**9: continue
            kind = 'topup_from_J5' if J in r['signers'] and r['d'] > 0 else ('payout' if DX in r['signers'] and r['d'] < 0 else 'other')
            w.writerow([d, iso(r['t']), r['sig'], ' '.join(r['signers']), r['d'] / 1e9, kind, json.dumps({k: v / 1e9 for k, v in r['big'].items() if k != DX})])
# USDC transfers out of HDyBe6
L = ['| day | time | signature | to (owner) | USDC |', '|---|---|---|---|---|']
for fn, owner in (('s16_899.json', 'E6HyA4… (ATA 899bwz…)'), ('s11_y112.json', 'EkEoyR… (ATA Y112Hn…)')):
    o = json.load(open(fn))
    for d, rows in o.items():
        for r in rows:
            v = r['from_hd'] if fn.startswith('s16') else -r['from_hd']
            if v > 0: L.append(f"| {d} | {r['time']} | `{r['sig']}` | {owner} | {v/1e6:,.2f} |")
open('appendix_hdybe6_usdc_out.md', 'w').write('\n'.join(sorted(L[2:], key=lambda s: s.split('|')[2]) and (L[:2] + sorted(L[2:], key=lambda s: s.split('|')[2]))) + '\n')
print(open('appendix_j5_txs_1201_1203.md').read()[:3000])
