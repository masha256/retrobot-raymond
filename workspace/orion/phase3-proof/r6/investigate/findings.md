# R6 investigation: PUMP Terminal negative days, the −20…27 % gap, the Terminal cashback, Mayhem USDC

Read-only Solana RPC (finalized), 2026-12-08. No pump.fun host was contacted. Scripts, raw outputs and tx lists are in this
directory (`s*.py`, `s*.json`, `tx_*.jsonl`, `appendix_*.md`, `doasx_gt1sol.csv`). Day boundaries (first slot with
blockTime ≥ 00:00Z): 12-01 475955783, 12-02 476359056, 12-03 476761816, 12-04 477164296, 12-05 477567109,
12-06 477971213, 12-07 478376042, 12-08 478781447 (`bounds.json`).

## TL;DR

1. **The missing outflow is a fourth J5XGH outflow kind: hourly SOL→USDC swaps.** The fee wallet signs
   `term9YPb…` `Route` → PumpSwap `BuyExactQuoteInV2` on the SOL/USDC pool `Gf7sXMoP8iRw4iiXmJ1nq4vxcRycbGXy5RL8a8LnTd3v`,
   usually 50 or 100 SOL a time. The USDC lands in J5's own USDC ATA `HDyBe6nbKzQ4cndSYTxZJkVFycP26QdKfyPryfqLYvis`. About 6 s
   later J5 forwards it to one of two USDC wallets:
   - `E6HyA4q59P6qNMFkj4PK7GZ2L4A9Y19b252fuqhdxtxY` (ATA `899bwzifM2yhweQcM7hvPAFRv3ju2wGdhPuycBnS4aVW`);
   - `EkEoyR589pibVpjHqidTPiLjL1k7CjnUqBouCPo6NrXJ` (ATA `Y112HnGYngcMG6NX6wLSUUzKKJeqzKaGRz8V6fSu198`).

   The backfill formula books the swapped SOL as lost fees. That makes 12-01/02 negative and the other days low.
   **There is no third SOL sweep destination and no internal fee→cashback transfer other than the known top-ups.**
   On 12-01..04 J5 made no sweeps to GKFwoa/78hoB at all (GKFwoa's few txs those days are 0.001-SOL dust from `GDQnER…`).
2. **Adding the swapped SOL back reconciles Terminal with DefiLlama:** 7-day total **$261.3k vs DL $252.5k (+3.5 %)**.
   Per day: +0.9, +13.3, −2.3, +14.1, −2.2, −1.6 and +3.1 %. The two +13-14 % days (12-02, 12-04) are on DL's side; see §A.4.
3. **The cashback wallet DoAsx is a pure payout float.** On 12-05 it made 3,278 DoAsx-signed System transfers to users
   totalling **457.38 SOL** (median 0.044 SOL, 52 over 1 SOL). It was funded by **5 × 100 SOL top-ups from J5 (500 SOL)**,
   while the in-trade cashback legs added only 0.02 SOL. DefiLlama nets these payouts as well (Revenue = fees − all DoAsx
   outflows), so the cashback is **not** the gap. Both sides are net of cashback.
4. **Mayhem USDC sweep: 295–1,027 USDC/day, 0.7–1.8 % of the SOL Mayhem figure.** It goes from the 8 reserved recipients'
   USDC ATAs to Gygj9's USDC ATA `65J3zUhD3hkHDjQio8zxu6BDT8DNPNJbNjHjyXe5fRZQ`. No other mint moves, and no lamports move apart from Gygj9's 8–12k-lamport tx fee.

## A. Where the fee wallet's SOL went (12-01..12-03, and 12-04..07 for the gap)

### A.1 Method
- I listed every J5XGH signature for each day: 375–425k a day, of which 175–198k succeeded (`okJ5_<day>.json`, ~400 pages a day).
  For the balance curve I read J5's postBalance at 96 evenly spaced successful signatures a day. Any segment whose change
  fell outside [0.3×, 3×] the median per-tx inflow (−0.2/+0.5 SOL slack) I bisected down to the single tx, and kept every
  leaf with |Δ| > 0.1 SOL. That took 179–380 getTransaction a day (`s6_j5drill.py`, `s6_j5_<day>.json`).
- **Closure check:** the J5 gross inflow (Δ + all outflows found) is 984–1,284 SOL a day, consistent with the 1.05–1.16k
  SOL that median × n predicts.
- No large J5 *inflow* exists on any day. Every leaf over 1 SOL is a J5-signed outflow.
- The full list for 12-01..03 is in `appendix_j5_txs_1201_1203.md` (61 txs, full signatures).
- The DoAsx side was fully scanned (every successful tx; see §B).

### A.2 What J5XGH signed (every J5 tx with |Δ| > 1 SOL)
All of them are signed by J5XGH. There are only four kinds:

| day | top-ups → DoAsx (System transfer) | SOL→USDC swaps (term9YPb… Route + PumpSwap BuyExactQuoteInV2) | sweeps 50/50 → GKFwoa / 78hoB | other | J5 Δ (day) | J5 gross inflow |
|---|---|---|---|---|---|---|
| 12-01 | 10 txs, 781.02 SOL | **9 txs, 497.45 SOL → 36,216.72 USDC** | 0 | 0 | +5.18 | 1,283.6 |
| 12-02 | 11 txs, 624.65 SOL | **17 txs, 701.10 SOL → 50,389.78 USDC** | 0 | 0 | −213.89 | 1,111.9 |
| 12-03 | 6 txs, 583.25 SOL | **8 txs, 462.43 SOL → 31,665.83 USDC** | 0 | 0 | +173.99 | 1,219.7 |
| 12-04 | 5 txs, 500.00 | 3 txs, 200.00 → 13,058.98 | 0 | 0 | +429.70 | 1,129.7 |
| 12-05 | 5 txs, 500.00 | 3 txs, 150.00 → 8,446.09 | 10 txs, 381.74 | 1 tx, 1.00 SOL → EkEoyR… (gas) | +19.30 | 1,052.0 |
| 12-06 | 4 txs, 400.00 | 1 tx, 100.00 → 6,150.34 | 458.40 | 0 | +25.36 | 983.8 |
| 12-07 | 6 txs, 600.00 | 3 txs, 150.00 → 9,218.56 | 460.40 | 0 | +45.22 | 1,255.6 |

How the ops run:
- J5 acts about once an hour, at hh:03–hh:54 drifting minute by minute.
- Top-ups are 100 SOL or a "fill-to" amount: 13.7–99.3 SOL on 12-01/02.
- Swaps are 50 or 100 SOL, plus remainders. The realised price is 68.5–72.8 USDC/SOL.

Example txs:
- Top-up: `3DEeS5tqyQAh4XD43tsBYdFEeKy3Dza812w5LJELMKfPZhPo9z7yo4QpzHi3h7zjiEQaPj8p2zwMMjTo6Yr7GWdv` (12-01 00:34:09Z, −100 SOL → DoAsx).
- Swap: `3qfVo5qxxemjvbeMjPWH7jEGG9rhhgYRYD2raRCQzWduBvrmJaUDRwSgBwSKGwD3iodqMaMYZDcUGZg4EYPxs2xj` (12-01 00:34:10Z, −50 SOL;
  pool WSOL vault `EjHirXt2…` +49.9875, protocol-fee ATA `GYH1Gae1…` +0.0125; +3,591.62 USDC to `HDyBe6…`).
- Forward: `3LboyUuJH4qonBXUQq9WaJWtZ7iznaSVL8S6K5YxyA1VUMjMkxTqMK89pZGUeAs56byRGTieM6qh3yqK4iyC4Sah` (12-01 00:34:16Z,
  3,591.62 USDC `HDyBe6` → `899bwz…`, owner E6HyA4).
- 12-02's −213.89 SOL is fully explained: 624.65 top-ups + 701.10 swapped − 1,111.86 inflow.
- 12-01 had no sweeps because J5 swapped to USDC instead of sweeping.

### A.3 The USDC leg (J5's USDC ATA HDyBe6…)
Every USDC outflow of `HDyBe6` is a J5-signed SPL transfer to one of two wallets
(`appendix_hdybe6_usdc_out.md`; `s16_899.json`, `s11_y112.json`):

| day | swap USDC in | → 899bwz (E6HyA4) | → Y112Hn (EkEoyR) | Δ HDyBe6 | direct USDC fees (Δ − swaps + outs) |
|---|---|---|---|---|---|
| 12-01 | 36,216.72 | 25,440.01 | 11,321.58 | +2,522.83 | 3,067.71 |
| 12-02 | 50,389.78 | 43,201.91 | 10,018.83 | −1,318.89 | 1,512.06 |
| 12-03 | 31,665.83 | 20,416.34 | 13,607.77 | −552.15 | 1,806.13 |
| 12-04 | 13,058.98 | 6,795.02 | 8,033.44 | −538.70 | 1,230.78 |
| 12-05 | 8,446.09 | 8,446.09 | 0 | +919.42 | 919.42 |
| 12-06 | 6,150.34 | 0 | 7,837.12 | −808.85 | 877.93 |
| 12-07 | 9,218.56 | 9,218.56 | 0 | +1,522.91 | 1,522.91 |

- **Direct USDC fees.** These are Terminal's 1 % fee on USDC-quoted trades: 8 of 8 sampled `HDyBe6` inflows are
  `term9YPb…` Route trades by users, each paying 1 % to J5's USDC ATA (`s20_hd_sample.json`). They come to $0.9–3.1k a day,
  ~3 % of Terminal. **DefiLlama ignores them**: its query sums SOL balance changes only.
- **The destinations.** Both receive USDC only from J5 in this window, apart from 0.001-USDC poisoning dust.
  - **E6HyA4/899bwz** (holds 76.4k USDC) pays round sums to a handful of wallets once a day at ~10–15Z: $90–$15,000, for
    example 15,000 to `H31vEBxS…` on 12-01. That looks like partner/affiliate/KOL payments.
  - **EkEoyR/Y112Hn** (holds 7.8k USDC) makes 148–225 EkEoy-signed USDC payouts a day, median $10–14 and max $1,000. That
    looks like a USDC rewards/referral payout float. J5 also sends EkEoy SOL for gas (1 SOL on 12-05).
  - I can't tell from chain data alone whether these are protocol revenue or a cost. pump.fun publishes nothing on them,
    and I did not probe pump.fun hosts.

### A.4 Reconciliation with DefiLlama
DefiLlama's Solana Terminal query (`fees/trading-terminal/index.ts`, read on GitHub) defines its two figures as:
- **Fees** = Σ positive SOL balance changes of J5XGH and DoAsx. It excludes DoAsx's leg in J5→DoAsx transfers.
- **Revenue** = Fees − Σ all negative SOL balance changes of DoAsx.

So DL Revenue = Δ J5 + Δ DoAsx + (every J5 outflow other than the top-ups). The backfill formula only adds back the
GKFwoa/78hoB sweeps, so the swaps are exactly the gap:

| day | backfill SOL | + swaps & other J5 out | = corrected SOL | price (row) | corrected $ | DL $ | Δ |
|---|---|---|---|---|---|---|---|
| 12-01 | −40.80 | +497.45 | 456.65 | 73.25 | 33,451 | 33,140 | +0.9 % |
| 12-02 | −109.00 | +701.10 | 592.10 | 72.24 | 42,770 | 37,755 | +13.3 % |
| 12-03 | 157.68 | +462.43 | 620.11 | 67.77 | 42,024 | 42,998 | −2.3 % |
| 12-04 | 352.98 | +200.00 | 552.99 | 64.98 | 35,933 | 31,483 | +14.1 % |
| 12-05 | 443.69 | +151.00 | 594.69 | 56.22 | 33,435 | 34,203 | −2.2 % |
| 12-06 | 437.64 | +100.00 | 537.64 | 60.22 | 32,375 | 32,895 | −1.6 % |
| 12-07 | 527.02 | +150.00 | 677.02 | 60.95 | 41,262 | 40,007 | +3.1 % |
| **7 d** | | **+2,261.98** | | | **261,251** | **252,481** | **+3.5 %** |

**12-02 and 12-04 (+13–14 %):**
- On our side, the J5 balance curve closes: gross inflow = Δ + the listed outflows, and it matches median × n.
- On 12-02 the 12-02 DoAsx full scan reproduces the backfill exactly: ΔDoAsx = +104.89, payouts 519.93, top-ups 624.65.
- So the residual is DL-side. Possible causes: its Dune `account_activity` coverage, its price, or the day it is stamped
  on. It is not a missing chain flow.

## B. The cashback wallet DoAsx…

Full scans of every successful DoAsx tx on 12-01 (3,808), 12-02 (3,413), 12-03 (5,490) and 12-05 (3,619): 16,330
getTransaction (`tx_DoAsx_<day>.jsonl`, `s17_doasx_stats_*.json`). Every tx with |Δ| > 1 SOL (294 rows) is in
`doasx_gt1sol.csv`.

| | 12-01 | 12-02 | 12-03 | 12-05 |
|---|---|---|---|---|
| payouts (DoAsx-signed plain System transfers, no program) | 3,777 txs, **827.00 SOL** | 3,381, **519.93** | 3,716, **599.67** | 3,278, **457.38** |
| payout median / p90 / max (SOL) | 0.048 / 0.269 / **162.46** | 0.048 / 0.275 / 24.88 | 0.049 / 0.269 / 25.25 | 0.044 / 0.226 / 29.09 |
| payouts > 1 SOL (count, SOL) | 83, 460.05 | 59, 188.89 | 68, 241.05 | 52, 171.96 |
| distinct payees of payouts > 0.1 SOL | 371 | 355 | 348 | 322 |
| funded: top-ups from J5 (J5-signed) | 10 txs, **781.02** | 11, **624.65** | 6, **583.25** | 5, **500.00** |
| funded: in-trade cashback legs | 21 txs, 0.002 | 21, 0.167 | 1,768, 0.107 | 336, 0.021 |
| Δ DoAsx (= backfill "cashback"; matches it exactly) | −45.98 | +104.89 | −16.31 | +42.65 |
| outflows not signed by DoAsx | 0 | 0 | 0 | 0 |
| payouts / J5 gross SOL inflow | 64 % | 47 % | 49 % | 43 % |

- There is no other large DoAsx tx type: every |Δ| > 1 SOL tx is either a J5 top-up or a DoAsx-signed payout.
- **12-01's single 162.46 SOL payout** (`4kk5nMHGKmqE99CZT26DdYTD3c36Dro92eJPHnQhD6VkBzWnTBzB1s44dnXp5xawXBVDaQDXKSajGqU6cpNKwRfY`,
  04:18:51Z, to `FUscmRE2GFTUqmegKy9e3sJWS73FQXakSQUWwnsu6coV`) makes 12-01 the heaviest cashback day.
