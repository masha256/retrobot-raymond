from lib import *
from findout import block_sig
S0,S1=477567109,477971213; T0=1796428800
def slot_of(t): return S0+int((t-T0)*(S1-S0)/86400)
def bal_at_slot(addr, slot):
    bs,_=block_sig(slot)
    r=sigs(addr,1,before=bs)[0]
    t=tx(r['signature']); ks=keys(t); i=ks.index(addr)
    return t['meta']['postBalances'][i], r['signature'], t['blockTime'], t
