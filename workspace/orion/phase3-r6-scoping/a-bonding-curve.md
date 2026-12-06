# A. pump.fun bonding-curve protocol fee: how to measure it (R6 scoping, 2026-12-06)

Read-only scoping. Every figure is tagged **MEASURED** (our own Alchemy Solana RPC reads, with the call and accounts) or
**CLAIMED / DEV-REF** (a third party, used for development only). Raw output is in `raw/a/`. The probe code is in
`raw/a/solrpc.py` and `raw/a/dayscan.py`. It reads the RPC URL from `.env` and never prints it.
RPC use for the whole scoping run: about 19k calls (`raw/a/rpc_calls_used.json`), at no more than about 8 req/s, outside
the blocked windows. 18.3k of those calls were `getTransaction` for the three-day ground-truth scan.

## TL;DR
- **Fee per trade (MEASURED):** a flat **95 bps protocol fee** plus a **30 bps creator slot**. There is no market-cap tiering
  in practice: FeeConfig holds a single tier with threshold 0.
  - The protocol fee is split **50/50**: `Global.buyback_basis_points = 5000`.
    - Half goes to **8 BuybackVault PDAs**, paid at once in every trade.
    - Half goes to **8 ProtocolFeeRecipient PDAs**. Newer `*_v2/_v3` trades first park this half inside the
      BondingCurve account (`protocol_fees`), and a sweep moves it to the recipients later.
- **Each BuybackVault holds a cumulative counter, `total_claimed`** (lamports swept out over its lifetime). So
  `total_claimed + lamports` is a monotonic lifetime-inflow counter, and reading it for all 8 vaults is a single
  `getMultipleAccounts` call.
  - => **bonding-curve protocol fee (SOL) = Δ Σ_vaults(total_claimed + lamports) × 10000 / buyback_basis_points.**
  - This is a contract-state read, the top rung of Orion's ladder.
  - Δtotal_claimed matched Σ `SweepBuybackEvent.sol_amount` **exactly** (MEASURED: 8/8 vaults, 150 events, 27-minute window).
- **Measured days.** These are exact boundary-to-boundary scans of both halves.

| UTC day | buyback half (SOL) | protocol half (SOL) | total (SOL) | 2 × buyback half | halves differ by |
|---|---|---|---|---|---|
| 2026-12-03 | 3702.608 | 3707.863 | **7410.47** | 7405.22 | +0.14 % |
| 2026-12-04 | 3602.200 | 3607.884 | **7210.08** | 7204.40 | +0.16 % |
| 2026-12-05 | 3422.437 | 3416.742 | **6839.18** | 6844.87 | −0.17 % |

- **Gap vs DefiLlama `pump.fun` dailyRevenue (DEV-REF):** we come in **32–42 % lower** in USD. DefiLlama's revenue also
  counts things we do not:
  - Mayhem-mode fees;
  - the 0.45 % app fee on website trades;
  - graduation fees;
  - fees on non-SOL-quoted curves (USDC, Xs8S…).

  Our number is the core SOL bonding-curve protocol fee only. See §6.
- **Creator fees:** there is no single account to read. The trade events give an exact ratio:
  **creator / protocol = 30/95 = 0.3158** (MEASURED on 41 SOL-quoted trades, value-weighted 0.31579). Most of this slot goes
  to `holder_rewards`, not to the creator. Recommendation: a cost line **derived from config**, labelled as derived, and a
  lower bound, because creators can set a fee from 30 to 100 bps. Otherwise mark it `not_measured`.
- **Gotcha for R6 code:** pump traffic now includes **transaction version 1**. `getTransaction` with
  `maxSupportedTransactionVersion: 0` fails with error -32015. Use `maxSupportedTransactionVersion: 1`.

## 1. Mechanism (MEASURED unless marked)

