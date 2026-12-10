# KfHbT5 lamports at each 10-21 sweep (catch-up phase) -> SOL swapped per sweep, implied SOL/USDC rate; boundary USDC floats
import json
from lib import tx, iso, keys
K='KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ'; F='3F72P7DKhYUZtTtz7WcgTcqcTe8trr2z8TBRw2mVXtnr'
a=json.load(open('s2_cls.json'))
sw=sorted([x for x in a if K in x['signers'] and x['d4i']>0], key=lambda x:x['t'])
out=[]
for x in sw:
    t=tx(x['sig']); ks=keys(t); m=t['meta']; i=ks.index(K)
    fb=[int(b['uiTokenAmount']['amount']) for b in m['preTokenBalances'] if ks[b['accountIndex']]==F]
    out.append({'t':x['t'],'sig':x['sig'],'usdc':x['d4i'],'K_pre':m['preBalances'][i],'K_post':m['postBalances'][i],'F_pre':fb[0] if fb else None,'ixs':[l for l in m['logMessages'] if 'Instruction:' in l][:6]})
    print(x['t'], x['d4i']/1e6, m['preBalances'][i]/1e9, (fb[0]/1e6 if fb else None), flush=True)
json.dump(out,open('s5_sweeps.json','w'),indent=1)
tr=json.load(open('s3_traj.json'))
for b in ('2026-10-20T00:00:00Z','2026-10-21T00:00:00Z','2026-10-22T00:00:00Z'):
    pre=[r for r in tr if r['t']<b]; post=[r for r in tr if r['t']>=b]
    print(b, 'last before', pre[-1]['t'], pre[-1]['post']/1e6, '| first at/after', post[0]['t'] if post else None, (post[0]['pre']/1e6) if post else None)