- Some recipients recur: `HeCboXx6…` took 24.9, 25.3 and 29.1 SOL on 12-02, 12-03 and 12-05. That looks like
  referral payouts to large referrers.

**Answer.** Yes, DoAsx pays users: thousands of small payouts a day plus a few large ones, 43–64 % of J5's gross SOL inflow. It is funded
almost entirely by J5 top-ups, not by the in-trade split.
- The DL adapter comment assumes "the cashback portion lands in DoAsx in-tx". That is not what the chain shows: the in-trade
  legs are about 0.02–0.17 SOL a day.
- It doesn't change the arithmetic, because DL subtracts all DoAsx outflows. Both DL and the backfill are **net of cashback
  paid (cash basis)**. The gross figure is DL "Fees": J5 gross inflow ≈ 1,052 SOL on 12-05.
- The accrual itself (cashback owed but not yet claimed) is off-chain. A day's payouts can exceed that day's fees, but in
  this window no day is negative once the swaps are added back.

**12-05 estimate:**
- cashback paid: **457.38 SOL ≈ $25.7k** at $56.22;
- cashback funded: **500.00 SOL ≈ $28.1k** (top-ups) + 0.02 SOL in-trade;
- gross SOL fees: 1,052.04 SOL (≈ $59.1k);
- retained after cashback: 594.69 SOL (≈ $33.4k).

