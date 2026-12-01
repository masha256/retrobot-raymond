# Hyperliquid info API and Orion dev-loop gotchas

## Hyperliquid (HYPE) first-party reads

- `userFillsByTime` is capped by count, not time. It serves only the most recent 10,000 fills, which is about 26 days for the Assistance Fund at ~580 fills/day. When a read starts before the earliest fill served, that fill's UTC day is partial, so take it from stored history or don't write it at all. Never write it as a full day. The API returns 429 after about 12 rapid calls; Orion's HTTP transport already retries with back-off, so adapters need no retry code of their own.
- Reserve-yield USDC payments land at 00:00Z and are spent on @107 buys the NEXT UTC day. They go from `0x5000…0000` to the fund `0xfefe…fefe`, and show in the fund's own `userNonFundingLedgerUpdates` as `{type: 'send', token: 'USDC'}`. The fund's ledger also carries ~95 other entries a day (spotTransfer BRIDGE, send KNTQ), so filter on type, token, user and destination. Fills already include the reserve-funded buys: fills + reserve_yield counts the yield twice. Net payments first-in-first-out against buys from the day after each payment.
- The fund's HYPE balance change runs ~5% above its fills, because some HYPE reaches the fund without a buy (not yet attributed). Burns, the daily drop in the spotMeta totalSupply, are ~14% of DefiLlama's HYPE revenue. Fills / 0.99 alone comes in ~20-25% below DefiLlama.
- Hyperliquid's own docs (Trading > Fees) say only that fees go to "HLP, the assistance fund, and deployers". The 99 % / 1 % (fund / HLP) split comes from DefiLlama's methodology, carried in through the HYPE onboarding spec. Cite it that way, and tell Mike the split isn't first-party, whenever a line uses 0.99 or 0.01.
- A HYPE flow that needs a start-of-day state (fund balance, gross supply) stores the raw state as a monitor_only level, the way PUMP stores `token_supply`. It then reads the stored rows (`ctx.observations`, filtered by a detail that names the address) plus one live read. Roll a balance reading back to 00:00Z by subtracting the fills between midnight and the read time. This avoids stashing state in a row's `inputs`. The `total_supply` row's recorded "total" and `hype.gross_supply` both come from the same `totalSupply()` helper, so history built from one joins the other's readings with no step at the boundary.

## Ingest plumbing

- A daily flow row is stamped at the end of the day it covers: observedAt = the covered day + 1 (`src/ingest/apiFlow.ts`). Any adapter that reads stored flow rows as history must map them back.
- Non-DefiLlama flow sources get apiFlow's default `REVISION_DAYS` (3) unless the adapter defines `AdapterDef.revisionDays(params)`, which `run.ts` passes through. Check this whenever a spec promises a longer revision window.
- `DailyPoint.slice` is only hashed into `response_digest`; nothing in it is stored readably. A per-day label the report or an operator must see (basis measured/spread/fills_only, gap bounds) goes in `DailyPoint.coverage`, which `writeApiFlow` writes to the row's `coverage` jsonb column (absent → null). Do this when writing the plan: grep the writer for the field before promising a value is "recorded in the row".
- A day is rewritten only when its value changes, so a coverage-only change on a revised day keeps the old coverage.
- A new adapter must also be added to `tests/provenance/adapterOrigins.test.ts`, `tools/sources-register/generate.ts` and `ADAPTER_SOURCE_TYPES` (its rung); otherwise the registry-coverage tests fail.
- Removing an adapter that `assets/*.yaml` still names breaks asset loading and the whole suite. Delete it in the same task that removes it from the YAML.

## Dev loop

- A new worktree needs its own `npm ci`. Symlinking `node_modules` to `../../node_modules` makes vitest fail with ERR_MODULE_NOT_FOUND, which looks like a red baseline.
- `tests/push/gitPublisher.test.ts` times out under `--maxWorkers=2` load; rerun it alone at `--maxWorkers=1` before counting it as a regression.
- SKILL.md is at the 100,000-character limit, so add new orion lessons to the `references/` files, not to SKILL.md.
