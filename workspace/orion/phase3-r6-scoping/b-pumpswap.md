# B — PumpSwap AMM protocol fee path (scoping, 2026-12-06)

Read-only. Every figure is MEASURED (RPC call, addresses) or CLAIMED (source). DEV-ONLY = GitHub pump-fun/pump-public-docs,
DefiLlama api/coins — references only; the design does not depend on them. Raw output in `raw/b/` (index at the end).
RPC: `ORION_SOL_RPC_URL` (Alchemy, key masked), ~3,900 calls total, ≤ ~8 req/s, sequential, 16:04–16:50Z.

## TL;DR
- **The measurable point exists, and it is contract-emitted.** All 8 protocol fee recipients are swept every ~5 min by one
  wallet, `C1oVomP6h1TbAyP9KETVFFhgVYXw2KrUsnLvwDQSC5r9`, which calls the **fee program's `ClaimProtocolFees`**
  instruction. That instruction isn't in the public IDL, but it emits an event per (recipient, mint) with the amount. The
  claim destination is stored on chain in `FeeProgramGlobal` `CHqnuTkj6sXDFknM652aEFPECZh9qVsBXWkhPohmV9dA`
  (first 32 bytes of `_reserved` = C1oVom).
- **PumpSwap WSOL and USDC claims** always land in C1oVom's WSOL ATA `AKJRXDtaWtuc55tYUELTh7855GLUuWPG234AfkojYKBk`
  (WSOL and USDC claims are always in the same tx: 89/89 sampled). That ATA is low-traffic: ~620–800 tx/day.
  **Daily cost is about 2 `getSignaturesForAddress` + ~700 `getTransaction`.** Backfill works the same way per day,
  back to **2026-11-25 21:10Z**: that is the first tx on the ATA, the day of the recipient rotation.
- **What we claim is only half of the protocol fee.** `buyback_basis_points` = 5000, so half of every protocol fee goes
  to the buyback vaults inside the trade. The other half goes to the 8 recipients, and that half is what C1oVom
  claims. Total PumpSwap protocol fee = claimed ÷ (1 − buyback_bps/1e4) = ×2. This matches the trades to ±1 lamport (MEASURED).
- **Measured, complete UTC days (PumpSwap, WSOL+USDC, total protocol fee incl. buyback half):**
  12-03 **$230.0k**, 12-04 **$194.3k**, 12-05 **$174.3k**. DefiLlama pumpswap `dailyRevenue` (DEV-ONLY): $234.8k, $163.1k,
  $167.3k, i.e. −2.0 %, +19.1 %, +4.2 %. USD conversion uses a DEV-ONLY SOL price. Orion has no SOL/USD rail yet.
- **The recipients are shared with the bonding curve** (same 8 addresses), and C1oVom claims the curve's native-SOL
  fees too. So one method covers both programs, split by mint: native SOL = curve, WSOL/USDC = PumpSwap. The full
  version scans `FeeProgramGlobal` instead (~2,500 tx/day).
- **LP and creator fees: not measurable, and not derivable from a fixed config ratio.** Each pool's bps come from the
  fee program's FeeConfig market-cap tiers. Creator bps run 5–95, and tier 0 flips to 93 bps protocol / 2 bps LP.
  Recommendation: `not_measured`.

## 1. Mechanism (MEASURED unless marked)

