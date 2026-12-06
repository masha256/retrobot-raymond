# D. Uncovered PUMP fee lines: can they be measured on chain cheaply? (R6 follow-up, 2026-12-06)

Read-only. No pump.fun host was contacted. Tags: **M** = MEASURED on our Alchemy Solana RPC (key masked, at most about 8 req/s);
**C** = CLAIMED; **DEV-REF** = DefiLlama, used for development only (`raw/c/llama-*`, `raw/c/dl-fees_*.ts`).
Raw output is in `raw/d/`; the totals are in `raw/d/measured_summary.json`. USD conversion uses the DEV-REF SOL/USD day
averages from a-bonding-curve.md: 12-03 67.83, 12-04 65.48, 12-05 56.29.
**RPC used: about 6.0k calls**, mostly `getTransaction`: 4,205 for the app-fee day scan, 699 for 7VtfL8 and 100 full
`getBlock`. The shared counter file raced between parallel processes, so this total is tallied per script.

## TL;DR

| child / line | where the money ends up (M) | verdict | cost per daily run | backfill | 12-05 measured | DEV-REF comparison |
|---|---|---|---|---|---|---|
| **Mayhem** | The 8 reserved recipients and their WSOL ATAs are emptied by **one `SweepFees` tx at exactly 00:00:00Z each day** into `Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA` | **cheap**. The sweep amount equals the previous UTC day's Mayhem fees | ~5–8 calls | daily sweep seen on 10-15, 11-01 and 11-20 (≥ 2026-10-15); ~25 calls per day with a boundary search | **758.68 SOL ≈ $42.7k** (12-04: 895.67 SOL ≈ $58.6k; 12-03: 723.69 SOL ≈ $49.1k) | Inside the `pump.fun` child: TradeEvent `fee` plus GesfTA inflows a second time. It can't be split out of that child |
| **App fee, web + mobile** | `KfHbT5…` swaps its SOL to USDC and sends USDC every ~5.5 min to `4iWr1Pc2cjnPxTUwbfSUZRGX9ffMAZwqpWyorfca2faN` (the USDC ATA of rewards wallet `BNrYN…`) | **measurable at cost**: a scan of `4iWr1P…`, keeping only the KfHbT5-signed inflows. Web and mobile can't be split on chain | 5 sig pages + **~4.2k getTransaction** | KfHbT5 has been the fee wallet since 2026-10-19 (C); the sweep path before that is unverified | **$169,612.78 USDC** (400 sweeps) | Mobile child $55.0k. Web is inside `pump.fun`; implied residual ≈ $280k (see §2) |
| **Terminal** | `J5XGH…` sweeps at irregular times, 50/50 to treasury `GKFwoagcyRMbgTurc11uSkzrh79AgrL72bF6M7JJaMvu` (~10 tx/day) and buyback `78hoB…`. It tops up the cashback wallet `DoAsx…` in 100-SOL lumps | **cheap**: Rev = ΔJ5XGH + ΔDoAsx + Σ sweeps (balances at the day boundaries + GKFwoa scan) | ~20–25 calls | GKFwoa's last 1000 sigs go back to 2026-09-01 | **443.69 SOL ≈ $25.0k** (sweeps alone: 381.74 SOL ≈ $21.5k). 12-04: 352.98 SOL ≈ $23.1k | DL $34.2k / $31.5k → **−27% both days** (open) |
| **Graduation** | `MigrateV2`. Net +0.00882 SOL to `39azUY…` per real migration (`pool_migration_fee` = 15,000,001 lamports) | **immaterial**. The 0.015 SOL fee × graduations could be derived, but ≤1,278 migrate txs/day, about half of them real | 2 sig pages (upper bound) | — | ≈ 6–9 SOL ≈ **$0.3–0.5k** (estimate) | DL has not counted graduation since 2025-11-05 (adapter TODO) |
| **USDC / other-quote curves** | Fees go in tokens to the vault/PFR ATAs, mixed with PumpSwap | **not measurable cheaply**. Vault counter `total_claimed_token2` is a raw-unit sum over all non-WSOL mints (M) | exact path needs ~2.4k getTransaction per day and still mixes in PumpSwap | — | sample estimate only: USDC curves ≈ **$5.3k** (90% CI $1.3–11.3k) | inside `pump.fun` |

