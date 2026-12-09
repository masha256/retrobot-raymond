from lib import *
UA='65J3zUhD3hkHDjQio8zxu6BDT8DNPNJbNjHjyXe5fRZQ'
GL='4wTV1YmiEkRvAtNtsSGPtUrqRYQMe5SKy2uB4Jjaxnjf'
R=['GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS','4budycTjhs9fD6xw62VBducVTNgMgJJ5BgtKq7mAZwn6','8SBKzEQU4nLSzcwF4a74F2iaUDQyTfjGndn6qUWBnrpR','4UQeTP1T39KZ9Sfxzo3WR5skgsaP6NZa87BAkuazLEKH','8sNeir4QsLsJdYpc9RZacohhK1Y5FLU3nC5LXgYB4aa6','Fh9HmeLNUMVCvejxCtCL2DbYaRyBFVJ5xrWkLnMH6fdk','463MEnMeGyJekNZFQSTUABBEbLnvMTALbT6ZmsxAbAdq','6AUH3WEHucYZyC61hqpqYUWVto5qA5hjHuNQ32GNnNxA']
WS='So11111111111111111111111111111111111111112'
out={}
def allsigs(a,maxpages=30):
    o=[];b=None
    for _ in range(maxpages):
        r=sigs(a,1000,before=b)
        o+=r
        if len(r)<1000: break
        b=r[-1]['signature']
    return o
u=allsigs(UA)
print('agentUSDC ATA sigs',len(u),'oldest',iso(u[-1]['blockTime']), u[-1]['signature'][:12])
out['ua']=[[x['signature'],x['slot'],x['blockTime'],bool(x['err'])] for x in u]
g=allsigs(GL,5)
print('global sigs',len(g),'oldest',iso(g[-1]['blockTime']))
out['global']=[[x['signature'],x['slot'],x['blockTime'],bool(x['err'])] for x in g]
for x in g:
    if '2026-09-15'<=iso(x['blockTime'])<='2026-11-05': print(' G',iso(x['blockTime']),x['signature'][:16],x['err'] is not None)
out['ata']={}
for r in R:
    v=rpc('getTokenAccountsByOwner',[r,{'mint':WS},{'encoding':'jsonParsed'}])
    out['ata'][r]=[a['pubkey'] for a in v['value']]
    u2=rpc('getTokenAccountsByOwner',[r,{'mint':USDC},{'encoding':'jsonParsed'}])
    out.setdefault('usdcata',{})[r]=[a['pubkey'] for a in u2['value']]
print(out['ata'],out['usdcata'])
save('s4.json',out)