## C. Mayhem second SweepFees (USDC)

Every tx is signed by `Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA` (instruction `SweepFees`) and succeeded. It drains the USDC
ATAs of all 8 reserved recipients into Gygj9's USDC ATA `65J3zUhD3hkHDjQio8zxu6BDT8DNPNJbNjHjyXe5fRZQ`:
- the 8 recipients are `GesfTA…`, `4budyc…`, `8SBKzE…`, `4UQeTP…`, `8sNeir…`, `Fh9Hme…`, `463MEn…`, `6AUH3W…`;
- in every tx the sum of the 8 drops equals the agent ATA's gain exactly;
- no other mint moves;
- the only lamport change is Gygj9's tx fee (8–12k lamports).

| fee day | tx (00:00Z next day) | USDC swept | SOL Mayhem $ (ours) | USDC / SOL-leg |
|---|---|---|---|---|
| 12-01 | `QGfpb13n…` 12-02T00:00:09Z | 488.83 | 57,296 | 0.85 % |
| 12-02 | `2nQqYndF…` 12-03T00:00:02Z | 562.16 | 50,854 | 1.11 % |
| 12-03 | `4exVwnba…` 12-04T00:00:01Z | 791.70 | 49,044 | 1.61 % |
| 12-04 | `4nEP98GZ…` 12-05T00:00:01Z | 1,027.09 | 58,202 | 1.76 % |
| 12-05 | `4BxBev6A…` 12-06T00:00:02Z | 294.73 | 42,655 | 0.69 % |
| 12-06 | `fkieWgJn…` 12-07T00:00:01Z | 415.55 | 36,896 | 1.13 % |
| 12-07 | `59QjRES3…` 12-08T00:00:01Z | 731.81 | 51,398 | 1.42 % |
| **7 d** | | **4,311.87** | 346,345 | **1.24 %** |

