### Task 1: `orion data set` gains `--by`, `--dry-run`, `--manual-only` — RET-246

**Files:**
- Modify: `src/cli/commands/data.ts` (`SetOpts`, the `set <asset> <metric> <value>` command, lines ~29-37 and ~167-210)
- Test: `tests/cli/cli.test.ts` (a new `describe('data set --manual-only / --by / --dry-run', ...)` block beside the
  existing `data set` tests near line 150)

**Interfaces:**
- Consumes: `getRegistryRow(db, id): Promise<RegistryRow | null>` from `src/db/registry.ts` (`state: 'inactive' |
  'active' | 'paused' | 'missing'`); `disclosedProvenance`; `insertObservation`; `OrionError(code, message)`.
- Produces, for Task 2: the CLI accepts
  `data set <a> <m> <v> --at <iso> --citation <url> --quote <text> [--detail <t>] --manual-only --by <who> [--dry-run] --json`.
  - With `--json` and `--dry-run`, it prints `{"dryRun": true, "observation": {...}}`.
  - With `--json` alone, it prints the inserted observation, the same shape as today.

Test fixture: MINI_ASSET_YAML (tests/helpers/assets.ts, not modified) has no `source` on any metric, so
`revenue_run_rate_usd` (level) is a manual metric and `flow_usd.fees` the flow. For `not_manual_metric`, the test
first rewrites `mini.yaml` as `MINI_ASSET_YAML.replace('price_usd: { type: level, unit: usd, staleness_days: 3,
critical: true }', "price_usd: { type: level, unit: usd, staleness_days: 3, critical: true, source: { type: http_json,
url: 'https://example.com/p', path: price } }")`, asserts that the replace changed the text, and then writes
`price_usd`. Seed the registry in the block's `beforeEach` with
`orion('asset', 'registry', 'seed', '--all', '--reason', 't', '--by', 'mike')`.
The valid base args are:
`['data','set','mini','revenue_run_rate_usd','200000000','--at','2026-06-20T00:00:00.000Z','--citation','https://x.com/a/status/1','--quote','crossed $200m','--manual-only','--by','raymond','--json']`.

- [ ] **Step 1: Write the failing tests**

```ts
it('--manual-only writes a confirmed disclosure with --by as approved_by', async () => {
  const o = JSON.parse(await orion(...BASE));
  expect(o).toMatchObject({ status: 'confirmed', citationUrl: 'https://x.com/a/status/1', value: 200000000 });
  expect((await getProvenanceByIds(testDb(), [o.id]))[0]).toMatchObject({ method: 'disclosed', sourceType: 'disclosure',
    locator: { approved_by: 'raymond', citation_url: 'https://x.com/a/status/1' } });
  const shown = JSON.parse(await orion('data', 'show', 'mini', 'revenue_run_rate_usd', '--json'));
  expect(shown[0]).toMatchObject({ id: o.id, value: 200000000 });
});
it('re-running at the same --at supersedes, one active row', ...);   // data show lists exactly one active row, the second id
it('--dry-run writes nothing and prints the row', ...);
  // count(*) of observations unchanged. The JSON is { dryRun: true, observation: { assetId: 'mini',
  // metricKey: 'revenue_run_rate_usd', value: 200000000, status: 'confirmed', citationUrl, quotedText: 'crossed $200m' } }.
  // A dry run after a real write leaves the real row's superseded_by null.
it.each([
  ['a sourced metric', { metric: 'price_usd', sourced: true }, 'not_manual_metric'],  // sourced: rewrite mini.yaml first (fixture note)
  ['a flow', { metric: 'flow_usd.fees', extra: ['--period-days', '30'] }, 'flow_not_allowed'],  // a flow is refused before the period-days rule
  ['--period-days on a level', { extra: ['--period-days', '30'] }, 'flow_not_allowed'],
  ['--provisional', { extra: ['--provisional'] }, 'provisional_not_allowed'],
  ['no --at', { drop: '--at' }, 'at_required'],
  ['a bad --at', { at: 'yesterday' }, 'invalid_at'],
  ['a future --at', { at: '<AS_OF + 1 day ISO>' }, 'at_in_future'],
  ['an http citation', { citation: 'http://x.com/a' }, 'citation_not_https'],
  ['no citation', { drop: '--citation' }, 'citation_not_https'],
  ['a blank quote', { quote: '   ' }, 'quote_required'],
  ['no quote', { drop: '--quote' }, 'quote_required'],
])('--manual-only refuses %s', async (_n, change, code) => {
  await expect(orion(...build(change))).rejects.toThrow(expect.objectContaining({ code }));
  // no row written
});
it('--manual-only refuses an unregistered or missing asset and accepts a paused one', ...);
  // An asset YAML 'two' written after the seed is refused with asset_not_registered. After
  // `asset pause mini --reason t --by mike` the write still succeeds. State 'missing': update the row with
  // testDb() SQL, `UPDATE asset_registry SET state = 'missing' WHERE asset_id = 'mini'`, then expect asset_not_registered.
it('--by blank is refused; without the new flags approved_by stays "user (data set)"', ...);
  // by_required. The existing test at line ~153 already pins the default; this test adds '--by', '  '.
```

`build(change)` is a small local helper over BASE (replace `--at`/`--citation`/`--quote` values, drop a flag with its
value, append `extra`, swap the metric).

- [ ] **Step 2: Run them to see them fail**

Run: `npx vitest run tests/cli/cli.test.ts -t "manual-only|dry-run|--by"`
Expected: FAIL (`unknown option '--manual-only'`).

- [ ] **Step 3: Implement in `src/cli/commands/data.ts`**

`SetOpts` gains `by?: string; dryRun?: boolean; manualOnly?: boolean`. Add the options `--by <who>`, `--dry-run` and
`--manual-only` (help text from the spec §1).

In the action, after the existing unknown-metric check, run a `manualOnly` guard in table order:

1. `def.source !== undefined` → `not_manual_metric`.
2. `def.type === 'flow' || periodDays !== undefined` → `flow_not_allowed`.
3. `provisional` → `provisional_not_allowed`.
4. No `--at` → `at_required`.
5. `Number.isNaN(Date.parse(at))` → `invalid_at`.
6. `Date.parse(at) > ctx.now().getTime()` → `at_in_future`.
7. `!citation?.startsWith('https://')` → `citation_not_https`.
8. `!quote?.trim()` → `quote_required`.

The guard runs before the existing flow and period-days checks, so a flow under `--manual-only` gets
`flow_not_allowed`. Then:

- `--by`: if given and blank → `by_required`. `approvedBy` is `opts.by ?? 'user (data set)'`.
- Inside `withDb`: with `manualOnly`, `getRegistryRow(db, assetId)`; a null row or `state === 'missing'` →
  `asset_not_registered`.
- Build the `insertObservation` input once. With `dryRun`, return `{ dryRun: true, observation: input }` without
  inserting. Text form: `would record: ${assetId} ${metric} = ${value} at ${observedAt} (${status}) ${citationUrl}`.
- Otherwise insert, with output exactly as today.

Every message names the flag to fix, e.g. `--manual-only: metric "x" has a source (fetched); only a metric with no
source takes a hand-entered disclosure`.

- [ ] **Step 4: Run the tests**

Run: `npx vitest run tests/cli/cli.test.ts`, then `npx tsc --noEmit -p tsconfig.json`.
Expected: all PASS (old `data set` tests included); tsc clean.

- [ ] **Step 5: Commit**

```bash
git add src/cli/commands/data.ts tests/cli/cli.test.ts
git commit -m "feat(cli): data set --manual-only, --by, --dry-run (RET-241)"
```

