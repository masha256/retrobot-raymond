# Final-review re-review — da7dba3..38f159c (RET-241)

### Finding Verdicts

- **1. IMPORTANT: `config.metrics[metric]` resolved inherited Object.prototype members (constructor/__proto__/toString), passing unknown_metric and the --manual-only guard and writing a confirmed row** — ADDRESSED. src/cli/commands/data.ts:218 now `Object.hasOwn(config.metrics, metric) ? config.metrics[metric] : undefined`, so the `!def` check at :219 throws `unknown_metric` before `manualOnlyGuard` (:220) and before any write, on both paths. Test tests/cli/cli.test.ts:275-281 `it.each(['constructor','__proto__','toString'])` runs `build({metric})` (BASE includes `--manual-only`, :172) and the same args with `--manual-only` filtered out, asserting `unknown_metric` both times and an unchanged `observationCount`. Fix report shows 3/3 failed pre-fix (rows written) and 39/39 after. `Object.hasOwn` is fine under tsconfig target ES2022; typecheck reported clean.
- **2. Minor: `flow_not_allowed` message circular for a level metric given --period-days** — ADDRESSED. src/cli/commands/data.ts:51-56 splits the check: flow → `metric "x" is a flow; only a level or schedule metric takes a hand-entered disclosure`; --period-days on non-flow → `--manual-only: drop --period-days; it applies only to flow metrics`. Code is `flow_not_allowed` in both, same order (flow first), so the existing cases at tests/cli/cli.test.ts:248-250 are unchanged.
- **3. Minor: orion-remote docstring should say --note becomes source_detail (--detail)** — ADDRESSED. scripts/provision/files/orion-remote:34 `--note becomes the row's source_detail (passed as --detail);`, matching the mapping at :533 `opt(o, 'note', '--detail')`.

### New Breakage in the Fix Diff

None. Behavior changes only for inherited names, and those now get `unknown_metric`. A flow given `--period-days` under --manual-only still hits the flow branch first, so its message and code stay the same.

### Out-of-Scope Observations

None.

### Verdict

**Fix round:** All findings addressed, no new Critical/Important breakage.
