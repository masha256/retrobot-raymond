# KfHbT5 SOL lamports, hourly 10-19 20:00 .. 10-22 01:00, via its newest sig before a block
import json
from lib import sigs, tx, iso, keys, block_first_sig, signers, rpc
K='KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ'; F='3F72P7DKhYUZtTtz7WcgTcqcTe8trr2z8TBRw2mVXtnr'
B={'2026-10-19':458626070,'2026-10-20':459023996,'2026-10-21':459421249,'2026-10-22':459823752}
T0=1760832000  # 2026-10-19T00:00Z
pts=[]
ds=sorted(B); 
for h in range(20, 74):
    d=h//24; frac=(h%24)/24
    s0=B[ds[d]]; s1=B[ds[d+1]] if d+1<len(ds) else s0+400000
    pts.append(int(s0+(s1-s0)*frac))
out=[]
for sl in pts:
    b, bs, bt = block_first_sig(sl)
    r = [x for x in sigs(K, 5, b) if x['err'] is None]
    if not r:
        print(iso(bt), 'no K sig before'); out.append({'t':iso(bt),'slot':bs,'none':True}); continue
    x = r[0]
    t = tx(x['signature']); ks = keys(t); m = t['meta']; i = ks.index(K)
    o={'t':iso(x['blockTime']),'slot':x['slot'],'sig':x['signature'],'K_pre':m['preBalances'][i],'K_post':m['postBalances'][i],'signers':signers(t)[:2]}
    out.append(o); print(o['t'], o['K_post']/1e9, o['signers'][0][:6], flush=True)
json.dump(out, open('s4_sol.json','w'), indent=1)
tk = rpc('getTokenAccountsByOwner', [K, {'programId':'TokenkegQfeYzswS4dHeEJAh5aRnnrMFRbn6AX6PCyY'}, {'encoding':'jsonParsed'}])
print([(a['pubkey'], a['account']['data']['parsed']['info']['mint'][:6], a['account']['data']['parsed']['info']['tokenAmount']['uiAmount']) for a in tk['value']])
