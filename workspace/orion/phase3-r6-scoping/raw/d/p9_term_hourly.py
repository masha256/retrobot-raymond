from balat import *
out={}
for A in ['J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5','DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb']:
    out[A]=[]
    for h in range(0,25,2):
        b,s,bt,_=bal_at_slot(A, slot_of(T0+h*3600))
        out[A].append([h,bt,b]); print(A[:6],h, iso(bt), b/1e9, flush=True)
save('p9_terminal_2hourly_1205.json',out)