### 1.1 GlobalConfig `ADyA8hdefvWN2dbGGWFotbzWxrAvLW83WG6QCVXvJKqw` (949 B, owner pAMMBay6…; decoded with the public IDL `idl/pump_amm.json`, exact length match)
| field | value |
|---|---|
| lp_fee_basis_points / protocol_fee_basis_points / coin_creator_fee_basis_points | 20 / 5 / 5 (**fallback only**, see 1.2) |
| protocol_fee_recipients[8] | 2aSWZ3QXsNLVVBr1UB1HxSw7sqMRR2pv2qa5ohsTi5Gp, 3Mqk6qHEj7r3TFNFYjCP85a5venbp2mefYQTSKVVchBC, A3cm36KqisUXVTSRCK6VQ7kvXLene4gsbQedhcd5MujQ, BWNNnhN6id5j71h5wfkzmXjnV2fgF9zA61FqGJJjnakw, DrcDxWxLi3i7Yd7cTyCyd44DE7pwS9BvFxSsPx1c7XTv, EAN7utdjyxhKVaqA69DRyxW5ffBhnidRZfifmfhwUgPm, Eh7hTLi6iMbT55jAEYVgtN5QaSb6z9Ytzwxs2LGG5qg4, Fso3Ggq2Um1pQT6Uzq8wDicgRh62vANYZUT8uqJd2fXh |
| reserved_fee_recipient + reserved_fee_recipients[7] (mayhem pools) | GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS, 4budycTjhs9fD6xw62VBducVTNgMgJJ5BgtKq7mAZwn6, 8SBKzEQU4nLSzcwF4a74F2iaUDQyTfjGndn6qUWBnrpR, 4UQeTP1T39KZ9Sfxzo3WR5skgsaP6NZa87BAkuazLEKH, 8sNeir4QsLsJdYpc9RZacohhK1Y5FLU3nC5LXgYB4aa6, Fh9HmeLNUMVCvejxCtCL2DbYaRyBFVJ5xrWkLnMH6fdk, 463MEnMeGyJekNZFQSTUABBEbLnvMTALbT6ZmsxAbAdq, 6AUH3WEHucYZyC61hqpqYUWVto5qA5hjHuNQ32GNnNxA |
| buyback_fee_recipients[8] (BuybackVault accounts, owner = fee program) | 5YxQFdt3Tr9zJLvkFccqXVUwhdTWJQc1fFg2YPbxvxeD, 9M4giFFMxmFGXtc3feFzRai56WbBqehoSeRE5GK7gf7, GXPFM2caqTtQYC2cJ5yJRi9VDkpsYZXzYdwYpGnLmtDL, 3BpXnfJaUTiwXnJNe7Ej1rcbzqTTQUvLShZaWazebsVR, 5cjcW9wExnJJiqgLjq7DEG75Pm6JBgE1hNv4B2vHXUW6, EHAAiTxcdDwQ3U4bU6YcMsQGaekdzLS3B5SmYo46kJtL, 5eHhjP8JaYkz83CWwvGU2uMUXefd3AazWGx4gpcuEEYD, A7hAgCzFw14fejgCp387JUJRMNyz4j89JKnhtKU8piqW |
| **buyback_basis_points** | **5000** (half of the protocol fee goes to buyback) |
| admin / mayhem_mode_enabled / is_cashback_enabled / max_configurable_creator_fee_bps | FFWtrEQ4B4PKQoVuHYzZq8FabGkVatYzDpEVHsK5rrhF / true / true / 300 |

### 1.2 Fee program FeeConfig for PumpSwap: `5PHirr8joyTMp9JMm6nW7hNDVyEYdkzDqazxPD7RaTjx`
This is the PDA `["fee_config", pAMM program id]` under `pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ`. `getProgramAccounts`
on the fee program is rejected ("scan aborted"), so derive the PDA instead. It **overrides** the global bps (CLAIMED in
the docs FEE_PROGRAM_README; confirmed by the bps in trade events):
- canonical (pump-migrated) pools use `fee_tiers` by pool market cap in lamports:
  - mcap < 420 SOL: **lp 2 / protocol 93 / creator 30**
  - from 420 SOL up: lp 20 / protocol 5, and creator steps down from 95 bps (420 SOL) to 5 bps (≥ 98,240 SOL), 25 tiers.
- USDC-quoted pools use `stable_fee_tiers`: the same shape, thresholds 0 … 20 M USDC.
- non-canonical pools use `flat_fees` 25/5/0. `exotic_flat_fees` are 20/5/5.
- The bonding-curve FeeConfig `8Wf5TiAheLUqBrKXeYg2JtAFFMWtKdG2BSFgqUcPVwTt` has a single tier: protocol 95 / creator 30.
  The Global fee_bps 95/5 in the BRIEF are fallbacks; the curve actually charges a 30 bps creator fee.

=> PumpSwap protocol bps is 5 everywhere **except tier-0 canonical pools (93 bps)**. In a 92-trade random sample,
1 tier-0 trade carried 13 % of all protocol fee lamports (`raw/b/trade_event_sample_96.json`).

### 1.3 Swap-level verification
Source: `raw/b/swap_verification.json`, 4 trades, plus 16 + 92 sampled events. The token-balance deltas of real v1
trades (buy, buy_exact_quote_in, sell; WSOL pools; tiers 5/30/75/95 and tier 0) match the BuyEvent/SellEvent exactly:
- protocol_fee_recipient WSOL ATA delta = `protocol_fee − buyback_fee` (e.g. 17,086,084 − 8,543,042 = 8,543,042).
- buyback vault WSOL ATA delta = `buyback_fee` = floor(protocol_fee × 5000/1e4). Across 92 events B/P = 0.49999.
- creator vault ATA delta = `coin_creator_fee`. The ATA is owned by the PDA `["creator_vault", coin_creator]` (pAMM).
- pool quote vault: on a sell, Δ = −(quote_out − lp_fee); on a buy, Δ = quote_amount_in − protocol − creator. Either way
  **the LP fee stays in the reserves**.