**Coverage of DefiLlama's parent `pump` dailyRevenue (DEV-REF):**

| day | curve + PumpSwap (synthesis) | + Mayhem | + Terminal | = cheap total | coverage | + app fee (4.2k calls/day) | coverage |
|---|---|---|---|---|---|---|---|
| 12-05 (DL $915.1k) | $559.3k (61.1%) | $42.7k | $25.0k | **$627.0k** | **68.5%** | $169.6k → $796.6k | **87.0%** |
| 12-04 (DL $953.1k) | $666.4k (69.9%) | $58.6k | $23.1k | **$748.1k** | **78.5%** | not scanned | — |

The cheap lines add about 7–9 points of coverage. The app fee is the big remaining piece, at about 18 points; it costs
~4.2k getTransaction a day, the same order as the curve backfill. Even with everything added, about $118k/day (13%) is
still missing on 12-05. Its most likely parts:
- non-SOL-quote curve fees and PumpSwap alt-quote mints;
- DefiLlama counting GesfTA's Mayhem fees twice (~$7k);
- the Terminal gap (~$9k);
- a possible web app-fee gap.
See §2.

**Scope caveat on Mayhem:** the swept SOL goes to `Gygj9…`. That wallet signs the Mayhem agent's own trades
(`BwWK17…` is the user) and holds about 3,077 SOL, so the fees look like the agent's working capital, not treasury income.
DefiLlama nevertheless books them as protocol revenue. Whether Orion counts them as revenue is Mike's call.

## 1. Per child (mechanism, M)

### 1.1 Mayhem: daily `SweepFees` at 00:00:00Z
- The reserved recipients are owned by `MAyhSmzXzV1pTf7LsNkrNwkWKTo4ougAJ1PPg47MD4e`: `GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS`, `4budycTjhs9fD6xw62VBducVTNgMgJJ5BgtKq7mAZwn6`,
  `8SBKzEQU4nLSzcwF4a74F2iaUDQyTfjGndn6qUWBnrpR`, `4UQeTP1T39KZ9Sfxzo3WR5skgsaP6NZa87BAkuazLEKH`, `8sNeir4QsLsJdYpc9RZacohhK1Y5FLU3nC5LXgYB4aa6`,
  `Fh9HmeLNUMVCvejxCtCL2DbYaRyBFVJ5xrWkLnMH6fdk`, `463MEnMeGyJekNZFQSTUABBEbLnvMTALbT6ZmsxAbAdq`, `6AUH3WEHucYZyC61hqpqYUWVto5qA5hjHuNQ32GNnNxA`.
- Their WSOL ATAs, which take the Mayhem PumpSwap pools' fees: `C93K8DX4YsABYJtHX9awzgZW3LWzBqBVezEbbLJH4yet`, `Bckr4rY4rUGvWtwqC9mnWN35LKzfPRcmsoMRYq6DFEjN`,
  `9tvBjCQ4m3954ESgxW9PnBPvW8afHEjKpkNEAdfN2D8U`, `CoRuMWRuDAsjB5SDMmYEcDuyQyaH3L2vVFvwBy1FF8Kr`, `21L1QB6DJ9HBvePgwN6jFuK3UT9mq2SgTq1oJ7D6cNiV`,
  `2i3uCDzDhr3pSvMPF5uBpUckLAv7XGdo2a8soiqNJMHk`, `BZeq7y8ajn5Pjpy5KjEhF6eBY2H9ippTpqCtQLQPsmJf`, `ghSBUgyxyvyurm1vJBkU4rUyLJoUipCZhFeiBogKCSy`.
- **Traffic.** About 96% of GesfTA's ~25k tx/day are agent trades (signer `Gygj9…`). Those leave the recipient's
  lamports unchanged (120-tx sample, `p4_mayhem_sample.json`). The rest are user trades on Mayhem coins, paying the 95 bps fee in.
