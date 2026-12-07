# SDD ledger — plan: docs/superpowers/plans/2026-12-06-orion-phase3-r6-pump-revenue.md
Linear: RET-22

Base: 10b5b5c (main 70d60cb + spec/plan). Worktree .worktrees/ret-22-pump-revenue. Baseline: 161 files passed / 1 skipped, 2285 tests passed (2026-12-06 16:04Z).
Execution: subagent-driven (Mike, 2026-12-06). Sub-tickets T1..T10 = RET-264..RET-273.

## Pre-flight scan

| pair / task | produces vs consumes | finding |
|---|---|---|
| T1 ↔ T3-T6 | SolanaReader, dayBoundary, signaturesBetween(fromSig, untilSig) | `until` with a foreign signature is not reliable on getSignaturesForAddress; slot bounds are exact. → R1 |
| T1 ↔ T5 | Mayhem needs a boundary at 00:00:00Z + 60 s, not a day start | dayBoundary(dayMs) too narrow → R1 (boundaryAt) |
| T1 ↔ prices | price transport already has slotAt/blockSignature/getTransaction (v1) | reuse, no behaviour change to the price path → R2 |
| T3 ↔ T8 | SOL-priced adapters vs config hash (`entriesFor` only counts price.* sources and transfer_flow tokens) | PUMP's hash would not include the SOL entry → R3 |
| T3-T6 ↔ T9 | plan decision 3 (skip stored days) vs spec §4 "recompute last 3 days" | recompute triples the nightly (~20k calls) for no change on finalized data → R4 |
| T3 | curve nightly: Δtotal_claimed for a past day needs that day's sweeps (~2.3k getTransaction), not 40-60 calls | spec §4 cost line understated → R5 |
| T3 (backfill) | sole sweeper 4zmJQ6 before 11-04 (scoping open q.) | controller probe 2026-12-06: 4zmJQ6 swept the same vaults on 2026-10-17 (1000 sigs 00:56-11:57Z, SweepBuyback, vaults 5YxQFd/GXPFM2/3BpXnf/5eHhjP/A7hAgC). Other sweepers not excluded → R6 |
| T4 ↔ T3 | parseClaimEvents in pumpDecode.ts (T3) consumed by T4 | consistent |
| T5 | terminal formula ΔJ+ΔD+sweeps reproduced to the lamport from fixtures (443.687447851 SOL) | ok; exact first block matters (README) |
| T6 | app fee sample/day totals reproduced (400 sweeps, 169,612.781983) | ok |
| T7 ↔ T9 | purge `--until` + `--source-type contract_state` on a configured metric | consistent |
| T8 | `storedFlowDays` exists on SourceContext (run.ts) | decision 3 uses it → R4 |
| T2 | adding a prices.yaml ref moves no asset hash until an asset uses it (entriesFor) | ok; T2 goldens must not move |
| each task self-consistency | T1-T9 tests vs code: consistent after R1-R6 | — |

