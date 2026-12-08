import json
for a in ['HDyBe6','JEBCrb']:
  for d in ['2026-12-0%d'%i for i in range(1,8)]:
    s=json.load(open(f'sigs_{a}_{d}.json')); print(a,d,len(s),sum(x['err'] is None for x in s))
