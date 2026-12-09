# do J5 swaps / USDC forwards / sweeps tag DfXygSm4 too? and DfXyg day sig count
from lib import *
DF = 'DfXygSm4jCyNCybVYYK6DwvWqjKee8pbDmJGcLWNDXjh'
o = load('s6_j5_2026-12-05.json')
sw = [r for r in o['found'] if 'BuyExactQuoteInV2' in r['ins']][:1]
swp = [r for r in o['found'] if GK in r['sol_counterparties']][:1]
fw = [r for r in load('s16_899.json')['2026-12-05'] if r['from_hd'] > 0][:1]
for lab, s in [('swap', sw[0]['sig']), ('sweep', swp[0]['sig']), ('usdc-forward', fw[0]['sig'])]:
    t = tx(s); print(lab, 'DfXyg in keys:', DF in keys(t), sol_deltas(t).get(DF))
