from lib import *
import glob, json
def block_sig(slot):
    for k in range(20):
        try:
            b = rpc('getBlock', [slot+k, {'transactionDetails':'signatures','maxSupportedTransactionVersion':1,'rewards':False,'commitment':'finalized'}])
            if b and b.get('signatures'): return b['signatures'][0], slot+k
        except RuntimeError as e:
            pass
    raise RuntimeError('noblock')
def window_sigs(addr, slo, shi):
    before, s = block_sig(shi+1)
    out=[]
    while True:
        r = sigs(addr, 1000, before=before)
        for x in r:
            if x['slot'] <= slo: return out[::-1]
            out.append(x)
        if len(r)<1000: return out[::-1]
        before = r[-1]['signature']
def bal_after(t, addr, ata_mode):
    if not ata_mode:
        ks=keys(t); i=ks.index(addr); return t['meta']['preBalances'][i], t['meta']['postBalances'][i]
    ks=keys(t); i=ks.index(addr)
    pre=[int(b['uiTokenAmount']['amount']) for b in t['meta']['preTokenBalances'] if b['accountIndex']==i]
    post=[int(b['uiTokenAmount']['amount']) for b in t['meta']['postTokenBalances'] if b['accountIndex']==i]
    return (pre[0] if pre else 0), (post[0] if post else 0)
def find_drop(addr, slo, shi, ata_mode=False, min_drop=10**8):
    """return txs in window whose own delta on addr is < -min_drop (bisect over ok sigs on post-balance vs start)"""
    ws=[x for x in window_sigs(addr, slo, shi) if x['err'] is None]
    cache={}
    def g(i):
        if i not in cache: cache[i]=tx(ws[i]['signature'])
        return cache[i]
    found=[]
    # linear scan if small, else bisect for first point where post < start-min_drop
    pre0,_=bal_after(g(0),addr,ata_mode)
    lo,hi=0,len(ws)-1
    _,posthi=bal_after(g(hi),addr,ata_mode)
    if posthi >= pre0 - min_drop and len(ws)>40:
        return ws, found, len(cache)  # no net drop detectable
    while hi-lo>1:
        m=(lo+hi)//2
        _,pm=bal_after(g(m),addr,ata_mode)
        if pm < pre0 - min_drop: hi=m
        else: lo=m
    for i in (lo,hi):
        p,q=bal_after(g(i),addr,ata_mode)
        if q-p < -min_drop: found.append((ws[i]['signature'], q-p, g(i)))
    return ws, found, len(cache)