### Global `4wTV1YmiEkRvAtNtsSGPtUrqRYQMe5SKy2uB4Jjaxnjf`
- Owned by program `6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P`. Size 1104 bytes.
- Decoded with the public IDL from `pump-fun/pump-public-docs` (DEV reference). The decode consumes exactly 1104 bytes, so
  the layout is verified. Output: `raw/a/global_decoded.json`.
- `fee_basis_points` = 95 and `creator_fee_basis_points` = 5. These are legacy fields: the 5 is not what trades pay (trades
  pay 30, see below).
- `fee_recipient` = `2aSWZ3QXsNLVVBr1UB1HxSw7sqMRR2pv2qa5ohsTi5Gp`.
- `fee_recipients[7]`, which together with `fee_recipient` make the 8 ProtocolFeeRecipient PDAs (**PFR**):
  `3Mqk6qHEj7r3TFNFYjCP85a5venbp2mefYQTSKVVchBC`, `A3cm36KqisUXVTSRCK6VQ7kvXLene4gsbQedhcd5MujQ`,
  `BWNNnhN6id5j71h5wfkzmXjnV2fgF9zA61FqGJJjnakw`, `DrcDxWxLi3i7Yd7cTyCyd44DE7pwS9BvFxSsPx1c7XTv`,
  `EAN7utdjyxhKVaqA69DRyxW5ffBhnidRZfifmfhwUgPm`, `Eh7hTLi6iMbT55jAEYVgtN5QaSb6z9Ytzwxs2LGG5qg4`,
  `Fso3Ggq2Um1pQT6Uzq8wDicgRh62vANYZUT8uqJd2fXh`.
- About the PFR accounts:
  - All 8 are owned by `pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ` and hold 10 bytes of data.
  - The 8-byte discriminator is `sha256("account:ProtocolFeeRecipient")`. That type is not in the public IDL.
  - The data holds no counter.
- Fields the controller's naive decode missed:
  - **`buyback_fee_recipients[8]`** (the 8 **BuybackVault** PDAs, owned by `pfeeU…`, 208 bytes each):
    `5YxQFdt3Tr9zJLvkFccqXVUwhdTWJQc1fFg2YPbxvxeD`, `9M4giFFMxmFGXtc3feFzRai56WbBqehoSeRE5GK7gf7`,
    `GXPFM2caqTtQYC2cJ5yJRi9VDkpsYZXzYdwYpGnLmtDL`, `3BpXnfJaUTiwXnJNe7Ej1rcbzqTTQUvLShZaWazebsVR`,
    `5cjcW9wExnJJiqgLjq7DEG75Pm6JBgE1hNv4B2vHXUW6`, `EHAAiTxcdDwQ3U4bU6YcMsQGaekdzLS3B5SmYo46kJtL`,
    `5eHhjP8JaYkz83CWwvGU2uMUXefd3AazWGx4gpcuEEYD`, `A7hAgCzFw14fejgCp387JUJRMNyz4j89JKnhtKU8piqW`.
  - **`buyback_basis_points` = 5000.**
  - `reserved_fee_recipient` `GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS` plus 7 `reserved_fee_recipients`. These are the
    Mayhem-mode accounts, owned by `MAyhSmzXzV1pTf7LsNkrNwkWKTo4ougAJ1PPg47MD4e`.
  - `creator_fee_configurable` = true, with `min_configurable_creator_fee_bps` = 30 and `max_configurable_creator_fee_bps` = 100.
  - `whitelisted_quote_mints` = [USDC `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`].
  - `block0_tax_bps` = 100.
  - `is_cashback_enabled` and `is_holder_reward_enabled` are both true.

### FeeConfig for pump `8Wf5TiAheLUqBrKXeYg2JtAFFMWtKdG2BSFgqUcPVwTt`
- PDA of `["fee_config", pump program id]` under the fee program `pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ`.
  Decoded in `raw/a/fee_config_pump_decoded.json`.
- All four fee sets read lp 0 / protocol 95 / creator 30 bps: `flat_fees`, the single `fee_tiers` entry (threshold 0),
  the single `stable_fee_tiers` entry, and `exotic_flat_fees`.