- All 108 sampled trades were v1 instructions, which pay out per trade. v2 instructions (`buy_v2`/`sell_v2`) accrue into
  `Pool.protocol_fees` and are swept by pump.fun with `sweep_protocol_fee` into the same recipient ATAs (CLAIMED, docs
  SWEEP_FEES.md), so the claim method catches them too, a little later.

### 1.4 Where the fee goes after the recipient ATAs (the measurable point)
- The recipient quote ATAs hold small balances (WSOL 0.06–0.17, USDC 0.2–0.75 at 16:06Z). Each one gets ~10–17 tx/s
  (1000 sigs per 58–103 s, `raw/b/quote_ata_sig_rates.json`). Neither a per-tx scan nor a balance delta is usable.
- Every ~5 min (288 WSOL claim txs on 12-05; the last claim before midnight is ~595 s before it, the first after is
  ~200–290 s after), signer **C1oVom** sends a tx with up to 8 `pfee…::ClaimProtocolFees` ixs. Accounts per ix:
  [C1oVom, FeeProgramGlobal CHqnuT…, recipient, mint, recipient ATA, C1oVom ATA, token program, event authority
  `D6QxXDt6hhcCpto4HiZKkN2YQ2iZRF5R7S3caCHpUsML`, pfee]. It drains each recipient ATA to 0.
- **Event layout** (anchor `Program data:`, 121 bytes, discriminator `83a3d1707b8569eb`): i64 timestamp, u8 recipient
  index (1–8), pubkey recipient, pubkey destination (C1oVom), pubkey mint (`111…1` = native SOL), u64 amount.
  The layout was reverse-engineered: it's not in the public IDL. It was checked against the token deltas in tx
  `5E87J2VqmLfdU4ijYMZuygYFXqac3kP1uEGxE5txWH6G4Qq692xL99rtVqwkGJiJpsRsXLxntRBeCgNJYgHywGMz`.
- Destination ATAs: WSOL `AKJRXDtaWtuc55tYUELTh7855GLUuWPG234AfkojYKBk`, USDC `AT8SyZ9PRis8D6t91XEzN7ivvEcrdDfTCQTLVNhRRMwU`.
  Seconds after each claim, C1oVom sells the WSOL and native SOL for USDC through Jupiter and sends the USDC to
  `7VtfL8fvgNfhz17qKRMjzQEXgbdpnHHHQRh54R9jP2RJ` (one of the pre-rotation "normal" fee recipients). So the destination
  balances sit at about 0; use the claim events, not balances.
- The C1oVom window (995 txs, 7.84 h, `raw/b/c1oVom_last1000_classified.json`) has 567 claim txs, split by mint set:
  423 "other mints only", 89 WSOL+USDC, 48 native SOL, 7 WSOL only. **No USDC claim happens without a WSOL claim in
  the same tx (89/89).** Other quote mints (PUMP, DOGE, PEPE…, xStocks, ~120 mints) are claimed in separate txs that
  don't touch AKJRX…. In that window, priced at DEV-ONLY current prices: native SOL $67.3k, WSOL $20.5k, other priced
  mints ≈ $3.1k, USDC $0.6k. Some mints have no price.
- Mayhem pools pay the reserved recipients, which C1oVom does **not** claim. Reserved WSOL ATAs have ~1000 sigs per
  0.6–0.75 h, and GesfTA…'s WSOL ATA grew 4.2716 → 4.2734 WSOL in ~6 min. That is negligible for PumpSwap. Ownership
  of mayhem fees is an open question.

## 2. Methods ranked (Orion ladder: contract state > single-address scans > curated lists)

