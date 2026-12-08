import json, statistics, collections
o = json.load(open('s11_y112.json'))
for d, rows in o.items():
    outs = [r for r in rows if r['y_delta'] < 0]
    ins_ = [r for r in rows if r['y_delta'] > 0]
    dests = collections.Counter()
    for r in outs:
        for k, v in r['src'].items(): pass
    sz = sorted(-r['y_delta'] / 1e6 for r in outs)
    insrc = collections.Counter()
    for r in ins_: insrc[r['signers'][0][:8]] += r['y_delta'] / 1e6
    print(d, 'outs', len(outs), 'sum', round(sum(sz), 1), 'median', sz and round(statistics.median(sz), 2), 'max', sz and round(max(sz), 1), 'signers', collections.Counter(r['signers'][0][:8] for r in outs).most_common(3), '| ins', len(ins_), {k: round(v, 1) for k, v in insrc.items()}, 'zero', sum(1 for r in rows if r['y_delta'] == 0))
print(json.dumps(o['2026-12-02'][5], indent=0)[:1500])
