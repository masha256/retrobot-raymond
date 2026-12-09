from lib import *
d4=load('s4.json'); d5=load('s5.json')
R=list(d4['ata'].keys()); A=R+[d4['ata'][r][0] for r in R]
out={}
for r in d5['rows']:
    if r['kind']!='SOL': continue
    t=tx(r['sig'])
    pre={a:bal(t,a,'pre') for a in A}; post={a:bal(t,a,'post') for a in A}
    lg=[l for l in t['meta']['logMessages'] if 'Program log' in l][:6]
    pk=[i.get('programId') for i in t['transaction']['message']['instructions']]
    out[r['sig']]={'pre':pre,'post':post,'logs':lg,'progs':pk,'fee':t['meta']['fee']}
    print(r['boundary'],r['time'],'pre',sum(pre.values())/1e9,'post',sum(post.values())/1e9,'postmin',min(post.values()),max(post.values()),pk,lg[:3])
save('s8.json',out)
