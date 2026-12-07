# R6 scoping synthesis (controller, 2026-12-06 ~17:15Z)

Sources: a-bonding-curve.md, b-pumpswap.md, c-composition-pricing-burns.md, prod/*.json.
Controller re-check 17:06Z: getMultipleAccounts on the 8 BuybackVaults vs subagent snapshot_2 (16:17Z, 12,775 slots):
Σ(total_claimed+lamports) +89.64 SOL in ~49 min (~2.6k SOL/day buyback half on a Sunday afternoon) -> counter live, 1 call.
Vault token counters (total_claimed_token1/2): mints unidentified; each vault owns thousands of token accounts
(non-SOL quote fees). Not usable without mint mapping -> design must not rely on them.

## Measured vs DEV-REF DefiLlama (pump parent dailyRevenue; prod row stamped D+1 = day D)

| UTC day | curve SOL (both halves) | curve USD* | PumpSwap USD* | measured total | DefiLlama parent (prod stamp D+1) | coverage |
|---|---|---|---|---|---|---|
| 12-03 | 7,410.5 | $502.7k | $230.0k | $732.7k | $1,182.8k | 62% |
| 12-04 | 7,210.1 | $472.1k | $194.3k | $666.4k | $953.1k | 70% |
| 12-05 | 6,839.2 | $385.0k | $174.3k | $559.3k | (not yet on prod) | - |
*SOL priced at DefiLlama hourly avg (DEV-REF); Orion has no SOL ref yet.

Gap = DefiLlama children not readable RPC-only: web app fee 0.45% + Mobile App (~5-7%+), Mayhem, graduation fees,
USDC/other-quote curves, Terminal (4%; proxy via 78hoB sweeps possible), Perps (~0).

## Method (controller pick, technical)
- Curve: BuybackVault counters x 10000/buyback_bps (Global, read same call). 1 call approx; ~40-60 for exact 00:00Z.
  Matches two-half total within 0.08% (3 days). Backfill ~2.4k getTransaction/day, depth 2026-04-28.
- PumpSwap: C1oVom WSOL ATA AKJRX... claim events (WSOL+USDC) x 2. ~620-800 getTransaction/day. Depth 2026-11-25.
  Cross-check: WSOL buyback sweeps into 2ifjK WSOL ATA 9fGuR... (12-04 1,331.9 vs claims 1,314.5).
- Both halves x2 rest on buyback_basis_points read on chain daily (5000), not on a disclosure.

## Decisions queued for Mike
Q1 revenue scope; Q2 burn history; Q3 cost lines; Q4 SOL/USD ref; Q5 12-01 prod gap (separate Bug ticket?).
Also folded into R6 without a question: retarget burn_wallet_a/b monitors to 2ifjK.../78hoB...; pump.yaml history param
dropped; getTransaction maxSupportedTransactionVersion 1.

## Rulings
- Q1 (Mike, 2026-12-06): Curve + PumpSwap measured; rest not_measured with a coverage note.
- Q2 (Mike): drop history param, delete all 363 DefiLlama-filled burn rows; short-labelled until 2027-01-15.
- Q3 (Mike): creator + LP fees both not_measured with reasons stated.
- Q4 (Mike): Raydium AMM v4 58oQChx4yWmvKdwLLZzBi4ChoCc2fqCUWBkwMihLYQo2 primary + Meteora DLMM 5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6 check (2%).
- Mike asked why not DefiLlama-equivalent coverage -> follow-up probe d-uncovered-fees.md (app fee / Mayhem / graduation / Terminal sweep destinations).
- Q5 (Mike): fold the Solana historic price-read fix into R6; 11-30 stays blank until R6 ships (R6 rollout re-backfills 11-30 PUMP price + buyback).
- d-uncovered-fees.md done. Controller check: Mayhem SweepFees tx 5mWpRNm1… at 2026-12-04T00:00:00Z, Gygj9 +723.6927 SOL, err none (matches).
- Spec a6d1034 review: 1/4 architecture APPROVED (Mike). 2/4, 3/4 (R6-H), 4/4 pending.
- Spec review: 2/4, 3/4 (R6-H = backfill each line to its reach, capped 2026-10-17), 4/4 APPROVED (Mike, "approve all recommendations").
- Plan approved, subagent-driven (Mike). SDD started; T1 (RET-264) dispatched. Ledger copy: workspace/orion/phase3-r6-sdd/progress.md
