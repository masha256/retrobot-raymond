# balance trajectory of 16 reserved accounts (lamports) sampled every 2h; detect any decrease outside SweepFees
from lib import *
import calendar
d4=load('s4.json'); B=load('bounds.json')
R=list(d4['ata'].keys()); A=R+[d4['ata'][r][0] for r in R]
s0=B['2026-10-17']['slot']; t0=calendar.timegm((2026,10,17,0,0,0))
try: out=load('s7.json')
except Exception: out={}
for h in range(1,121,2):
    key=iso(t0+h*3600)
    if key in out: continue
    est=s0+int(h*3600*4.62)
    sl=slot_at(t0+h*3600, est-3000, est+3000)
    sig,sl2,bt=block_first_sig(sl)
    row={}
    for a in A:
        r=sigs(a,1,before=sig)
        if not r: row[a]=None; continue
        t=tx(r[0]['signature'])
        row[a]=[bal(t,a,'post'),t['blockTime'],r[0]['signature'],ixs(t)[0]]
    out[key]=row; save('s7.json',out)
    print(key, sum(v[0] for v in row.values() if v)/1e9, flush=True)