- => **The tiered schedule currently holds one tier, so the fee is flat: protocol 95 bps, creator 30 bps by default.**

### Per-trade verification (TradeEvent self-CPI decoded)
Files: `raw/a/trade_sample_*.json`, 53 trade events in total.
- Every non-Mayhem SOL-quoted trade showed:
  - `fee_basis_points` = 95 and `fee` = ceil(0.95 % × sol_amount);
  - `buyback_fee_basis_points` = 5000 and `buyback_fee` = floor(fee/2);
  - `creator_fee_basis_points` = 30 (100 on some Xs8S-quoted curves in the first sample).
- Balance deltas match the event:
  - Example tx `65sUqWoweaH1…`: sol 9,876,542 lamports, fee 93,828.
    PFR `EAN7ut…` +46,914 and vault `9M4giF…` +46,914.
  - Example tx `5…GXPF` sell: sol 38,237,436, fee 363,256, vault +181,628.
- **Deferred protocol half.** `buy_exact_quote_in_v3` / `sell_v3` trades (most trades in the sample) carry
  `fee_recipient = 11111111111111111111111111111111`.
  - The vault still receives its half at once.
  - The protocol half (and the creator fee) accrue inside the BondingCurve account (`BondingCurve.protocol_fees`,
    `creator_fee`). Example: curve `F1YNd26BFo7gNVmD8kfpug6ux7nNecBNUSqh12tLUAdG` held `protocol_fees` = 0.1888 SOL.
  - A sweep (`sweep_protocol_fee` → `SweepBondingCurveFeeEvent`) later moves it to the PFRs. Its signer was not found among
    C1oVom's transactions (open question).
  - The deferral explains the ±0.17 % day-level difference between the two halves.
- **Mayhem mode.**
  - Trades by the Mayhem agent (`user = BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s`) pay **0** fee.
  - Non-agent trades on Mayhem coins pay 95 bps entirely to a reserved recipient (for example `4budyc…`), with
    `buyback_fee` = 0. **No buyback half** on these trades.
- **Non-SOL quote curves** (USDC, `Xs8S1uUs1zvS2p7iwtsG3b6fkhpvmwz4GYU3gWAmWHZ`) pay their fees in tokens to ATAs.
  These never touch lamports.
- PFR and vault addresses are also the PumpSwap protocol-fee and buyback recipients. PumpSwap pays them **WSOL into their
  ATAs**; in every PumpSwap trade sampled, the lamports of the PFR/vault account itself did not change.
  - This is why "10–100 tx/s per recipient" is mostly PumpSwap traffic.
  - It is also why **lamport-only** accounting on the PFR and vault accounts isolates the bonding curve.

### Where the SOL goes (MEASURED, exact for the 3 days)
- **Buyback half.** Signer `4zmJQ6KQXftutXjLAHJFmgANchhPD98Tm9vpNe3zogGP` calls `sweep_buyback` (about 2.3–2.5k tx/day, one to
  four vaults per tx).
  - It moves vault lamports to **`2ifjKjqtETDeHXKsrRxeKWUuwUtXxNS4HepT6eftj6Qz`** (a system wallet, 79.7 SOL at probe time).
  - It moves vault WSOL (PumpSwap) to that wallet's WSOL ATA `9fGuRouYy1fH9F4pPjniVVxiLrAbxZa6PYtVPhTD2Nz1`: 1.32–1.60k SOL/day.
  - The same tx also sweeps a Token-2022 mint `Pre8AREmFPtoJFT8mQSXQLh56cwJmM7CFDRuoGBZiUP`.
  - On 12-05: vault lamport outflows = 3415.58 SOL = lamports received by `2ifjKj…` in sweep txs.
  - CLAIMED (DefiLlama adapter comment): `2ifjKj…` swaps to PUMP via Jupiter and burns it, since 2026-11-04 08:10 UTC.
  - The old buyback wallets `99mRw3EzdJZWEUjgp1nrU4WeHsukUBjbh7gYE7pm4F3c` and `9jHrTCwpDANHLNQz5cem6XLUBM8KiTWKe766Br6KVCXM`
    return `null` from `getMultipleAccounts` (closed or empty) and are retired.
  - `2ifjKj…` is **not** a clean single-address point. It also gets PumpSwap buybacks through its WSOL ATA and runs its own
    swaps and unwraps.
