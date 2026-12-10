# classify 4iWr1P txs: 10-21 non-burst, plus samples of 10-20/10-21 bursts and 10-19
import json, collections, random
from lib import tx, iso, signers, tok_deltas, keys
S='4iWr1Pc2cjnPxTUwbfSUZRGX9ffMAZwqpWyorfca2faN'; K='KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ'
a=json.load(open('sigs_4iWr1P.json'))
pick=[x for x in a if iso(x['t'])[:13] in ('2026-10-21T14','2026-10-21T20','2026-10-21T21','2026-10-21T22','2026-10-21T23')]
random.seed(1)
for h in ('2026-10-20T19','2026-10-21T18','2026-10-19T21','2026-10-19T22','2026-10-19T23','2026-10-19T19'):
    pick += random.sample([x for x in a if iso(x['t'])[:13]==h and not x['err']], 15)
out=[]
for x in pick:
    t=tx(x['sig']); d=tok_deltas(t)
    me=sum(v for (acc,o,m),v in d.items() if acc==S)
    others=[(acc,o,m[:4],v) for (acc,o,m),v in d.items() if acc!=S]
    out.append({'sig':x['sig'],'t':iso(x['t']),'signers':signers(t),'d4i':me,'others':others,'K':K in keys(t)})
    print(out[-1]['t'], out[-1]['signers'][:2], me/1e6, [(o[1][:6] if o[1] else None,o[2],o[3]/1e6) for o in others][:3], flush=True)
json.dump(out,open('s2_cls.json','w'),indent=1)