- **Balance shape.** GesfTA's 2-hourly balance on 12-05 (`p5_…json`) climbs smoothly from ~0 just after 00:00Z to 122.26
  SOL at 23:59:59. The "falling balance" a-bonding-curve.md saw was this daily sweep.
- **The sweep** (`p7_mayhem_sweeps.json`) is one tx per day:
  - Signer `Gygj9…`, instruction `SweepFees`, in the first slot after the UTC boundary (blockTime 00:00:00Z).
  - It drains all 16 accounts (SOL plus WSOL) to `Gygj9…`, leaving rent. GesfTA keeps 0.00102 SOL.
  - 12-06 sweep (day 12-05) `477971214`: 758.68 SOL, of which ~19.4 is WSOL.
  - 12-05 sweep `2HgVxYRHPqD9rd1UqVbnT1w6Zx5RKSeJUjbpTkDHrgusbYjddoXe4Ek2XCyshpwZZrAnfX2XrSHzUVdaDRFT6AaT`: 895.67 SOL.
  - 12-04 sweep: 723.69 SOL.
  - The same 00:00Z sweep exists on 2026-11-20 (524.40), 11-01 (480.41) and 10-15 (485.75) (`p12_mayhem_depth.json`).
- **Method:** at the D+1 boundary, `getSignaturesForAddress(GesfTA, before = a sig ~40 slots after the boundary)`, then
  fetch the first few txs and keep the one with `SweepFees` → the sum of outflows.
  - It is one tx per day, a single-address read, and needs no indexer.
  - Guard: alarm if no `SweepFees` lands within ±5 min of 00:00Z. A missed sweep would merge two days.
  - Fees from trades in the boundary slot itself fall into the next day. That is negligible.
- **DefiLlama overlap (DEV-REF):** the non-agent Mayhem TradeEvent carries `fee` = 95 bps (M, `raw/a/trade_sample_feeconfig*.json`:
  fee_recipient `4budyc…` / `4UQeTP…`, fee 562,963). So DefiLlama's TradeEvent sum already counts Mayhem, and
  `getSolanaReceived(GesfTA)` adds GesfTA's ~1/6 share again (~125 SOL ≈ $7k on 12-05).
  - Our 6,839 SOL curve figure is the vault ×2 and excludes Mayhem (Mayhem has no buyback half), so Mayhem adds on top of
    our curve line without double counting.

### 1.2 App fee (web + mobile): KfHbT5 → swap → 4iWr1P
- `KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ` carries ~0.93M sigs/day (1000 per 93 s, M), with a float of ~7–10 SOL and ~200 USDC.
- It signs two kinds of tx (`p3_app_fee_outflows.json`):
  - (a) Jupiter-style SOL → USDC swaps. Example `58mTo7r2cN4CCb4m12yh…`: 5.73 SOL → 354.62 USDC, pool vaults `H7j5NP…` / `HTvjzs…`.
  - (b) plain USDC transfers from its ATA `3F72P7DKhYUZtTtz7WcgTcqcTe8trr2z8TBRw2mVXtnr` to **`4iWr1Pc2cjnPxTUwbfSUZRGX9ffMAZwqpWyorfca2faN`**,
    the USDC ATA of `BNrYNyQZhdGRs8Rvi98WGTjhxab2wFTdGtVjW72RGyh4`. DefiLlama calls BNrYN "the rewards wallet" (C).
- **Full 12-05 scan of 4iWr1P** (`tx_4iWr1P_2026-12-05.jsonl`): 4,205 txs, all ok.
  - 400 inflows signed by KfHbT5 = **$169,612.78**, every 333 s (median), 100–1,784 USDC each, smooth hourly
    ($3.8–13.3k/h).
  - 1 non-fee inflow: **5,000,000 USDC from `6LY1JzAFVZsP2a2xKrtU6znQMQ5h4i7tocWdgrkZzkzF`** (treasury top-up).
    Filtering by signer/source is required.
  - 1 dust inflow.
  - 3,803 outflows signed by BNrYN: 1.007M USDC paid out to 3,803 distinct recipients (rewards).
