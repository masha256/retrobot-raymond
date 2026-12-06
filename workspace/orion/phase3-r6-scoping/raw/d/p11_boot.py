"""Bootstrap the sampled ratio estimator over p11_blocks.jsonl (resample blocks). Writes p11_estimator.json."""
import json, random, os
D = os.path.dirname(os.path.abspath(__file__)) + '/'
B = [json.loads(l) for l in open(D + 'p11_blocks.jsonl')]
P = 56.29            # SOL/USD 12-05 day avg, DEV-REF (a-bonding-curve.md)
CURVE_EXACT = 6839.18  # SOL, exact both halves 12-05 (a-bonding-curve.md)
def lines(L):
    return {
        'curve_protocol': 2 * L['curve_sol_bb'] / 1e9,
        'mayhem': (L['mayhem_sol'] + L['mayhem_wsol']) / 1e9,
        'app_fee_all': L['app_sol_web'] / 1e9 + L['app_sol_mob'] / 1e9 + (L['app_usdc_web'] + L['app_usdc_mob']) / 1e6 / P,
        'app_fee_web': L['app_sol_web'] / 1e9 + L['app_usdc_web'] / 1e6 / P,
        'app_fee_mobile': L['app_sol_mob'] / 1e9 + L['app_usdc_mob'] / 1e6 / P,
        'usdc_curve': 2 * L['curve_usdc_bb'] / 1e6 / P,
        'pumpswap_protocol': 2 * (L['amm_wsol_bb'] / 1e9 + L['amm_usdc_bb'] / 1e6 / P),
        'terminal_gross_J5XGH_inflow': L['term_sol'] / 1e9,
    }
X = [lines(b['L']) for b in B]
keys = list(X[0])
def ratio(sample, k):
    c = sum(x['curve_protocol'] for x in sample)
    return sum(x[k] for x in sample) / c if c else float('nan')
random.seed(42)
boot = {k: [] for k in keys}
for _ in range(5000):
    s = [random.choice(X) for _ in X]
    for k in keys: boot[k].append(ratio(s, k))
out = {'n_blocks': len(B), 'n_tx': sum(b['ntx'] for b in B), 'bytes_mean': sum(b['bytes'] for b in B) / len(B),
       'lat_mean_s': sum(b['lat'] for b in B) / len(B), 'trades': {k: sum(b['n'][k] for b in B) for k in B[0]['n']},
       'sol_usd': P, 'curve_exact_sol': CURVE_EXACT, 'lines': {}}
for k in keys:
    v = sorted(boot[k]); r = ratio(X, k)
    lo, hi = v[int(0.05 * len(v))], v[int(0.95 * len(v))]
    hw = (hi - lo) / 2 / r if r else float('nan')
    n10 = len(B) * (hw / 0.10) ** 2 if r else None
    out['lines'][k] = {'sampled_sol': sum(x[k] for x in X), 'R': r, 'R_ci90': [lo, hi], 'est_sol': r * CURVE_EXACT,
                       'est_usd': r * CURVE_EXACT * P, 'est_usd_ci90': [lo * CURVE_EXACT * P, hi * CURVE_EXACT * P],
                       'rel_halfwidth': hw, 'blocks_for_pm10pct': n10}
    print(f"{k:30s} R={r:.4f} CI90=[{lo:.4f},{hi:.4f}] est={r*CURVE_EXACT:8.1f} SOL ${r*CURVE_EXACT*P/1e3:7.1f}k  CI ${lo*CURVE_EXACT*P/1e3:.1f}-{hi*CURVE_EXACT*P/1e3:.1f}k  hw={hw:.0%} n10={n10 and round(n10)}")
json.dump(out, open(D + 'p11_estimator.json', 'w'), indent=1)
