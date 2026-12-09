from lib import *
import calendar
out={}
for d in ['2026-10-16','2026-10-17','2026-10-18','2026-10-19','2026-10-20','2026-10-21','2026-10-22']:
    ts=calendar.timegm(time.strptime(d,'%Y-%m-%d'))
    est=462670870-int((calendar.timegm(time.strptime('2026-10-29','%Y-%m-%d'))-ts)*4.66)
    s=slot_at(ts,est-30000,est+30000)
    t,_=block_time(s)
    out[d]={'slot':s,'bt':iso(t)}; print(d,s,iso(t),flush=True)
save('bounds.json',out)
# volume check
G='GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS'
r=sigs(G,1000)
print('Gesf latest', len(r), iso(r[0]['blockTime']), iso(r[-1]['blockTime']), r[-1]['slot'])