Immaterial (≈ $616/day), but exact and cheap: one extra getTransaction per day once the adapter knows the signature.

## D. Recommendation for Terminal (measurement)

**Fix:** count J5's USDC leg. Keep the existing SOL balances and sweeps, and add what left J5 as USDC:

```
terminal_usd(d) = P_SOL(d) × [ ΔJ5XGH + ΔDoAsx + Σ SOL sweeps J5→{GKFwoa, 78hoB} − treasury/buyback top-ups ]   (as today)
               + [ ΔHDyBe6 (J5's USDC ATA) + Σ USDC transfers HDyBe6→{899bwz…, Y112Hn…} ]                         (new, USDC = $1)
```

- **Meaning.** Fees retained after the SOL cashback payouts. The swapped SOL is valued at its realised USDC price, and
  Terminal's direct 1 % USDC-quote fees are included.
  - 12-01..07: $36.3k, 44.0k, 44.2k, 37.2k, 34.3k, 33.4k, 42.9k.
  - 7-day $272.3k vs DL $252.5k (+7.8 %). Of that, ~4 points are the direct USDC fees ($10.9k/7 d) that DL omits.
- **SOL-only variant.** To match DL's SOL-only definition, instead add Σ SOL of the J5-signed swaps: +3.5 % over 7 days.
  Same scan, read the J5 lamport delta.
