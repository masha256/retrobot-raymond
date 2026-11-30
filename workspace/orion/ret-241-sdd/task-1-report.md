# Task 1 report — RET-246: `orion data set` gains `--by`, `--dry-run`, `--manual-only`

Status: DONE_WITH_CONCERNS (the concerns are minor; see the end)
Commit: a0b3ecb `feat(cli): data set --manual-only, --by, --dry-run (RET-246)` (on branch ret-241-remote-data-set)

## What I built
`src/cli/commands/data.ts`
- `SetOpts` gets `by?`, `dryRun?`, `manualOnly?`. New options `--by <who>`, `--dry-run`, `--manual-only`, each with help text.
- `manualOnlyGuard()` runs right after the unknown-metric check, before the existing flow and period-days checks.
  It checks in the spec's table order: not_manual_metric, flow_not_allowed (a flow, or `--period-days`),
  provisional_not_allowed, at_required, invalid_at, at_in_future (against `ctx.now()`), citation_not_https,
  quote_required. Every message starts with the flag to fix (`--manual-only: ...`).
- `--by`: a blank value is refused with `by_required`, with or without `--manual-only`. `approvedBy` is `opts.by ?? 'user (data set)'`.
- Inside `withDb`, with `--manual-only`: `getRegistryRow`. No row, or `state === 'missing'`, gives `asset_not_registered`.
  `paused` and `inactive` are accepted.
- The `insertObservation` input is built once. `--dry-run` skips the insert and prints `{ dryRun: true, observation: input }`
  (with `--json`) or `would record: <asset> <metric> = <value> at <observedAt> (<status>) <citation>`.
- Without the new flags, the output and `approved_by` are unchanged. The existing test at ~line 153 still passes.

`tests/cli/cli.test.ts`: a new nested `describe('data set --manual-only / --by / --dry-run')` with 17 tests. Its beforeEach
seeds the registry. The tests cover:
- a write with `--by` as `approved_by`, then `data show`;
- superseding at the same `--at` (one active row; the old row's `superseded_by` is the new id);
- `--dry-run`: JSON, text form, without `--manual-only`, and after a real write (the row count is unchanged and the real row's `superseded_by` stays null);
- 12 refusal cases, each checking that no row was written. I added "a flow without --period-days" to the brief's list;
- unregistered and missing assets are refused (also under `--dry-run`); a paused asset is accepted;
- a blank `--by` (`'  '` and `''`) is refused; the default stays `user (data set)`; `--by` also works without `--manual-only`.

## Deviations from the brief (both are fixture problems; the behaviour matches the brief and spec)
1. **The sourced-metric fixture in the brief is an invalid config.** Adding `source: { type: http_json, ... }` to `price_usd`
   makes `loadAsset` throw `invalid_asset_config` ("http_json cannot be the primary source of a required metric"), so the
   command never reaches the guard. I used `source: { type: constant, value: 1, note: test }` instead. The test still checks
   that the replace changed the text.
2. **`UPDATE asset_registry SET state = 'missing'` on a paused row breaks a CHECK constraint**
   (`(state = 'paused') = (paused_from IS NOT NULL)`). The test runs it after `asset pause`, so it also sets `paused_from = NULL`.

Commit message: I used RET-246, as the dispatch said. The brief's Step 5 says RET-241.

## Test commands (real output)
- RED: `npx vitest run --maxWorkers=1 tests/cli/cli.test.ts`: 17 new tests failed with `unknown option '--manual-only'`; the 19 existing tests passed.
- GREEN: `npx vitest run --maxWorkers=1 tests/cli/cli.test.ts`: **Tests 36 passed (36)**.
- `npx tsc --noEmit -p tsconfig.json`: exit 0.
- `npx vitest run --maxWorkers=2 tests/cli tests/db`: **Test Files 33 passed (33), Tests 334 passed (334)**.

## Self-review notes / concerns
- `--dry-run` runs the checks the spec lists (config, `--manual-only`, registry, `disclosedProvenance`). It does not run
  `insertObservation`'s own checks: `toIso` on `--at`, a finite value, and `checkedProvenance`. Without `--manual-only`, a
  dry run with a bad `--at` (e.g. `yesterday`) would print a row that the real write refuses with `invalid_timestamp`.
  Under `--manual-only` this can't happen, because the guard already rejects a bad `--at`. `parseNumber` still runs, so a
  bad value is refused in a dry run too. If Task 2 or a reviewer wants exact parity, the fix is to export a validate step
  from observations.ts.
- The dry-run `observation.observedAt` is `--at` exactly as typed, not normalised to ISO. The spec says "the row it would
  insert", which is the input. With `--manual-only` the test passes a full ISO string.
- A small ordering change on the default path: `parseNumber(value / --period-days)` now runs before the DB is opened, not
  inside `withDb`. The error code and message are the same. Only the order relative to a DB-connection failure changes.
- `--by` is accepted without `--manual-only` too, as spec §1 describes it as a general option.
