from lib import *
import calendar
B=load('bounds.json')
AG='Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA'
G='GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS'
s0=B['2026-10-19']['slot']
sig,sl,bt=block_first_sig(s0+int(90*4.6))
print('anchor',sl,iso(bt))
for a in (AG,G):
    r=sigs(a,1000,before=sig)
    print(a[:6],len(r), r and iso(r[0]['blockTime']), r and iso(r[-1]['blockTime']))
