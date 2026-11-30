# Final whole-branch review — ret-241-remote-data-set (RET-241)

Range: e6fe550..da7dba3 (spec fe4414f, plan e6f4fc6/ff28a4c, T1 a0b3ecb, T2 da7dba3). I reviewed it read-only, in one
pass, myself. Targeted checks ran in a scratch copy under $TMPDIR (since deleted), against
`ORION_TEST_DATABASE_URL=postgresql://orion_dev@/orion_test?host=/var/run/postgresql`. The worktree was not modified,
apart from this file.

## Strengths

- **The cross-task contract matches.** orion-remote `v_data` `set` (orion-remote:522-533) emits
  `data set <a> <m> <v> --at <day>T00:00:00.000Z --citation <u> --quote <q> [--detail <n>] --manual-only --by <who> [--dry-run] --json`.
  Every element is an option that T1 declares (data.ts `set` command). The program has no global options and no
  `passThroughOptions`/`allowUnknownOption`, so commander cannot route any of these to another parser.
- **The forced command is sound.**
  - Caller text reaches node only as single argv list elements: `run()` calls `subprocess.run(list)`, with no shell.
  - Every caller-supplied element is either the value after a fixed flag or a positional checked by `ASSET_RE` or
    `METRIC_RE`.
  - `parse()` refuses any word that starts with `-` and is not a declared flag. It also refuses a flag value that
    starts with `-`, and `text_value` refuses a leading `-` in the quote and the note. So no caller word can become a
    CLI option.
  - `remote.log` gets only `verb argc result` (`log_call`, :1196). The test asserts that the log has no asset, metric,
    value, URL or quote text.
  - Every refusal raises `Refused` before `passthrough`. The test asserts zero node calls across 46 refusal commands,
    and pins the decoy-shell marker.
- **The row meets migration 0006.** `disclosedProvenance` gives `method=disclosed`, `source_type=disclosure`.
  `citation_url` comes from `--citation`, which is required twice: by orion-remote and by the CLI guard (and again by
  `disclosedProvenance`). `status` is `confirmed`, because the guard refuses `--provisional`. So
  `observations_disclosure_citation` (`source_type <> 'disclosure' OR citation_url IS NOT NULL …`) always holds.
  Scratch run: the DB row reads `method=disclosed, source_type=disclosure, citation_url set, status=confirmed`.
- **ingest step 7 will pick the row up.**
  - run.ts:691-702 filters `listActiveObservations(vvv, revenue_run_rate_usd)` to confirmed rows
    (`allow_provisional` is off for VVV). `latestLevel` then takes the newest `observedAt`.
  - `2026-11-24T00:00:00.000Z` is newer than `2026-10-14T00:00:00.000Z` and in the past, so it becomes the
    `dedupeKey`. The format matches obs 28638 and `toIso`.
  - #36 (key 10-14) will not be raised again. It stays open until `resolve 36`, as the spec says.
- **The default path has no regressions.**
  - Without the new flags, `approvedBy` is still `'user (data set)'` and the output lines are identical.
  - The existing `data set` tests still pass, and a new test re-pins the default `approved_by`.
  - The only behavioural difference is ordering: a bad `value`/`--period-days` now fails before the DB opens. See
    deferred minor 4.
- **The `--manual-only` rule matches today's configs.** I enumerated non-flow metrics with no `source` across all 13
  assets: exactly `hype.staker_emission_share` and `vvv.revenue_run_rate_usd`, as spec §1 says. So no derived or
  computed metric slips through on a missing `source` key.
- **Dry runs are well tested.** `--dry-run` still opens the DB and runs the registry check, and the tests prove three
  things: no row is written, nothing is superseded, and the check still applies to an unregistered asset.

## Issues

### Critical

None.

### Important

1. **`--manual-only` accepts Object.prototype keys as metrics. `constructor` and `__proto__` are reachable over ssh.**
   - File: src/cli/commands/data.ts:214 (`const def = config.metrics[metric]`), with orion-remote:130
     (`METRIC_RE = ^[a-z0-9_.]{1,64}$`).
   - What's wrong:
     - `config.metrics` is a plain object, so `config.metrics['constructor']` is `Object` and
       `config.metrics['__proto__']` is `Object.prototype`. Both are truthy and pass `unknown_metric`.
     - In `manualOnlyGuard`, `def.source` is `undefined` (so it passes `not_manual_metric`). `def.type` is
       `undefined`, which is not `'flow'`. So the guard passes, and `insertObservation` writes a confirmed disclosure.
     - Verified in a scratch vitest against the test DB: `data set mini constructor 1 --at … --citation https://x.com/a --quote q --manual-only --by raymond --json`
       and the same for `__proto__` and `toString` each wrote a confirmed `disclosed`/`disclosure` row with
       `metric_key` set to that key.
     - Both `constructor` and `__proto__` match `METRIC_RE`, so orion-remote passes them straight through on prod.
       `toString` is stopped only because it has a capital letter.
   - Why it matters:
     - The spec puts "only a metric with no source, defined in the asset config" in the CLI precisely because
       orion-remote can't check it. This is a hole in that rule on the prod write path.
     - A typo-free but hostile or mistaken call leaves a junk confirmed row for a metric that doesn't exist. Nothing
       raises an anomaly for it, and only `reject <id>` removes it.
     - It is not a privilege escalation: the caller already holds the deploy key.
     - The same lookup is also pre-existing on the default dev path.
   - Fix (a few lines, before the stage cut):
     - Use `const def = Object.hasOwn(config.metrics, metric) ? config.metrics[metric] : undefined;`.
     - Optionally harden the guard to refuse unless `def.type` is `level` or `schedule`.
     - Add a cli.test.ts case: `constructor` and `__proto__` under `--manual-only` must fail with `unknown_metric`,
       with no row written.
     - The 14 other `config.metrics[...]` lookups in src are read-side and out of scope (see below).