- **Protocol half.**
  - About every 10 minutes the signer **`C1oVomP6h1TbAyP9KETVFFhgVYXw2KrUsnLvwDQSC5r9`** (a system wallet holding about
    1 SOL) sends `ClaimProtocolFees` (fee program, private instruction) for all 8 PFRs in one tx, and sweeps each PFR to its
    rent floor of 0.00070104 SOL. Example tx `3DHRkC2cY1Z21ejJE24A1gy7hkJ5Kwir5xnhfqpvWqTPtvberPEnxuj9bHjE9bb1pWvHsaqiB2yq9MrMha95mY6k`:
    20.374 SOL to C1oVom.
  - Daily: 142–144 PFR-claim txs, out of 3.1–3.6k C1oVom txs/day.
  - C1oVom's other txs are:
    - PumpSwap token claims (`ClaimProtocolFees|TransferChecked`);
    - claims from a second recipient set (`CsDLPv…`, `ApEtkh…`, `FLZwYt…` …) into
      `AKJRXD…`, probably PumpSwap. Only prefixes were captured; get the full addresses in topic B;
    - about 290 Jupiter swaps a day, **SOL → USDC**. Example: 20 SOL → 1224.66 USDC. 12-05 total: 3508 SOL out.
  - **C1oVom had zero non-PFR SOL inflows above 0.001 SOL on all 3 days**, so a scan of C1oVom alone does measure the
    protocol half.
  - Where its USDC goes afterwards was not traced (open question).

## 2. Methods ranked (Orion ladder: contract state > single-address scan > curated list; no indexer)

| # | Method | Ladder | Daily-run cost | Backfill cost per day | Accuracy |
|---|---|---|---|---|---|
| **1 (recommended)** | **BuybackVault counters**: `S = Σ_8 (total_claimed + lamports)`; revenue = ΔS × 10000/`buyback_basis_points` (= ×2). Read Global in the same `getMultipleAccounts` (9 accounts). | contract state | **1 call** for an approximate day (run-time to run-time). **About 40–60 calls** for an exact UTC boundary, as described below the table | about 2.3–2.5k `getTransaction` + 3 sig pages + about 30 boundary calls | 2× buyback half vs the true sum of both halves: −0.07 % / −0.08 % / +0.08 % on 12-03/04/05. Excludes Mayhem and non-SOL quote fees (see §6) |
| 2 | PFR half via single-address scan of `C1oVom…` (sum the PFR lamport decreases in its txs) + boundary PFR balances | single-address scan | about 4 sig pages + about 3.2–3.6k `getTransaction` | same | Exact for SOL that reached the PFRs; lags fee accrual by the curve deferral (±0.17 %/day). Depends on an operational hot wallet (C1oVom started about 2026-11-25) |
| 3 | Both halves exact (methods 1+2 combined, what we ran) | scan | about 5.5–6k `getTransaction` | same | ground truth for validation only |
| 4 | Sum TradeEvents | indexer-like | millions of tx/day | — | infeasible |
| ✗ | Plain balance delta of a PFR or vault | — | — | — | meaningless (swept every few minutes) |
| ✗ | `GlobalVolumeAccumulator` `Hq2wp8uJ9jCPsYgNHex8RtqdvMPfVGoYwjvF1ATiwn2Y` | — | — | — | all zero (incentive program off) |

How the exact boundary works for method 1, for UTC boundary B:
1. Find the first slot with `blockTime ≥ B`: binary search with `getBlockTime`, about 20 calls. A slot-rate estimate cuts
   this to about 5–8 calls.
