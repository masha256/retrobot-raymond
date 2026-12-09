from lib import *
d3=load('s3.json'); d4=load('s4.json')
R=list(d4['ata'].keys()); WS={d4['ata'][r][0]:r for r in R}; UC={d4['usdcata'][r][0]:r for r in R}
RES=set(R)|set(WS)
own={}
for a in R+list(WS)[:1]:
    v=rpc('getAccountInfo',[a,{'encoding':'base64'}])['value']; own[a]=v and v['owner']
print('owners',{k[:6]:v for k,v in own.items()})
rows=[]
for b in sorted(d3):
    for t in d3[b]['txs']:
        if t['ins']!=['SweepFees']: continue
        sol=t['sol']; ag=sol.get('Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA',0)
        drop=-sum(v for k,v in sol.items() if k in RES)
        touched=sorted(k[:6] for k in sol if k in RES)
        others={k[:8]:v for k,v in sol.items() if k not in RES}
        udrop=-sum(v for a,o,m,v in t['tok'] if m==USDC and a in UC)
        uin=sum(v for a,o,m,v in t['tok'] if m==USDC and a not in UC)
        wsol_tok=sum(v for a,o,m,v in t['tok'] if a in WS)
        kind='SOL' if drop else ('USDC' if udrop else '?')
        r=dict(boundary=b,kind=kind,sig=t['sig'],slot=t['slot'],time=t['time'],signers=t['signers'],err=t['err'],sol_drop_lamports=drop,sol_drop=drop/1e9,
               n_reserved_touched=len(touched),others=others,usdc_drop=udrop/1e6,usdc_in=uin/1e6,wsol_token_delta=wsol_tok/1e9)
        rows.append(r); print(b,kind,t['time'],t['slot'],t['sig'][:16],'SOL',drop/1e9,'n',len(touched),'others',others,'USDC',udrop/1e6,uin/1e6,'wsoltok',wsol_tok/1e9)
save('s5.json',{'owners':own,'rows':rows})
