# On-chain and first-party prices (no CoinGecko): methods, checks, traps

Use when adding or changing a token's price in `prices.yaml`, building a price reader, or explaining a price gap.
Orion's rule: no live CoinGecko/DefiLlama read; CoinGecko only as a labelled dev-only reference in probes.

## Picking the method (per token ref, one primary + one check)
1. Chainlink `<token>/USD` feed (`latestRoundData`, 8 decimals) when its heartbeat is short (1 h) or the token is a tight stable.
2. Feeds with a 24 h heartbeat / 1-2% deviation (CRV, CVX, SKY) give a STEPPED hourly series: make the deepest pool primary
   and the feed the check (pool medians sit ~2x closer to the market).
3. Wrappers (cvxCRV/sdCRV/yCRV): Curve wrapper/CRV pool `price_oracle()` (EMA) x the CRV ref.
4. Pools quoted in WETH/another token: TWAP x that quote's feed (Aerodrome VVV/WETH x ETH/USD), or chained through
   another ref (DIEM/VVV x VVV). Chained refs are priced in dependency order in the same hour's read; a missing quote
   = no price, never a stale quote.
5. Off-chain: Hyperliquid spot candle, Lighter spot candle, PumpSwap vault reserves; each x Ethereum USDC/USD of the
   same hour (price chain 1 first each hour and hand its feed values to the other chains).
- The check must not be computed from the primary's own pool/feed. When the primary becomes the Chainlink feed, an old
  "price vs Chainlink" check turns circular: move it to a pool.
- A token with no second venue of real depth (sdCRV: ~$430 pool) gets a sanity bound in quote units, labelled
  `no_independent_check`; a same-venue check (HYPE perp vs spot) is labelled `same_venue`. Tell Mike both labels.
- `valid_from` = the first hour Orion needs (oldest flow row / oldest price_usd row to rebuild), not the method's
  birth: history on Solana costs ~8-15 requests per hour. But it can never be earlier than the first hour every
  contract the method reads exists: find the token's and each pool's creation block (binary-search `eth_getCode`
  non-empty between two blocks) before setting it. An asset's history start is not its pool's: after a token
  migration the priced address and its pools can be weeks younger than the asset's oldest rows, so every hour before
  creation is a `call_failed` re-read on every run, and those older price levels cannot be rebuilt (refused rows stop
  the release). Raise those to Mike as a decision (keep/delete/price the predecessor token) before the release; he has
  chosen delete (a clean chain-only history over CoinGecko residue), so list that option first.
- Never estimate a historical block as `head - days x blocks_per_day`: chains change block time (Base sped up), so the
  estimate lands at the wrong date. Read the block's timestamp, or use the stored `hour_blocks` row.
- Measure archive reach before promising a history horizon: one multicall per chain at the horizon's first hour
  reading every primary, check and feed (non-zero answers).

