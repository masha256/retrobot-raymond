# SDD ledger — plan: docs/superpowers/plans/2026-11-29-orion-transfer-flow-beacon-ignore.md
Linear: RET-240

Plan approved by Mike 2026-11-29 ("Approved, before merging wait for coordination with other in progress work trees").
Ruling: execution method = subagent-driven (my recommendation; Mike's approval named no method) — cost if wrong: extra review seats only.
Ruling: delegate_task has no per-dispatch model parameter; SDD model tiers can't be applied, every child runs the session model — cost: spend only.
Ruling: merge gate — PR opens as ready but is NOT merged and no stage deploy until coordinated with in-flight worktrees (ret-20-aero-pool-scan holds R4/RET-205 release) per Mike — cost if wrong: delay only.
Baseline (main dab0844 + spec/plan docs): full suite 9 failures in tests/db/{purge,reprice,supplyLevels}.test.ts; those 3 files alone 49/49 pass -> load flakes, not regressions. typecheck clean.

## Preflight scan
| Rows | Produces / consumes | Finding |
|---|---|---|
| T1 -> T2 | beaconOf(code): string|null, fixture tests/fixtures/ingest/beacon-proxies.json | consistent names |
| T2 -> T3 | from_ignore_beacons_of key, FlowGroup.ignoreBeaconsOf | consistent |
| T1 -> T3 | fixture beacon_proxy_a19acc | consistent |
| T1 self | 1024-byte pad test: 283+741 = 1024 -> match; cap test >1024 -> null | consistent with "at most 1024" |
| T2 self | `from_any` test edits the scan like existing test ~L203; no-getCode test: scanner throws at openDayScanner, how it surfaces in fetchAsset unknown -> brief allows either | Ruling: implementer asserts whatever surface the existing clone no-getCode path gives (if none tested, assert the scan's failure carries the message) — cost: weaker assertion form only |
| T3 self | hash read from failing test then pinned (not a golden-from-code issue: hash pins are regression pins) | ok |
| T4 | controller-only | ok |
Task 1: dispatched implementer sa-0-85a1af92 (deleg_728aa6c1), BASE 109cc3c
Task 1: implementer DONE d7d6d4c (5/5 file, full suite 2182 pass); dispatched reviewer sa-0-ef1226ef (deleg_616d3f7f), range 109cc3c..d7d6d4c
Task 1: minor (deferred): the overlap branch (lastIndex = index+1) isn't covered by any test; it would need contrived bytecode
Task 1: minor (deferred): the module-level /g regex depends on a manual lastIndex reset; matchAll would be cleaner (polish)
Task 1: complete (commits 109cc3c..d7d6d4c, review clean)
Task 2: dispatched implementer sa-0-7de65abc (deleg_a2e4d8a6), BASE d7d6d4c
Task 2: implementer DONE c989f2f (full suite 2191 pass); tokenBackfill shares openDayScanner so it ignores beacons too (same as clones)
Task 2: dispatched reviewer sa-0-0c488de6 (deleg_87f16e20), range d7d6d4c..c989f2f
Task 2: minor (carry to T3): stale "clone detection" comments at src/ingest/transport/rpc.ts:87 and tests/helpers/fetchHarness.ts:62; they should name from_ignore_beacons_of too
Task 2: minor (deferred): codeOf caches raw bytecode, not parsed {impl, beacon}; memory only (senders are few)
Task 2: minor (deferred): the listed-beacon test doesn't assert getCode === 1; the one-code-read test covers the cache
Ruling: the reviewer's ⚠️ "no other asset hash moves / mini pin" is pinned by T3 Step 4 (full suite, every asset hash pin) and was already green in T2's full run (2191 pass) — cost if wrong: caught by T3's suite
Task 2: complete (commits d7d6d4c..c989f2f, review clean)
Task 3: dispatched implementer sa-0-75215a61 (deleg_5b5ece44), BASE c989f2f
Task 3: implementer DONE_WITH_CONCERNS e6fe550 (re-pinned second VVV pin in tests/config/load.test.ts:359; tests/cli/purge.cli.test.ts flaked once, then passed 3/3 alone)
Task 3: dispatched reviewer sa-0-6e29a52d (deleg_a4928a95), range c989f2f..e6fe550
Ruling: the final whole-branch review and its one fix wave run BEFORE T4's prod-copy proof, so the proof exercises reviewed code — cost: none
T4 prep: OLD side = own detached worktree .worktrees/proof-old-ret240-dab0844 (rel-2026.11.28.1 had no dist; didn't touch another session's worktree), npm ci + build OK
Ruling: T3 reviewer ⚠️ "a new Venice burner still raises" is pinned by T2's tests in tests/ingest/flow.ignore.test.ts ("an unlisted beacon's proxy still raises", "control: a new plain contract and a new EOA still raise") — cost if wrong: a hidden burner, re-checked by the T4 proof (non-family unlisted identical OLD vs NEW)
Task 3: minor (deferred): in vvv.ingest.test.ts:212/218, `before` isn't filtered by sink (it works because VVV has one flow group, asserted)
Task 3: minor (deferred): the BEACON_PROXY_CODE one-liner at vvv.ingest.test.ts:154 is long
Task 3: minor (recommend final wave): tests/cli/purge.cli.test.ts is a flake not on the known list (failed once in the full run, 3/3 alone); track it, no code change in this branch
Task 3: minor (deferred): no VVV-level negative case (T2 covers it)
Task 3: complete (commits c989f2f..e6fe550, review clean)
Final review: dispatched sa-0-7ad45c65 (deleg_127fa1c0), range dab0844..e6fe550
Final review: Approved, 0 Critical/Important. All deferred minors stay deferred; all rulings sound. No shared files with ret-20-aero-pool-scan (it sits at main dab0844). Only VVV's hash moves across 13 assets (verified).
Ruling: no final fix wave. The only new suggestion, a VVV-level negative test (Minor #3), is optional hardening already covered on the mini asset by T2, and the T4 proof checks non-family unlisted senders on real data — cost if wrong: one missing regression test
T4: prod_copy.py started 03:50Z (proc_3c6550fea8ca) -> $TMPDIR/ret240; log workspace/orion/ret-240/proof/copy.log
Mike (thread, human turn): main has the latest from the other build; clear to merge to main and ship to stage for soak after review. Merge gate lifted.
T4 proof PASS (workspace/orion/ret-240/proof/verdict.json). Prod copy p2proof_20261130t034956z (196,624 rows, observation sums equal). `data fetch vvv --backfill-days 3 --dry-run --json`, OLD dab0844 vs NEW e6fe550, days 2026-11-27..29:
- 9 flow rows identical (flow_usd.burn 26,733.54 / 26,179.16 / 26,887.92; flow_tokens.burn 1,003.95 / 994.55 / 1,055.90; burn_programmatic = burn).
- OLD: 4 unlisted (0x6a98…4644, 0xc548…20a6, 0xcb07…7ef7 = #66, 0xc516…4e54), all 4 matching a listed beacon by getCode. NEW: 0 unlisted, note "4 from ignored beacon proxies". 0 non-family on both sides.
- The level rows differ only by spot-read time (04:04:40 vs 04:05:43), which is expected.
- OLD anomalies = 4 unlisted_sender + revenue_disclosure_stale; NEW = revenue_disclosure_stale only.
Cleanup done (schema dropped, scratch dir removed).
Task 4: complete
Ship: main ff dab0844..e6fe550 pushed over HTTPS (ls-remote e6fe550); tag orion-2026.11.30.1 (3bd6f86 -> e6fe550) pushed; build.sh started. Stage and prod were both on 2026.11.28.1 (no other soak in flight).
build.sh orion-2026.11.30.1: 2193 passed | 1 skipped (162 files); tarball sha256 6323913…c8c2.
deploy.sh stage orion-2026.11.30.1: exit 0, stage moved from 11.28.1 to 11.30.1, no migrations, daemon heartbeat on the new tag 04:10:42Z. Next levels 06:15Z, nightly 2026-12-01 02:45Z.
Soak cron e2fb64f34263 left paused: per Mike, a .2 (another feature plus this one) replaces .1 on stage in about 20 minutes and owns the soak.
