from lib import *
from findout import window_sigs
import sys
G='GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS'
def bt(s):
    for k in range(10):
        try: return rpc('getBlockTime',[s+k]), s+k
        except RuntimeError: pass
def slot_at(ts, lo=440000000, hi=477567109):
    while hi-lo>2:
        m=(lo+hi)//2; t,_=bt(m)
        if t>=ts: hi=m
        else: lo=m
    return hi
out={}
for day,ts in [('2026-11-20',1795132800),('2026-11-01',1793491200),('2026-10-15',1792022400)]:
    s=slot_at(ts)
    ws=[x for x in window_sigs(G,s-3,s+60) if x['err'] is None]
    found=None
    for x in ws[:40]:
        t=tx(x['signature']); d=sol_delta(t,G)
        if d< -10**8:
            ks=keys(t); ch={k:po-pr for k,pr,po in zip(ks,t['meta']['preBalances'],t['meta']['postBalances']) if po!=pr}
            dest=max(ch,key=ch.get); found={'sig':x['signature'],'bt':t['blockTime'],'dest':dest,'dest_in':ch[dest]/1e9,'n_src':sum(1 for v in ch.values() if v<0),'ins':[l for l in t['meta']['logMessages'] if 'Instruction:' in l][:3]}; break
    out[day]={'slot':s,'n_window_sigs':len(ws),'sweep':found}; print(day,s,len(ws),found,flush=True)
save('p12_mayhem_depth.json',out)
