# Forced-command verbs and release scripts (pluto-remote, deploy tooling)

These rules apply to `scripts/provision/files/pluto-remote`, which is the root-installed Python script a deploy key runs, and to the bash release and provision scripts. Orion's `orion-remote` follows the same rules. Check each rule in review and pin it with a test.

## Parsing and output

- Split `SSH_ORIGINAL_COMMAND` with POSIX `shlex` and run with no shell at all. Scan for control characters outside quotes before splitting, and refuse a NUL or newline with exit 64.
- ssh joins argv into one string, so a caller has to wrap a query twice: `sql-ro "'select ...'"`. The verb refuses anything other than exactly one argument after the split.
- Pass caller SQL to the CLI after `--`, as in `db query-ro -- <sql>`. Without it, commander reads a query that starts with `-- comment` as an unknown option.
- Print exactly one JSON line per call, with `ok` always present.
  - Build the environment object (test-hook parsing, `pwd` lookups) inside the same guard, so a failure still prints a JSON line and never a traceback.
  - Exit 64 means only a caller usage error.
  - Every refusal exits 1. That includes a wrong Unix user and a release that lacks the subcommand.
- Honour the script's test hooks only when `PLUTO_REMOTE_TEST=1` and uid != 0. Have the provisioning self-check confirm that the SSH server can't pass those variables in from a client.
- The child environment is exact: `HOME`, `PATH` (node bin plus `/usr/bin:/bin`), `PLUTO_DIR` and `XDG_RUNTIME_DIR`. `systemctl --user` reaches the user manager only through that runtime dir, with linger on.
- Release CLI calls that must return JSON need the global flag, as in `cli.js --json runs` and `--json agent probe`. Without it they print text. `board` and `runs` take `--date` in the CLI, so map the verb's `--day` onto it.

## Locks fail closed

- Treat the run lock as open only when the unit's `ActiveState` is exactly `inactive` or `failed`. Every other value is locked: `deactivating`, `reloading`, empty and `n/a`. If you list the locked states instead, the lock opens during a stop, while the dying run still holds the DB.
- A failing `systemctl show` or DB query raises. It never counts as unlocked.
- Read the `daily_runs` running rows `order by id desc`, and treat `truncated: true` as locked. Otherwise stale rows can push the live one past the row cap.
- The DB half of the lock goes through the current release. With no release yet, only the unit state counts, and that is safe because no run can have happened.

## File reads and writes as the service user

- Read user-writable files (reports, `deploys.log`) through one helper. It opens with `O_NOFOLLOW|O_NONBLOCK`, then checks `S_ISREG` and `st_nlink == 1` with `fstat` and enforces a size cap. Only the last path component is protected from symlinks, so a symlink or a hard link to the install's secrets file would otherwise leak it.
- Tail big logs (the last N MB) rather than refusing them.
- Append to `deploys.log` with `O_APPEND|O_CREAT|O_NOFOLLOW` and mode 600, one JSON line per event.

## install, switch, rollback, load

- **install:**
  - Stream stdin to a `.partial` file, enforce the size cap while reading, then check the sha256.
  - Validate tar members before extracting: everything under `<tag>/`, regular files and directories only, no absolute paths or `..`. Then extract with `filter='data'`.
  - On any failure, remove both `.partial` paths, so `releases/` holds only complete releases.
- **switch** runs in this order:
  1. lock check;
  2. predeploy `.backup`, only if a DB exists;
  3. atomic repoint: `os.symlink` to `current.new`, then `os.replace`, with a relative target;
  4. migrate through `--json config show`, only if both the DB and the config exist;
  5. read `schema_after`.

  Read `schema_before` through the TARGET release's `query-ro`, so it works on the first switch, and so no migration happens.

  If the migration fails, repoint back (or remove `current` when there was no previous release), log `switch_failed`, and name the predeploy copy for a manual restore.
  `switch` refuses `already on <tag>` before anything else: a same-tag switch would log `from == to`, and that line then becomes the rollback target, so the real previous release and its predeploy copy become unreachable.

  Write the `deploys.log` line before pruning old predeploy copies, and make the pruning best-effort. A prune error raised after the repoint would otherwise leave no log line, and rollback would then pick the wrong release.
