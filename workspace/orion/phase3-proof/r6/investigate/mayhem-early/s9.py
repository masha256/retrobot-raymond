# continuity check: per account, samples + sweep pre/post points must be non-decreasing except at SweepFees txs
from lib import *
s7=load('s7.json'); s8=load('s8.json'); d5=load('s5.json')
sw={r['sig']:r for r in d5['rows'] if r['kind']=='SOL'}
accts=list(next(iter(s8.values()))['pre'])
viol=[]; npts=0
for a in accts:
    pts=[]
    for sig,v in s8.items():
        bt=None
        for r in d5['rows']:
            if r['sig']==sig: bt=r['slot']
        pts.append((bt,0,v['pre'][a],'pre '+sig[:10])); pts.append((bt,1,v['post'][a],'post '+sig[:10]))
    for k,row in s7.items():
        x=row.get(a)
        if x: pts.append((None,2,x[0],k,x[1],x[3]))
    # order: samples by blockTime; sweeps by slot -> convert sample to slot via blockTime: use time ordering
    seq=[]
    for sig,v in s8.items():
        r=sw[sig]; t=calendar_t=r['time']
        seq.append((r['time'],0,v['pre'][a],'pre '+sig[:10])); seq.append((r['time'],1,v['post'][a],'post '+sig[:10]))
    for k,row in s7.items():
        x=row.get(a)
        if x: seq.append((iso(x[1]),2,x[0],'sample@'+k+' '+','.join(x[3])))
    seq.sort()
    prev=None
    for p in seq:
        npts+=1
        if prev and p[2]<prev[2] and not (p[1]==1):
            viol.append((a[:8],prev,p))
        prev=p
print('points',npts,'violations',len(viol))
for v in viol[:30]: print(v)
