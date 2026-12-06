from lib import *
import time, sys
A = ['KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ','3F72P7DKhYUZtTtz7WcgTcqcTe8trr2z8TBRw2mVXtnr','BNrYNyQZhdGRs8Rvi98WGTjhxab2wFTdGtVjW72RGyh4',
 '4iWr1Pc2cjnPxTUwbfSUZRGX9ffMAZwqpWyorfca2faN',
 'GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS','4budycTjhs9fD6xw62VBducVTNgMgJJ5BgtKq7mAZwn6','8SBKzEQU4nLSzcwF4a74F2iaUDQyTfjGndn6qUWBnrpR','4UQeTP1T39KZ9Sfxzo3WR5skgsaP6NZa87BAkuazLEKH','8sNeir4QsLsJdYpc9RZacohhK1Y5FLU3nC5LXgYB4aa6','Fh9HmeLNUMVCvejxCtCL2DbYaRyBFVJ5xrWkLnMH6fdk','463MEnMeGyJekNZFQSTUABBEbLnvMTALbT6ZmsxAbAdq','6AUH3WEHucYZyC61hqpqYUWVto5qA5hjHuNQ32GNnNxA',
 'J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5','DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb','78hoB7emUo7zF5kdNf9TFxzpLRKCy8Jgft5cu69Byuax']
n = int(sys.argv[1]); dt = float(sys.argv[2])
rows = []
for i in range(n):
    r = rpc('getMultipleAccounts', [A, {'encoding':'jsonParsed'}])
    row = {'slot': r['context']['slot'], 't': time.time(), 'v': []}
    for v in r['value']:
        if v is None: row['v'].append(None); continue
        d = v['data']
        if isinstance(d, dict) and d.get('program') == 'spl-token':
            row['v'].append(int(d['parsed']['info']['tokenAmount']['amount']))
        else:
            row['v'].append(v['lamports'])
    rows.append(row)
    time.sleep(dt)
save('p2_poll_%d.json' % int(time.time()), {'addrs': A, 'rows': rows})
for j,a in enumerate(A):
    seq = [r['v'][j] for r in rows]
    d = [b-a_ for a_,b in zip(seq, seq[1:])]
    print(a[:6], seq[0], 'net', seq[-1]-seq[0], 'ups', sum(x for x in d if x>0), 'downs', sum(x for x in d if x<0), 'ndown', sum(1 for x in d if x<0))
print(calls())
