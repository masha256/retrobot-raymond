from balat import *
import random, collections, json
J='J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5'; Dx='DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb'
out={}
b,s,bt,_=bal_at_slot(J,477164296); out['J5_bal_1204_0000']=[b,bt]; print('J5 12-04 00:00',b/1e9,iso(bt))
S=[x for x in json.load(open('sigs_DoAsxPQg_2026-12-05.json')) if x['err'] is None]
random.seed(3); pick=random.sample(S,120)
c=collections.Counter(); a=collections.Counter(); ex=[]
for x in pick:
    t=tx(x['signature']); d=sol_delta(t,Dx); jd=sol_delta(t,J); sg=signer(t)
    k=('in' if d>0 else 'out' if d<0 else 'zero', 'DoAsx_signs' if Dx in sg else 'J5_signs' if J in sg else 'other', 'J5_in_tx' if J in keys(t) else '')
    c[k]+=1; a[k]+=d
    if len(ex)<6 and d!=0: ex.append({'sig':x['signature'],'d':d,'jd':jd,'k':k,'ins':[l[26:] for l in t['meta']['logMessages'] if l.startswith('Program log: Instruction: ')][:5]})
out['doasx_sample']={str(k):[c[k],a[k]] for k in c}; out['ex']=ex
for k in c: print(k,c[k],a[k]/1e9)
for e in ex: print(e)
save('p15_terminal_doasx_sample.json',out)
