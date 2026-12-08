# J5's token accounts + sig counts of its USDC ATA over 12-01..12-07
from lib import *
r = rpc('getTokenAccountsByOwner', [J, {'programId': 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'}, {'encoding': 'jsonParsed', 'commitment': 'finalized'}])
r2 = rpc('getTokenAccountsByOwner', [J, {'programId': 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'}, {'encoding': 'jsonParsed', 'commitment': 'finalized'}])
accts = []
for x in r['value'] + r2['value']:
    i = x['account']['data']['parsed']['info']
    accts.append([x['pubkey'], i['mint'], i['tokenAmount']['uiAmountString']])
    print(x['pubkey'], i['mint'], i['tokenAmount']['uiAmountString'])
for a, m, _ in accts[:1]: pass
save('s7_j5_token_accounts.json', accts)
# extra bounds 12-06..12-08
B = load('bounds.json')
T05 = 1796428800; S05 = B['2026-12-05']; S06 = B['2026-12-06']; rate = (S06 - S05) / 86400
for k, d in [(2, '2026-12-07'), (3, '2026-12-08')]:
    ts = T05 + k * 86400; g = int(S05 + k * 86400 * rate)
    B[d] = slot_at(ts, g - 8000, g + 8000); print(d, B[d])
save('bounds.json', B)