| # | Method | Ladder | Covers | RPC per daily run | Per backfill day | Depth |
|---|---|---|---|---|---|---|
| **A (recommended)** | Scan sigs of C1oVom's WSOL ATA `AKJRX…` for UTC day D (± a margin), `getTransaction` each (`maxSupportedTransactionVersion: 1`), keep `ClaimProtocolFees` events, sum by mint (WSOL, USDC). Gross up by ÷(1 − buyback_bps/1e4), with buyback_bps read daily from GlobalConfig. | single-address scan of emitted events | PumpSwap WSOL+USDC pools (≈ 85–90 % of PumpSwap value; see the gap) | 1–2 sig pages + ~620–800 getTransaction + 1 getAccountInfo; ≈ 6 min at the measured ~2 tx/s sequential latency | same | from **2026-11-25 21:10Z** (first AKJRX… tx; 7,271 sigs total) |
| B | Same events via sigs of FeeProgramGlobal `CHqnuT…` (every claim tx is in it: 567/567) | single-address scan | **all** claimed mints, incl. curve native SOL and the long tail | ~3 pages + ~2,500 getTransaction | same | not paged (≥ 9.5 h per 1000 sigs) |
| C | Sigs of C1oVom itself | single-address scan | same as B, plus Jupiter and transfer noise | ~3 pages + ~3,050 getTransaction | same | — |
| D | Gross up from the buyback side: BuybackVault counters `total_claimed`, `_token1`, `_token2` (contract state) | contract state | all programs and mints mixed | 8 getAccountInfo | — (no archive state; past values only from sweep tx events) | — |
| ✗ | Per-trade events, or Δbalance of recipient ATAs | — | — | ~10 M tx/day; ATAs drained every 5 min | — | — |

D isn't usable for a PumpSwap line: the counters mix all mints and both programs into one u64. For example 5YxQFd…:
total_claimed 240,592,492,177,975; token2 743,069,554,599,094. The buyback sweeps go to
`2ifjKjqtETDeHXKsrRxeKWUuwUtXxNS4HepT6eftj6Qz` (authority `4zmJQ6KQXftutXjLAHJFmgANchhPD98Tm9vpNe3zogGP`, `SweepBuybackEvent`).
That is relevant to the burn/buyback scope, not this line.

Day assignment for A: use the claim-tx blockTime. Claims run every ~5 min, so a day boundary shifts at most ~5 min of
accrual (≈ 0.35 %), and the shift cancels across days. An exact boundary correction would need a page through 8
recipient ATAs at ~15 tx/s each. Not worth it.

## 3. Measured days (method A, complete, not sampled)
2,089 txs fetched on AKJRX… for 12-02 23:30Z → 12-06 00:30Z (`raw/b/backfill_dw_claims.json`; per day:
`raw/b/measured_days_pumpswap_claims.json`). All claim events had destination C1oVom. No non-WSOL/USDC mints appeared in
AKJRX… txs.

| UTC day | AKJRX txs | WSOL claim txs | WSOL claimed (recipient half) | USDC claimed | SOL/USD (DEV-ONLY, mean of 4 coins.llama.fi points) | recipient half USD | **total protocol fee (×2)** | DefiLlama dailyRevenue (DEV-ONLY) | Δ |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-03 | 796 | 286 | 1,596.50 SOL | 7,207.79 | 67.51 | $114,992 | **$229,984** | $234,796 | −2.0 % |
| 2026-12-04 | 621 | 282 | 1,314.53 SOL | 9,710.31 | 66.50 | $97,133 | **$194,265** | $163,117 | +19.1 % |
| 2026-12-05 | 649 | 288 | 1,326.24 SOL | 11,608.70 | 56.95 | $87,138 | **$174,276** | $167,302 | +4.2 % |

- **DefiLlama day stamp:** the `totalDataChart` timestamp is 00:00Z of the day covered. The same-date comparison above
  fits best: the ±1-day shifts give +16…+41 % or −17 % gaps. Orion's `llama_revenue` rows are stamped at day END (per
  the BRIEF), so prod row D = DefiLlama D−1.
- DefiLlama `dailyFees`: $1.67M / $1.16M / $1.19M (≈ 7.1× revenue). Its methodology text says 0.20/0.05/0.05 %, which
  is stale against the tiers.
- Not in our figure: non-WSOL/USDC quote mints (≈ +13 % of PumpSwap value in today's window, though partly bonding-curve
  alt-quote coins), mayhem pools (negligible), and v2 fees still waiting in pools (a timing lag only). Price is a
  4-point mean, not per-claim. The 12-04 +19 % gap is not explained.

## 4. LP and creator fees
- **LP fee:** goes into the pool quote reserve on every trade (MEASURED on the 4 trades). That's thousands of pools,
  mixed with swap flow. Not measurable from a single address.
- **Creator fee:** goes to per-creator vault ATAs (PDA `["creator_vault", coin_creator]`; v2 trades accrue it in
  `Pool.creator_fees` first). That's millions of addresses. Not measurable.
- **A fixed config ratio is wrong.** lp/protocol is 4 on canonical tiers ≥ 1, 5 on non-canonical, and 0.02 on tier 0.
  creator/protocol runs 1–19 on canonical, 0 on non-canonical, 0.32 on tier 0. In the 92-trade sample (uniform over
  recipient-ATA sigs), L/P = 3.47 and C/P = 7.69. DefiLlama's implied (fees−revenue)/revenue is ≈ 6.1, against our
  sample's 11.2: high variance, mix-dependent.
