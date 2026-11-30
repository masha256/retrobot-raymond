### Task 2: orion-remote `data set` verb, tests and docs — RET-247

**Files:**
- Modify: `scripts/provision/files/orion-remote`:
  - the docstring verb list (lines 19-63);
  - new constants and checks beside `DAY_RE`/`text_value` (~lines 109-135, ~276-306);
  - `v_data` (~452-492): a `set` branch, and `"data set"` in the final refusal message.
- Test: `scripts/provision/test/test_orion_remote.py`, a new `class DataSetVerbTests(VerbTests)`, or methods in
  `VerbTests` (it sets a current release).
- Modify: `docs/ops/deploy.md` "## The ssh verbs (any release)" block (line ~1265); `docs/ops/daemon.md` verb block
  (line ~136).

**Interfaces:**
- Consumes: Task 1's CLI argv (above); the existing `parse`, `pattern`, `text_value`, `by_of`, `WHO_RE`, `ASSET`,
  `METRIC_RE`, `DAY_RE` and `passthrough`.
- Produces: `VALUE_RE`, `CITATION_MAX = 500`, `past_day(v) -> str` (DAY_RE + `datetime.date.fromisoformat` + not
  after `utc_now().date()`), `https_url(v) -> str`.

- [ ] **Step 1: Write the failing tests**

```python
Q = 'Venice just crossed $200m annualized revenue'
URL = 'https://x.com/ErikVoorhees/status/2125059544569274703'
BASE = f"data set vvv revenue_run_rate_usd --value 200000000 --observed-at 2026-11-24 --citation {URL} --quote {shlex.quote(Q)}"

def test_data_set_passes_through(self):
    self.assertEqual(self.last(BASE), ['data', 'set', 'vvv', 'revenue_run_rate_usd', '200000000', '--at', '2026-11-24T00:00:00.000Z',
                                       '--citation', URL, '--quote', Q, '--manual-only', '--by', 'raymond', '--json'])
    self.assertEqual(self.last(BASE + " --note 'Mike approved 2026-11-29' --for mike --dry-run"),
                     [..., '--quote', Q, '--detail', 'Mike approved 2026-11-29', '--manual-only', '--by', 'mike via raymond', '--dry-run', '--json'])
    self.assertEqual(self.last(BASE.replace('200000000', '0.25')), [...'0.25'...])   # a ratio (HYPE staker_emission_share)
    # flag order is free: --quote first, --value last, same argv

def test_data_set_quote_survives_ssh_quoting(self):
    q = """it's "200m"; $HOME `id` $(touch /tmp/x) \\ & | > 100%"""
    argv = self.last(BASE.replace(shlex.quote(Q), shlex.quote(q)))
    self.assertEqual(argv[argv.index('--quote') + 1], q)
    self.assertFalse(os.path.exists(self.marker))
    self.assertNotIn('200m', '\n'.join(self.log_lines()))   # remote.log has no argument text
    # a newline inside quotes passes through too: shlex.quote('a\nb') arrives as 'a\nb'

def test_data_set_refusals(self):
    today = datetime.datetime.now(datetime.timezone.utc).date()
    n = len(self.calls())
    for cmd in (
        # value
        *(BASE.replace('--value 200000000', f'--value {v}') for v in ('1e8', '-5', '007', 'NaN', 'Infinity', '200,000,000', '200000000.', '1' * 16, '0.' + '1' * 13, "''")),
        # date
        BASE.replace('2026-11-24', (today + datetime.timedelta(days=1)).isoformat()),
        BASE.replace('2026-11-24', '2026-02-30'), BASE.replace('2026-11-24', '2026-11-24T02:50:00Z'), BASE.replace('2026-11-24', '24/11/2026'),
        # citation
        BASE.replace(URL, 'http://x.com/a'), BASE.replace(URL, shlex.quote('https://x.com/a b')),
        BASE.replace(URL, 'https://x.com/' + 'a' * 500), BASE.replace(URL, 'ftp://x'),
        # quote, note, who
        BASE.replace(shlex.quote(Q), shlex.quote('x' * 2001)), BASE.replace(shlex.quote(Q), "'   '"),
        BASE + " --note ''", BASE + " --for 'mike; id'",
        # required flags, one at a time
        *(drop(BASE, f) for f in ('--value', '--observed-at', '--citation', '--quote')),
        # parse() rules
        BASE + ' --value 1', BASE + ' --by mike', BASE + ' --provisional', BASE + ' --manual-only', BASE + ' extra',
        BASE.replace('vvv', 'VVV'), BASE.replace('revenue_run_rate_usd', 'Revenue'), 'data set', 'data set vvv',
    ):
        rc, _o, err = self.remote(cmd)
        self.assertEqual(rc, 64, cmd)
    self.assertEqual(len(self.calls()), n)   # node never ran
    self.assertTrue(all(l.endswith(' data 0 refused') or ' refused' in l for l in self.log_lines()[-3:]))

def test_data_set_accepts_today(self):   # observed-at = today UTC passes
def test_data_unknown_sub_lists_set(self):   # 'data frob' -> 64, message contains '"data set"'
```

