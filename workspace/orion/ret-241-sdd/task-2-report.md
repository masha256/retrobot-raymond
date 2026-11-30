# Task 2 report: orion-remote `data set` verb (RET-247)

Status: DONE. Commit: `da7dba3` feat(orion-remote): data set verb for cited disclosures on prod/stage (RET-247), on top of a0b3ecb.

## What was built

`scripts/provision/files/orion-remote`:
- Docstring verb list: the `data set` entry (after `data compare-usd`), verbatim from the brief.
- `CITATION_MAX = 500`; `VALUE_RE = ^(0|[1-9][0-9]{0,14})(\.[0-9]{1,12})?$`.
- `past_day(v)`: DAY_RE fullmatch -> `datetime.date.fromisoformat` (ValueError -> `bad --observed-at: not a calendar day`)
  -> after `utc_now().date()` -> `--observed-at is in the future`.
- `https_url(v)`: `https://` prefix and longer than it, <= 500 chars, no `isspace()`/control/DEL characters.
- `v_data` `set` branch: `parse()` with asset/metric positionals and the brief's flag table; each of
  `--value/--observed-at/--citation/--quote` missing -> `--<flag> required (usage: ...)`; passthrough argv
  `data set a m v --at <d>T00:00:00.000Z --citation c --quote q [--detail note] --manual-only --by <by_of> [--dry-run] --json`.
- Final `data:` refusal message lists `"data set"`.

`scripts/provision/test/test_orion_remote.py`: `import datetime`; module constants `DS_Q`, `DS_URL`, `DS_BASE`, helper
`drop(cmd, flag)` (shlex.split / shlex.join); `class DataSetVerbTests(RemoteCase)` (own setUp with a current release,
`last = VerbTests.last`; not a VerbTests subclass, so VerbTests' tests are not run twice):
- `test_data_set_passes_through`: full argv for base, with `--note/--for/--dry-run`, value `0.25`, value `0`, reordered
  flags; remote.log line `data 12 ok`.
- `test_data_set_quote_survives_ssh_quoting`: `it's "200m"; $HOME \`id\` $(touch /tmp/x) \ & | > 100%` and `a\nb`
  arrive as one identical argv element; PWNED marker absent; remote.log contains none of the argument texts.
- `test_data_set_refusals`: 45 commands (brief's list plus `+5`, `.5`, `'1 '`, `https://` alone, newline/tab in the URL,
  ESC in the quote, `--at`, `--dry-run` twice), each exit 64 with `orion-remote: ` stderr; node never ran; precise log
  check (resolved ambiguity): exactly one new remote.log line per command, each ending ` refused`, none containing the
  quote; message checks for future date, impossible date, `--quote required`, `--value required`.
- `test_data_set_accepts_today`, `test_data_unknown_sub_lists_set`.

Docs: `docs/ops/deploy.md` "The ssh verbs (any release)" block line + sentence below (single-quote quote/note; re-run with
same date supersedes); `docs/ops/daemon.md` verb block line in that block's style.

## Commands run (real output)

- RED: `python3 scripts/provision/test/test_orion_remote.py -k data_set -k data_unknown` -> `Ran 5 tests, FAILED (failures=5)`,
  all on the old `data: only ...` refusal (exit 64).
- GREEN: same -> `Ran 5 tests, OK`.
- `python3 scripts/provision/test/test_orion_remote.py` -> `Ran 72 tests, OK` (baseline 67 + 5).
- `ORION_TEST_DATABASE_URL=... npx vitest run --maxWorkers=1 tests/release/orionRemote.test.ts tests/cli/cli.test.ts`
  -> `Test Files 2 passed (2), Tests 38 passed (38)`.
- `python3 -m py_compile scripts/provision/files/orion-remote` -> OK (the `scripts/provision/files/__pycache__` it
  created was deleted; pack.sh ships scripts/provision/).

## Self-review

- No shell, argv list only via `passthrough`; StaticTests still pass. Argument text never logged (log_call is unchanged).
- Existing `VerbTests` case `data set aero price_usd 1` still refused (missing required flags / extra positional).
- Validators use fullmatch; `$`-before-newline is not an issue.

## Concerns (minor)

- A quote or note that begins with `-` is refused (`parse()` treats it as a missing value, and `text_value` refuses it
  too): per spec, but an operator quoting e.g. "-5% ..." must rephrase.
- `test_data_set_accepts_today` uses UTC today; it would only flake if the UTC date rolls over between test and script
  (milliseconds apart).
