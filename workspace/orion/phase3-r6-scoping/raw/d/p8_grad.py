from lib import *
import collections
M='39azUYFWPz3VHgKCf3VChUwbpURdCHRxjWVowf5jUJjg'
s=sigs(M,1000); ok=[x for x in s if x['err'] is None]
print('39azUY page span h', (s[0]['blockTime']-s[-1]['blockTime'])/3600, 'n', len(s), 'ok', len(ok))
recs=[]
for x in ok[:12]:
    t=tx(x['signature']); ks=keys(t)
    ch=[(k,po-pr) for k,pr,po in zip(ks,t['meta']['preBalances'],t['meta']['postBalances']) if abs(po-pr)>=10**6]
    ins=[l for l in t['meta']['logMessages'] if 'Instruction:' in l]
    recs.append({'sig':x['signature'],'bt':t['blockTime'],'signers':signer(t),'ins':ins[:15],'ch':ch,'tok':[[k[0],k[1],v] for k,v in tok_deltas(t).items() if v][:10]})
    print(iso(t['blockTime']), signer(t)[:2], ins[:6]); print('   ', ch[:12])
save('p8_migrator_sample.json',{'page':s,'txs':recs})
