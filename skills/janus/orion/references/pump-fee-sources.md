# PUMP (pump.fun) fee sources on Solana — where each fee stream is measurable (R6 scoping, 2026-12)

Full scoping: `~/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/` (a-d findings, synthesis.md, raw probes).
Spec: `docs/superpowers/specs/2026-12-06-orion-phase3-r6-pump-revenue-design.md` (RET-22).

- Fee recipients (PFRs, buyback vaults, app-fee wallet) run 10-100 tx/s and are swept every few minutes: a balance
  delta of a fee account is meaningless and a per-tx scan is infeasible. Measure where the fees DRAIN to.
- Curve (0.95%, split 50/50 by Global `buyback_basis_points`): 8 BuybackVaults (fee program pfeeUx...) carry a lifetime
  `total_claimed`; Δ Σ(total_claimed + lamports) x 10000/bps = curve protocol fee (matched exact scan within 0.16%).
  Vault `total_claimed_token1` = WSOL; `token2` = raw-unit sum of every other mint (useless).
- PumpSwap: claimer C1oVom... calls undocumented `ClaimProtocolFees` every ~5 min; scan EACH mint's own claim ATA
  (WSOL -> AKJRX..., USDC -> AT8Sy...): USDC-only claim txs never touch the WSOL ATA, so one scan undercounts USDC.
  Sum events per mint, x2. Depth only from 2026-11-25 (recipient rotation).
- Mayhem: TWO `SweepFees` txs by agent Gygj9... in the first seconds after 00:00:00Z = previous day's fees: one moves
  SOL out of the 8 reserved recipients (+ their WSOL), ~9 s later one moves their USDC ATAs -> Gygj9's USDC ATA
  65J3zU... (no lamports, ~1.2% of the SOL leg). Orion counts both (SOL x P + USDC at par); a day needs exactly one
  SOL-moving sweep, and agent SOL gain must equal reserved drop - tx fee (fail otherwise). A classifier that treats
  "no lamports moved" as a no-op silently drops the USDC sweep: classify by every balance kind of the reserved set.
  The SOL sweep is usually at 00:00:00Z but can be seconds late (10-28: 00:00:04Z, no skipped slot): the adapter
  accepts it anywhere in the 60 s scan window with advisory `pump:mayhem_late_sweep` (each sweep takes everything since
  the previous one, so totals are conserved). Before blaming a skipped slot, `getBlocks(slot-30, slot)` + `getBlockTime`.
  It can also be EARLY (day 10-18's SOL sweep at 23:59:59Z, one slot before B(d+1)): the SOL window is
  [boundaryAt(00:00Z-10 s), boundaryAt(+60 s)), early ones get `pump:mayhem_early_sweep`. Reserved balances only ever
  drop at SweepFees (they are Mayhem-program PDAs), and daily sweeps run back to at least 2026-07.
  Never page Gygj9's signature list to find sweeps: it signs ~1000 txs/min (a 10-min scan covered ~5 min of chain).
  Cheap probes instead: a reserved recipient's USDC ATA (D3ANwvai..., owner 463MEn, ~500 txs/day) sees every USDC
  SweepFees (each touches all 8 reserved USDC ATAs; SOL sweeps touch none of them) -> the USDC part of day d is listed
  over [d 00:30Z, d+1 00:30Z), closing before prod's 00:45Z nightly. No cheap probe sees SOL sweeps: the reserved WSOL
  accounts (~49k txs/day) and the sweep-only-looking accounts 13ec7X.../8FoNgz... (>60k/h) are touched by every trade.
  So a day with no SOL sweep in its window FAILS (a held day can't be told from a sweep >60 s late, which would lose a
  whole day); app fee, whose scan covers the whole day, may store a held 0 only on a full day's rise of 3F72P7.
  Slots run ~403k/day (~4.67/s): anchor bisections on a known day-first slot, not 2.5/s.
- Exact-shape asserts proven on a 7-day window (exact second, one sweep/day, account sets) meet older chain behaviour
  only in the full stage backfill: expect a STOP per quirk, each needing RPC diagnosis -> ruling -> fix -> new tag ->
  redeploy -> rerun (the runner resumes from stored steps). Budget hours for it before the Sunday refresh.
- Ad-hoc RPC probes from uranus: a python script reading `ORION_SOL_RPC_URL` from `/home/hermes/git/orion/.env`
  (never print it); save captured txs (`getTransaction`, `maxSupportedTransactionVersion`) straight into
  `tests/fixtures/pump/tx/` for the no-network implementer.
- Run cache vs retries: `withRunCache` (ctx.http in `fetchAsset`) memoises every POST promise, rejected ones included,
  keyed by URL+body, and JSON-RPC bodies reuse `id: 1` -> a retry/backoff/re-query through ctx.http returns the cached
  failure and never reaches the RPC, and every tx reply is held for the whole fetch. Solana/high-volume adapters read via
  the uncached `ctx.rawHttp`. Test retry paths through `fetchAsset`/the real ctx factory: tests on a bare uncached
  reader passed while the daemon path was broken (only the final whole-branch review caught it).
- Terminal: J5XGH... balance + DoAsx... cashback + sweeps (to GKFwoa... / 78hoB...) MISSES J5's 4th outflow kind:
  hourly J5-signed SOL->USDC swaps (term9YPb Route + PumpSwap BuyExactQuoteInV2, pool Gf7sXM...) into J5's USDC ATA
  HDyBe6..., forwarded ~6 s later to 899bwz.. (owner E6HyA4, partner-style round payouts) / Y112Hn.. (owner EkEoyR, ~200
  small USDC payouts/day). That caused the negative 12-01/02 days and the -20..27% gap; adding the swapped SOL matches
  DefiLlama within +-3% on 5/7 days (7d +3.5%). DL = SOL only: Σ+Δ(J5,DoAsx) − all DoAsx outflows (net of cashback).
  HDyBe6 also takes direct 1% USDC-quote Terminal fees (~$1-3k/day, DL omits). Cheap read: HDyBe6 sig list ∩ the two
  destination lists. DoAsx = payout float funded by J5 top-ups (in-trade legs ≤0.2 SOL/day). Every J5 op tags DfXygSm4
  (1000 lamports) but DfXyg has ~1.5M sigs/day: useless. Details: workspace/orion/phase3-proof/r6/investigate/findings.md.
  Orion's measure (Mike's pick): SOL part x P_SOL + ΔHDyBe6 + forwards to the two USDC ATAs (counts direct USDC fees,
  ~+8% vs DL), ~15-50 extra calls/day; the USDC payouts are treated as revenue, not cost.
