import json
o=json.load(open('s9_usdc_2026-12-02.json'))
for r in o['found']:
    for k,v in r['tok'].items(): print(r['time'],k,v)