### Minor

1. **The `flow_not_allowed` message reads oddly for a level metric with `--period-days`.**
   - File: data.ts:51-53.
   - It prints "metric "x" is a level metric and --period-days is given; only a level or schedule metric without
     --period-days is accepted".
   - The text is correct but circular. "drop --period-days (a disclosure is a level)" would be clearer. Cosmetic.
2. **orion-remote's docstring for the verb doesn't name the `--detail` mapping.**
   - File: orion-remote:24-27.
   - `--note` becomes the row's `source_detail` (`--detail`). This is worth one word, because `data show` displays it
     as the detail. Docs polish.

## Triage of the ledger's deferred minors

| # | ledger minor | triage |
|---|---|---|
| T1-1 | dry-run skips insertObservation's own validation (finite value, period, provenance) | OK to defer. Over ssh the value is VALUE_RE-checked and `parseNumber` runs before the dry-run branch. The provenance comes from `disclosedProvenance`, which throws on a missing citation. Only a dev-CLI dry run without `--manual-only` is affected. |
| T1-2 | dry-run `observedAt` echoes `--at` as typed | OK to defer. orion-remote always sends the normalised `…T00:00:00.000Z`. |
| T1-3 | `invalid_at` accepts any `Date.parse` string | OK to defer. orion-remote pins `DAY_RE` + `fromisoformat`. On the dev CLI a loose string is a pre-existing behaviour of `--at`. |
| T1-4 | value / `--period-days` parsed before the DB opens | OK to defer. This is error ordering only: the same codes and the same exit. |
| T1-5 | text dry-run prints a null citation | OK to defer. It is unreachable: `disclosedProvenance` throws first. |
| T1-6 | test gaps (no-manual-only dry-run output unasserted; inactive asset untested) | OK to defer. The row count is asserted for the first. `inactive` takes the same `state !== 'missing'` branch as `paused`, which is tested. |
| T2-1 | test_orion_remote.py:1003-1004 `cmds[13]`/`cmds[14]` index-coupled | OK to defer. A wrong index fails loudly; it can't give a false pass. |
| T2-2 | today/tomorrow computed in the test process (UTC-midnight flake) | OK to defer. The window is the sub-second gap between the test computing today and the subprocess doing so. It is test-only. |
| T2-3 | `https_url` lets C1 / zero-width / bidi characters through | OK to defer. These stay single argv elements, so there is no injection. Display spoofing needs the trusted caller, and the stored URL is shown by `data show` for review. Tighten later with `str.isprintable()` + ASCII-only if wanted. |
| T2-4 | a quote/note starting with `-` is refused | OK to defer. This conforms to the spec, and the production quote ("Venice just crossed …") is unaffected. |

None of the deferred minors needs fixing before merge.

## Declined to judge

- The 14 other `config.metrics[key]` lookups in src (report, ingest, describe). They are read-side, driven by config
  keys rather than caller text, and outside this branch's diff. Only the `data set` lookup is on the new remote write
  path.
- Whether prod's registry has `vvv` in a state other than `missing`. I can't check prod from here. The rollout's
  `--dry-run` step (spec §5) surfaces `asset_not_registered` before any write.
- The `data set` race with a concurrent nightly (no run lock). This is pre-existing: `insertObservation` takes the
  asset lock in its transaction, and the spec doesn't ask for more.
- Unicode homoglyph and IDN citations. These are the policy question behind T2-3 and are not a code defect here.

## Recommendations

- Fix Important #1 and add its test before cutting orion-2026.11.30.2. It is a ~3-line change in T1's file and needs
  no orion-remote change, so `orion-host.sh` is unaffected.
- On stage, keep the planned dry run before the real write. It exercises the registry check against real data.

## Assessment

**Ready to merge? With fixes.** Only Important #1 needs fixing; no deferred minor blocks.

**Reasoning:** The cross-task argv contract, the forced command's security properties, the 0006 CHECK and the step-7
re-keying are all correct and tested. One real hole in the CLI's manual-only rule, prototype keys passing as metrics,
is reachable from the prod ssh verb. It should be closed with an `Object.hasOwn` lookup before the release is cut.
