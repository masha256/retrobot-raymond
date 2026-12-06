import json,collections,sys
ATA='4iWr1Pc2cjnPxTUwbfSUZRGX9ffMAZwqpWyorfca2faN'; USDC='EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
R=[json.loads(l) for l in open(sys.argv[1]) if 'error' not in l]
c=collections.Counter(); a=collections.Counter()
for r in R:
    d=sum(v for o,m,acc,v in r['tok'] if acc==ATA)
    if d>0:
        src=[o for o,m,acc,v in r['tok'] if m==USDC and v<0]
        k=('in', r['signers'][0], tuple(src[:1]))
    elif d<0: k=('out', r['signers'][0][:6], tuple(r['ins'][:2]))
    else: k=('zero', r['signers'][0][:6], tuple(r['ins'][:2]))
    c[k]+=1; a[k]+=d
print(len(R), 'span', min(r['bt'] for r in R), max(r['bt'] for r in R))
for k,v in c.most_common(25): print(v, round(a[k]/1e6,2), k)
