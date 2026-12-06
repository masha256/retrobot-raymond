# Phase 3 R6 scoping brief: PUMP revenue from Solana fee accounts (Linear RET-22)

Read-only scoping, 2026-12-06. Goal of the release: PUMP's revenue line stops reading DefiLlama
(`flow_usd.llama_revenue` = DefiLlama `dailyRevenue`, slug `pump`) and comes from Orion's own reads of Solana over our
own RPC. pump.fun's terms (§21(h)) bar automated access to its platform: NEVER call any pump.fun host
(pump.fun, frontend-api*.pump.fun, swap-api, advanced-api, etc.). DefiLlama / Dune / Solscan / GitHub may be read
during scoping as DEV-ONLY references (label them so); the design must not depend on them.

## What the phase spec said (2026-11-09, §4 PUMP)
"Revenue from the Solana fee accounts (bonding-curve and PumpSwap protocol fee accounts as single-address
`balance_delta` reads; creator fees and LP fees as cost lines where measurable, otherwise `not_measured`). The burn
side (`solana.supply_burn_daily`) drops its DefiLlama `history` param; days before the first supply reading are simply
absent. Unlocks become a cited manual schedule (D10, ALREADY DONE in R1). Jupiter price check replaced (DONE in R2).
History: DefiLlama rows deleted. Fee-account history is readable by signatures back as far as the RPC serves them;
to be measured."

## Controller's first probe (2026-12-06 ~16:05Z) — this already breaks the spec's premise
- pump bonding-curve program `6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P`, Global account
  `4wTV1YmiEkRvAtNtsSGPtUrqRYQMe5SKy2uB4Jjaxnjf` (1104 bytes). My naive decode (verify it! layout may be off):
  fee_recipient `2aSWZ3QXsNLVVBr1UB1HxSw7sqMRR2pv2qa5ohsTi5Gp`, fee_basis_points 95, creator_fee_basis_points 5,
  fee_recipients[7] = 3Mqk6qHEj7r3TFNFYjCP85a5venbp2mefYQTSKVVchBC, A3cm36KqisUXVTSRCK6VQ7kvXLene4gsbQedhcd5MujQ,
  BWNNnhN6id5j71h5wfkzmXjnV2fgF9zA61FqGJJjnakw, DrcDxWxLi3i7Yd7cTyCyd44DE7pwS9BvFxSsPx1c7XTv,
  EAN7utdjyxhKVaqA69DRyxW5ffBhnidRZfifmfhwUgPm, Eh7hTLi6iMbT55jAEYVgtN5QaSb6z9Ytzwxs2LGG5qg4,
  Fso3Ggq2Um1pQT6Uzq8wDicgRh62vANYZUT8uqJd2fXh.
  Since 2025-09 pump.fun has a separate fee program (dynamic, market-cap-tiered fees; `pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ`,
  FeeConfig accounts) — the Global fee_bps may not be what trades pay. Verify on chain.
- PumpSwap AMM program `pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA`, GlobalConfig `ADyA8hdefvWN2dbGGWFotbzWxrAvLW83WG6QCVXvJKqw` (949 bytes).
- Signature rate: the last 1000 signatures of 2aSWZ3… span 10 s; 3Mqk6q… 91 s; A3cm36… 15 s => ~10-100 tx/s per
  recipient (millions/day). SOL balances are only 3-6 SOL => the recipients are swept continuously.
  => A per-transaction scan of a fee recipient is infeasible, and a plain balance change of a fee recipient is
  meaningless (sweeps). The design has to find a measurable point: e.g. the sweep DESTINATION (a low-traffic
  collector whose inflows are the sweeps), the recipients' cumulative counters if any, or a protocol-state counter.

## Prod facts (read-only, `workspace/orion/phase3-r6-scoping/prod/`)
- `flow_usd.llama_revenue` (third_party, DefiLlama dailyRevenue): 552 rows total, 420 live, 2025-10-12..2026-12-05.
  The ticket's "502 rows" is stale. Recent: ~$0.95-1.35M/day (11-21..12-05).
- `flow_usd.buyback` / `flow_tokens.buyback` (adapter `solana.supply_burn_daily`, labelled contract_state):
  412/413 live rows 2025-10-20..2026-12-06. Rows before 2026-10-16 come from the adapter's DefiLlama
  `history` param (dailyHoldersRevenue), yet are stamped `contract_state` (provenance mislabel). First on-chain
  supply reading: 2026-10-16. Recent burns ~$0.37-0.60M/day (~45% of DefiLlama revenue; company cut the burn share
  from 100% to 50% of its fee slice on 2026-04-28).
- Prod defect found: `flow_usd.buyback` has NO live row stamped 2026-12-01 => prod `report yield pump` (day 12-04)
  shows holder flow `annualized: null`. Separate from R6 but must be explained/fixed.
- Rows are stamped at day END (a row stamped D covers UTC day D-1) — verify per series before reading day timing.

## Asset config
`/home/hermes/git/orion/assets/pump.yaml` (read it). Solana adapters: `src/ingest/adapters/solana.ts`. Price refs:
`prices.yaml` (PUMP = PumpSwap PUMP/USDC vault reserves x Ethereum USDC/USD; check Meteora DLMM). Fees are paid in
SOL (bonding curve) and in the pool's quote token (PumpSwap; mostly WSOL, some USDC) => the design needs a SOL/USD
price on Orion's own rails (Chainlink SOL/USD on Ethereum, or a deep SOL/USDC Solana pool) — check what exists.

## RPC
`ORION_SOL_RPC_URL` (Alchemy) in `/home/hermes/git/orion/.env`. Read it in code, never print it (mask `/v2/<key>`).
Keep to <= ~10 requests/s, no parallel hammering; prod uses the same key. Avoid 13:00-14:30Z and 00:30-02:00Z.
Record calls used. `getSignaturesForAddress` pages of 1000; `getTransaction` with `maxSupportedTransactionVersion: 0`.
Solana has no archive balance read: a past balance = the account's post-balance in the last tx before the boundary.

## Rules for every scoping subagent
- Read-only. Never write to `/home/hermes/git/orion` (no files, no commits), never touch prod/stage, never edit any
  skill, memory or profile file. Write ONLY under `~/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/`.
- Mark every figure MEASURED (with the call/addresses) or CLAIMED (with the source). Give full base58 addresses.
- Save raw probe output (JSON) under `phase3-r6-scoping/raw/<your topic>/` and a findings file `<topic>.md` with:
  mechanism, accounts, method options ranked against Orion's ladder (contract state > single-address scans >
  curated lists; no indexer), RPC cost per daily run and per backfill day, backfill depth, measured figures for
  complete UTC days 2026-12-03, 12-04 and 12-05 (or as many as the method allows), open questions.
