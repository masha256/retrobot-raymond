from lib import *
import json, sys, os
B=json.load(open(os.path.expanduser('~/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/a/dayscan_state.json')))['boundaries']
def bsig(d): return B[d]['sig']
T0={'2026-12-04':1796342400,'2026-12-05':1796428800,'2026-12-06':1796515200}
def day_sigs(addr, day, nextday, maxpages=40):
    before=bsig(nextday); start=T0[day]; out=[]; p=0
    while p<maxpages:
        r=sigs(addr,1000,before=before); p+=1
        for x in r:
            if x['blockTime'] is not None and x['blockTime']<start: return out,p,False
            out.append(x)
        if len(r)<1000: return out,p,False
        before=r[-1]['signature']
    return out,p,True
if __name__=='__main__':
    addr=sys.argv[1]; day=sys.argv[2]; nd=sys.argv[3]
    o,p,cap=day_sigs(addr,day,nd, int(sys.argv[4]) if len(sys.argv)>4 else 40)
    print(addr, day, 'sigs',len(o),'ok',sum(1 for x in o if x['err'] is None),'pages',p,'capped',cap)
    save('sigs_%s_%s.json'%(addr[:8],day), o)