- **Not cheap.** The inflows are 10% of the ATA's txs, and `getSignaturesForAddress` returns no signer, so every tx must
  be fetched: ~4.2k getTransaction a day (~35 min at the observed ~2 tx/s).
  - Day boundaries: the KfHbT5 float is under ~$1k, so the error is <0.5%/day without a boundary correction.
- **Web vs mobile can't be told apart on chain.** 138 of the 150 sampled KfHbT5 inflow txs invoke `6Vo3245e…`
  (DefiLlama's "mobile app program"), and its `BondingCurveV3` wrapper appears in web-looking trades too. Report one combined line.
- Before 2026-10-19 20:17Z the fee went to BNrYN directly (C, adapter). That era's path is not probed.

### 1.3 Terminal: J5XGH → GKFwoa / 78hoB, DoAsx float
- `J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5` (≈648 SOL) takes trade fees at about 25k+ sigs/day. It signs two kinds of tx:
  - **sweeps:** amount split exactly 50/50 to `78hoB7emUo7zF5kdNf9TFxzpLRKCy8Jgft5cu69Byuax` (buyback) and
    **`GKFwoagcyRMbgTurc11uSkzrh79AgrL72bF6M7JJaMvu`** (treasury: 3,143.6 SOL + 312.6k USDC; on 12-05 its only 10 txs were these sweeps);
  - **top-ups** of `DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb` (cashback/referral float), 100 SOL each, for example
    `YcCEhZYJBMMuKGCTfPub5H29jwzZdkqpFoZ5xKAmSizfJnRYga8NRQEnzrJhqhfT5nRKcgAzqfRRH8kqQgBJeR4`.
- Both tx types tag `DfXygSm4jCyNCybVYYK6DwvWqjKee8pbDmJGcLWNDXjh` with 1,000 lamports. That account is busy (>12k sigs/day), so it is no help.
- In a 120-tx DoAsx sample, 90% of txs were DoAsx-signed payouts (avg 0.073 SOL). The rest were trades that carry its tiny cashback leg.
- **Sweeps are lumpy:** 10 on 12-05, **0 on 12-04** (GKFwoa had no J5XGH tx that day). So "2 × GKFwoa inflow" is not a daily figure.
- **Accrual formula, with DefiLlama's definition** (fees into both wallets − cashback payouts):
  **Rev = ΔJ5XGH + ΔDoAsx + Σ sweeps**. The top-ups cancel out.
  - 12-05: +19.30 + 42.65 + 381.74 = **443.69 SOL**.
  - 12-04: +429.70 − 76.72 + 0 = **352.98 SOL**.
  - Cost: 4 boundary balances (sig `before` boundary, limit 1, + getTransaction) + 1 GKFwoa page + ~10 getTransaction.
- **It is 27% under DefiLlama on both days.** Likely causes:
  - Terminal fees paid in tokens: J5XGH owns USDC and USD1 ATAs (`JEBCrbJZdJ4yE2tqk5byMaQQeAm5HsT31vyj5CtCi1Yf` USD1).
  - 78hoB's other SOL source: `F7p3dFrjRTbtRp8FRF6qHLomXbKRBzpvBLjtQcfcgmNe`, 1.77 SOL on 12-05.
  - Pricing differences.
  - Not resolved.
- The formula assumes J5XGH's only outflows are sweeps and top-ups. That is seen in the hourly balances, not proven by a full scan.

### 1.4 Graduation
- `pool_migration_fee` = 15,000,001 lamports (Global, M). `MigrateV2` txs credit the migrator
  `39azUYFWPz3VHgKCf3VChUwbpURdCHRxjWVowf5jUJjg` with **+8,822,721 lamports net** (one tx +14,852,681). The rest of the
  curve's SOL moves to the new pool's WSOL vault, for example `9k4Y3w…` / `5eNyMT…`, owned by the pool.
- 12-05: 1,278 ok `39azUY` txs. About half are real migrations; the rest are racing no-ops with no balance change (6 of 12 sampled).
  That gives ≈ 6–9 SOL/day, about $0.4k. Immaterial (0.05%). Since 2025-11-05 DefiLlama's TradeEvent path does not count it either.
- `39azUY` holds 5,064 SOL and is the withdraw authority, so it is not a clean balance point. Use `not_measured (immaterial)`,
  or count × 0.0088 SOL if wanted.

### 1.5 Non-SOL-quote curves: BuybackVault token counters mapped
- Two `getMultipleAccounts` snapshots 4,237 slots (~15 min) apart, plus every `SweepBuybackEvent` in between
  (`p10_vault_token_counters.json`), matched **exactly on 8/8 vaults**:
  - `total_claimed` = SOL;
  - `total_claimed_token1` = **WSOL**;
  - `total_claimed_token2` = **the raw-unit sum of every other mint** swept (USDC, PUMP, xStocks `Xs…`, pump coins; 7–22 mints per vault).
- So token2 is meaningless for value, and no counter isolates USDC.
- Exact USDC buyback-half amounts exist only in the SweepBuyback events by mint, which needs scanning `4zmJQ6…`'s ~2.4k txs a day.
  Even then curve USDC and PumpSwap USDC are mixed in the same vault ATAs.
- In the window, vault USDC sweeps were only 11.35 USDC per 15 min (~$1.1k/day buyback half), which looks inconsistent with
  topic B's 11.6k USDC/day PumpSwap claim half. Open.
- The block sample (§3) puts USDC-curve fees at ~$5k/day. **Verdict: not_measured.**

## 2. Do the streams converge downstream? (Mike's "other fees total")
**No.** Each uncovered stream ends at its own destination, and none of them is the curve + PumpSwap treasury.

| candidate collection point | 12-05 txs | inflow sources 12-05 (M) | clean "other fees" point? |
|---|---|---|---|
| `7VtfL8fvgNfhz17qKRMjzQEXgbdpnHHHQRh54R9jP2RJ` (USDC ATA `3beutiWC6iV5Hz2RC711oXTqWa93rHUwsS58xWBHyTd6`, 2.41M USDC) | 699 ok (956 sigs) | **only C1oVom** (697 txs): 144 USDC transfers = **$350,838**, plus ~40 alt-quote mints as raw tokens (PUMP, xStocks…). 2 owner txs (`GhsuheYZYG3KEBnGifZmwtkv8wVvQ1unSU2rKkpwZ9Ak`), 1 outflow | No. It receives the curve + PumpSwap protocol halves only. Its USDC exceeds the a/b protocol halves at DEV-REF prices (~$280k) by ~$70k (alt-quote sales? lag?), which is worth a look as a possible "protocol half incl. alt-quote" point |
| `4iWr1P…` (BNrYN USDC) | 4,205 | KfHbT5 sweeps $169.6k (app fee); one 5M USDC treasury top-up from `6LY1Jz…` | app fee only, and mixed with reward payouts and treasury top-ups |
| `Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA` | ~1,000 sigs/min | the daily Mayhem `SweepFees` + agent trading flows | No (busy agent wallet, 3,077 SOL float) |
| `GKFwoagcyRMbgTurc11uSkzrh79AgrL72bF6M7JJaMvu` | 10 | only J5XGH sweeps (Terminal half) | Terminal only |
| `2ifjKjqtETDeHXKsrRxeKWUuwUtXxNS4HepT6eftj6Qz` / `78hoB…` | 3,916 / 77 | buyback halves (curve + PumpSwap / Terminal) | buyback only, not the uncovered streams |

=> A single "other fees" total read is **not possible**. The cheapest honest total is the sum of the per-line reads:
- Mayhem: 1 tx/day.
- Terminal: ~20 calls.
- App fee: 4.2k calls.

Their 12-05 total is **$237.3k** (42.7 + 25.0 + 169.6).
DefiLlama's "other" for 12-05, parent minus PumpSwap minus our curve, is 915.1 − 167.3 − 385.0 = **$362.8k** (DEV-REF).
That leaves ~$125k unexplained. Its components, as far as they can be sized:
- non-SOL-quote curves, sampled ~$5k;
- the GesfTA double count, ~$7k;
- the Terminal gap, ~$9k;
- the remaining ~$100k+: most likely the web app fee or non-USDC alt-quote curve fees. This is not resolved by RPC.

The DefiLlama-implied web app fee (pump.fun child − TradeEvent(curve + Mayhem) − GesfTA) is ≈ $225k against our total
app of $169.6k, which includes mobile.

## 3. Sampled ratio estimator (Mike's test; `p11_blocksample.py`, `p11_boot.py`, `p11_estimator.json`)
- **Setup:**
  - 100 uniformly random slots over UTC 12-05, each fetched with `getBlock` (encoding json, full, v1, no rewards).
  - Each block averaged 449 txs, **2.93 MB** of payload, **1.12 s** latency (max 4.4 s).
  - The blocks held 3,704 pump-program txs, 6,577 PumpSwap txs, 187 app-fee inflows and 70 Mayhem-fee txs.
- **Attribution** uses balance deltas, not events: curve protocol fee = 2 × vault lamport increases in pump txs, and the
  other lines likewise. Bootstrap: 5,000 resamples of blocks; 90% CI. Estimate = R × the exact curve fee (6,839.18 SOL).

| line | R | R 90% CI | estimate 12-05 | exact / reference | blocks for ±10% |
|---|---|---|---|---|---|
| PumpSwap protocol (**known check**) | 0.474 | 0.328–0.681 | $182.4k | b: **$174.3k** (+4.7%) | ~1,400 |
| App fee (web + mobile) | 0.177 | 0.118–0.269 | $68.3k (CI $45–103k) | **exact $169.6k**, outside the CI (−60%) | ~1,800 |
| Mayhem | 0.496 | 0.056–1.364 | $190.9k | **exact $42.7k** (+347%; one block = 81% of the sample) | ~17,000 |
| USDC-quote curve | 0.014 | 0.003–0.030 | $5.3k | — | ~9,000 |
| Terminal gross inflow to J5XGH | 0.200 | 0.122–0.302 | $76.9k (gross fees, before cashback) | — | ~2,000 |

- **Verdict: not usable for revenue.** It checks out only on the dense, smooth line (PumpSwap).
  - On the two lines with exact values it misses badly: Mayhem is tail-dominated, and the app fee comes out 2.5× low with
    a CI that excludes the truth.
  - Per-tx app fees in the sample average 0.00077 SOL, against ~0.0035–0.004 SOL implied by the exact sweep total, which
    points to heavy-tailed big trades.
- A ±10% CI on the app-fee line would need about **1,800 blocks/day: ~5.3 GB and ~35 min**. That costs the same order as
  the exact 4.2k-tx scan, and the bias is still unaddressed.

## 4. Recommendation for R6 (technical)
1. Add **Mayhem**: the daily `SweepFees` amount, 1 tx. Get Mike's scope ruling first, since the fees go to the agent's wallet.
2. Add **Terminal**: ΔJ5XGH + ΔDoAsx + sweeps (~20 calls), labelled "SOL leg only, −27% vs DefiLlama unexplained".
   Or keep it `not_measured`.
3. **App fee:** measurable exactly, but at ~4.2k getTransaction/day. It is the single largest missing line, ~$170k/day,
   so it is worth it if the RPC budget allows (the same order as the curve backfill scan). Filter by signer KfHbT5 and source ATA 3F72P7.
4. Graduation, USDC/alt-quote curves: `not_measured` (immaterial / mixed with PumpSwap).

## 5. Open questions
1. The ~$100k+/day residual against DefiLlama on 12-05 (§2). Candidates: the web app fee (DefiLlama implies ~$225k
   against our $169.6k for web + mobile), and alt-quote curve fees.
2. The 7VtfL8 USDC inflow ($350.8k) is ~$70k above the curve + PumpSwap protocol halves. Do alt-quote claims get sold
   into USDC there?
3. Terminal is −27% on both days. Check J5XGH's USDC/USD1 ATAs and the `F7p3dF…` inflows to 78hoB.
4. Is Mayhem PUMP revenue? It is swept to the agent operator `Gygj9…`.
5. Run the app-fee scan for 12-04 too (another ~4.2k calls; skipped to stay within budget). Also find the app-fee path
   before 2026-10-19.
