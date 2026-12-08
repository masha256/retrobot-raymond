# RET-274 evidence (2026-12-07)
Root cause: run.ts firstAdapterFlow is true on every HYPE run because flow_usd.reserve_yield (periodic payments) never
writes a fetch cursor -> ctx.backfillDays = 90 (DEFAULT_API_FLOW_BACKFILL_DAYS) on every nightly -> feeBuysByDay reads
93 days of reserve payments; 10-04 ($14.58M) and 11-03 ($15.92M) payments fall on days with no fills and no history
(af_buys_direct purged per R12) -> netReserve FIFO carries them onto the oldest fill days -> zeros.
Simulation of the 12-07 00:47Z run reproduces prod exactly (obs 12-05 0, 12-06 2.572M, 12-07 1.957M).
Files: af-fills-snapshot-20261207.json (20,000 fills, earliest 2026-11-23T06:46:40Z), af-reserve-payments-20261207.json,
prod-rows-20261207.json (sql-ro rows, af_fee_buys/af_fee_inflow obs>=11-25).

## Fix + rollout (2026-12-07, Mike chose fast track)
- Branch ret-274-hype-reserve-netting, commit 6066d48, PR https://github.com/masha256/orion/pull/3 (main untouched, 70d60cb).
- Tests: 3 new (netReserve unknownDay unit; adapter long-read scenario; HYPE e2e routine run reads today-10d), 1 changed
  (history test payment moved from unknown d-1 onto history d0). Full suite 2288 passed / 1 skipped.
- Live proof: live-proof.ts / live-proof.out (14-day read == prod's pre-bug 12-03 rows; 12-03 nets only its own payment).
- Tag orion-2026.12.07.1 (branch tag) built: tarball sha256 72bed66463e3d49ca3273a1a4775e5865794ab781fcbfb48df3432a64318653d.
  Build run 1 hit a timing flake (tests/agent/tools.test.ts, 6 s timeout under load ~4); passes alone; run 2 green.
- deploy.sh stage orion-2026.12.07.1 --branch ret-274-hype-reserve-netting: 19:46Z, no migrations.
- One-shot soak check cron ad0e2b855246 at 2026-12-07 20:15 PT (after the 02:45Z stage nightly), delivers to the Linear thread.
- Prod (needs Mike's go): ff main to 6066d48 over HTTPS; deploy.sh prod orion-2026.12.07.1 from a detached worktree of the tag;
  job run-now backfill hype --metrics flow_usd.af_fee_buys,flow_usd.af_fee_inflow --backfill-days 14.
  The backfill must run while the API's fills still reach back to day 11-27 (obs 11-28): ~12-09/12-10 at ~1.5 days/night.
  Fallback: af-fills-snapshot-20261207.json.
- Follow-up (not fixed): routine vs 14-day reads differ ~0.1% on days 12-04/12-05 (5.637 vs 5.643M): likely fundFills paging
  (`from = last + 1` at a page boundary shared by same-ms fills).

## Prod (2026-12-08, Mike: "Go for prod")
- Soak cron ad0e2b855246: SOAK OK (stage obs 12-02..12-08 non-zero, parity diffs explained).
- main ff 70d60cb..6066d48 over HTTPS; PR #3 merged. deploy.sh prod orion-2026.12.07.1 (from .worktrees/rel-orion-2026.12.07.1): exit 0, no migrations, soak gate OK.
- Earliest API fill at backfill time: 2026-11-25T12:38:40Z.
- job 1555868 backfill hype af_fee_buys,af_fee_inflow 14 days: done 19:22Z. Obs 11-28..12-06 restored (none 0); obs 11-28..12-05 = $23.40M.
