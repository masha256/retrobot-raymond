from lib import *
import time
W = {'app_fee':'KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ','rewards_BNrYN':'BNrYNyQZhdGRs8Rvi98WGTjhxab2wFTdGtVjW72RGyh4',
 'mayhem_GesfTA':'GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS','term_J5XGH':'J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5',
 'term_DoAsx':'DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb','term_bb_78hoB':'78hoB7emUo7zF5kdNf9TFxzpLRKCy8Jgft5cu69Byuax',
 'migrator_39azUY':'39azUYFWPz3VHgKCf3VChUwbpURdCHRxjWVowf5jUJjg'}
out = {'t': time.time()}
r = rpc('getMultipleAccounts', [list(W.values()), {'encoding':'base64','dataSlice':{'offset':0,'length':0}}])
out['slot']=r['context']['slot']
out['accounts'] = {k:{'addr':a,'lamports':(v or {}).get('lamports'),'owner':(v or {}).get('owner')} for (k,a),v in zip(W.items(), r['value'])}
out['tokens']={}
for k in ['app_fee','rewards_BNrYN','mayhem_GesfTA','term_J5XGH','term_DoAsx','term_bb_78hoB']:
    for prog in ['TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA','TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb']:
        t = rpc('getTokenAccountsByOwner', [W[k], {'programId':prog}, {'encoding':'jsonParsed'}])
        out['tokens'].setdefault(k, [])
        for a in t['value']:
            i=a['account']['data']['parsed']['info']
            out['tokens'][k].append({'ata':a['pubkey'],'mint':i['mint'],'amt':i['tokenAmount']['uiAmountString']})
for k,v in out['tokens'].items():
    v.sort(key=lambda x:-float(x['amt'])); print(k, len(v), v[:6])
for k,v in out['accounts'].items(): print(k, v)
save('p1_snapshot.json', out)
print(calls())