2. Take that slot's first signature with `getBlock` (`transactionDetails: "signatures"`).
3. For each vault, `lamports(B)` = the post-balance in its last tx before B: `getSignaturesForAddress(before = boundary sig,
   limit 1)`, then `getTransaction`. That is 16 calls for 8 vaults.
4. `total_claimed(B) = total_claimed(now) − Σ sweeps since B`. If the run starts at 00:05Z, those sweeps come from 4zmJQ6's
   signatures since B: about 1.6 tx/min, so about 1 page and about 10 `getTransaction` calls.
- `before = <any signature>` works for addresses that are not in that tx (MEASURED).
- Store S(B) each day. A day's revenue is S(B_{D+1}) − S(B_D).

**Backfill depth (MEASURED with `getSignaturesForAddress(before = old-slot signature, limit 1)` probes, Alchemy):**
- History is served at least back to 2026-02 (no signatures before about 2026-04 because the accounts did not exist yet).
  Account `FFWtrE…` returned 1000 signatures spanning 235 days.
- The first activity of each account, at about ±8 h resolution:
  - BuybackVault `5YxQFd…`: about 2026-04-23.
  - Sweeper `4zmJQ6…`: about 2026-04-28. This matches the CLAIMED 50 % buyback policy start on 2026-04-28.
  - PFR `2aSWZ3…`: about 2026-11-20. CLAIMED rotation: the old recipients stop on 2026-11-25.
  - `C1oVom…`: about 2026-11-25.
- => Method 1 can backfill to about **2026-04-28**. Before 2026-11-04 the destination of the sweeps differed (CLAIMED), which
  does not affect the counter. It still needs a check that `4zmJQ6` was the only vault sweeper in that era.
- Method 2 can backfill to only about **2026-11-25**.
- Earlier days (100 %-to-buyback era 2025-07-14..2026-04-28, old recipients `CebN5W…` and others per DefiLlama) would need a
  different address set. Recommend leaving them absent.

## 3. Measured days (MEASURED; `raw/a/dayscan_state.json`, `raw/a/measured_days_summary.json`)
Boundaries = the first slot with blockTime ≥ 00:00:00Z:

| Day | Boundary slot | Boundary signature |
|---|---|---|
| 12-03 | 476761816 | `3i9X4YHD…` |
| 12-04 | 477164296 | `4XXvGdmh…` |
| 12-05 | 477567109 | `65N3dD7E…` |
| 12-06 | 477971213 | `MQ7kbgbY…` |

How each half was computed: inflow = Σ(lamports at B1 − lamports at B0) + Σ outflows in the sweeper's txs within [B0, B1).
- Buyback half: 2252–2456 SweepBuyback txs per day.
- Protocol half: 142–144 PFR-claim txs per day, found in 3148–3577 C1oVom txs.

| UTC day | Total SOL (both halves) | SOL/USD day avg (DEV-REF, DefiLlama coins) | Our USD | DefiLlama `pump.fun` dailyRevenue, stamped D (DEV-REF) | Ours vs DEV-REF |
|---|---|---|---|---|---|
| 2026-12-03 | 7410.47 | 67.83 | 502.7k | 855.6k | −41.2 % |
| 2026-12-04 | 7210.08 | 65.48 | 472.1k | 697.6k | −32.3 % |
| 2026-12-05 | 6839.18 | 56.29 | 385.0k | 658.6k | −41.5 % |

Other DefiLlama series for the same days (DEV-REF):
- `pump.fun` dailyHoldersRevenue (buyback): 441.6k / 355.3k / 368.2k. This covers all products (pump.fun, PumpSwap and Terminal),
  so it is not comparable with our buyback half alone.
- Parent `pump` dailyRevenue: 1.183M / 0.953M / 0.915M.

**DefiLlama timestamp convention (DEV-REF):**
- Rows are stamped at the 00:00Z **start** of the day they cover. On 2026-12-06 16:xxZ the last row is 1796428800
  (2026-12-05) and equals `totalLastFullDay`.
