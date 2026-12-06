from findout import *
from lib import *
G='GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS'
res={}
for day,s in [('2026-12-04',477164296),('2026-12-05',477567109),('2026-12-06',477971213)]:
    ws=[x for x in window_sigs(G,s-3,s+40) if x['err'] is None]
    for x in ws:
        t=tx(x['signature']); d=sol_delta(t,G)
        if d < -10**9:
            ks=keys(t)
            ch={k:po-pr for k,pr,po in zip(ks,t['meta']['preBalances'],t['meta']['postBalances']) if po!=pr}
            tk=[[k[0],k[1],ks[k[2]],v] for k,v in tok_deltas(t).items() if v]
            dest=max(ch,key=ch.get)
            res[day]={'sig':x['signature'],'bt':t['blockTime'],'slot':t['slot'],'signers':signer(t),'dest':dest,'dest_in':ch[dest],'src_out':-sum(v for k,v in ch.items() if v<0),'changes':ch,'tok':tk,'fee':t['meta']['fee']}
            print(day, iso(t['blockTime']), t['slot'], 'dest', dest, ch[dest]/1e9, 'n src', sum(1 for v in ch.values() if v<0), 'tok', tk)
            break
    else: print(day,'no sweep in window', len(ws))
save('p7_mayhem_sweeps.json',res)
# owners of the 8 extra accounts
xs=[k for k,v in res['2026-12-05']['changes'].items() if v<0 and k not in ('GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS',)]
r=rpc('getMultipleAccounts',[xs,{'encoding':'jsonParsed'}])
for k,v in zip(xs,r['value']):
    print(k, v and v['owner'], v and (v['data'].get('parsed',{}).get('info',{}).get('owner') if isinstance(v['data'],dict) else len(v['data'][0])), v and v['lamports'])
print(calls())