- **Recommendation:** cost lines `not_measured`. An "estimated" line would need a daily random sample of N trade events
  (e.g. N = 300 → 300 getTransaction calls) to get value-weighted L/P and C/P. Variance is high (single tier-0 or whale
  trades dominate), and it's a sample, not a measurement. Only add it if the product wants an indicative figure,
  clearly labelled.

## 5. Shared recipients with the bonding curve
**Yes.** The bonding-curve Global fee_recipient plus fee_recipients[7] (BRIEF decode) are exactly the same 8 addresses
as PumpSwap `protocol_fee_recipients`. The docs (FEE_RECIPIENT_ROTATION.md, DEV-ONLY) say "common for both programs"
from Nov 25. The curve pays native SOL to the recipient accounts themselves: 2aSWZ3… grew ~1.5 SOL in 6 min. C1oVom
claims that SOL with the same `ClaimProtocolFees` ix and event, with mint = `11111111111111111111111111111111`: 48 txs
/ 1,074 SOL in 7.84 h. **So a single sweep-destination method covers both**, split by event mint: native SOL = bonding
curve, WSOL/USDC = PumpSwap.
- The SOL claims don't touch AKJRX…. To cover both, use B (FeeProgramGlobal sigs, ~2,500 tx/day). The cheaper option
  is A plus a separate scan for SOL claims: C1oVom sigs, filtering txs whose writable set holds the recipients and no
  ATA. That can't be pre-filtered, so it costs as much as C.
- The buyback half is paid at trade time into the BuybackVaults for both programs. The same gross-up applies if the
  curve's buyback_bps is also 5000 (check the pump Global).

## Open questions
1. `ClaimProtocolFees` and its event are undocumented (not in the public pump_fees IDL). The layout is reverse-engineered
   from 3 txs. Pin it with more samples and alarm on any drift: discriminator `83a3d1707b8569eb`, length 121.
2. Are WSOL claims purely PumpSwap? 16/16 sampled WSOL-ATA inflows and 6/6 USDC-ATA inflows were pAMM trades. SOL-paired
   curves pay native lamports. Token-quoted bonding curves could also pay into the USDC or other ATAs.
3. Alt-quote mints (~120, ≈ 13 % of non-native value today) have no price on Orion's rails (PUMP has one, via
   prices.yaml). Options: include PUMP-quoted only, or report as not_measured.
4. A SOL/USD rail is needed. Candidates: Chainlink SOL/USD on Ethereum (address not verified here), or a deep
   SOL/USDC pool. Not checked.
5. Before 2026-11-25 21:10Z the claim destination ATA didn't exist. Pre-rotation recipients (62qc2C…, 7VtfL8…) and their
   sweep path are unexplored, so history before that needs a second method. 7VtfL8… now receives the USDC proceeds.
6. The +19 % gap on 12-04 against DefiLlama is not explained.
7. Mayhem (reserved) recipients: who owns those fees, and should they count? They're negligible today.
8. RPC quirks (Alchemy):
   - `getTransaction` **must use `maxSupportedTransactionVersion: 1`**; v1 txs exist, so the BRIEF's `0` errors with -32015.
   - `getSignaturesForAddress` returns **[] for the pAMM program id and for GlobalConfig ADyA8…**, but works for
     FeeProgramGlobal and the event authority.
   - The ~2 tx/s sequential latency sets the run time.

## Raw files (`raw/b/`)
globalconfig(.json|_decoded.json), feeconfig_amm/pump.json + feeconfigs_decoded.json, fee_program_CHqnuT.json + fee_program_global_decoded.json,
recipient_wsol_usdc_accounts.json, quote_ata_sig_rates.json, sample_txs_2aSWZ3_wsol.json, swap_verification.json,
trade_event_sample_96.json, sweep_out_tx_2aSWZ3_wsol.json, claim_protocol_fees_tx_5E87J2.json,
sigs_<C1oVom|AKJRX|AT8Sy|CHqnuT|4zmJQ6|CsDLPv>.json, c1oVom_last1000_classified.json, c1_claims_by_mint_usd_devref.json,
buyback_vaults_decoded.json, backfill_dw_sigs.json, backfill_dw_claims.json, measured_days_pumpswap_claims.json,
dw_history_depth.json, usdc_ata_2aSWZ3_sample_sources.json, devref_defillama_pumpswap.json, devref_llama_prices.json,
devref/ (public IDLs + docs), lib.py + backfill_dw.py (probe code).
