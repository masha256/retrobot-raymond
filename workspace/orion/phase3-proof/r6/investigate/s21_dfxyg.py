# do DoAsx payouts / in-trade legs / top-ups reference DfXygSm4? (tests the cheap top-up finder idea)
from lib import *
DF = 'DfXygSm4jCyNCybVYYK6DwvWqjKee8pbDmJGcLWNDXjh'
rows = [json.loads(l) for l in open('tx_DoAsx_2026-12-05.jsonl')]
pick = [r for r in rows if J in r['signers']][:2] + [r for r in rows if DX in r['signers'] and r['d'] < 0][:4] + [r for r in rows if r['d'] > 0 and J not in r['signers']][:3]
for r in pick:
    t = tx(r['sig']); ks = keys(t)
    print(iso(r['t']), 'J5-signed' if J in r['signers'] else ('payout' if DX in r['signers'] else 'trade-leg'), round(r['d'] / 1e9, 4), 'DfXyg in keys:', DF in ks, 'DfXyg delta', sol_deltas(t).get(DF))
