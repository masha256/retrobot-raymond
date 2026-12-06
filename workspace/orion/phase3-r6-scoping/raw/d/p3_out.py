from findout import *
P=json.load(open(sorted(glob.glob('p2_poll_*.json'))[-1])); A=P['addrs']; R=P['rows']
res={}
for addr,ata in [('KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ',False),('3F72P7DKhYUZtTtz7WcgTcqcTe8trr2z8TBRw2mVXtnr',True)]:
    j=A.index(addr)
    for a,b in zip(R,R[1:]):
        if b['v'][j] < a['v'][j]:
            ws,found,nc=find_drop(addr,a['slot'],b['slot'],ata, 10**8 if not ata else 10**7)
            print(addr[:6], 'window sigs', len(ws), 'tx fetched', nc)
            for s,d,t in found:
                print('  drop',s[:20],d,'signers',signer(t))
                ks=keys(t)
                ch=[(k,po-pr) for k,pr,po in zip(ks,t['meta']['preBalances'],t['meta']['postBalances']) if po!=pr]
                print('  sol changes',ch[:10]); print('  tok',[(k[0],k[1][:6],v) for k,v in tok_deltas(t).items() if v])
                res.setdefault(addr,[]).append({'sig':s,'delta':d,'signers':signer(t),'sol':ch,'tok':[[k[0],k[1],v] for k,v in tok_deltas(t).items() if v],'logs':t['meta']['logMessages'][:30],'blockTime':t['blockTime']})
save('p3_app_fee_outflows.json',res); print(calls())
