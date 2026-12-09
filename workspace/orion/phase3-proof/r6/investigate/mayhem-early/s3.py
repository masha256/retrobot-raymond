# per boundary: sigs in [B-120s, B+180s] of agent, 2 reserved recips, agent USDC ATA; intersect; fetch candidates
from lib import *
import sys
B=load('bounds.json')
AG='Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA'
R=['GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS','4budycTjhs9fD6xw62VBducVTNgMgJJ5BgtKq7mAZwn6']
UA='65J3zUhD3hkHDjQio8zxu6BDT8DNPNJbNjHjyXe5fRZQ'
def window(addr, before, tmin):
    out=[]; b=before
    while True:
        r=sigs(addr,1000,before=b)
        if not r: break
        out+= [x for x in r if (x['blockTime'] or 0)>=tmin]
        if (r[-1]['blockTime'] or 0)<tmin or len(r)<1000: break
        b=r[-1]['signature']
    return out
res={}
try: res=load('s3.json')
except Exception: pass
for d in sys.argv[1:]:
    s0=B[d]['slot']; T0=calendar_ts= None
    sig,sl,bt=block_first_sig(s0+int(180*4.6))
    tmin=bt-300
    W={a:window(a,sig,tmin) for a in [UA]+R}
    S={a:{x['signature'] for x in v} for a,v in W.items()}
    cand=(S[R[0]]&S[R[1]]) | S[UA]
    print(d,'anchor',iso(bt),{a[:6]:len(v) for a,v in W.items()},'cand',len(cand),flush=True)
    out=[]
    for c in cand:
        t=tx(c); ins,_=ixs(t)
        sd=sol_deltas(t); td=tok_deltas(t)
        out.append({'sig':c,'slot':t['slot'],'time':iso(t['blockTime']),'bt':t['blockTime'],'err':t['meta']['err'],'signers':signers(t),'ins':ins,
          'sol':sd,'tok':[[a,o,m,v] for (a,o,m),v in td.items()]})
    out.sort(key=lambda x:x['slot'])
    for o in out: print(' ',o['time'],o['slot'],o['sig'][:12],[s[:6] for s in o['signers']],o['ins'],'err' if o['err'] else '', 'nsol',len(o['sol']),'ntok',len(o['tok']),flush=True)
    res[d]={'anchor':iso(bt),'counts':{a:len(v) for a,v in W.items()},'txs':out}
    save('s3.json',res)
