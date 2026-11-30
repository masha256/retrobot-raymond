# Task 1 (RET-246) review — a0b3ecb (base ff28a4c)

### Spec Compliance

- ✅ Spec compliant.
  - Options and `SetOpts` fields: data.ts:46-48, 97-103.
  - Guard order matches the spec §1 table and brief steps 1-8: data.ts:56-74. It is called after `unknown_metric` and before `missing_period_days`/`unexpected_period_days` (data.ts:109, 111-119), so a flow gets `flow_not_allowed` (test diff:275-276).
  - The codes are exactly the nine from the plan, plus `by_required` (data.ts:110). The blank check uses `.trim()`, so `''` and `'  '` are both refused (tests diff:319-320).
  - Manual metric = `def.source === undefined` (data.ts:57). `type: derived` is a `source` variant (src/config/sources.ts:128, schema.ts:17), so it is refused too. Flows are refused at data.ts:60.
  - Registry: a null row or `state === 'missing'` gives `asset_not_registered` (data.ts:154-162). `paused`/`inactive` pass. This check runs before the dry-run short-circuit, so a dry run checks the registry too (test diff:308).
  - Dry run: `insertObservation` is skipped (data.ts:163). Output is `{ dryRun: true, observation: input }` with all eleven fields the spec lists (data.ts:140-152, 166). The text form matches the spec (data.ts:167).
  - DB untouched (Review Focus): the row count is unchanged, and after a real write the real row's `superseded_by` stays null (tests diff:257, 264, 268-270).
  - Default path: `approvedBy` is `opts.by ?? 'user (data set)'` (data.ts:139). The output call is unchanged (data.ts:171). The existing default-provenance test is untouched (diff:186-187).
  - Task 2's argv shape (`--at <day>T00:00:00.000Z ... --manual-only --by <who> [--dry-run] --json`) matches BASE (tests diff:197-200).
- Deviations from the brief: both are justified fixture fixes, and the behaviour is unchanged.
  - The sourced fixture uses `constant` because `http_json` is an invalid primary source for a required metric (tests diff:288-293).
  - The `missing` UPDATE also nulls `paused_from` to satisfy the CHECK constraint (tests diff:312).
  - The commit says RET-246, not the brief's RET-241, as the dispatch instructed.
- ⚠️ Cannot verify from diff: the brief/report has one extra case ("a flow without --period-days", diff:276). It is test-only and harmless.

### Strengths

- The guard is a small pure function with clear, actionable messages. Every message starts with `--manual-only:` and names the flag to fix (data.ts:56-74).
- The `insertObservation` input is built once and shared by the dry-run and real paths (data.ts:140-152). The printed row cannot drift from the inserted one.
- The registry check sits inside the same `withDb` as the insert. A dry run therefore exercises exactly the checks a real write runs, up to `insertObservation` (data.ts:153-164).
- The tests hit the real DB and the real CLI, with no mocks:
  - every refusal asserts that the row count is unchanged (diff:297-299);
  - superseding is checked through `superseded_by` (diff:236-237);
  - the Review Focus items each have a direct assertion (diff:268-270, 302-316).
- Each test gets a fresh `home` (cli.test.ts:22-25), so the per-test YAML rewrite at diff:295 cannot leak into other tests.

### Issues

#### Critical (Must Fix)
None.

#### Important (Should Fix)
None.

#### Minor (Nice to Have)

1. **data.ts:140-152, 163: `--dry-run` skips `insertObservation`'s own validation.**
   - What's wrong: `toIso` on `observedAt`/`fetchedAt` and `checkedProvenance` (src/db/observations.ts:141, 169-173, 215-217) don't run in a dry run. Without `--manual-only`, `data set ... --at yesterday --citation https://… --dry-run` prints a "would record" row that the real write refuses with `invalid_timestamp`.
   - Why it matters: the spec says `--dry-run` "runs every check", and here a dry run passes where the real write fails.
   - Task 2 is not affected. Under `--manual-only`, `invalid_at` uses `Date.parse`, which accepts exactly what `toIso` (`new Date`) accepts, so the gap can't be reached on the remote path.
   - Fix (optional): export a `validateObservationInput` from observations.ts and call it before the dry-run return.
2. **data.ts:143, 166: the dry-run `observation.observedAt` is `--at` as typed, not normalised.** The stored value would be `toIso(--at)`. The two are identical for Task 2's canonical `…T00:00:00.000Z` input, but `--at 2026-06-20` would print a different string from the one the row stores. Fix: normalise it with the same helper as item 1.
3. **data.ts:68: `invalid_at` accepts any `Date.parse`-able string, not just an ISO instant.** For example, V8 accepts `June 20 2026`. The spec wording is "doesn't parse as an ISO instant". This matches what `insertObservation` itself accepts, and orion-remote enforces `DAY_RE` upstream, so this is cosmetic. Tighten it with an ISO regex only if the CLI check should stand alone.
4. **data.ts:144-145: on the default path, `parseNumber(value / --period-days)` now runs before `withDb` instead of inside it.** The error code and message are unchanged. The only observable change is when the DB is unreachable and the value is also invalid: you now get `invalid_number` instead of a connection error. This doesn't materially break the "byte for byte" constraint; noted for the record.
5. **data.ts:167: without `--citation`, the text dry-run line would end in `null`.** It can't be reached today, because `disclosedProvenance` throws `citation_required` first (src/provenance/types.ts:107). It is fragile if that ever changes, so guard with `?? ''` or leave as is.
6. **Test gaps:**
   - tests diff:263: the dry run without `--manual-only` checks only the row count, not its JSON output.
   - Spec §1 says an `inactive` asset is accepted, and no test covers it.
   - No test calls `--by` with `--dry-run` without `--manual-only` (low value).

   All three are coverage polish.

### Assessment

**Task quality:** Approved

**Reasoning:** The guard, the registry check, `--by` and `--dry-run` match spec §1 and the brief. The Review Focus items (dry run touches nothing, paused accepted, missing/unregistered refused) are implemented and each one is asserted against the real DB. The remaining gaps are the dry run's partial validation parity off the `--manual-only` path and some test-coverage polish. Neither affects Task 2's call.

Checks run (read-only):
- Named risk: is `type: derived` a `source`? Confirmed at src/config/sources.ts:128 and schema.ts:17.
- Named risk: does dry-run parity differ from `insertObservation`'s checks? Read src/db/observations.ts:141-173 and 215-217, then compared `toIso` with `Date.parse`.
- Named risk: does the per-test YAML rewrite leak into other tests? cli.test.ts:22-25 creates a fresh home per test.
- Named risk: what does `disclosedProvenance` check? It throws `citation_required` on a missing citation (src/provenance/types.ts:103-113).
- No tests re-run.
