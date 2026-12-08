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
Task 2: review clean (approved, 0 Critical/Important, task-2-review.md).
Task 2: minor (deferred): live path error still says "PumpSwap vaults" (offchainMethods.ts:582) + stale solanaHour comment — fixed with T3's fix round (wording only).
Task 2: minor (deferred): SOL Meteora check priced-swap path and live SOL path untested at 9 decimals — covered by T10 proof (real SOL hours) ; verify 11-30T06:00Z crowd hour prices on first live backfill.
Task 2: complete (commits 3c23f5b..72938ca, review clean)
Task 3: implementer DONE_WITH_CONCERNS (83f71ee R7-R9 follow-ups, b26b64a curve); suite 2343/1 skip; vault1 total_claimed 241605966487634.
Ruling R10: R4 amended to the pool.ts planner precedent: day plan = (closed days in window not stored) ∪ {yesterday}, sorted oldest first, capped at param max_scan_days (default 3); yesterday is always re-read so the series is never empty (writeApiFlow throws on an empty series = failure streak) and a same-day rerun costs one day. Fixes T3 concerns 1 (empty series) and 2 (first run 90 days → capped; T9 runner raises the cap explicitly). Shared helper in pump.ts used by T4-T6. — if wrong: one extra day of reads per rerun.
Ruling R11: curve origin 'onchain' (implementer judgment) accepted — the reads are first-party chain state, not an API; review to check origin's consumers.
Task 3: review dispatched (review-72938ca..b26b64a.diff). Task 7: dispatched in parallel (BASE b26b64a; disjoint files).
Task 3: review — Needs fixes: I1 planner not R10 (Important); M1 vault authority unchecked; M2 sweeper tx with vault outflow but no event ignored; M3 lamportsAt trusts sig row err/slot; M4 spacing only for ORION_SOL_RPC_URL host.
Task 3: fix round 1 dispatched (I1, M1, M2, M3 + T2 wording minors). M4: minor (deferred): Ruling R12: accepted — PUMP uses ORION_SOL_RPC_URL only.
Task 3: notes for T8 (reviewer): purge PUMP's api-origin revenue rows before the onchain lines write the same metric? (T8 metrics are new keys pump.*; check); SOL hours for yesterday must be stored before the pump adapters price it (run order) — carried into T8/T9 dispatch.
Task 7: implementer DONE_WITH_CONCERNS (c9075ca); suite 2347/1; PUMP config hash pin moved only (528e63e1...).
Task 7: carried to T9: orion-remote `data purge` needs --until; rollout uses --until 2026-10-16 (inclusive bound; 10-17 is live). Carried to T8: pump.yaml comments line 29, 95-96 still describe burn history.
Task 7: review dispatched (review-b26b64a..c9075ca.diff).
Task 7: review approved; Important (rollout, not code): purge bound. Controller verified on prod read-only (2026-12-07): live PUMP flow_tokens.buyback and flow_usd.buyback rows with observed_at < 2026-10-18 = 363 each (2025-10-20..2026-10-17T00Z); the run at 10-17 13:05Z had "0 days from getTokenSupply" (all DefiLlama), the run at 10-18 had 1 on-chain day. Daily rows sit at end of day (observed_at = D+1 00Z).
Ruling R13: rollout purge is `--until 2026-10-17` (observed_at day, inclusive) for both metrics, expecting 363 rows each, dry run first; first remaining row 2026-10-18T00Z. Supersedes the T7 implementer's concern 2 and my earlier note. — verified on prod — if wrong: one DefiLlama row kept or one live row lost (dry-run count guards).
Task 7: minor (deferred) → T9: purge test with a daily row at its end-of-day timestamp + `--until` help text ("a daily row sits at the end of its day"); export file records the --until bound; stale reprice.ts:19 comment; rollback note: previous release + --backfill-days on PUMP would refill from DefiLlama (routine runs don't).
Task 7: complete (commits b26b64a..c9075ca, review approved)
Task 3: fix round 1 DONE (428b9ca, eef0e33); suite 2353/1. Re-review dispatched (review-c9075ca..eef0e33.diff). Task 4: dispatched in parallel (BASE eef0e33).
Task 3: re-review — all findings addressed (task-3-rereview.md).
Task 3: minor (deferred): planScanDays does not validate max_scan_days itself (callers must validate first) — carried to T5/T6 dispatch; "no meta" wording cosmetic — accepted.
Task 3: complete (commits 72938ca..eef0e33, review clean after 1 fix round)
Task 4: implementer DONE_WITH_CONCERNS (86cf439); suite 2369/1.
Ruling R14: the usdc PumpSwap source scans the claimer's USDC ATA AT8SyZ9PRis8D6t91XEzN7ivvEcrdDfTCQTLVNhRRMwU (scan_account per source), the sol source AKJRX. — each metric scans the account its money lands in, so a USDC-only claim can't be missed (T4 concern 3); same cost as now (two scans, T4 concern 1 accepted) — if wrong: none known; fixtures show both ATAs in every mixed claim tx.
Ruling R15: T4 additions accepted: a day with no claim event fails (claims run ~every 10 min; a zero day means a broken read); foreign-destination/unknown-recipient claims of the metric's mint are counted with a warning — REVIEW to judge whether counting (vs excluding) them is right; planScanDays opts.firstDay accepted; ordered recipient compare accepted (pump ships the list in a fixed order; a reorder failing loudly is fine).
Task 4: review dispatched (review-eef0e33..86cf439.diff; R14 to be applied in fix round). Task 5: dispatched in parallel (BASE 86cf439).
Task 4: review — Needs fixes: I1 R14 not applied (Important); M1 wording "counted" vs excluded; M2 claim_txs counts any-claim txs; M3 synthetic placement of native/other-mint fixtures; M4 dummy price map for usdc.
Controller probe (2026-12-07, RPC, 37 calls): AT8Sy (USDC ATA) and AKJRX (WSOL ATA) both first tx 2026-11-25 21:10:04Z; AT8Sy has MORE txs/day (min 930, e.g. 11-27 1202) than AKJRX (min 507, 11-27 742) → USDC-only claim txs exist and the AKJRX scan missed them; scoping's USDC figures (e.g. 12-05 11,608.70) are likely undercounts. R14 is a real fix, not a precaution.
Ruling R16: valid_from 2026-11-25T21:10:00Z holds for both sources (measured). A day with no claim event of the source's mint fails for both (AT8Sy ≥930 tx/day). usdc nightly ≈ 1k getTransaction. Acceptance for USDC compares to a fresh AT8Sy scan, not scoping's AKJRX figure.
Ruling R17 (R15(b) revised per reviewer): foreign-destination / unknown-recipient claims of the metric's mint are EXCLUDED from value, counted in the slice, with a warning (as built); fix the wording. M2 fixed (claim_txs = txs with a claim of the metric's mint). M3, M4: minor (deferred), accepted.
Task 5: implementer DONE_WITH_CONCERNS (08f25c5); suite 2389/1.
Ruling R18: Mayhem complete version accepted: read every agent tx in [B(d+1), B(d+1)+60 s) (~1000 getTransaction/day, ~2 min) so none/two/late sweeps all fail. Mayhem amount = drop of the 8 reserved recipients + their WSOL ATAs (fee collected; = Gygj9 inflow + the agent's tx fee, e.g. 723.692717337 vs 723.692702762 SOL); both stored; acceptance compares the reserved drop. Nightly estimate now ≈ 7.4k + 1k (mayhem) + 1k (usdc) ≈ 9.5k calls (~20 min at 8/s).
Task 4: fix round 1 dispatched (I1/R14, R16, R17 wording, M2). Task 5: review dispatched in parallel (review-86cf439..08f25c5.diff).
Task 4: fix round 1 DONE (12ed092); suite 2391/1. Note: pump.yaml (T8) must give each pumpswap source its own scan_account. Re-review dispatched (review-08f25c5..12ed092.diff).
Task 5: review — Needs fixes: I1 Terminal books treasury/buyback → J5XGH/DoAsx inflows (refunds/top-ups) as fees silently, and throws when the fee wallet signs one (inconsistent). M1 windowTx dup (done by T4 fix), M2 sequential mayhem fetch (3-5 min), M3 rotation message, M4 token-balance validation naming the tx, M5 test gaps, M6 skipped-slot hint in "late" error.
Ruling R19: Terminal treats any lamport flow from treasury/buyback (or the fee wallet's own sweeps reversed) INTO J5XGH or DoAsx, seen in the scanned treasury/buyback txs, as non-fee: subtracted from the day with warning `pump:terminal_topup:<d>` and listed in the slice — regardless of signer. Top-ups from other wallets are not visible without scanning DoAsx/J5XGH (~25k tx/day): stated limit in the row detail and T9 README. — subtract (not fail) because treasury top-ups of DoAsx recur (100-SOL lumps) and failing would stall the line — if wrong: a refund booked as non-fee understates fees by that amount, visible in the slice.
Ruling R20: M2 — Mayhem fetches may run up to the reader's 4-in-flight concurrency (order of results irrelevant; checks unchanged). M3, M4, M5, M6 fixed in the round.
Task 5: fix round 1 dispatched (I1/R19, M2-M6).
Note for T9: the nightly must not start before 00:05Z (Mayhem needs the finalized boundary at today 00:01Z) — orion's nightly runs later; verify in T9.
Task 4: re-review — all findings addressed (mutation-verified per-mint scan). Minor (deferred): no test for an all-unmatched day; out-of-day error no longer names the day. Carried to T8: config test that the usdc pumpswap source resolves to AT8Sy.
Task 4: complete (commits eef0e33..12ed092 incl. 86cf439, review clean after 1 fix round)
Task 5: fix round 1 DONE (1e4fac8); suite 2398/1. Concerns: top-ups detected by balance changes (any treasury/buyback→J5XGH/DoAsx movement in a tx), visible in slice; closed WSOL ATA rent excluded from mayhem. Re-review dispatched (review-12ed092..1e4fac8.diff). Task 6: dispatched in parallel (BASE 1e4fac8).
Task 5: re-review — all findings addressed (mutation-verified). Minor (deferred): N1 fee-wallet-signed tx that both sweeps and receives a top-up fails the read (loud, never miscounts; unlikely shape); N2 first-failing error order under concurrency; mayhem excludes closed-ATA rent (T9/T10 comparison allows it).
Task 5: complete (commits 12ed092..1e4fac8 incl. 08f25c5, review clean after 1 fix round)
Task 6: implementer DONE_WITH_CONCERNS (90c6c2e); suite 2409/1. Nightly now ≈ 13.7k calls (~30 min at 8/s) — T9 budgets it.
Task 6: review dispatched (review-1e4fac8..90c6c2e.diff). Task 8: dispatched in parallel (BASE 90c6c2e; files: assets/pump.yaml, income statement, PUMP re-pins).
Task 6: review approved (0 Critical/Important); fix round 1 dispatched for M1 (signer-set tests) + M2 (warn on excluded inflows); M3-M5 minor (deferred), accepted.
Task 8: implementer DONE_WITH_CONCERNS (6108c77); suite 2410/1; PUMP hash 528e63e1→1dd9ef1a; other 12 assets zero diff.
Task 8: BLOCKER-level product questions for Mike (spec consequences I missed): (1) spec §6's `other` not_measured revenue line makes PUMP's revenue total null (and growth, payout ratio, mcap/revenue); (2) after the purge, holder flow is null (not "short-labelled") until 2027-01-15 because holders lines can't take `started`. Asked Mike via clarify; T8 review waits for the answer.
Task 6: fix round 1 DONE (dccfbdb); suite 2412/1; paramsDoc left unchanged (pack golden embeds it). Re-review dispatched (review-6108c77..dccfbdb.diff).
Ruling R22: explicit backfills lift the R10 cap: when the run is an explicit `--backfill-days` run (run.ts opts.backfillDays set; distinct from the first-run default window), planScanDays' cap = the window, so one backfill job per metric fills every missing day; routine and first-run stay capped at max_scan_days. Done in T9 (small src change + tests). — without it the T9 runner would need ~17 jobs per metric — if wrong: an explicit 50-day backfill is one long job (resumable per R4/decision 3).
Task 9: dispatched (BASE dccfbdb) in parallel with T6 re-review; purge step of the runner parametrized pending Mike's Q-B.
Task 6: re-review — all findings addressed. Minor (deferred): `inflows.length > 0` not pinned by a 1-inflow assertion.
Task 6: complete (commits 1e4fac8..dccfbdb excl. T8's 6108c77: 90c6c2e, dccfbdb; review clean after 1 fix round)
Task 9: implementer DONE_WITH_CONCERNS (fdd7589 R22, 6e31195 purge minors, 6d866e7 tools/docs); suite 2416/1; python 198 OK; orion_remote 73 OK. Nightly 00:45Z prod / 02:45Z stage (after 00:05Z ✓). Price ordering confirmed.
Ruling R23: the runner's `fit` check (won't queue a job that would cross the next closed window) accepted — prevents a 7 h app-fee job straddling the quiet window; app-fee backfill runs 02:45-13:00Z on prod.
Note for rollout: Mike re-runs orion-host.sh (new orion-remote `data purge --until`) before the runner's purge step.
Task 9: review dispatched (review-dccfbdb..6d866e7.diff).
Task 9: review — Needs fixes: Important: a killed/failed long line job stores nothing (adapters return the whole series at the end), so "resumes on rerun" is false at job level, and 5-7 h jobs block the single daemon worker (~12 missed hourly levels runs; backfill.ts expects <4 h). Minors: 1 mayhem scoping figures rounded (rent comparison noise); 2 no duplicate-job guard; 3 fit estimate ignores yesterday/wait/real rate; 4 no test for llama dry-run vs sql-ro mismatch; 5 timestamps wall clock vs R6_NOW; 6 allowlist overlap (T10 rewrites).
Ruling R24: the runner queues each line in growing windows (--backfill-days 7, 14, 21, … up to the line's span, last step exact), each job waited for; with R4 skipping stored days each job reads ~7 new days + yesterday (~1 h for app fee), stores its days, and lets levels run between jobs. R22's lift stays (needed for any explicit window > 3). Docs/R22 text corrected: resumability is per job (per ~7-day step), not per day. — keeps every job <~1.5 h — if wrong: more jobs/queue overhead (~7 per line).
Task 9: fix round 1 dispatched: R24, minors 1 (use exact reserved drops from fixtures where available, else mark rounded and skip the rent comparison), 2 (duplicate guard: refuse if a pump backfill job is queued/running, via the existing job list verb), 4 (test). 3, 5, 6: minor (deferred).
Task 9: fix round 1 DONE_WITH_CONCERNS (64c0d0c); test_r6 41/41 (~200 s, 38 fake jobs); duplicate guard sees newest 100 job slots (~4 days) — accepted; burn pair one 9-day job — accepted (cheap line). Re-review dispatched.
Task 9: re-review — all findings addressed. Minor (deferred): the duplicate guard's 100-slot (~4 days) limit is not stated in docs — fold into T8 rework/T10 doc pass; plan doc line 60 historical, left.
Task 9: complete (commits dccfbdb..64c0d0c: fdd7589, 6e31195, 6d866e7, 64c0d0c; review clean after 1 fix round)
Waiting: Mike's Q-A (revenue `other` line) and Q-B (holder `started`) before the T8 rework/review and T10.
Mike (2026-12-07, Q-A/Q-B): "Drop not measured lines, accept blank pump holder flow until 1-15".
Ruling R25: drop the `other` not_measured REVENUE line; coverage (~87% of DefiLlama on 12-05; unread: USDC/other-quote curves, graduation, Perps) stated in a note that renders with the revenue section. The creators/lps not_measured COST lines stay (Mike's Q3 ruling; they blank gross profit only, not revenue/holder figures; dropping them would show gross profit = revenue) — interpretation stated to Mike. Holder flow blank until 2027-01-15 accepted (no holders `started`). Spec §6 corrected by controller and re-synced.
Task 8: rework dispatched (R25), then review.
Task 8: rework DONE (ec0951f; 22a803f T9 doc minor); suite 2416/1; PUMP hash 1dd9ef1a→81d216f3; listing bar passes; other assets zero diff.
Ruling R26: no revenue-line note field exists; coverage text lives in the curve line's label (JSON report) and in README/release notes; text report unchanged — no schema change for a note (Mike: no scope creep) — if wrong: Mike asks for it in the text view → small follow-up.
Spec amended for R25/Q-B (controller commit) and re-synced.
Task 8: review dispatched (review-t8.diff: 6108c77 + ec0951f, goldens excluded; flatdiff to be re-run by reviewer).
Task 8: review approved (0 Critical/Important). Minor (deferred) → T10 doc pass: stale comments tests/cli/cli.test.ts:86-90 and src/report/parity.ts:128-129; null holder-flow reason in release notes; revenue-line note field as a future follow-up; confirm or reword "~87%" in the curve label from T10 acceptance (USDC undercount); watch report-day wait on six lines during soak.
Task 8: complete (commits 90c6c2e..ec0951f: 6108c77, ec0951f; review clean)
Main moved: 6066d48 (RET-274, Val, HYPE run.ts per-batch first-fetch backfill + netReserve), released as orion-2026.12.07.1 — now on PROD (status 2026-12-08 19:22Z). Branch conflicts in src/ingest/run.ts with R22 (fdd7589).
Ruling R27: merge main (6066d48) into ret-22-pump-revenue (merge commit, no rebase: branch is pushed), resolve run.ts keeping RET-274's per-batch first-fetch context AND R22's explicit-backfill flag; full suite; reviewed before T10. T10's old side = orion-2026.12.07.1.
Ruling R28: T10 proof backfills the copy over a short window (2026-12-01..yesterday, all lines; ~8 days, ~70k RPC calls, ~2.5 h) — it proves the code and figures; the full R6-H backfill is exercised by r6-backfill.sh on stage (and then prod). — full backfill three times (copy, stage, prod) costs ~1.1M calls for no extra proof — if wrong: a long-window defect shows first on stage (no prod impact).
Merge e98d8cc: controller-verified — run.ts differs from main only by R22's `explicitBackfill` line; hype files identical to main; suite 2420/1; new run-level test (first fetch capped, explicit lifts). Pushed.
Task 10: proof started 19:38Z (workspace/orion/phase3-proof/r6/r6-proof.sh; old proof-old-6066d48, new proof-new-e98d8cc; R28 window 2026-12-01..yesterday).
Task 10 proof run 1 STOPPED at mayhem (outcome failed, nothing written): 12-02T00Z window holds 2 SweepFees txs by Gygj9: 46GsThiG (slot 476359058, +782.163670571 SOL to agent from the 8 reserved + their 8 paired accounts) and QGfpb13n (slot 476359100, 9 s later, moved nothing; agent paid 8058 lamports fee). R18's "double sweep → fail" was too strict.
Ruling R29: within [B(d+1), +60 s), exactly one SweepFees tx must move lamports out of the reserved set; extra SweepFees txs that move nothing out of the reserved set are no-op re-sweeps — ignored, counted (`noop_sweeps`) in the row detail and warned; their tx fee is not revenue. Two value-moving sweeps or none still fail. — the second tx observed is a zero-transfer retry — if wrong: a real second sweep still fails the day.
Task 10: mayhem fix dispatched (R29); proof resumes on the same copy.
R29 fix: 858fb45 (suite 2426/1; PUMP pack params_doc re-pinned only). Implementer found the 12-02 "no-op" QGfpb13n moves 488.832069 USDC from the reserved recipients' USDC ATAs to the agent — Mayhem has an occasional USDC sweep.
Ruling R30: Mayhem USDC sweeps are not measured in R6 (488.83 USDC vs ~782 SOL ≈ $100k+ that day, <0.5%; seen only 12-02 among fixture days); the SOL-only sweep is ignored per R29, warned with its signature; the coverage note and README name it; a Mayhem USDC line is a follow-up for Mike. — keeps scope — if wrong: undercount of <0.5% of Mayhem.
Task 10: proof resumed 20:08Z on the same copy with new=858fb45; R29 fix review dispatched in parallel.
R29 review: approved (0 C/I). Minors 1-4 (branch tests for classifier, "changes" wording, R18 inflow check in measureSweep, USDC mention in the warning) → fix dispatched now (shared worktree; proof runs from proof-new worktree, unaffected). R30 coverage text/README → T10 doc pass.
