# PUMP app-fee line: why 2026-10-20 has no sweep (and 10-21) — read-only RPC, 2026-12-10

Data: `sigs_4iWr1P.json` (every 4iWr1P sig 10-19 18:31Z .. 10-22 00:00Z), `sigs_3F72P7_early.json` (every sig of
KfHbT5's USDC ATA 3F72P7… from its first tx to 10-22 00:00Z, 471k), `s2_cls.json` (4iWr1P txs classified), `s3_traj.json`
(3F72P7 USDC balance every 20 min), `s4_sol.json` (KfHbT5 SOL balance hourly), `s5_sweeps.json` (all 94 sweeps of 10-21
with KfHbT5 lamports). Scripts s1..s5 in this dir.

## Plain answer

The fee mechanism existed and fees were collected from 10-19 20:17Z, but **KfHbT5 did not sweep anything into 4iWr1P
until 2026-10-21T20:34:40Z**. Until then it just accumulated: USDC fees piled up in its own USDC ATA
`3F72P7DKhYUZtTtz7WcgTcqcTe8trr2z8TBRw2mVXtnr` (created 10-19 20:17:33Z) and SOL fees in its lamports. No other
destination, no other sweeper. Both balances rise monotonically (sampled every 20 min / hourly), with no outflow:

| point | 3F72P7 USDC | KfHbT5 SOL |
|---|---|---|
| 10-19 20:17Z (start) | 0 | 0 |
| 10-20 00:00Z | 6,220.67 | 171.82 |
| 10-21 00:00Z | 48,522.92 | 1,176.82 |
| 10-21 20:34Z (pre first sweep) | 83,577.25 | 2,040.38 |
| 10-22 00:00Z | 163.42 | 7.83 |

**First sweep:** `5fJfsQ9rdrkqde5egJnKnn3c2Ay72u24cJ3W7JVhw9oBcT3YzHpbi6dYhY1cuQgYGwpesTCQhBZs1H7UtbxszQZX`,
2026-10-21T20:34:40Z, 83,574.92 USDC (the whole USDC backlog). Then 44 catch-up sweeps of ~5,400 USDC every ~40 s
until 21:13:41Z: each follows a KfHbT5 SOL->USDC swap of ~49.5 SOL (rate ≈ $108-109/SOL), draining KfHbT5 from 2,040 to
5.5 SOL. From ~21:19Z the normal pattern starts (pairs of sweeps every ~5.5 min, KfHbT5 float 5-14 SOL).

10-21 under the adapter's definition: **94 sweeps = 331,602.948735 USDC**, of which 308,493.75 is the catch-up (45
sweeps, 20:34-21:13Z) = fees accrued since 10-19 20:17Z, and 23,109.20 is regular sweeping (49 sweeps). So 10-21 would
not fail; it would be stored at ~2.5x a normal day. 10-22 starts with a normal float, so 10-22 onward is clean.

### What the 3,386 "payouts" on 10-20 are
All 3,386 txs of 4iWr1P on 10-20 fall in 19:12-19:27Z and are signed by **BNrYN…** (the rewards wallet that owns
4iWr1P): one-recipient USDC payouts (0.39 .. 353 USDC in the sample of 15). 10-21 is the same: a 3,886-tx payout burst
at 18:39-18:46Z, plus one excluded inflow (3,000,000 USDC top-up signed by `6LY1JzAFVZsP2a2xKrtU6znQMQ5h4i7tocWdgrkZzkzF`,
14:12:23Z; the same treasury that topped up 5M on 12-05), plus the 94 KfHbT5 sweeps from 20:34Z.

### Side notes
- 4iWr1P is older than `valid_from`: it has txs from at least 10-19 18:31Z (31k txs that day). Before ~20:17Z it took
  the 0.45% fee directly inside trade txs (signers FHpcNS… + user, i.e. the BNrYN era DefiLlama describes); a few
  6aQtW5…-signed order txs still paid it directly until ~23:59Z on 10-19. 10-19 20:17:33Z is really 3F72P7's first tx
  (KfHbT5's switch-on), not 4iWr1P's.
- Fee inflows to KfHbT5 are in trade txs it does not sign (FHpcNS…, 6aQtW5…, users).

## Correct values for 10-20 / 10-21
- Same definition (USDC swept by KfHbT5 into 4iWr1P): **10-20 = 0 (truly no sweep)**, **10-21 = 331,602.95 USDC**
  (a 2-day backlog; misattributed in time). Neither is a correct daily fee.
- Accrual definition (ΔUSDC of 3F72P7 + ΔSOL of KfHbT5 × SOL price; exact because there are no outflows before the first
  sweep; for 10-21 = swept + end float − start float):
  - 10-19 (20:17-24:00Z, partial): 6,220.67 USDC + 171.82 SOL ≈ **$24.9k**
  - **10-20: 42,302.26 USDC + 1,005.00 SOL ≈ $151k** (SOL at ~$108.5, the 10-21 swap rate; use the day mean)
  - **10-21: 331,602.95 + 163.42 − 48,522.92 USDC + (7.83 − 1,176.82) SOL × ~$108.5 ≈ $156k**
  - Check: 24.9k + 151.3k + 156.4k ≈ 332.6k = total swept 331.6k + end float ~1.0k.
  These fit the later days ($113-133k/day stored from 10-22; the 10-20/21 SOL leg is priced at an approximate rate).

## Recommended fix
Move the line's start to the first full day of regular sweeps: **`valid_from: "2026-10-22T00:00:00Z"`,
`started: "2026-10-22"`** in `assets/pump.yaml` (and fix the yaml/adapter comment: 10-19 20:17Z is KfHbT5's/3F72P7's
start, the first sweep into 4iWr1P is 10-21 20:34:40Z). Do NOT move it only to 10-21: 10-21 would store the 331.6k
backlog. Note in the line's citation that ~$332k of app fees accrued 10-19 20:17Z..10-21 20:34Z were swept in one
catch-up on 10-21 and are not attributed to days. If Mike wants 10-20/10-21 filled, it needs a second, accrual-basis
path (Δ3F72P7 USDC + ΔKfHbT5 SOL × day-mean SOL price, valid only while no sweep runs) for those two days — more code
for two days; not recommended.
