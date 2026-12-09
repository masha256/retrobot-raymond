# On-chain revenue scans (pool_scan class: multi-chain DEX fees, incentives, on-chain pricing)

Depth for a release that replaces a third-party revenue series with Orion's own multi-chain read (AERO's
`pool_scan` was the first; HYPE/PUMP/CRV follow the same shape). Read before scoping or planning such a release.

## Scoping
- Measure chains before pinning any value: a throwaway `.probe/*.mts` inside the release worktree (viem and tsx
  resolve only from that worktree's `node_modules`, not from `$TMPDIR`), reading the key from `orion/.env`, piping
  output through `sed -E 's#/v2/[A-Za-z0-9_-]+#/v2/***#g'`, and `rm -rf .probe` after. Per chain record
  `eth_chainId`, mean block time over ~200k blocks, and the widest `eth_getLogs` span the provider accepts
  (probe 10k/50k/100k/500k/1M blocks). The Alchemy key works across chains by swapping the subdomain
  (`opt-`, `arb-`, `ink-`, `robinhood-`, `arc-`, `elysium-mainnet`); Ink caps getLogs at 10,000 blocks.
- Never trust a protocol's GitHub deployment files for the chain list: read the protocol's own registry on chain
  (Aero: Base root Voter `chains()`), which found a chain the repo files lacked. Cross-check each sub-agent's
  headline finding with one read of your own before it goes into a spec.
- Reconcile scoping sums against the stored prod rows (pulled read-only) before trusting a sub-agent's DEV-REF
  comparison; a DefiLlama row stamped D covers UTC day D-1.
- Before designing a `balance_delta` read of a fee account (especially on Solana), probe it in two calls first:
  the time span of its last 1000 signatures (`getSignaturesForAddress` limit 1000) and its balance. If the span is
  seconds and the balance is small next to the daily fee flow, the account is swept continuously. Its balance change
  then means nothing, and a per-tx scan is infeasible (millions of txs/day). Measure at the sweep destination or at
  a program-state counter instead, and correct the phase spec's method in the first select. pump.fun's bonding-curve
  fee recipients are this shape (10-100 tx/s each, 3-6 SOL held).
- Solana fee measurement points that worked (look for these before any per-tx scan):
  - A program-state lifetime counter on the account the fee is swept FROM: Σ(`total_claimed` + lamports) over
    pump's 8 BuybackVault PDAs (`Global.buyback_fee_recipients`, owner fee program `pfeeU…`) is monotonic, so its
    daily delta is the buyback half exactly; full fee = delta x 10000 / `buyback_basis_points` read from Global in the
    same `getMultipleAccounts`. One call gives a run-time-to-run-time delta only. A PAST UTC day is not cheap: the
    counter has no history, so the day = Σ sweep amounts in [B(d), B(d+1)) (scan the sweeper's ~2.3k txs) + Δ vault
    lamports at the boundaries (each vault's last pre-boundary tx). Budget ~2.4k calls/day unless a boundary counter
    is stored each night. A sweep-based day assumes one sweeper: verify it every run by reading the vaults twice
    (context slots s0, s1) and requiring Σ sweeper sweeps in (s0, s1] = Σ Δtotal_claimed, failing the read otherwise.
  - A single low-traffic claimer wallet whose claim instruction emits per-recipient/per-mint events: scan its
    signatures and sum the events (~700 tx/day for PumpSwap). Undocumented event layouts need a decode test and an
    alarm on layout change.
  - A once-a-day sweep: if a busy fee wallet set is drained by ONE tx at a fixed time (pump Mayhem: `SweepFees` at
    exactly 00:00:00Z = the previous UTC day's fees), read that tx. Proving it is the ONLY sweep needs every tx of
    the signer in [B(d+1), B(d+1)+60 s); a busy signer (an AI trading agent, ~1k tx/min) makes that ~1k
    `getTransaction`/day, fetched 4 in flight, not the ~5 calls of reading one tx. Missing, duplicate or off-time
    sweeps fail the day, never write zero (say in the error that a skipped slot at 00:00:00 can cause "late").
    Fetch every tx of the window during scoping, not just the first: the same signer may send a second sweep of
    another mint (pump Mayhem's daily USDC SweepFees, ~1% of the SOL leg) that a lamport-only view calls a no-op.
    Classify a sweep as value-moving on lamports AND token balances (one test per classifier branch), count each
    mint's sweep, and check the destination's inflow = swept drop − its tx fee.
    Measure the amount as the drop of the swept accounts (+ their WSOL ATAs, WSOL counted once), not the
    destination's inflow: the two differ by the signer's tx fee, and the destination may be a trading wallet.
  - Balances + sweeps: a wallet swept at irregular times (some days not at all) = Δbalance at the two boundaries +
    Δ of any wallet it tops up (cashback) + Σ sweeps out (~20 calls). Before fixing the formula, enumerate EVERY
    outflow kind of the wallet on 2-3 days with a balance drill (all its signatures, postBalance at a 96-point grid,
    bisect any segment off the median per-tx inflow down to the single tx, keep every |Δ| > 0.1 SOL tx; check gross
    inflow ≈ median x n): an outflow kind the formula doesn't add back reads as lost fees, and a negative day or a
    steady gap vs DefiLlama is that signature (pump Terminal swapped SOL to USDC hourly and forwarded it). Also read
    the third party's adapter source (DefiLlama `fees/<protocol>/index.ts` on GitHub) for its exact definition before
    calling a gap theirs or ours.
  - Swap→forward leg: value it as Δ(the fee wallet's token ATA) + Σ forwards to the known destinations, found
    cheaply by intersecting the ATA's signature list with each destination's (getTransaction only on the hits); a
    guard residual (ΔATA − swap proceeds + forwards ≥ 0 and ≤ a cap) catches unlisted outflows larger than the
    direct fees only. A swap before B(d+1) whose forward lands after it must join day d's guard set: also list
    [B(d+1), B(d+1)+120 s] (needs that window finalized, so runs before ~00:03Z can't read yesterday). A guard throw
    aborts the whole run and no day is written, so a guard that misfires on genuine data stalls the line. Any flow from the sweep destinations
    (treasury, buyback) back INTO the measured wallets is a top-up/refund, not a fee, whoever signs it: subtract
    it, warn, list it in the row slice, and don't fail (top-ups recur and failing stalls the line). Top-ups from
    wallets you don't scan stay invisible; state that limit in the row detail.
  - A swap-and-forward wallet: when the fee wallet swaps to USDC and forwards it, scan the low-traffic destination
    and keep only inflows SIGNED BY the fee wallet; the destination also receives treasury top-ups and pays out
    rewards, which an unfiltered inflow sum would count.
  - Decode program accounts with the protocol's public IDL (all bytes consumed = layout right); a naive offset decode
    misses fields (it missed the buyback vaults and split bps).
  - `getTransaction` needs `maxSupportedTransactionVersion: 1` on current Solana traffic; `0` fails with -32015 on v1
    txs. `getTokenAccountsByOwner` on a fee vault returns thousands of airdrop/quote-token accounts: filter by `mint`.
- Scope EVERY child of the third-party breakdown (e.g. DefiLlama's parent `totalDataChartBreakdown`) for a drain
  point before the first revenue-scope select: tracing each busy wallet's outflows to its destination is cheap
  (~1-2k calls per child), and asking scope on a partial picture forces a later amendment select. Recommend adding
  every child that has an exact drain-point read, each as its own line, even an expensive one (~4k calls/day):
  Mike picks measured coverage over RPC cost, and a line he doubts (fees to an agent's wallet) stays droppable by
  config.
- When on-chain coverage is partial vs the third-party figure, put the WHY and the alternatives in the coverage
  select itself, because Mike asks for them next: DefiLlama reads a third-party indexer (Dune decoded tables), Solana
  RPC has no past balances so busy wallets mean one `getTransaction` per tx (an app-fee wallet ran ~1.1M tx/day).
  Price these options for the uncovered slices: (a) one accurate TOTAL "other fees" line read where the busy fee
  wallets converge downstream (inflows by counterparty, non-fee money excluded, minus the lines already measured);
  (b) a sampled ratio estimate (random full `getBlock`s, line share / sampled measured line x the exact measured
  line, CI by block bootstrap, validated on a line measured exactly), labelled estimated. Validate before offering
  it: a heavy-tailed line (few large trades) fails because one block can hold most of the sample (pump Mayhem came
  out 4.5x high, app fee 2.5x low), and +-10% on a diffuse line needed ~1,800 blocks/day, about an exact scan's
  cost, so sampling rarely beats per-line exact reads; (c) `not_measured` (as a revenue LINE it blanks the revenue
  total and every ratio on it, so offer it as a coverage note on the measured total instead, unless Mike wants the
  blank);
  (d) an own event-stream indexer (forward-only, new infra, own ticket). Volume x fee rate alone does not work when
  each slice is charged on a different volume (app users, special coin modes, other quote mints).
- Count the rows a release will purge by their locator, not by `source_type`. An adapter that fills old days from a
  third-party `history` param stamps those rows with its own rung (e.g. `contract_state`), so a
  `source_type = third_party` count misses them. Split the rows on `locator.params.history` plus the first on-chain
  reading's date, and state the window/growth loss of deleting them as a priced option (delete and label the short
  window, or backfill on chain).
- Check every wallet the asset YAML monitors is still live (last signature date) during scoping: protocols move
  buyback/burn wallets and fee recipients without notice, and a monitor on a dead wallet reads a flat level forever.
  Retarget them in the same release.
- Cross-check the holder line against the measured revenue split before the proof (e.g. burned USD vs the sum of the
  measured buyback halves): a material gap means an unmeasured funding source or a different split; report it as an
  open item, never tune to it.
- Before scoping, re-read the ticket's checklist against the asset YAML: items an earlier release already shipped
  (a cited unlock schedule, a replaced price check) are dropped from the design and named as done in the first reply.
- In the prod pull, gap-check every live daily series of the asset (consecutive dates per metric) and read its
  `report yield` for null figures: one missing day in the window nulls that line's `annualized` on prod. Report it
  as a live defect with its reproduced cause, whether it self-heals (revision window), and a select: separate bug
  ticket shipped ahead vs folded into the release. Mike folds the fix in when the release touches the same code.
- Solana historic price reads give up after a fixed tx budget: a non-swap program touching the quote vault
  (e.g. `Hutus9…`) can fill the budget and drop the hour every night, and the nightly retry fails identically.
  A tx can't be classed as a swap without fetching it, so the fix is a larger budget (`MAX_PRIMARY_TX` 8 -> 32),
  still bounded by the 6 h staleness and signature-page caps, plus a refill of the lost hour at rollout.
- A new SOL (or other base) price ref on a constant-product pool whose base is the token and quote is USDC fits
  the existing `solana_vaults` method unchanged (it only requires quote = USDC); a CLMM (Orca/Raydium CLMM) needs
  a new sqrt-price method. Chainlink SOL/USD on Ethereum is a ~2% deviation feed: a check, not an hourly primary.

## Method rules (protocol-agnostic)
- Day boundaries: `s` = first block >= D 00:00Z, `e` = first block >= D+1 00:00Z, found by timestamp search;
  read state at `s-1` and `e-1` (a call at block N returns the state after N).
- Solana day boundaries are SLOTS: B(D) = the exactly-first produced block with blockTime >= D 00:00Z (step back
  until the previous produced block is earlier; a bisection stopped ~10 slots late moved real wallet balances), plus
  that block's first signature. Page `getSignaturesForAddress` with `before = B(D+1).signature` and keep rows with
  `slot >= B(D).slot` (and `slot < B(D+1).slot` as a guard, with its own test); never rely on `until` with a
  signature that isn't the address's own. Re-query a slot answering -32009 once before treating it as skipped: a
  transient reply on the true boundary block moves B(D) a block late, and two runs computing the same boundary then
  drop or double one block's txs. A past balance = the account's postBalance in its last successful tx before the
  boundary block, re-checking `meta.err` and the slot on the fetched tx, not only the signature row.
- The shared reader's `getTransaction` result is an unchecked cast: every decoder validates the fields it reads
  (pre/postBalances length vs static + loaded account keys, base64 length, discriminator) and throws by name. For a
  sweep-based line also check each vault's decoded `authority` equals the configured sweeper, and throw when a
  sweeper tx drains a configured vault without emitting its event (an `emit_cpi` move would otherwise undercount
  history silently).
- Read each factory's own tape/accumulator getter; never assume one address per protocol (Arc Lite used
  different tapes). Pools absent at `s-1` start at 0. Pools not registered with the tape record nothing: count and
  list them, and treat a gauge on one as drift.
- A cumulative fee counter gives gross; the allocator/voter share usually needs a log scan (pending delta +
  collected events): a state-only estimate from reward-per-vote indices blew up near zero voting supply.
- Incentive streams: allocator-earned = rate x (overlap with the day - zero-allocation seconds), from contract
  state; class them by creator address from a reviewed list. Mirror the contract's lazy weekly checkpoint backfill
  (read `supplyAt(w-1)` for each week boundary skipped since the last checkpoint): lock ends are week-aligned, so a
  pool's last allocation expiring at a boundary otherwise reads as > 24 h of zero allocation until someone
  checkpoints, and a legitimate state fails the run.
- Read the allocator's pending fees on the pool side (CL `gaugeFees()`, V2 `pendingFees(gauge)`), not the gauge's
  own getter, which returns 0 while the gauge is unactivated or capped.
- Pricing with no CoinGecko/DefiLlama: reviewed anchor token ADDRESSES -> Chainlink USD feeds (description()
  checked on chain), then a deepest-pool graph with a priced-side depth floor and a hop cap, then the token's own
  pool, then unpriced. Never match anchors by symbol (Base has several "USDC"s and a spoof LINK). Never use
  tokenized-stock feeds as anchors (stale over weekends/holidays). Take the stable/volatile curve from the creating
  factory (`stable()` reverts on stable pools). A chain with no feeds can anchor on another chain's feed read at
  the matching timestamp, with Mike's sign-off.
- A live coverage percentage cannot divide by a DEV-REF value: value the still-unpriced fees with a floorless graph
  (coverage only, never stored).
- Enforce "no tokenized-stock anchors" in the adapter's `validateParams` (anchor feed `description()` must be on a
  fixed crypto/stable allowlist): the pricing code trusts whatever anchors config lists.
- A null read (revert or decode failure) of anything a number depends on must fail the chain-day, never default:
  a null `s-1` accumulator read as "absent" puts a pool's lifetime fees into one day, a null registration read
  silently drops the pool, a null pending reads as 0. The only legitimate null is a pool created during the day
  (no code at `s-1`), and that needs a successful `s-1` pool-count read to prove it. Treat negative per-pool deltas
  (gross or allocator) as failures too: counters are monotonic and a negative allocator means missed logs.
- Read pools from each factory's LIVE tape getter at `e-1` and only compare it with config (drift warn): reading the
  config tape after a migration gives stale or zero gross with only a warning.
- Prove every configured contract exists at each chain's backfill start: `eth_getCode` at the first day's `s-1` for
  every address, binary-searching the deploy block of any that is empty. A chain that joined later needs a per-chain
  start date (chain-days before it not read, counted 0, marked not live); the planner takes the oldest missing day
  first, so one pre-deploy chain-day fails the backfill and every nightly forever.
- Registration lags pool creation: a gauged pool can be unregistered on the tape for its first day(s), so its tape
  gross is 0 while its gauge accrues fees and the allocator <= gross gate trips. Count a gauged-unregistered pool's
  allocator accrual as its gross (LP share 0, reported per chain); ungauged unregistered pools stay excluded.
- Key collected-fee events by the event's indexed gauge (+ token), not the emitting contract, so a rewards manager
  serving two gauges can't double count.
- Live-check, before the prod-copy proof, the first backfill day, each chain's first live day and a recent day
  (adapters on the real config with `since` = that day, via a `.probe/*.mts`): a one-recent-day golden hid both the
  pre-deploy and the registration-lag failure.

## Orion code pitfalls (where a new adapter family plugs in)
- The series writer used to stamp every adapter row `api` and treat other origins as foreign: a `pool_scan`
  (origin `onchain`) series must take its origin from provenance, or it conflicts with its own rows and stalls.
- Build any per-chain RPC on `priceRpcFactory ?? rpcFactory`: levels/refresh wrap `rpcFactory` to record the fetch
  block, so another chain's `latestBlock()` would become the asset's stored `block_number`.
- A new anomaly kind needs a migration (the `anomalies_kind_check` constraint): route adapter warnings through the
  existing advisory `cross_check_mismatch` with a namespaced dedupe key.
- Existing check types (`sum`, `coverage`, `two_path`) compare window sums with a symmetric tolerance: a one-sided
  bound (allocator <= gross) or a per-chain coverage floor goes in the adapter (fail the run / warn).
- Income statement schema: `scope` is `complete | protocol_share_only | partial`; below-line `to` is `holders |
  protocol`; `started` zero-fill and short-window annualizing apply to revenue lines only (cost/holder lines inherit
  through `of`). A series with no 91-day history needs revenue lines with `started`, CRV's two-revenue-line shape
  (each passed on whole with `of`) so unreconciled is exactly 0, and the statement-level `history_start` key (window
  label "N of 91 days" + growth null until the prior window starts on or after it). Never key a statement-wide guard
  on line-level `started`: HYPE and LIT each carry one young `started` line inside a full history, so such a guard
  nulls their published growth and PEG. A recycled-subsidy line that is shown but not holder flow is a below-line
  line with `in_holder_flow: false` (needs a `note`). Check every enum against `src/config/incomeStatement.ts`
  before writing it into a spec. Holders lines take no `started`: a holder series shorter than the window (e.g.
  after purging third-party-filled history) renders holder flow, payout ratio and the protocol remainder NULL until a
  full window exists, not "short-labelled"; say that in the spec and put it to Mike as a priced option (accept the
  blank, keep the old rows until the window fills, or add holder `started`). Revenue lines have no `note` field and
  there is no statement-level note, so a coverage note can only ride in a line's `label` (JSON report only; the text
  report prints line ids).
- Adapters run once per metric with no RPC cache: memoize a multi-metric scan per run context (a WeakMap on the
  SourceContext). The series writer throws on an empty series, so return at least one day every run.
- Run warnings are deduped per metric request, not per run: emit scan-level warnings (drift, coverage, dropped
  anchors) from ONE metric of the set (the monitor-only gross metric), or each posts once per metric.
- Give a history-limited adapter a `since` date param and set it on every metric: routine runs scan the oldest
  missing days first, and days before the contracts existed fail every nightly.
- Retiring the old metric key (new keys for the new series) lets one `data purge <asset> --metric <old> --yes`
  remove every source type of it (third_party and derived corrections) plus its cursor; keeping the key needs a
  two-step purge before any backfill.
- `createHttpTransport` spaces requests to one host 250 ms apart (`defaultSpacingMs`), which caps any RPC reader at
  ~4 req/s whatever its own limiter allows (a ~7k-call nightly takes ~30 min). Give the RPC host its own
  `hostSpacingMs` in `src/ingest/deps.ts`, built from the env var's host only, never logging the URL. The transport
  also retries 429s itself inside the reader's backoff; that stacking is bounded and acceptable on the failure path.
- `CHAINS.maxLogRange` (Base 2,000) is tuned for transfer scans; a once-a-day scan should carry its own per-chain
  `log_range` from the measured provider span (1M on Alchemy except Ink 10k), or Base costs ~216 getLogs/day.
  Don't change the CHAINS row itself: transfer_flow assets would move.
- Test fixtures: trim them from the scoping `raw/` day files, mark any invented datum `"synthetic": true`, and have
  the reviewer diff fixture pools against the raw files by script, so expected values aren't circular.
- Scoping probes usually save tx SUMMARIES, not full `getTransaction` JSON: the controller re-fetches the full txs
  (and boundary txs at the exact first block) into `tests/fixtures/<asset>/` before Task 1, recomputes each line's
  day total from them to the lamport against the scoping figure, and writes a README with each file's source and
  expected value. Grep the fixture tree for key patterns before the implementer commits it. The fixtures hold a
  SAMPLE of a day's txs, so a full-day scoping figure can't be a unit-test sum: tests sum the fixture txs against
  hand sums of their events, and the full-day figure goes in the README and the adapter's doc comment as the
  acceptance target checked live. Fix any brief that asks for a full-day sum from fixtures before dispatch.
- Backfill jobs: `job run-now backfill <a> --metric <k>` (repeatable) `--backfill-days N` (<= 400, one attempt, kept
  clear of the nightly). For a long multi-chain history, cap days scanned per run in the adapter (oldest missing
  first, from the stored days) and loop the job, so a lost lease costs one chunk.
- Fee recipient/vault lists are read from the program's global accounts every run and compared with the named
  addresses in config; a difference fails the read by name (pump rotated its recipients mid-year). Each scanned
  destination also gets a `valid_from` instant: days before it are not written, never zero.
- One revenue source paid in two tokens (SOL + USDC claims) becomes one metric per token, each row carrying a single
  `token`/`amount`: `data reprice` recomputes value = amount x new price, so a mixed row would drop the other token.
  USDC series are `usdNative` (par), as Lighter's. Each metric scans the account ITS token lands in (the claimer's
  WSOL ATA vs its USDC ATA), never one shared account: count both accounts' signatures per day first; the USDC ATA
  carried ~2x the WSOL ATA's txs, i.e. USDC-only claims a WSOL-ATA scan never sees. Check each scan account's first
  signature for its `valid_from`. A high-frequency claim/sweep line (hundreds/day) fails a day with no event of its
  mint rather than writing 0. Exception: a line whose second-token part is a derived leg of the same fee (a swap's
  USDC proceeds) and whose source type `data reprice` skips (`contract_state`) can stay one metric with amount =
  value / P_base (a base-token equivalent, so `flow_usd_chain_v`'s amount x mean price keeps the leg); say so in
  the YAML comment and keep the real base amount in the row detail.
- Re-cost the nightly from the built adapters, not the spec: per-line estimates grow once exactness checks land
  (pump went 5.5k -> ~13.7k calls, ~30 min at 8/s). Put the measured total in the gate report and stage soak.
- For RPC-bound day reads, plan days as pool.ts does: (closed days in the window that `ctx.storedFlowDays(metric)`
  does not hold) ∪ {yesterday}, oldest first, capped by a `max_scan_days` param (default 3) that never drops
  yesterday. Finalized chain data doesn't change, so don't re-read the whole revision window (it triples the
  nightly), but always re-read yesterday: `writeApiFlow` throws on an empty series, so a planner that skips every
  stored day fails a same-day rerun as a source failure (failure streak). The cap matters because a first run with no
  cursor gets `ctx.backfillDays` = 90 by default. An explicit `--backfill-days` run lifts the cap to its window (a
  SourceContext flag set only when the operator passed the option), but adapters return their whole series at the end
  and nothing is written before that, so one long job (5-7 h for a ~50-day app-fee or curve line) that is killed or
  hits one bad day stores nothing, and it blocks the daemon's single worker meanwhile. Queue each line in growing
  windows (`--backfill-days` 7, 14, 21, … to the line's span, each waited for): stored days are skipped, so each job
  reads ~7 new days + yesterday (≲1.5 h), progress survives per step, and hourly levels run between steps. Refuse to
  queue while a backfill of the asset is already queued/running. Redoing a stored day = purge, then backfill. Export
  the planner once and reuse it in every adapter of the family.
- An adapter valued at a chain price that config doesn't otherwise reference (e.g. SOL for SOL-paid fees) takes an
  explicit `price_ref` param, and `entriesFor`/`chainPricedSources` must count it: the asset hash covers only the
  prices.yaml entries `entriesFor` finds, so an implicit ref leaves a price-method change invisible to the hash.
- `data purge` refuses a metric that is still configured: the per-env order is deploy, export+purge the old key,
  backfill, verify one active row per metric per day.
- `data purge` selects by metric + `--source-type` only and refuses a configured metric's current type: deleting the
  third-party-filled days of a metric that stays configured (rows stamped with the live rung) needs a day bound
  (`--until <day>`) added to purge in the release plan, with the export unchanged.
- `--until X` bounds `observed_at` (rows with observed_at < X+1 00:00Z), and a daily flow row for data day D is
  stamped D+1 00:00Z. To delete data days <= D use `--until D+1`. Implementers and reviewers get this off by one in
  opposite directions, so settle it on prod read-only before writing the release block: count live rows with
  `observed_at < <bound>` plus min/max observed_at, and read the run-level `source_detail` ("N days from
  getTokenSupply readings; M days from DefiLlama") of the rows either side of the bound. Put the expected count in
  the block and require the dry run to match it.

## Prod-copy proof (controller)
- Before building the sides, `git fetch` GitHub main and `git merge-tree` it against the branch: if main moved
  (another session's release is now on prod), merge main into the branch (merge commit; the branch is pushed, no
  rebase), have the conflict resolution reviewed, and take the old side from the CURRENT prod tag.
- Old side = a detached worktree at the prod tag, new side = a detached worktree at the commit under test, both built,
  `node_modules` symlinked after `cmp -s` of the lock files. One background script (refusing the prod nightly window
  and the RPC quiet windows): `prod_copy.py` -> old/new `report yield` x13 at D (today-2) and D-91 -> export the old
  third-party rows from the copy with psql as the dev-only acceptance reference -> purge on the copy -> loop
  `data fetch <a> --metric <each new key> --backfill-days <n> --json` until every metric has every day -> new reports
  -> flatdiff all 13 with an empty allowlist (the 12 untouched must show nothing) -> acceptance script.
- When the new lines' full history costs hundreds of thousands of RPC calls, backfill the copy over a short recent window only (e.g. the first of the month to yesterday, ~8 days): that proves the code and the per-day figures. The full history is exercised once by the env runner on stage, then on prod; a third full run on the copy spends shared quota and proves nothing more. Ledger it as a ruling.
- `data fetch --json` exits 0 even when every source failed: read the JSON's `outcome` and stop on anything but
  `ok`, and count stored days per metric with psql after each run. A failed bound/coverage gate shows up only there.
- The copy's home (`$P/new/assets/`, `prices.yaml`) is a config SNAPSHOT taken at copy time: after a new commit,
  rebuild the new worktree AND copy its changed YAML into the copy home (`cmp -s` every file), or config validation
  refuses the new params.
- Re-measuring a line on the same copy after a fix (no second prod copy): `data resolve <id> --note ..` its open
  anomalies, then `data purge <a> --metric <m> --source-type <its type> --until <last observed_at day>` (a configured
  metric's live type needs `--until`; balance reads are `contract_state`, tx scans `log_scan` — query the type), check
  the dry run's count, then `--yes`, then `data fetch --backfill-days N`. Run the purge dry run once by hand and read
  its JSON error before scripting the rerun: each refusal costs a full background round trip otherwise.
- Expect the live proof to surface method defects the fixtures can't (a second daily sweep, a missed outflow kind):
  read the acceptance table's per-day gaps and every open anomaly on the copy, not just PASS, and investigate any
  negative day or steady per-line gap vs the third party before calling the proof done.
