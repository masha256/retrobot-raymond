# R6 scoping (c): composition, SOL/USD, burn history, prod 12-01 gap

Read-only, 2026-12-06 16:05-17:05Z. No pump.fun host contacted. DefiLlama, GitHub and DexScreener were read as
**DEV-ONLY references**. Raw output is in `raw/c/`. Calls used: about 3,100 Solana JSON-RPC calls (Alchemy, at 6-7 req/s or
less; the counter for the first ~1,000 was lost when a kernel timed out), about 20 Ethereum eth_calls, 8 DefiLlama
requests, 9 GitHub raw reads, 1 DexScreener request, and about 20 prod `sql-ro` queries. Tags: M = MEASURED, C = CLAIMED.

## Headlines (read these first)

1. **The burn wallets changed on 2026-11-04.** `99mRw3EzdJZWEUjgp1nrU4WeHsukUBjbh7gYE7pm4F3c` signed its last tx on
   2026-11-06T12:18Z and `9jHrTCwpDANHLNQz5cem6XLUBM8KiTWKe766Br6KVCXM` on 2026-11-05T16:14Z. Neither had any
   signature on 12-05 (M). The burns now come from `2ifjKjqtETDeHXKsrRxeKWUuwUtXxNS4HepT6eftj6Qz` (pump.fun + PumpSwap)
   and `78hoB7emUo7zF5kdNf9TFxzpLRKCy8Jgft5cu69Byuax` (Terminal) (C: DefiLlama `fees/pumpdotfun.ts`, "wallets supplied
   by the pump.fun team"; M: both are active and burn PUMP). The fee program `pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ`
   sends them fees with `SweepBuyback` txs (M). This breaks nothing in Orion: the burn read is the supply drop, which
   does not depend on any wallet. But the `burn_wallet_a_pump` / `burn_wallet_b_pump` monitors in `assets/pump.yaml`
   now watch dead wallets.
2. **Before 2026-04-28 the buybacks were not burned.** The bought PUMP was parked in
   `G8CcfRffqZWHSAQJXLDfwbAkGE95SddUqVXnTrL4kqjm` (C: DefiLlama comment). On 2026-04-28 that wallet burned it in one go:
   123,100,000,000 PUMP at 20:52:40Z plus 941,340,810 at 21:16:55Z (M, getTransaction). It holds 0 PUMP now (M). On a
   supply-drop basis, 2025-10-19..2026-04-27 has about 0 burned, and 04-28 has a one-day lump of about 124.04B PUMP. The
   DefiLlama `dailyHoldersRevenue` history now in prod counts PUMP *bought*, not burned (C: adapter code).
3. **Prod 12-01 gap:** one hourly PUMP price is missing (2026-11-30T06:00). The reproduced reason is `read_budget_spent`,
   and it happens the same way on every run. **It does not self-heal**, and it also blanks the holder-flow annualized
   figure until 2027-03-01 even if history is kept. See (d).

## (a) What DefiLlama's `pump` dailyRevenue includes (DEV-ONLY reference)

`api.llama.fi/summary/fees/pump?dataType=dailyRevenue` → id `parent#pump`. It is the sum of five children
(`totalDataChartBreakdown`). Raw files: `llama-pump-dailyRevenue.json` and per-child `llama-<slug>-dailyRevenue.json`.

| child (id) | revenue definition (adapter) | accounts / query | 30 d revenue 11-06..12-05 | share |
|---|---|---|---|---|
| pump.fun (4449), `fees/pumpdotfun.ts` | pump's full 0.95% bonding-curve slice (**before** the 50% buyback; not netted), + Mayhem fees, + graduation fees (pre-11-05 path), + 0.45% app fee on **web** trades and conditional orders (since 2026-10-16) | Dune `pumpdotfun_solana.pump_evt_tradeevent` (decoded TradeEvent `fee`, by quote mint) ≥2025-11-05; before that, wallet inflows (Dune 4313339) to 8 old recipients (`CebN5WGQ…` etc.). Mayhem: SOL/WSOL inflows to `GesfTA3X2arioaHp8bbKdjG9vJtskViWACZoYvxp4twS`. App fee: SOL/USDC inflows to `KfHbT5Jrr5SV3CDkQVCLiSNWyVv5DmuVaCzbAHrzMFQ` (from 10-19 20:17Z; before that `BNrYNyQZhdGRs8Rvi98WGTjhxab2wFTdGtVjW72RGyh4`) in txs that have a `dex_solana.trades` row, or are by order program `Dsug6JqUcLJaTJCx7ufPREeHjnMakmVEAYSi5oaAEnzK`, and do not run app program `6Vo3245eszAb5wuqEMw8mGdbfRUdKbHhDHP5LcaGuTAB` | $25,949,088 | 72.09% |
| PumpSwap (5936), `fees/pump-swap/index.ts` | protocol_fee (0.05%) per trade; LP fees (0.20%) and coin-creator fees (0.05%) are supply side | Dune `pump_amm_evt_buyevent` / `sellevent` joined to `createpoolevent`, summed per quote mint (top 10,000 quote mints) | $6,725,758 | 18.68% |
| pump.fun Mobile App (8404), `fees/pumpfun-app.ts` | 0.45% app fee on mobile trades (txs that run `6Vo3245e…`); started 2026-10-16 | same Dune query as the web app fee, `is_app = 1` | $1,878,748 | 5.22% |
| Terminal (7768, formerly Padre), `fees/trading-terminal/index.ts` | fees minus cashback/referral payouts | Solana: non-internal inflows to `J5XGHmzrRmnYWbmw45DbYkdZAU2bwERFZ11qCDXPvFB5` + `DoAsxPQgiyAxyaJNvpAAUb2ups6rbJRdYrCPyWxwRxBb`, less outflows of DoAsx… (Dune; ≤2026-06-23 cached Dune 7788861). EVM fee wallets on Ethereum `0xa74FA823bC8617fa320A966b3d11B0f722eF09eE`, BSC `0x2b0A28A0A9197F8Af5d1B8371C048e92Dd78B640`, Base `0x16388de42c5829fD0E88c8Eb001eF43bfc93F177` | $1,444,174 (Solana $1,442,764; EVM $1,410) | 4.01% |
| pump.fun Perps (9352), `factory/hyperliquid.ts` | Hyperliquid builder-code fees | Hyperliquid builder account | $2 | 0.00% |
| **total** | | | **$35,997,770** | 100% |

Breakdown for the brief's days, by DefiLlama day (M, API). The DefiLlama row for day D appears in prod stamped D+1:

| day | pump.fun | PumpSwap | Terminal | Mobile App | total | dailyHoldersRevenue |
|---|---|---|---|---|---|---|
| 2026-12-03 | 855,578 | 234,796 | 42,998 | 49,428 | 1,182,800 | 441,596 |
| 2026-12-04 | 697,579 | 163,117 | 31,483 | 60,966 | 953,145 | 355,329 |
| 2026-12-05 | 658,561 | 167,302 | 34,203 | 55,013 | 915,079 | 368,231 |

- **Stamp check (M):** prod `flow_usd.llama_revenue` stamped D equals DefiLlama's value for timestamp D-1 00:00Z: 72 of
  127 rows since 08-01, every row from 2026-09-24 on. The 55 rows that don't match (08-01..09-23, plus 10-07) are about
  5.7% *higher* than DefiLlama today. DefiLlama revised them later, and they sit outside the 30-day `revision_days`. The
  buyback history rows match `dailyHoldersRevenue` with the same D-1 shift.
- **HoldersRevenue** (attributed to the pump.fun child only) is PUMP *bought* by the buyback wallets (Allium
  `solana.assets.transfers` into `3vkpy5…`, `88uq8J…`, `3YNxfR…`, `99mRw3…`, `9jHrTC…`, `2ifjK…`, `78hoB…`), priced
  through CoinGecko. Over 30 days it is 45.4% of pump.fun + PumpSwap + Terminal revenue (the 50% policy, diluted by
  the 100%-protocol Mayhem, app and graduation lines) and 43.0% of the parent total.
- DefiLlama's comment on fee recipients (C): the bonding-curve and PumpSwap protocol fee recipients were rotated in
  November 2026. The old 8 recipients stop on 2026-11-25. The 8 listed for reference (`2aSWZ3…`, `DrcDxW…`, `EAN7ut…`,
  `Fso3Gg…`, `BWNNnh…`, `Eh7hTL…`, `3Mqk6q…`, `A3cm36…`) "each receive half of the event fee". This matches the
  controller's Global decode.

**What an RPC-only Orion read can cover:**

| child | RPC-only read | verdict |
|---|---|---|
| pump.fun bonding-curve fee (most of the 72%) | fee recipients run 10-100 tx/s (brief). A per-tx scan is infeasible. Cheap candidate (M): the `SweepBuyback` txs into `2ifjK…` (3,916 sigs/day on 12-05, about half of them sweeps). Under the 50% policy, the sweep = the buyback half of pump.fun + PumpSwap fees, so revenue ≈ 2 × sweep, but that is a policy-derived figure, not a measured one. The protocol-kept half's destination still has to be found (topic a/b). | measurable only through sweeps/collectors, else **not_measured** |
| PumpSwap protocol fee (18.7%) | same sweep route (`2ifjK…` is "pump.fun + PumpSwap") | same as above. The two can't be split apart through the sweep |
| Mayhem fee (inside pump.fun) | `GesfTA3X…`: >25,000 sigs on 12-05 (capped at 25 pages, M) | **coverage gap / not_measured** |
| App fee, web (inside pump.fun) + Mobile App (5.2%) | `KfHbT5Jr…`: >25,000 sigs on 12-05 (capped, M). DefiLlama also needs `dex_solana.trades` to tell fees from treasury moves | **not_measured** (coverage gap ≈ 5-7% of revenue) |
| Terminal (4.0%) | `J5XGHmzr…`: >25,000 sigs on 12-05 (capped, M); `DoAsx…` 3,619. Its buyback share goes to `78hoB…` (77 sigs on 12-05, M) → 2 × sweep proxy | proxy via `78hoB…` sweeps, else **not_measured** |
| Perps (0%) | Hyperliquid, not Solana | **not_measured** (immaterial) |

## (b) SOL/USD on Orion's rails

- **Price refs today (M, `prices.yaml`, `src/prices`):** 17 refs. There is **no SOL or WSOL ref**: no
  `So11111111111111111111111111111111111111112` anywhere in `src/`, `prices.yaml` or `assets/`. PUMP
  (`solana:mainnet/pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn`, valid_from 2026-10-12) is priced as follows:
  - Primary `solana_vaults`: PumpSwap PUMP/USDC base vault `8TqK4PL3x7zWR2dNinr1LMi8Uf4vTRSFE2Ev1yYW9bhC` / quote
    vault `68Vdm7mQJ7RBxWioLVEUXbeTTpTtyiR1CL9vLRxmdr8t`, × the Ethereum USDC/USD feed
    `0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6`. Live, it reads the accounts. In history, it reads the newest
    successful tx of the quote vault before H+1h: its `postTokenBalances`, ≤6 h old, budget 10 pages × 100 sigs and 8
    getTransaction (`src/prices/offchainMethods.ts`).
  - Check `meteora_dlmm` pair `9SMp4yLKGtW9TnLimfVPkDARsyNSfJw43WMke4r7KoZj`, 2%: the active bin live; in history, the
    newest swap with a USDC leg ≥10 USDC.
  - `vaultReserves` requires quote mint = USDC; `dlmmReservesOf` requires the x/y pair to be {mint, USDC}.
- **Chainlink SOL/USD on Ethereum (M, `raw/c/chainlink-sol-usd-eth.json`):** proxy `0x4ffC43a60e009B551865A93d232E33Fce9f01507`.
  `description()` = "SOL / USD", 8 decimals, aggregator `0xa88757c4d7f75c672a07ae1cf8011c4552a275f0`, answer 61.80697086
  at 2026-12-06T15:24:23Z. Its last 8 rounds were 1-10 h apart and each moved about 2.0-2.2%. It behaves as a **~2%
  deviation feed** (C: Chainlink's published threshold, not verified), so between updates it can be off by up to ~2%.
  That makes it fit as a check with tolerance ≥2.5%, not as an hourly primary.
- **Solana SOL/USDC pools (M, `raw/c/sol-usdc-pools-onchain.json`; candidates from DexScreener, DEV-ONLY):**

| pool | program | vaults (SOL / USDC) | SOL | USDC | TVL $ | price read |
|---|---|---|---|---|---|---|
| Orca Whirlpool `Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` | `whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc` | `EUuUbDcafPrmVTD5M6qoJAoyyNbihBhugADAxRMn5he9` / `2WLWEuKDgkDUccTpbwYp1GToYktiSB1cXvreHUwiSUVP` | 183,963 | 2,914,875 | 14.29M | sqrt_price → 62.0858 (CLMM: vault ratio meaningless) |
| Raydium AMM v4 `58oQChx4yWmvKdwLLZzBi4ChoCc2fqCUWBkwMihLYQo2` | `675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8` | `DQyrAcCrDXQ7NeoqGgDCZwBvWDcYmFCjSb9JtteuvPpz` / `HLmqeL62xR1QoZ1HKKbXRrdN1p3phKpxRMb2VVopvBBz` | 78,854 | 4,888,883 | 9.76M | vault ratio 61.9993 (need_take_pnl adjusts by <0.0001%) |
| Raydium CLMM `3ucNos4NbumPLZNWztqGHNFFgkHeRMBQAVemeeomsUxv` | `CAMMCzo5YL8w4VFF8KVHrK22GGUsp5VTaW7grrKgrWqK` | `4ct7br2vTPzfdmY3S5HLtTxcGSBfn6pnw98hsS6v359A` / `5it83u57VRrVgc51oNV19TTmAJuffPx5GtGwQr7gQNUo` | 62,639 | 959,441 | 4.83M | sqrt_price → 62.0857 |
| PumpSwap `Gf7sXMoP8iRw4iiXmJ1nq4vxcRycbGXy5RL8a8LnTd3v` | `pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA` | base = **USDC** `nML7msD1MiJHxFvhv4po1u6C4KpWr64ugKqc75DMuD2`, quote = **WSOL** `EjHirXt2bQd2DDNveagHHCWYzUwtY1iwNbBrV5j84e6j` | 31,992 | 1,982,485 | 3.96M | vault ratio 61.9681 |
| Meteora DLMM `5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6` (bin step 4) | `LBUZKhRxPF3XUpBCjp4YzTKgLccjZhTSDM9YuVaPwxo` | `EYj9xKw6ZszwpyNibHY7JD5o3QgTVrSdcBp1fMJhrR9o` / `CoaxzEh8p5YyGLcj36Eo3cUThVJxeKCs7qvLAGDYwBcz` | 29,168 | 633,107 | 2.44M | active bin → 62.1227 |
| Meteora DLMM `BGm1tav58oGcsQJehL9WXBFXF7D27vZsKefj4xJKD5Y` (bin step 10) | same | `DwZz4S1Z1LBXomzmncQRVKCYhjCqSAMQ6RPKbUAadr7H` / `4N22J4vW2juHocTntJNmXywSonYjkndCwahjZ2cYLDgb` | 27,186 | 659,957 | 2.34M | active bin → 62.0627 |

  Pool accounts and vault balances were read in two `getMultipleAccounts` calls a few slots apart, so the prices differ
  by 0.1-0.25%.
- **Recommendation (house rule: deepest pool × Chainlink stable feed, checked by an independent pool):**
  - **Primary:** Raydium AMM v4 `58oQCh…` vault reserves × Ethereum USDC/USD. It is the deepest *constant-product*
    pool ($9.8M), so the `solana_vaults` history recipe (vault `postTokenBalances` after the last swap) is a valid price.
    It needs a small method generalisation: the code requires quote = USDC, and a v4 variant could subtract
    `need_take_pnl_*` at offsets 192/200 (immaterial today). The deepest pool overall is the Orca Whirlpool ($14.3M), but
    as a CLMM it needs a new `sqrt_price` method, live and historic (the post-swap sqrt price comes from the Traded event
    or a re-decode). That is more code for little gain.
  - **Check:** Meteora DLMM `5rCf1D…` through the **existing** `meteora_dlmm` kind, with no code change (x = WSOL,
    y = USDC passes `dlmmReservesOf`). An alternative check is Chainlink SOL/USD on Ethereum at a tolerance of at least
    2.5%.
  - PumpSwap `Gf7sX…` works with the existing `solana_vaults` code only if inverted pairs (base USDC) are allowed. It is
    the shallowest of the constant-product options, so not preferred.
  - New ref `solana:mainnet/So11111111111111111111111111111111111111112`. Its `valid_from` must be measured against the
    pool's history. Recent volume: v4 ~$2.8M/24h and DLMM ~$24M/24h (DexScreener, DEV-ONLY). Check that the 6-hour
    last-swap age rule holds at night.
  - The R6 fee lines in SOL/WSOL then use this ref. USDC-quoted PumpSwap fees use USDC/USD directly.

## (c) Burns: what `history` does, the cost of dropping it, and a backfill

**What `history` does** (`src/ingest/adapters/solana.ts` `supplyBurnDaily`, lines 211-260):
- On-chain days come from `burnsByDay(stored total_supply readings + one read now)`. A day is complete only when one
  reading is at or before its start and one at or after its end.
- `history` is fetched only while `windowStart < firstReadingMs`. It reads
  `api.llama.fi/summary/fees/pump?dataType=dailyHoldersRevenue` and keeps every DefiLlama day whose start is before the
  first reading. The day that contains the first reading is kept too, so the two series meet without a gap.
- Each point is labelled with DefiLlama's day. The writer stamps flow rows at day end, so a history row stamped D holds
  DefiLlama day D-1.
- On-chain days win. History days are DefiLlama USD with no `amount`. With `unit: tokens` they are converted to tokens
  at the day's chain price (USD / price) when the day has its 24 hours, otherwise skipped. The whole series is labelled
  `contract_state`, which mislabels the DefiLlama days.

**Prod (M, `raw/c/prod-buyback-hist-vs-chain.json`):**
- The first `total_supply` getTokenSupply reading was 2026-10-16T20:13:25Z.
- `flow_usd.buyback` history rows (`amount` null): **363 live rows stamped 2025-10-20..2026-10-17** (DefiLlama days
  2025-10-19..2026-10-16).
- On-chain rows: 49 stamped 2026-10-18..12-06 (covered days 10-17..12-05), with the 12-01 stamp missing.
- `flow_tokens.buyback` has `amount` null up to 11-09, so for tokens `amount` doesn't mark history. Use `fetched_at`
  instead: history rows have fetched_at ≤ 2026-10-17T13:05Z.

**If `history` is dropped and those 363 rows deleted** (report keys = covered day = stamp − 1;
`windowSum` needs every day in the window; computed in Python):

| | 12-01 gap repaired | 12-01 gap left |
|---|---|---|
| 91-day holder flow (covered days 2026-10-17 → end) first non-null | report day **2027-01-15** (stamp 2027-01-16) | **2027-03-01** |
| 182-day growth first non-null | report day **2027-04-16** | **2027-05-31** |

Today the report shows null annualized because of the gap. With history kept but the gap left, annualized also stays
null until 2027-03-01 and growth until 2027-05-31. So the gap fix matters either way. Setting the statement's
`history_start: 2026-10-17` (Phase 3 R4 opt-in, `growthOf`) makes growth say "not meaningful" instead of "needs 182
complete days".

**Burn traffic (M):**

| wallet / ATA | day | sigs | ok | sig pages (1000) |
|---|---|---|---|---|
| `99mRw3…` wallet | 2026-11-01 | 20,345 | 20,291 | 21 |
| `9jHrTC…` wallet | 2026-11-01 | 6,735 | 6,723 | 7 |
| `99mRw3…` wallet | 2026-06-01 | 22,218 | 22,117 | 23 |
| `9jHrTC…` wallet | 2026-06-01 | 4,926 | 4,902 | 5 |
| `99mRw3…` PUMP ATA `9WtcfpuiF6dVKroycsi3E1k7vYQP8XmT7RBjcptdcfjX` | 11-01 / 06-01 | 17,645 / 21,896 | 17,592 / 21,798 | 18 / 22 |
| `9jHrTC…` PUMP ATA `HxT8kiUKxJ7jdvWfDeRZQzQia4wyRCNN2iRBjMUzcimN` | 11-01 / 06-01 | 6,716 / 4,899 | 6,704 / 4,876 | 7 / 5 |
| `99mRw3…`, `9jHrTC…` | 2026-12-05 | 0 | 0 | 1 |
| `2ifjK…` wallet / ATA `7rGfGqbxRH5GaVW7q3FoELfJ2qYF4wqKRtgmKysD7Zuu` | 2026-12-05 | 3,916 / 1,538 | 3,867 / 1,489 | 4 / 2 |
| `78hoB…` wallet / ATA `78TsNCAkm7iZvsjN3Df1pevrkymCGbP8xeMsVrPHJK4Z` | 2026-12-05 | 77 / 55 | 76 / 54 | 1 / 1 |

- Tx mix (M, samples): in the old regime (11-01) about 50% of txs were burns (13 of 25 and 8 of 15), so about 12-13k
  burns a day, more than the onboarding note's ~9k. On 2026-03-01 a sample of 20 had 0 burns, only swaps and transfers.
- **Full on-chain burn total for 2026-12-05 (M, `burns-by-ata-2026-12-05.json`):** 86 burn txs, **163,599,154 PUMP**
  (`2ifjK…` 159,247,357 in 72 txs; `78hoB…` 4,351,797 in 14 txs). It took 1,569 calls in 551 s. Prod's supply-drop row
  for the same day is 166,841,928 (stamp 12-06), 1.9% higher, which fits a reading-to-reading spread of 00:48Z→00:48Z
  and any third-party burns.
- **RPC depth (M):** Alchemy serves signatures and transactions back to wallet creation: `99mRw3…`'s first tx is
  2025-11-11T19:17:48Z, and `G8Cc…`'s first tx (2025-07-11T10:53:48Z) is readable with getTransaction.

**Backfill cost:**
- There is no cheaper path to burn amounts. `getSignaturesForAddress` returns no amounts. Burn txs can't be told apart
  from swaps by their signatures. The mint's signature list also includes every `transferChecked`, because the mint is a
  read-only account there.
- Tx metadata has token-account pre/post balances but **not the mint supply**, and Solana has no past-slot read. So the
  total supply at past day boundaries can only be rebuilt as current supply + Σ burns since, which costs the same.
- The cheapest exact recipe is the burn wallets' PUMP ATAs (wallet sweeps and claims drop out): sig pages, then one
  getTransaction per successful sig.
- The range that would replace the deleted history is 2025-10-19..2026-10-16:
  - **2025-10-19..2026-04-27:** about 0 burns. The buyback wallets bought and parked PUMP in `G8Cc…`. A supply-drop
    backfill gives ≈0 a day, which is the truthful burn but not what DefiLlama's "bought" series shows.
  - **2026-04-28:** the 124.04B lump from `G8Cc…` (3 txs, cheap to read).
  - **2026-04-28..2026-10-16 (171 days):** about 24-27k successful ATA txs a day → **about 4.3M getTransaction + about
    4.6k signature pages**. That is ~5 days of nonstop calls at 10 req/s (~18 days at the 2.8 tx/s single-stream rate
    measured here), on the key prod shares.
  - Doing it per wallet instead of per ATA would cost ~10% more.
- **Recommendation:**
  - Do **not** backfill. Drop `history`, delete the 363 USD rows and the matching token rows (stamps ≤ 2026-10-17), and
    set `history_start: 2026-10-17`. Accept null annualized until 2027-01-15 (after repairing 11-30).
  - A backfill would buy at most 171 days at a cost of millions of calls. The 04-28 lump would also distort any
    91-day or 182-day window that contains it (~124B PUMP).
  - If Mike wants one cited history figure, the 04-28 lump plus a sample-validated daily average is cheap, but it is not
    a measured daily series.
  - Separately, retarget or retire `burn_wallet_a_pump` / `burn_wallet_b_pump` (dead wallets), for example to
    `2ifjK…` and `78hoB…`.

## (d) Prod: why `flow_usd.buyback` has no live row stamped 2026-12-01

- `flow_tokens.buyback` stamped 12-01 exists: id 35222, 196,472,953 PUMP, fetched 2026-12-01T00:47Z. The USD row is
  missing because covered day **2026-11-30 has 23 of 24 PUMP chain hours**. Hour **06:00Z** is absent (every other
  ref has it). `supply_burn_daily` needs all 24 hours, so it writes no USD row.
- Every pump fetch_run since then (778, 792 … 845) says "flow_usd.buyback: not in the series, skipped: 2026-11-30".
  Row 36373's detail says "no price (fewer than 24 chain hours …) for 2026-11-30".
- `total_supply` readings are continuous: 11-29 00:46, 11-30 00:48, 12-01 00:47, 12-02 00:47, 12-03 00:48. Daily drops
  were 172.9M, 197.3M, 172.0M and 150.8M.
- The levels job 1139521 (2026-11-30T07:15Z) reported `prices: written 16, missing 1, errors []`. It stored no reason.
- **Root cause (M, reproduced in `raw/c/pump-price-hour-2026-11-30T06.json`):**
  - Seeking from the first block at 07:00Z (slot 475669940), the PUMP quote vault
    `68Vdm7mQJ7RBxWioLVEUXbeTTpTtyiR1CL9vLRxmdr8t`'s newest 100 signatures include 47 failed ones.
  - The 8 newest *successful* txs, every ~50 s from age 12 s to 362 s, are all from program
    `Hutus9CXrCqhnR6qHnhuU6pfqWXbgo3fXbn56KXNV7A9`. They reference the vault but leave neither vault in
    `postTokenBalances`, so they are not swaps.
  - `MAX_PRIMARY_TX = 8` is spent before a real swap is reached, so the hour ends with `read_budget_spent`.
- **Does it self-heal? No.** The writer retries the missing hour on every nightly run (`chainHourPrices` → writer for
  the 7-day window), but the chain history is fixed, so the retry fails the same way. The run of 2026-12-07 is the last
  whose window still holds 11-30. From 2026-12-08 nothing asks for it again.
- PUMP's history has no other short day (M: only 11-30 = 23 hours, and today, which is still open).
- **Fix:**
  1. Code: count only txs that *write* the vault (or that hold both vaults in `postTokenBalances`) against the budget,
     or skip the non-swap program by its pattern, or raise `MAX_PRIMARY_TX` with signature-level filtering.
  2. Then `job run-now backfill-prices --from 2026-11-30 --to 2026-12-01 --refs solana:mainnet/pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn`,
     then `job run-now backfill pump --metrics flow_usd.buyback --backfill-days 8` (or more, once 12-08 has passed).
  3. Without the fix, the holder-flow annualized figure stays null until report day 2027-03-01 and growth until
     2027-05-31, with or without R6.

## Open questions

- Where does the protocol-kept 50% of pump.fun + PumpSwap fees go after the sweep (the counterpart of `2ifjK…`)? Is
  2 × SweepBuyback an acceptable revenue line? It is policy-derived and was 45.4% of the matching DefiLlama revenue over
  30 days.
- Can the Mayhem, app-fee and Terminal fee wallets (>25k sigs a day each) be read at a sweep destination instead of
  per tx?
- Should the 2026-04-28 124B stash burn be stored if a backfill is ever done? It would dominate any window.
- Is the SOL/USD primary on Raydium AMM v4 or the Orca Whirlpool (new CLMM method)? Does the v4 pool pass the 6-hour
  last-swap rule overnight?
