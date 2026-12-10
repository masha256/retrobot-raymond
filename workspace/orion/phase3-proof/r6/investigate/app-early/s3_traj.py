# 3F72P7 USDC balance trajectory 10-19 20:17 .. 10-22 00:00 from sampled txs (~every 20 min) + boundary txs
import json, collections
from lib import tx, iso, signers, keys, tok_deltas
F='3F72P7DKhYUZtTtz7WcgTcqcTe8trr2z8TBRw2mVXtnr'; K='KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ'; S4='4iWr1Pc2cjnPxTUwbfSUZRGX9ffMAZwqpWyorfca2faN'
a=[x for x in json.load(open('sigs_3F72P7_early.json')) if not x['err']]
a.sort(key=lambda x:(x['slot']))
print('per day', sorted(collections.Counter(iso(x['t'])[:10] for x in a).items()))
s4=set(x['sig'] for x in json.load(open('sigs_4iWr1P.json')))
both=[x for x in a if x['sig'] in s4]; print('in both lists', len(both), iso(both[0]['t']) if both else None)
picks={}
last=None
for x in a:
    k=x['t']//1200
    if k!=last: picks[x['sig']]=x; last=k
# last tx before each boundary
for b in (1760918400+0, 1761004800, 1761091200):
    pre=[x for x in a if x['t']<b]
    if pre: picks[pre[-1]['sig']]=pre[-1]
picks[a[-1]['sig']]=a[-1]
out=[]
for s,x in sorted(picks.items(), key=lambda kv: kv[1]['slot']):
    t=tx(s); ks=keys(t); m=t['meta']
    def bal(side):
        for b in m[side+'TokenBalances'] or []:
            if ks[b['accountIndex']]==F: return int(b['uiTokenAmount']['amount'])
    kl = m['postBalances'][ks.index(K)] if K in ks else None
    r={'sig':s,'t':iso(x['t']),'slot':x['slot'],'pre':bal('pre'),'post':bal('post'),'K_lamports':kl,'signers':signers(t)[:2],'d':[(o[:6] if o else None,m_[:4],v) for (acc,o,m_),v in tok_deltas(t).items()][:4]}
    out.append(r); print(r['t'], (r['post'] or 0)/1e6, kl, r['signers'][0][:6], r['d'][:3], flush=True)
json.dump(out,open('s3_traj.json','w'),indent=1)