Ruling R1: SolanaReader day bounds are SLOTS. `boundaryAt(tsMs): Promise<{ slot: number; signature: string; blockTime: number }>` = the first produced block with blockTime ≥ ts and its first signature; `dayBoundary(dayMs) = boundaryAt(dayMs)`. `signaturesBetween(address, from: Boundary, until: Boundary)` pages getSignaturesForAddress with `before = until.signature` (the block's first tx, so the whole boundary block is excluded) and keeps rows with `slot >= from.slot`, stopping once a page's last row is below `from.slot`. Never `until` with a foreign signature. — exact by construction (every tx in the boundary block has blockTime ≥ ts) — if wrong: day totals off by the txs of one block.
Ruling R2: `solanaReader` composes the existing `solanaPriceTransport` for slot search and blockSignature (no change to the price path) and adds its own getMultipleAccounts (raw base64 data), getSignaturesForAddress paging and full getTransaction. — reuse proven slot search — if wrong: two slot-search implementations drift.
Ruling R3: SOL-valued pump adapters take a required param `price_ref` (`solana:mainnet/So11111111111111111111111111111111111111112`); `entriesFor` (src/prices/config.ts) adds any adapter source's `params.price_ref`, and `chainPricedSources` (src/config/load.ts) lists such sources, so PUMP's config hash includes the SOL entry and a SOL price-method change moves PUMP's hash only. No existing asset uses `price_ref` (grep 2026-12-06). Done in T3 (first SOL adapter). — if wrong: a SOL method change would not move PUMP's hash.
Ruling R4: decision 3 applies to every run: an adapter computes only closed days in its window (`days`, default 3; backfill: `ctx.backfillDays`) that `ctx.storedFlowDays(metric)` does not already hold; the 3-day window is a catch-up for missed nightlies, not a recompute of finalized chain data. Supersedes spec §4's "recomputed each night". — finalized reads don't change; cost ~3x RPC saved — if wrong: a day read from an incomplete RPC answer stays wrong until a manual `--backfill-days` rerun (which re-reads: a backfill run with `--backfill-days` recomputes days NOT stored only; to redo a stored day, purge-then-backfill — documented in T9 README).
Ruling R5: curve nightly cost ≈ 2.4k getTransaction (the day's sweeps), so the nightly is ≈ 7.4k calls, not ≈ 5.5k; no extra boundary-counter level (simpler). Spec §4 cost figure superseded; measured on stage soak. — if wrong: ~2.3k extra calls/night; fix later with a stored boundary counter.
Ruling R6: the curve adapter checks the sweeper assumption live each run: read the 8 vaults (getMultipleAccounts, with its context slot) at the start and again at the end of the run; Σ sweep amounts by `sweeper` with slot in (slot0, slot1] must equal Σ Δtotal_claimed between the two reads (exact lamports); a mismatch fails the read ("another signer moved vault lamports"). The day figure itself = Σ sweeps by `sweeper` in [B(d), B(d+1)) + Σ (lamports(B(d+1)) − lamports(B(d))). Backfill days rely on the sweeper scan (no counter history), stated in the row slice `basis: 'sweeper_scan'`. — if wrong: a second sweeper before 11-04 would undercount backfill days.

Step 0 (controller): fixtures written to tests/fixtures/pump/ (README lists sources; no key; 400K). T1's implementer commits them with T1.
Task 1: dispatched (BASE 10b5b5c)
Task 1: implementer DONE_WITH_CONCERNS (3c23f5b); focused 16/16 rerun by controller; full suite 2299 pass/1 skip/2 timeouts (link, sky ingest; pass alone) — load-sensitive, as known.
Task 1: review dispatched (package review-t1-nofixtures.diff, fixtures excluded). Task 2: dispatched (BASE 3c23f5b) in parallel (pipeline cadence; reviewer read-only via git show).
Ruling R1b: SolanaReader.accounts(keys) returns { slot, values } (context slot) — given in the T1 dispatch, recorded here (reviewer noted it was missing from the ledger).
Task 1: review clean (spec compliant, 0 Critical/Important, task-1-review.md).
Task 1: minor (deferred): HTTP layer retries 429 x3 (up to 60 s Retry-After) inside the reader's 1/2/4/8 backoff: up to 15 attempts, stats undercount — Ruling R7: accepted (failure path only, bounded); documented in the reader's comment in T3.
Task 1: minor (deferred): real rate capped ~4/s by http defaultSpacingMs 250 — Ruling R8: T3 sets hostSpacingMs = 125 for the ORION_SOL_RPC_URL host in src/ingest/deps.ts (rate only, no value change), so the reader can reach 8/s; nightly ~15 min instead of ~31.
Task 1: minor (deferred): -32009 treated as skipped on a possibly transient reply could move a boundary one block — Ruling R9: fixed in T3's first commit (re-query a -32009 slot once before skipping), with a test.
Task 1: minor (deferred): slot<until.slot guard untested — Ruling R9: test added in T3's first commit.
Task 1: minor (deferred): transaction() casts without validating pre/postBalances/signatures — T3+ decoders validate the fields they read (carried into T3-T6 dispatch).
Task 1: complete (commits 10b5b5c..3c23f5b, review clean)
Task 2: implementer DONE (72938ca); focused 52/52 rerun by controller; golden diff empty.
Task 2: review dispatched (review-3c23f5b..72938ca.diff). Task 3: dispatched (BASE 72938ca).
