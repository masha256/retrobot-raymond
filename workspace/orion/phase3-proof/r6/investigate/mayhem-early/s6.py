from lib import *
P='MAyhSmzXzV1pTf7LsNkrNwkWKTo4ougAJ1PPg47MD4e'
B=load('bounds.json')
sig,sl,bt=block_first_sig(B['2026-10-19']['slot']+int(10*4.6))
r=sigs(P,1000,before=sig)
print(len(r), iso(r[0]['blockTime']), iso(r[-1]['blockTime']))
