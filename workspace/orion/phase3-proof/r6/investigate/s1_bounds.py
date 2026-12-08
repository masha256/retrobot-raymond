# day boundaries 12-01..12-04 + hourly balances J5XGH/DoAsx 12-01..12-03
from lib import *
T05, S05, S06 = 1796428800, 477567109, 477971213
rate = (S06 - S05) / 86400
out = {}
for d, ts in [('2026-12-01', T05 - 4*86400), ('2026-12-02', T05 - 3*86400), ('2026-12-03', T05 - 2*86400), ('2026-12-04', T05 - 86400)]:
    guess = int(S05 - (T05 - ts) * rate)
    s = slot_at(ts, guess - 6000, guess + 6000)
    t, _ = block_time(s); tp, _ = block_time(s - 1)
    out[d] = s; print(d, s, iso(t), iso(tp))
out['2026-12-05'] = S05; out['2026-12-06'] = S06
save('bounds.json', out)