`drop(cmd, flag)` removes the flag and the value after it (a local helper on shlex-split words, re-joined with
`shlex.join`). `BASE` and `Q` are module or class constants. The `[...]` lines spell out the full argv in the real test.

- [ ] **Step 2: Run them to see them fail**

Run: `python3 scripts/provision/test/test_orion_remote.py -k data_set -v`
Expected: FAIL (`'data: only ...'` refusal, exit 64 on the pass-through tests).

- [ ] **Step 3: Implement in `scripts/provision/files/orion-remote`**

New constants: `VALUE_RE = re.compile(r'^(0|[1-9][0-9]{0,14})(\.[0-9]{1,12})?$')`, `CITATION_MAX = 500`.

New checks:
- `past_day(v)`: fullmatch DAY_RE, then `datetime.date.fromisoformat` (a ValueError → `Refused('bad --observed-at:
  not a calendar day')`), then later than `utc_now().date()` → `Refused('--observed-at is in the future')`.
- `https_url(v)`: `startswith('https://')`, longer than `len('https://')`, at most CITATION_MAX, and no character with
  `c.isspace()` or `ord(c) < 32 or c == '\x7f'`.

The `v_data` branch, `sub == 'set'`. The usage string is the verb line from the spec. Then:

```python
o = parse(rest, [('asset', ASSET, True), ('metric', pattern(METRIC_RE, 'metric'), True)],
          {'--value': pattern(VALUE_RE, 'value'), '--observed-at': past_day, '--citation': https_url,
           '--quote': text_value('quote'), '--note': NOTE, '--for': pattern(WHO_RE, 'name for --for'), '--dry-run': None}, usage)
```

- Any of `value`, `observed_at`, `citation`, `quote` missing → `Refused(f'--<flag> required (usage: {usage})')`.
- Pass through: `['data', 'set', a, m, value, '--at', f'{day}T00:00:00.000Z', '--citation', c, '--quote', q] +
  opt(o, 'note', '--detail') + ['--manual-only', '--by', by_of(o)] + (['--dry-run'] if o.get('dry_run') else []) +
  ['--json']`.

`parse()` turns `--observed-at` into key `observed_at` and `--dry-run` into `dry_run`.

Docstring verb list, after the `data compare-usd` line:

```
  data set <a> <metric> --value <n> --observed-at <YYYY-MM-DD> --citation <https url> --quote <text>
           [--note <text>] [--for <who>] [--dry-run]
                                  records a cited disclosure (confirmed): orion data set ... --manual-only --by raymond;
                                  Orion refuses a metric with a source, a flow, a future date, an unregistered asset
```

- [ ] **Step 4: Docs**

- `docs/ops/deploy.md` "The ssh verbs" block: add
  `ssh orion-<env> data set <a> <metric> --value <n> --observed-at <d> --citation <https url> --quote '<text>' [--note '<text>'] [--for <who>] [--dry-run]   # a cited disclosure (RET-241); orion-host.sh re-run + this release`.
  Add one sentence below the block: the quote and note are single-quoted in the ssh command (orion-remote re-splits it
  with shlex). A re-run with the same date supersedes the earlier row.
- `docs/ops/daemon.md` verb block: the same line, in that block's style.

- [ ] **Step 5: Run everything**

Run:
- `python3 scripts/provision/test/test_orion_remote.py -v`
- `npx vitest run tests/release/orionRemote.test.ts tests/cli/cli.test.ts`
- `python3 -m py_compile scripts/provision/files/orion-remote`

Expected: all PASS, including the existing `StaticTests` (no `shell=True` and the like).

- [ ] **Step 6: Commit**

```bash
git add scripts/provision/files/orion-remote scripts/provision/test/test_orion_remote.py docs/ops/deploy.md docs/ops/daemon.md
git commit -m "feat(orion-remote): data set verb for cited disclosures on prod/stage (RET-241)"
```

## After the tasks (not SDD tasks; spec §5)

The full suite runs (`npm test`). Then the PR, a release tag, `deploy.sh stage <tag>` and Mike's `orion-host.sh`
re-run. Then the stage write (dry run, then real), `data show`, and the next stage nightly re-keying the stale check to
2026-11-24. Last, `deploy.sh prod <tag>`, the prod write, and `resolve 36`.
