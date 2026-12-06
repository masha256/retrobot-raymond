from balat import *
G='GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS'
out=[]
for h in range(0,25,2):
    b,s,bt,_=bal_at_slot(G, slot_of(T0+h*3600))
    out.append([h,bt,b]); print(h, iso(bt), b/1e9, flush=True)
save('p5_mayhem_GesfTA_2hourly_1205.json',out)
