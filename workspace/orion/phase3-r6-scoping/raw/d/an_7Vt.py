import json,collections,sys
W='7VtfL8fvgNfhz17qKRMjzQEXgbdpnHHHQRh54R9jP2RJ'
R=[json.loads(l) for l in open(sys.argv[1]) if 'error' not in l]
c=collections.Counter(); a=collections.defaultdict(collections.Counter)
for r in R:
    sold=sum(v for k,v in r['sol'] if k==W)
    toks=[(m,v) for o,m,acc,v in r['tok'] if o==W]
    if sold: toks.append(('SOL',sold))
    srcs=sorted(set(o for o,m,acc,v in r['tok'] if v<0 and o!=W))[:2]
    for m,v in toks:
        k=('in' if v>0 else 'out', r['signers'][0], m[:6], tuple(s[:8] for s in srcs) if v>0 else tuple(r['ins'][:2]))
        c[k]+=1; a[k]['amt']+=v
print(len(R), 'span h', (max(r['bt'] for r in R)-min(r['bt'] for r in R))/3600)
for k,v in c.most_common(40): print(v, a[k]['amt'], k)
