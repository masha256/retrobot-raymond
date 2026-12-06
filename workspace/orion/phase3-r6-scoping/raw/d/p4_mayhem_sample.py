from lib import *
import random, json, collections
G='GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS'; AG='BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s'
s=sigs(G,1000); ok=[x for x in s if x['err'] is None]
print('page span s', s[0]['blockTime']-s[-1]['blockTime'], 'ok', len(ok))
random.seed(5); pick=random.sample(ok,120)
recs=[]
for x in pick:
    t=tx(x['signature']); ks=keys(t)
    d=sol_delta(t,G)
    progs=sorted(set(ks[ix['programIdIndex']] if 'programIdIndex' in ix else ix.get('programId') for ix in t['transaction']['message']['instructions']))
    sg=signer(t)
    big=[[k,po-pr] for k,pr,po in zip(ks,t['meta']['preBalances'],t['meta']['postBalances']) if abs(po-pr)>10**7]
    wsol=[[k[0],v] for k,v in tok_deltas(t).items() if v and k[1].startswith('So111') and k[0]==G]
    recs.append({'sig':x['signature'],'bt':t['blockTime'],'d':d,'wsol':wsol,'signers':sg,'agent_in':AG in ks,'progs':progs,'big':big,'logs':[l for l in t['meta']['logMessages'] if 'Instruction:' in l][:12]})
save('p4_mayhem_sample.json',recs)
c=collections.Counter(); amt=collections.Counter()
for r in recs:
    k=('in' if r['d']>0 else 'out' if r['d']<0 else 'zero')+('/agent' if r['agent_in'] else '/user')+('/signerG' if G in r['signers'] else '')
    c[k]+=1; amt[k]+=r['d']
for k in c: print(k,c[k],amt[k]/1e9)
for r in recs:
    if r['d']<0 or (r['agent_in'] and r['d']!=0): print(r['d']/1e9, r['signers'][:2], r['logs'][:6], r['big'][:5]); 
print(calls())
