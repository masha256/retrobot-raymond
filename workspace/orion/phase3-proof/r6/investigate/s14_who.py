from lib import *
res = load('s13_after_swap_2026-12-02.json')
addrs = set()
for r in res:
    for k in r['cp']:
        a, o, m = k.split('|')
        if m == USDC and not a.startswith('nML7'): addrs.add((a, o))
for a, o in addrs:
    print('ATA', a, 'owner', o)
    for x in (a, o):
        info = rpc('getAccountInfo', [x, {'encoding': 'jsonParsed', 'commitment': 'finalized'}])['value']
        print('  ', x, 'lamports', info and info['lamports'] / 1e9, 'owner-prog', info and info['owner'], 'exec', info and info['executable'],
              'parsed' if info and isinstance(info['data'], dict) else (info and len(info['data'][0])), (info['data']['parsed']['info'].get('tokenAmount', {}).get('uiAmountString') if info and isinstance(info['data'], dict) else ''))
        s = sigs(x, 1000)
        print('   last1000 sigs span', iso(s[-1]['blockTime']), '->', iso(s[0]['blockTime']), len(s))
