from lib import *
import random, collections
K='KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ'; USDC='EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
s=sigs(K,1000); ok=[x for x in s if x['err'] is None]
span=s[0]['blockTime']-s[-1]['blockTime']; print('span',span,'ok',len(ok),'of',len(s))
random.seed(7); pick=random.sample(ok,150)
recs=[]; agg=collections.Counter(); cnt=collections.Counter()
for x in pick:
    t=tx(x['signature']); ks=keys(t); sg=signer(t)
    d=sol_delta(t,K); u=sum(v for k,v in tok_deltas(t).items() if k[0]==K and k[1]==USDC)
    progs=sorted(set(ks[ix['programIdIndex']] if 'programIdIndex' in ix else ix.get('programId') for ix in t['transaction']['message']['instructions']))
    ins=[l[26:] for l in t['meta']['logMessages'] if l.startswith('Program log: Instruction: ')][:8]
    cls=('self' if K in sg else 'pumpprog' if '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P' in ks else 'amm' if 'pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA' in ks else 'order' if 'Dsug6JqUcLJaTJCx7ufPREeHjnMakmVEAYSi5oaAEnzK' in ks else 'other')
    mob='6Vo3245eszAb5wuqEMw8mGdbfRUdKbHhDHP5LcaGuTAB' in ks
    cnt[(cls,mob)]+=1; agg[(cls,mob,'sol')]+=d; agg[(cls,mob,'usdc')]+=u
    recs.append({'sig':x['signature'],'cls':cls,'mobile':mob,'d_sol':d,'d_usdc':u,'progs':progs,'ins':ins,'signers':sg})
save('p14_app_fee_wallet_sample.json',{'span_s':span,'n_page':len(s),'recs':recs})
for k,v in cnt.items(): print(k,v,'sol',agg[k+('sol',)]/1e9,'usdc',agg[k+('usdc',)]/1e6)
for r in recs:
    if r['cls'] in ('other','order') or abs(r['d_sol'])>2*10**8: print(r['cls'],r['d_sol']/1e9,r['d_usdc']/1e6,r['progs'][:4],r['ins'][:4])
