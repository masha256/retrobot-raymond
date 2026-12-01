# SDD ledger — plan: docs/superpowers/plans/2026-11-29-orion-remote-data-set.md
Linear: RET-241

Branch ret-241-remote-data-set, base origin/main e6fe550; spec fe4414f, plan ff28a4c. Tasks: T1 = RET-246, T2 = RET-247.
Env: node_modules symlinked from ret-240's (identical lock); ORION_TEST_DATABASE_URL='postgresql://orion_dev@/orion_test?host=/var/run/postgresql'.
Baseline: tests/cli/cli.test.ts 19 passed; test_orion_remote.py 67 OK.

## Pre-flight scan

| pair / task | produces vs consumes | finding |
|---|---|---|
| T1 -> T2 | T1 CLI flags `--manual-only --by --dry-run`, `--detail`, `--at` ISO; T2 argv uses exactly those | consistent |
| T1 self | tests: 9 codes + by_required; code guard order (table) runs before the existing flow check, so a flow gets flow_not_allowed | consistent; fixture note says MINI has no sources, the sourced case rewrites mini.yaml |
| T2 self | refusal list vs checks: `--value ''` refused by pattern (empty); `--note ''` by text_value; `--for 'mike; id'` by WHO_RE; `--by`/`--provisional`/`--manual-only` unknown flags | consistent |
| T2 self | `text_value` refuses a leading '-' and parse() refuses a flag value starting with '-' | a quote starting with '-' is refused; accepted (spec says text_value) |

Ruling: none needed.
Task 1: dispatched implementer sa-0-b5d8a807 (BASE ff28a4c)
Mike 2026-11-29 20:15 PT: after finishing, cut orion-2026.11.30.2 from latest main to staging so RET-244 (orion-2026.11.30.1, already on stage) and this soak together tonight. Checked: branch base e6fe550 == origin/main == orion-2026.11.30.1, no rebase needed; re-check origin/main before tagging. Next stage nightly 2026-12-01T02:45Z (18:45 PT 11-30).
Mike 2026-11-29: GO to merge + deploy orion-2026.11.30.2 to stage if task + final reviews pass. He re-runs orion-host.sh tomorrow (11-30) morning PT; stage verb test after that.
Task 1: implementer DONE_WITH_CONCERNS a0b3ecb (36/36 cli, 334/334 cli+db); concerns: constant-source fixture, paused_from null for missing, dry-run skips insertObservation's own checks, dry-run prints --at as typed
Task 1: review spec OK, quality approved, 0 Critical/Important
Task 1: minor (deferred): dry-run skips insertObservation's own validation (invalid_timestamp, finite value, provenance) — only reachable without --manual-only
Task 1: minor (deferred): dry-run observedAt echoes --at as typed, not normalised ISO
Task 1: minor (deferred): invalid_at accepts any Date.parse string (orion-remote pins the format first)
Task 1: minor (deferred): value/--period-days parsed before DB open (ordering only vs DB-unreachable)
Task 1: minor (deferred): text dry-run line prints null citation (unreachable today)
Task 1: minor (deferred): test gaps: no-manual-only dry-run output unasserted; inactive asset acceptance untested
Task 1: complete (commits ff28a4c..a0b3ecb, review clean)
Task 2: dispatched implementer sa-0-dffeb5d2 (BASE a0b3ecb)
Task 2: implementer DONE da7dba3 (72 OK python, 38 vitest)
Task 2: review spec OK, quality approved, 0 Critical/Important; ⚠️ (CLI accepts --detail with --manual-only --by --dry-run --json) resolved by controller: scratch vitest ran the exact T2 argv dry + real, PASS (file removed)
Task 2: minor (deferred): test_orion_remote.py:346-347 cmds[13]/[14] index-coupled assertions
Task 2: minor (deferred): today/tomorrow computed in test process (UTC-midnight flake window)
Task 2: minor (deferred): https_url lets C1 / zero-width / bidi chars through (argv-safe; cosmetic)
Task 2: minor (deferred): quote/note starting with '-' refused (text_value; spec-conformant)
Task 2: complete (commits a0b3ecb..da7dba3, review clean)
Final review: NOT ready — Important: config.metrics[metric] prototype lookup (constructor/__proto__ pass unknown_metric + manual-only, reachable over ssh); minors: flow_not_allowed msg circular for level+--period-days; docstring doesn't say --note -> --detail. Deferred minors triaged: all 10 ok to defer. Fix wave dispatched (BASE da7dba3).
Final fix: 38f159c (cli 39/39, orionRemote 2/2, py 72 OK, typecheck clean)
Final re-review: 3/3 ADDRESSED, no new breakage. Final review clean.
Shipped: PR #1 opened; main ff 38f159c (Mike's pre-approved merge); tag orion-2026.11.30.2 (6e75eee -> 38f159c) pushed; build.sh running (log workspace/orion/ret-241-sdd/build-orion-2026.11.30.2.log)
Build: orion-2026.11.30.2 2213 passed/1 skipped, tgz sha256 022f2947bcbd0d14cccc80c0467650b87e8cfd5deaa2cb3d9a41ffab374b8d59
Stage: deploy.sh stage orion-2026.11.30.2 EXIT 0 (from .1; migrations none; registry none); daemon heartbeat on .2; old orion-remote refuses `data set` (64) as expected until orion-host.sh re-run.
Provision snapshot for Mike: /home/hermes/orion-provision-38f159c/provision (orion-remote sha256 13d3132c3b33e6ed608b28466725a49eb25ba847c856b5479f07995788d2f797)
Next: Mike orion-host.sh (11-30 AM PT) -> stage dry run + real write VVV $200M -> data show -> nightly 2026-12-01T02:45Z re-keys stale check -> soak script -> deploy.sh prod (Mike go) -> prod write -> resolve 36.
Mike orion-host.sh re-run: SELF-CHECK 61 passed, 0 failed. New orion-remote live on stage+prod (lists "data set"); prod still on orion-2026.11.28.1.
Stage soak nightly 2026-12-01T02:45Z on .2: done, no failed sources.
Stage: dry run OK (approved_by 'mike via raymond'); refusals over ssh OK (constructor unknown_metric; usage_index/flow not_manual_metric; 1e8 64; 2099 64); real write obs 35298 confirmed 200000000 @2026-11-24, in data show.
Stage: run-now refresh vvv job 1351640 done, anomalies_raised [] ; #36 not re-raised (last_seen 02:48Z unchanged). usage_index 11-24 23046 -> 12-01 23870 (+3.6%, < 30%).
Prod (Mike go): deploy.sh prod orion-2026.11.30.2 EXIT 0 (from .28.1, migrations none, SOAK OK). Dry run OK; write obs 35294 confirmed 200000000 @2026-11-24 (in data show above 28638). resolve 36 -> resolved. run-now refresh vvv job 1180601 done, anomalies_raised []; no new stale anomaly. RET-241 DONE.