- **How to find the USDC transfers cheaply:**
  1. List `HDyBe6`'s signatures for the day: 3.6–5.8k sigs, **4–6 getSignaturesForAddress**.
  2. List `899bwz…` (2–31 tx/day) and `Y112Hn…` (163–251 tx/day): 1 page each.
  3. Intersect the three lists. The hits are exactly the J5 forwards (2–17 txs/day). **getTransaction only those.**
  4. ΔHDyBe6 comes from the newest successful tx at each boundary (one getTransaction per boundary, shared between days).
  5. Find the swap txs: in the HDyBe6 list, each is the J5-signed tx ~6 s before a forward. Fetching them costs +2–17
     getTransaction. They give the "SOL swapped" figure and feed guard (a).
- **Guards:**
  - (a) The direct-USDC residual (ΔHDyBe6 − swap USDC in + forwards out) must be ≥ 0 and roughly the size of the 1 %
    USDC-quote fee. It was $0.88–3.07k/day. A negative or outsized residual means an HDyBe6 outflow to an unlisted
    destination (or an unlisted inflow): raise an anomaly, don't write the day.
  - (b) Keep the existing `terminal_negative` warning. With the USDC leg counted, none of 12-01..07 is negative.
- **RPC cost per day (incremental):** ~4–6 HDyBe6 sig pages + 2 destination pages + 2–17 forwards + 2–17 swaps + 1
  boundary read, i.e. **≈ 10–45 calls/day**. That is on top of today's ~20–25 for the SOL part, so **≈ 35–70
  requests/day** in total. No 400-page J5 listing is needed.