- So DefiLlama row D covers UTC day D. Orion's `flow_usd.llama_revenue` row stamped D+1 (end-of-day stamp) should therefore
  match DefiLlama D.

## 4. Creator fees
- There is no single account.
  - The creator slot goes to per-creator `creator_vault` PDAs, or to `creator_fee` accrued in the curve (v2/v3), or is
    redirected to `holder_rewards` (holder-reward coins: about 99 % of the sampled creator-fee value), to cashback (cashback
    coins), or to fee-sharing shareholders.
  - Summing it would mean scanning thousands of PDAs, or the events.
- **A derived ratio is exact under the current config.** FeeConfig sets creator 30 bps and protocol 95 bps, so
  creator/protocol = 0.3158.
  - MEASURED value-weighted on 41 non-Mayhem SOL-quoted trades: 0.315790.
  - Caveat: the per-curve `creator_fee_bps` can be set from 30 to 100 bps (`creator_fee_configurable`). One sampled
    Xs8S-quoted curve ran 100 bps. So the ratio is a lower bound for any day where configured coins trade.
- Recommendation:
  - Report a creator-fee cost line `derived_from_config` = protocol fee × FeeConfig.creator_bps / FeeConfig.protocol_bps
    (read each run), labelled derived/lower-bound.
  - If R6 only allows measured lines, use `not_measured`.
  - Note that "creator fee" economically now goes mostly to holders.

## 5. What a daily run would read (method 1)
- Every run:
  - `getMultipleAccounts([Global 4wTV1Y…, 8 BuybackVaults])`: buyback_bps check, `total_claimed`, lamports.
  - `getAccountInfo(FeeConfig 8Wf5Ti…)`: protocol/creator bps, alert on change.
- For an exact boundary, add the steps in §2: about 40–60 calls in total per day.
- **Guards:**
  - `buyback_basis_points` must equal 5000 throughout the day (an `update_buyback_config` or `set_params` change → flag the day).
  - The set of vaults in `Global.buyback_fee_recipients` must be unchanged.
  - The vault discriminator must be `99a64790b3bd89fb`.
- **Validation:** once a week, run method 2 (the C1oVom scan) on one day. The two halves should agree within about 0.3 %.

## 6. Open questions
1. **The 32–42 % gap to DefiLlama.** DefiLlama `pump.fun` revenue also counts the following (all CLAIMED from adapter
   `fees/pumpdotfun.ts`, saved as `raw/a/defillama_pumpdotfun_adapter.ts`):
   - Mayhem fees: SOL/WSOL inflows to `GesfTA…`;
   - the app fee: 0.45 % on web trades since 2026-10-16, paid to `KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ`, about
     1.1M tx/day (MEASURED: 1000 signatures in 79 s);
   - graduation fees;
   - USDC-quoted curve fees.

   None of these flow through the 50/50 vault split. Whether R6's PUMP revenue should include them is a scope decision. Each
   would need its own measurable point:
   - The Mayhem reserved recipients are working capital: their balances **fell** 141 SOL from 12-05 to 12-06 (MEASURED), so
     no balance-delta read works on them.
   - The app-fee wallet is too busy to scan.
2. **Non-SOL quote curves** (USDC and Xs8S…) pay fees in tokens to the PFR and vault ATAs, mixed with PumpSwap.
   - The `BuybackVault.total_claimed_token1` and `total_claimed_token2` counters exist, but their mints are not identified and
     PumpSwap shares them.
   - Size not measured.
3. Who signs `sweep_protocol_fee` (the curve-deferred half)? It never showed up among C1oVom's or 4zmJQ6's txs.
   It does not affect method 1.
4. Before 2026-11-04, was `4zmJQ6` the only signer moving lamports out of the vaults? This matters for backfill with method 1.
   Spot-check one October day.
5. Where C1oVom's USDC goes after its SOL → USDC swaps. Treasury? Not needed for revenue.
6. PumpSwap shares the same PFR and vault accounts. Topic B should reuse the token side (the WSOL ATAs and the
   token counters on the vault).
