# Task 2 review (RET-247): orion-remote `data set`, a0b3ecb..da7dba3

### Spec Compliance

- ✅ Spec compliant (spec §2, §4; brief Steps 1-4; global constraints).
  - Verb usage string matches spec §2 verbatim (orion-remote:196-197); docstring entry after `data compare-usd`, verbatim from brief (orion-remote:79-82).
  - `VALUE_RE` is exactly the mandated regex (orion-remote:127); `CITATION_MAX = 500` (:104).
  - `past_day`: DAY_RE fullmatch → `date.fromisoformat` (ValueError → `not a calendar day`, `from None`) → `> utc_now().date()` → `in the future` (:149-159). `utc_now()` is tz-aware UTC (orion-remote:153-154, checked).
  - `https_url`: prefix + non-empty host part, ≤500, no `isspace()`/C0/DEL (:162-170).
  - Quote and note use `text_value` (TEXT_MAX 2000, no leading `-`, control chars except \n\t refused; checked orion-remote:283-294); `--for` uses `WHO_RE`.
  - Required-flag loop gives `--<flag> required (usage: ...)` (:201-203).
  - Passthrough argv matches the global constraint element for element: `['data','set',a,m,value,'--at',day+'T00:00:00.000Z','--citation',c,'--quote',q] + opt(note→--detail) + ['--manual-only','--by',by_of(o)] + [--dry-run] + ['--json']` (:204-206). Goes through `passthrough` → `orion()` argv list; no shell.
  - Final refusal lists `"data set"` (:207).
  - Tests cover every spec §4 item: argv with/without note/for/dry-run (test:280-291); shell metacharacters + newline arrive as one identical element, PWNED marker absent (test:293-301); remote.log contains no argument text (test:302-304, 340-345); value forms 1e8, -5, 007, NaN, Infinity, 200,000,000, 200000000. and more (test:312-314); tomorrow and 2026-02-30 refused, today accepted (test:316-317, 351-353); http/whitespace/over-long citation (test:320-323); over-long quote, repeated flag, unknown flag, missing required flags (test:325-333); node never ran (test:339).
  - Docs: deploy.md "The ssh verbs (any release)" line + sentence (deploy.md:56-60); daemon.md verb block line in that block's style (daemon.md:29-30).
- ⚠️ Cannot verify from diff: that Task 1's CLI accepts `--detail` together with `--manual-only --by --dry-run --json` in this order (reviewed clean in Task 1; the stage dry run in §5 rollout will exercise it end-to-end).

### Strengths

- Validators are small, single-purpose, and placed beside their peers (`count`, `metric_list`); they reuse `parse`/`pattern`/`text_value`/`by_of`/`opt` instead of re-implementing anything.
- Refusal test is stronger than the brief: one new remote.log line per command, each ending ` refused`, none containing the quote (test:340-345), instead of the brief's loose `[-3:]` check; extra edge cases `+5`, `.5`, `'1 '`, bare `https://`, newline/tab in URL, ESC in quote, `--at`, `--dry-run` twice.
- Quote test asserts the full argv, not just the quote element (test:297), so a split or a merge of neighbouring elements would also fail.
- Checked: `MAX_COMMAND = 8192` (orion-remote:97) leaves room for a 2000-char quote + 2000-char note + 500-char URL under normal shlex quoting.
- `DataSetVerbTests(RemoteCase)` with `last = VerbTests.last` (test:268-274) avoids re-running all VerbTests methods a second time; its setUp duplicates VerbTests.setUp exactly (checked test:636-644), so it's a sound deviation from the brief's `(VerbTests)` suggestion.

### Issues

#### Critical (Must Fix)
None.

#### Important (Should Fix)
None.

#### Minor (Nice to Have)
- test_orion_remote.py:346-347: `cmds[13]` / `cmds[14]` depend on where the value tuple ends (13 items). Adding a value case silently retargets these message assertions to the wrong commands. Name the two commands (`future = ...`, `impossible = ...`) and reuse them in the tuple.
- test_orion_remote.py:307,316 and 351-353: "today"/"tomorrow" are computed in the test process. Across a UTC midnight, "tomorrow" becomes today inside orion-remote and gets accepted (rc 0, node runs), and the accepts-today test can fail the other way. The window is milliseconds and the implementer flagged it. Fine to leave as is, or make `utc_now()` overridable under `ORION_REMOTE_TEST`.
- orion-remote:168: `https_url` checks `isspace()` and C0/DEL. It lets through C1 controls that aren't whitespace (U+0080-U+009F apart from U+0085) and zero-width/bidi characters (U+200B, U+202E). These don't affect safety, since the value goes as an argv element, but they could put a misleading citation in the row. Optional: refuse `unicodedata.category(c)` in `Cc`/`Cf`, or require ASCII. The spec only asks for "whitespace or control characters", so this is not a compliance gap.

### Assessment

**Task quality:** Approved

**Reasoning:** The verb is a direct, argv-only composition of existing validated helpers, and it matches the spec's refusal set and passthrough shape exactly. The tests check the real subprocess behaviour: the argv node receives, the shell-decoy marker, remote.log contents and the call count. Only small test-robustness points remain.
