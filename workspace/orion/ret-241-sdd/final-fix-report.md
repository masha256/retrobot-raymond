# Final-review fix report — ret-241-remote-data-set (RET-241)

Commit: 38f159c on da7dba3.

## Changes
1. Important — src/cli/commands/data.ts `data set`: metric lookup is own-property only
   (`Object.hasOwn(config.metrics, metric) ? config.metrics[metric] : undefined`), so `constructor`, `__proto__`,
   `toString` get `unknown_metric` on both the --manual-only and plain paths. METRIC_RE in orion-remote unchanged.
   TDD: new cli.test.ts `it.each(['constructor','__proto__','toString'])` in the `data set --manual-only` block asserts
   `unknown_metric` with and without --manual-only and an unchanged observations count. Before the fix: 3 failed
   (each wrote a confirmed row, e.g. metricKey "toString"); after: pass.
2. Minor — manualOnlyGuard `flow_not_allowed` split into two messages (same code):
   flow: '--manual-only: metric "x" is a flow; only a level or schedule metric takes a hand-entered disclosure';
   --period-days on a non-flow: '--manual-only: drop --period-days; it applies only to flow metrics'.
3. Minor — orion-remote docstring (data set): "--note becomes the row's source_detail (passed as --detail)".

## Verification (ORION_TEST_DATABASE_URL=postgresql://orion_dev@/orion_test?host=/var/run/postgresql)
- `npx vitest run --maxWorkers=1 tests/cli/cli.test.ts -t "Object.prototype"` (pre-fix): 3 failed | 36 skipped (39)
- `npx vitest run --maxWorkers=1 tests/cli/cli.test.ts`: 1 file, 39 passed (39)
- `npx vitest run --maxWorkers=1 tests/release/orionRemote.test.ts`: 1 file, 2 passed (2)
- `python3 scripts/provision/test/test_orion_remote.py`: Ran 72 tests, OK
- `npm run typecheck` (tsc --noEmit): clean
- __pycache__ under scripts/provision removed; only the 3 files above staged (node_modules untouched).