- Terminal's USDC-leg guard: direct residual = ΔHDyBe6 - swap USDC in + forwards out must be >= 0 and <= a cap. A swap
  just before midnight forwarded just after lands in day d's residual: look 120 s past B(d+1) for forwards and add their
  swaps to day d's GUARD set only. Consequence: a run before ~00:03Z can't measure yesterday (needs that window final).
- Curve's live sweeper check (Δtotal_claimed of the 8 vaults == the sweeper's SweepBuyback sum over the run) once fell
  short by one sweep 2 slots before the end read: signature-index lag, not a second signer (re-listing closed it to the
  lamport). The check now waits for the index and re-lists before failing.
- Measured 7d (12-01..07) vs DefiLlama: six lines = 89.3% coverage; Terminal +7.8%; curve/mayhem/terminal/app match
  hand-checked scoping to <=0.08%. Unread: USDC/other-quote curve fees, graduation, Perps.
- J5 balance drill (sig list + 96-pt grid + bisection) found every J5 op for ~400 sig pages + 180-380 getTransaction/day;
  a single sequential getTransaction loop runs ~2.7/s (latency-bound): shard by index across processes sharing one
  flock throttle to reach the 8 req/s cap. Never `pkill -f <script>` from the terminal tool: it matches its own shell.
- App fee (web+mobile 0.45%): KfHbT5...-signed USDC inflows to 4iWr1P...; ~4.2k getTransaction/day. KfHbT5 took fees
  from 10-19 20:17Z (its USDC ATA 3F72P7 created then) but swept NOTHING until 10-21 20:34:40Z (one 83.6k + 44x~5.4k
  catch-up = ~2 days of backlog, 331.6k on 10-21); 10-20 has 0 sweeps. Mike chose: the app line starts 10-22 (first
  clean sweep day), the ~$307k of 10-20/21 named in the notes, not estimated. Details:
  workspace/orion/phase3-proof/r6/investigate/app-early/findings.md.
- No single convergence wallet; sampling random blocks FAILED exact checks (Mayhem 4.5x high, app fee 2.5x low) —
  don't propose sampled estimators for lumpy fee streams.
- Burn wallets 99mRw3/9jHrTC retired 2026-11-05/06; burns now via 2ifjK... and 78hoB.... Nothing burned before
  2026-04-28 (one 124B lump); DefiLlama holdersRevenue counts PUMP bought, not burned.
- RPC quirk: `getTransaction` needs `maxSupportedTransactionVersion: 1` (v1 txs exist; 0 -> error -32015).
- Price-read pitfall: Solana historic `lastTx` budget (MAX_PRIMARY_TX 8) can be spent on non-swap txs touching the
  quote vault (program Hutus9...), dropping an hour permanently (PUMP 2026-11-30T06:00).
- DefiLlama `pump` parent = pump.fun 72% / PumpSwap 19% / Mobile 5% / Terminal 4% / Perps ~0 (30d to 12-05);
  prod row stamped D = DefiLlama day D-1.