## Pricing a long tail of fee tokens (hundreds of tokens per day, e.g. DEX pool fees)
- Anchors = a reviewed list of token ADDRESSES per chain with a Chainlink USD feed (stables, ETH, BTC), never symbol matches: a chain can carry several "USDC"s with real liquidity and a spoof "LINK" deeper than the real one.
- Everything else: spot of the token's deepest pool against an already-priced token with a priced-side floor (~$10k; up to 3 hops), then the token's own pool against its priced side as fallback, then unpriced (reported as coverage). Measured: 99.99% coverage, chain-day totals within ~0.5% of a dev-only reference; a $250k floor drops coverage to ~89%.
- Don't use Chainlink tokenized-stock feeds as anchors: they go 48+ h stale over weekends/holidays and sit several % off the on-chain market.
- A chain with no Chainlink feeds needs a cross-chain anchor (another chain's feed for the same asset): Mike's decision, label it.
- Solidly-style pools: `stable()` can revert; derive the curve from the factory that created the pool, or stable pools price tens of % off.
- Boundary state for a UTC day: a call at block N returns state AFTER N, so read day D's accumulators at B(D)-1 and B(D+1)-1, where B = first block at or after 00:00Z.
- Coverage in live code can't divide by a dev-only reference: value the still-unpriced fees with the same graph run with no floor and more hops (coverage denominator only, never stored), and list what no path reaches with token amounts.
- A stale anchor feed (older than its heartbeat + margin) is dropped for the day, not reused: the graph re-prices that token through the remaining anchors (USDC via a deep WETH/USDC pool), so value stays bounded; warn when it happens.
- Probe each new chain once before pinning a chain row: `eth_chainId`, mean block time over ~200k blocks, and the provider's `eth_getLogs` span limit (Alchemy caps some chains, e.g. Ink, at 10,000 blocks; others accept 1M+). A log reader must also halve its range on a provider range/too-many-results error.

## Check outcomes never open anomalies
A level `cross_checks` mismatch opens a `cross_check_mismatch` anomaly, which starts a paid triage run on prod. So hourly
price checks are stored on the `prices` row (`check_gap_pct`) and alerted as `ORION WATCH <env> price ...` lines; keep
level price cross-checks only where the asset already had one, and make "no reading" (e.g. zero liquidity) a skip,
not a source failure (which would build a failure streak).

## Explaining posted ORION WATCH lines (Mike: "why are these watch logs happening?")
1. The lines are NOT in the daemon `logs` verb (it caps at `logs 2000` and only has job start/done lines). They are in
   `ssh orion-<env> jobs` JSON: `levels` jobs' `result.prices.breaches` (price lines), `result.fired` / `result.cleared`
   (metric `watch` lines). Dump `jobs` to a scratch file and list the jobs that have breaches/fired/cleared, newest first;
   "the last N" are usually one levels run's batch (one hour, several assets).
2. Sign: `check_gap_pct = (check - primary) / primary`. Read each ref's primary/check `kind` in `prices.yaml` (main).
3. Pull the hour's market move from Coinbase hourly candles
   (`https://api.exchange.coinbase.com/products/<SYM>-USD/candles?granularity=3600&start=..&end=..`, rows
   `[t, low, high, open, close, vol]`); Binance's API returns 451 from this host.
4. Most breaches are a timing mismatch in a fast hour, not bad data: an hourly AVERAGE (TWAP) vs an end-of-hour value
   (Chainlink latest, v3 spot, or a TWAP ratio x the end-of-hour ETH/USD feed). In a selloff the average sits above the
   close, so the gap sign is predictable: TWAP check vs end-value primary -> positive (CAKE); spot check vs TWAP primary
   -> negative (AERO); VVV (VVV/WETH TWAP x end ETH/USD) -> positive when ETH drops; DIEM is chained through VVV and just
   echoes VVV's gap. Confirm every sign matches the move and gap size tracks the hour's range, and that the next levels
   runs show `breaches: []` with `missing: 0`. Report per asset, then the structural point.
5. Noise remedies to offer (staging first, Mike decides): `consecutive: 2` on the check (config only; yCRV/cvxCRV
   already use it) — recommend this first; or time-align a mixed-timing primary (average the USD feed over the same hour;
   code change that moves price values).

## Hour semantics
Row `ts = H` prices [H, H+1h) and is read at B(H+1h) = first block at or after H+1h; v2 TWAP between B(H) and B(H+1h).
Pass one block-read cache across consecutive hours (B(H+1h) of hour h = B(H) of hour h+1), so a v2 chain costs N+1
multicalls for N hours, not 2N. Search each hour's block from the previous hour's block with a first-guess step
(Base: 2 s blocks before block 53,556,128, 0.2 s after; a nominal-rate search costs ~21 getBlock per hour).

## Venue facts and traps (re-verify with one probe before relying on them)
- **Uniswap v3 `observe([3600,0])`** returns 8 words: offsets 64/160, len 2, tickCumulatives at words 3-4 (int56,
  two's complement as uint256). Mean tick -> 1.0001^tick, mind token0/token1 side and decimals. Low-cardinality pools
  revert on 1 h observe at some hours.
- **Uniswap v4** has no oracle: read `getSlot0(poolId)` / `getLiquidity(poolId)` via StateView
  (Ethereum 0x7fFE42C4a5DEeA5b0feC41C94C136Cf115597227); skip the check when in-range liquidity is 0 (a zero-liquidity
  pool shows a stale price ~99% off).
- **Lighter** `/api/v1/candles?market_id=&resolution=1h&start_timestamp=<ms>&end_timestamp=<ms>&count_back=N` ->
  `{c:[{t,o,h,l,c,v,...}]}`; `t` is the candle START and the newest candle is the still-open hour: price closed candles
  only (t + 1h <= now). `/candlesticks` is 403. Live mid from `/api/v1/orderBookOrders` (price strings, best ask/bid).
- **Hyperliquid** `candleSnapshot` serves only the newest ~5,000 hourly candles (rolling): write any history you need
  before it falls out of the window.
- **PumpSwap**: price = USDC vault / PUMP vault. The PUMP mint and vault are **Token-2022** (programId TokenzQd...).
  Past hours: slot at the hour (slots ~0.215 s), a signature from that block as the `before` cursor of
  `getSignaturesForAddress` on the quote vault, `getTransaction(..., {maxSupportedTransactionVersion: 1})`, reserves from
  the first swap's `postTokenBalances` (accountIndex resolves over accountKeys + loadedAddresses). Read only our own
  Solana RPC, never a pump.fun endpoint (its terms bar automated access).
- **Meteora DLMM** LbPair (904 bytes): active_id i32 @76, bin_step u16 @80, token_x_mint @88, token_y_mint @120,
  reserve_x @152, reserve_y @184. The pair OWNS spam token accounts (a second USDC account), so take reserves from the
  LbPair's reserve keys, never "owner == pair". Live price = active-bin price (1 + bin_step/1e4)^active_id x
  10^(dec_x - dec_y), NOT the reserve ratio; history = a swap's execution price from the reserve deltas.
- Any check priced from ONE swap's execution (Meteora history, last-trade checks) needs a minimum notional: dust
  swaps (a few raw USDC units) round to absurd prices and give check gaps of 10^5 %, i.e. false WATCH breaches. Skip
  to the previous qualifying swap, or no reading when none is in the window.
- Finding a Solana pool address: `getProgramAccounts` with memcmp on the mint is refused by the provider (scan limit);
  look the address up once from a pool directory as a dev-only reference, then verify owner program, mints and bin
  step on chain.
- Decimals and quote-token addresses an implementer "knows" must be read on chain (decimals(), symbol()) before review.

## Proving a price swap on the prod copy (before the release)
1. Copy `prices.yaml` into BOTH proof homes from each side's own config source (see `subagent-execution.md`).
2. Old and new homes share ONE schema: save the old release's baseline reports (D, D-91, default day) BEFORE writing
   any chain price, and diff old vs new at that point too; it isolates the method change (per-transfer vs hourly view)
   from the price-source change. Expect zero numeric diffs there.
3. Smoke one day for all refs first, then size the full rebuild from its per-chain call counts; plan estimates were
   ~3x low (BNB/Base block search dominates). Run the full rebuild with a stop time clear of prod's nightly (shared
   RPC key); a driver that calls `writeChainPrices` in 10-min budgets resumes for free (stored hours are skipped).
   Per-run `missing` lists repeat across resumed runs: count from the DB, not by summing them.
4. Read the result from the DB: per ref rows, check-gap median/p99/max, over-tolerance counts, and chain vs CoinGecko
   (dev-only reference) by month. A month where CoinGecko diverges while both independent chain sources agree is a
   CoinGecko fact to report, not a reader bug (confirm `hour_blocks.block_ts` is on the hour first). A ref with few
   rows -> check contract creation (valid_from rule above); a giant max gap -> look at the check's `detail` for dust.
5. Dry runs for every asset (compare-usd, reprice, rebuild-price-levels, purge-prices), then `pg_dump -n <schema>`
   before any `--yes`, so the apply can be redone after fixes. Report per-metric old->new sums, refused, skipped by
   reason, remaps, derived recomputes and inactive CoinGecko rows.
6. Apply in release order on the copy: reprice `--yes` x13, reprice dry run again (must be 0 repriced/recomputed),
   rebuild-price-levels `--yes`, purge-prices dry + `--yes`, market_data purge per price metric. Then assert from the
   DB: 0 `coingecko` prices rows, 0 `coingecko:*` tokens, and only the still-in-scope market_data metrics left
   (`circulating_supply`); read each purge's `withoutReplacement` list, not just its exit code.
7. New-dist reports at D, D-91 and default day vs the step-2 old baseline; plus the OLD release's default-day reports
   on the purged data vs the new ones (rollback check, expect 0 diffs).
8. After a fix commit: build a fresh `.worktrees/proof-<sha>`, `drop schema` + `pg_restore` the dump, delete and
   re-write only the price rows whose method changed (e.g. the PUMP check), rerun 5-7, and diff the reports against the
   first run (0 diffs means the fix moved nothing else). A method that now reads more per hour (a check scanning past
   dust swaps) is several times slower; don't wrap the writer in a short `timeout`.
9. Release-gate allowlist from the proof: bound each moved path at max(2x the proof's move, a class floor). The
   proof is two days; the release compares each env's own days, so fitted-only bounds fail closed. Floors: single-
   instant price-derived fields (price, mcap, fdv, per-token, yields) = 2x the token's 90-day p99 hourly
   |chain/CoinGecko-1| (measure on the copy before the purge; ~3-5% for volatile tokens, 10% where no pair exists);
   summed USD flows 2%; growth/PEG by abs/rel floors. Cover every USD-derived path of a class, moved or not; non-USD
   fields get no entry. Tell Mike the floors explicitly: they are wider than the table he signed.
10. Sign-off table for Mike, per asset at D: price, revenue, holder flow, yield, net yield, growth, PEG as % change vs
   the old release, then D-91 flows. Explain any large growth/PEG move from the two window sums (prior vs current
   quarter, old vs new): they are ratios of small numbers, and a sign flip is usually a few-% shift in the prior window.

## Re-pricing stored history (release side)
Adding chain prices does not change stored `value`: re-value in place from the chain-only view (`data reprice`), with an
export first, derived rows (e.g. VVV usage_index) recomputed over every repriced day (not only days whose value changed
in this run: an interrupted run otherwise leaves derived rows stale for good), a non-zero exit when rows are refused, and
the CoinGecko token refs remapped to address refs before pricing. Tell DefiLlama-era rows apart by the adapter's own rule
(PUMP: days before the first stored supply reading), and skip them with a reason rather than refusing them.

Purging the replaced CoinGecko price levels (`data purge --source-type market_data`) must refuse while any targeted row
has no rebuilt row at its `observed_at`, except rows before the ref's `valid_from` (unrebuildable by definition: deleted,
listed as `withoutReplacement`, only on Mike's decision); without that rule the purge silently deletes price history the
rebuild refused. The release block states the expected `beforeValidFrom`/`withoutReplacement` counts per asset (any other
= stop) and pre-checks rejected market_data price rows via `sql-ro` (expected 0): the purge sees rejected rows but the
rebuild reads only active ones, so one rejected row stops the purge with nothing the rebuild can fix.
