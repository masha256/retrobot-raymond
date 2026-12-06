# Backfill PumpSwap protocol-fee claims (recipient half) for complete UTC days by scanning
# C1oVom's WSOL ATA (AKJRX...) signatures and decoding fee-program ClaimProtocolFees events.
import sys, json, base64, struct, datetime, collections
sys.path.insert(0, '/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/b/')
from lib import *

DW = 'AKJRXDtaWtuc55tYUELTh7855GLUuWPG234AfkojYKBk'
CLAIM_EV = bytes.fromhex('83a3d1707b8569eb')
START = int(datetime.datetime(2026, 12, 3, tzinfo=datetime.timezone.utc).timestamp())
END = int(datetime.datetime(2026, 12, 6, tzinfo=datetime.timezone.utc).timestamp())

allsig = []; before = None
while True:
    s = sigs(DW, 1000, before=before)
    if not s: break
    allsig += s; before = s[-1]['signature']
    if s[-1]['blockTime'] < START - 1800: break
json.dump(allsig, open(RAW + 'backfill_dw_sigs.json', 'w'))
sel = [x for x in allsig if START - 1800 <= x['blockTime'] < END + 1800 and not x['err']]
print('sigs', len(allsig), 'selected', len(sel), 'calls', CALLS, flush=True)

rows = []
for n, x in enumerate(sel):
    tx = gtx(x['signature'])
    if not tx: continue
    claims = []
    for l in tx['meta']['logMessages'] or []:
        if l.startswith('Program data:'):
            bb = base64.b64decode(l.split(': ')[1])
            if len(bb) == 121 and bb[:8] == CLAIM_EV:
                claims.append({'idx': bb[16], 'recipient': b58e(bb[17:49]), 'dest': b58e(bb[49:81]),
                               'mint': b58e(bb[81:113]), 'amount': struct.unpack_from('<Q', bb, 113)[0]})
    logs = sorted(set(l.split('Instruction: ')[1] for l in tx['meta']['logMessages'] or [] if 'Instruction: ' in l))
    rows.append({'sig': x['signature'], 'bt': tx['blockTime'], 'slot': tx['slot'], 'signer': tx['transaction']['message']['accountKeys'][0], 'ixs': logs, 'claims': claims})
    if n % 200 == 0: print(n, CALLS, flush=True)
json.dump(rows, open(RAW + 'backfill_dw_claims.json', 'w'))
print('done', len(rows), CALLS)
