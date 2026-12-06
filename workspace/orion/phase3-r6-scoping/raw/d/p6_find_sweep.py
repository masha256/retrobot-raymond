from balat import *
import sys
A=sys.argv[1]; tlo=int(sys.argv[2]); thi=int(sys.argv[3]); thr=float(sys.argv[4])*1e9
lo,hi=slot_of(tlo),slot_of(thi)
blo,_,_,_=bal_at_slot(A,lo)
while hi-lo>200:
    m=(lo+hi)//2; b,s,bt,_=bal_at_slot(A,m)
    print(m,iso(bt),b/1e9,flush=True)
    if b < blo - thr: hi=m
    else: lo=m
from findout import window_sigs
ws=[x for x in window_sigs(A,lo,hi) if x['err'] is None]
print('window', len(ws))
for x in ws:
    t=tx(x['signature']); d=sol_delta(t,A)
    if d < -thr/2:
        ks=keys(t)
        ch=[(k,po-pr) for k,pr,po in zip(ks,t['meta']['preBalances'],t['meta']['postBalances']) if po!=pr]
        print('SWEEP',x['signature'],iso(t['blockTime']),d/1e9,signer(t),ch,[l for l in t['meta']['logMessages'] if 'Instruction' in l][:10])
        save('p6_sweep_%s.json'%A[:6], t); break
print(calls())