- **rollback** targets the `from` of the newest successful `switch` line. It refuses `already on <target>`, so a repeated `--restore-predeploy` can't restore twice. The restore never leaves a moment without a DB file: `os.link(db, aside)`, move `-wal`/`-shm` aside, then `os.replace(tmp, db)`.
- **load:**
  - It refuses unless the timer's `UnitFileState` does not start with `enabled` AND its `ActiveState` is exactly `inactive`. A disabled timer that is still active fires anyway. It also needs an installed release, because the integrity check and the counts run through it.
  - Members are `pluto.sqlite`, `pluto.config.json`, `reports/` and `reports/<safe>.md`, with one leading `./` accepted and stripped. The bare `.` entry is skipped. Duplicates after stripping, links, `..` and anything else are refused. Make the tar with `tar -C <dir> -cf - pluto.sqlite pluto.config.json reports`.
  - It moves old files aside and never deletes them. The secrets file and `transcripts/` are never touched. If a move fails partway, move back what can be moved back, log `load_failed`, and name both directories in the error.
  - Give its `integrity_check` its own long timeout, not the `sql-ro` one.
  - A `.backup` copy of the live DB keeps its WAL header. The read-only `integrity_check` then leaves a 32 KB `-shm` and an empty `-wal` in the work directory, and its cleanup fails with ENOTEMPTY. After the check, refuse a non-empty `-wal`, since the copy then isn't self-contained, and change nothing. Otherwise unlink both sidecars as lstat-checked regular files. Fix this in the verb, not with a runbook `journal_mode=delete` step. Test it with a real WAL-mode copy made with the sqlite3 backup API, not only a fake.
  - Compare the copy's `max(schema_migrations.id)` with the current release's `RELEASE.schema` before any change: refuse a DB newer than the release, and report both numbers. An older DB is accepted, and the next CLI call migrates it with no predeploy copy, so confirm the counts before running anything that opens the install.
- `pluto-backup`'s member check uses exactly `load`'s member rule (flat `reports/<safe>.md`). Then every backup restores through `load`; a looser backup rule produces bundles that `load` refuses on the day you need them.
- Judge timer state with one rule everywhere: `UnitFileState` starting with `enabled` (including `enabled-runtime`) counts as enabled in `status` and in `load`'s refusal.
- Wrap the stdout write in `emit` in a `try/except OSError`. A client that hung up raises BrokenPipeError, and a second `emit` from the error handler then loses the `remote.log` audit line.
- Cap the extracted size as a running sum of `member.size`, not only the compressed stdin bytes, and refuse before extracting.
- Every refusal happens before any change. Test it by snapshotting the tree with `os.walk` before and after.
- Serialise every mutating verb (install, switch, rollback, load, run-now, timer) with a non-blocking `flock` on one lock file. Refuse with exit 1 when it is busy. Read verbs take no lock.
  - The systemd timer can't take that flock, so a deploy can still race the daily fire. The runbook rule is: deploy outside 06:45–09:00 PT.

## Host helper scripts (ping, backup)

- A healthchecks ping URL is a credential. Pass it to curl only as `url = "..."` through `--config -` on stdin, never on argv, which is visible in `ps`. Validate it with `^https://[^[:space:]"\\]+$` first.
- A ping helper always exits 0, so a ping failure never fails the unit it reports on.
- `pluto-backup` runs as root, but it takes the DB snapshot as `pluto-prod`. It runs a constant script through `runuser`, which does a `.backup` into a private dir under `~/incoming/` and tars it with the config and reports to stdout. Root then checks the members, runs `integrity_check` on its own `tar -xOf` copy, and encrypts. Root never touches the install tree. The rule and why are in the orion skill's `references/platform-provisioning.md`, under "Writing them".
- Blank `KEY=` lines in the install's `.env` template are safe. Pluto reads every credential, the version override and the webhook through a non-blank check (`nonBlank()` / `trim() || null`), so blank means unset. Keep that invariant when adding a key.

## Bash release scripts

- Under `set -euo pipefail`, a command substitution whose pipeline ends in a grep that matches nothing aborts the whole script, silently. A fallback after it (`${x:-none}`) never runs. Write `{ grep ... || true; }` inside the substitution, and test the no-match path end to end with fake `npm`/`npx` on PATH.
- Pin reproducibility in the harness, not only with a `cmp` of two packs. Two packs made within the same second can't catch a stored gzip mtime. Assert the gzip header bytes 3–7 are zero (`od -An -tx1 -j3 -N5`, meaning `gzip -n`) and that `tar -tzf` output is in `LC_ALL=C sort` order.
- `pack.sh` writes `RELEASE` into its source directory. Keep `/RELEASE` git-ignored, so a manual pack doesn't dirty the tree that `build.sh` checks.
- `deploy.sh` must be re-runnable after "install ok, switch failed" (a run held the lock): when `install` refuses as already installed and `status` shows the tag is not current, go on to `switch`; when it is current, stop with `already on <tag>`. Otherwise the only recovery is a hand-typed `switch` the runbook never names.
- In deploy tests, unset any `GH_PAT` already in the environment (`env -u GH_PAT`). Assert that only the git calls that talk to the origin carry it, and that ssh never does. A local-path origin never prompts for credentials, so the credential helper itself doesn't run in tests.
