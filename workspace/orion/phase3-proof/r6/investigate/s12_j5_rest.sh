#!/bin/sh
cd "$(dirname "$0")"
for d in 2026-12-04 2026-12-05 2026-12-06 2026-12-07; do
  python3 -u s2_sigs.py J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5 $d
  python3 - $d <<'PY'
import json, sys, os
d = sys.argv[1]
s = json.load(open(f'sigs_J5XGHm_{d}.json'))
ok = [[x['signature'], x['slot'], x['blockTime']] for x in s if x['err'] is None][::-1]
json.dump(ok, open(f'okJ5_{d}.json', 'w')); print(d, len(s), len(ok)); os.remove(f'sigs_J5XGHm_{d}.json')
PY
  python3 -u s6_j5drill.py $d > s6_$(echo $d | tr -d '-' | cut -c5-).log 2>&1
done
