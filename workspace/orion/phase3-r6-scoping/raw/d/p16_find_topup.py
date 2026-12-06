from balat import *
from findout import window_sigs
import sys
A=sys.argv[1]; tlo=int(sys.argv[2]); thi=int(sys.argv[3]); thr=float(sys.argv[4])*1e9
lo,hi=slot_of(tlo),slot_of(thi)
blo,_,_,_=bal_at_slot(A,lo)
while hi-lo>150:
    m=(lo+hi)//2; b,s,bt,_=bal_at_slot(A,m); print(m,iso(bt),b/1e9,flush=True)
    if b > blo + thr: hi=m
    else: lo=m; blo=min(blo,b) if False else blo
ws=[x for x in window_sigs(A,lo,hi) if x['err'] is None]; print('window',len(ws))
for x in ws:
    t=tx(x['signature']); d=sol_delta(t,A)
    if d>thr/2:
        ks=keys(t); ch=[(k,po-pr) for k,pr,po in zip(ks,t['meta']['preBalances'],t['meta']['postBalances']) if po!=pr]
        print('TOPUP',x['signature'],iso(t['blockTime']),d/1e9,signer(t),ch[:6]); save('p16_topup_%s.json'%A[:6],{'sig':x['signature'],'bt':t['blockTime'],'d':d,'signers':signer(t),'ch':ch}); break