- **Periodic audit (not daily):** the J5 balance-drill used here costs ~400 getSignaturesForAddress + ~180–380
  getTransaction per day. Run it monthly, or when the guard fires, to catch a new outflow kind such as a new sweep
  destination.

**For Mike to decide:**
- (1) Are the USDC disbursements (E6HyA4 partner-style lumps; EkEoy small USDC payouts) revenue (DL's view) or cost of
  revenue like the SOL cashback? If cost, the *retained* figure is P×backfill SOL + ΔHDyBe6 (USDC kept):
  - 12-01..07: −$0.5k, −$9.2k, $10.1k, $22.4k, $25.9k, $25.5k, $33.6k;
  - 12-01/02 are still negative;
  - I'd report them as a separate `terminal_usdc_disbursements` line either way.
- (2) Gross fees for the coinrevs "gross user-paid fees" line (cashback paid as cost of revenue):
  - gross = retained + DoAsx payouts, where DoAsx payouts = J5 top-ups − ΔDoAsx (the in-trade legs are ≤ 0.2 SOL);
  - the top-ups (4–11/day) are the only missing piece, and reading every DoAsx tx costs 3.4–5.5k getTransaction a day.
  - Checked and rejected: every J5 op (top-up, sweep, swap, USDC forward) tags `DfXygSm4…` with 1,000 lamports, while
    payouts and in-trade legs don't (13 sampled txs, `s21/s22`). But DfXyg carries ~17 sigs/s (~1.5M a day), so
    intersecting with its signature list is not cheap.
  - Feasible instead: a DoAsx balance bisection, the same method as the J5 drill.
    - Between top-ups the DoAsx balance only falls: payouts average ~0.14 SOL, and in-trade legs add ≤ 0.2 SOL a day.
    - Every ≥ 13 SOL top-up therefore shows as a rising segment on a 96-point grid.
    - Cost: ~4–6 sig pages + ~100–150 getTransaction a day. This is not built yet.
- (3) Mayhem USDC (≈1.2 % of Mayhem): add it as a USDC leg of the existing Mayhem read. It is cheap.

## Files
- `findings.md` (this file)
- `bounds.json`
- `s6_j5_<day>.json` (J5 drill), `appendix_j5_txs_1201_1203.md`
- `s9_usdc_<day>.json`, `s11_y112.json`, `s16_899.json`, `appendix_hdybe6_usdc_out.md`
- `s17_doasx_stats_*.json`, `tx_DoAsx_*.jsonl`, `doasx_gt1sol.csv`
- `s18_terminal_reconciliation.json`
- `s4_mayhem_usdc.json`
- `s20_hd_sample.json`
- `rpc_calls.json` (approximate per-method counts)
