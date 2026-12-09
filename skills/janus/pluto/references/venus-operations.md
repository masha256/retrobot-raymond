# Operating the venus install: procedure

Every step below has been verified end to end. The always-on rules are in SKILL.md under "Operating the venus install".

1. **Reach venus.** `ssh -i ~/.ssh/pluto-prod_ed25519 -o BatchMode=yes -o IdentitiesOnly=yes pluto-prod@192.168.0.12 <verb> [args]`.
   There is no ssh config alias. The key only runs `pluto-remote`; anything else returns
   `not an allowed verb`. Start with `status`.
2. **Check a provisioning run Mike reports.** He usually pastes only `SELF-CHECK: N passed, 0 failed`. Recount the
   expected N from the `selfcheck` lines at the end of the snapshot's `pluto-host.sh` for the flags he used.
   - Some checks run only when a flag or file is present: `--deploy-key` adds 2, the run URL file adds 2, the
     backup URL file adds 1, and `--enable-backups` adds 3.
   - Confirm the run with a real `ssh … status`, not with the count alone.

   When Mike asks for a `pluto-host.sh` command to copy and paste, give him the full block:
   - `cd /tmp/pluto-provision`, then `umask 077`;
   - write each secret URL with `cat > /tmp/<x>.url` (he pastes it, then presses Ctrl-D), so it never goes
     through chat or shell history;
   - repeat `--deploy-key /tmp/raymond-pluto.pub`, with the `printf` that recreates it in case /tmp was cleared;
   - finish with `rm -f` of the URL files, and state the expected SELF-CHECK count.
3. **Release.** Work outside 06:45–09:00 PT.
   - Tag with `git tag -a pluto-YYYY.MM.DD.N <merge sha>`, push it over HTTPS, and check it with `ls-remote`.
   - Run `bash scripts/release/build.sh <tag>` in the foreground with a 600 s timeout (it takes about 3 min).
   - Then run `bash scripts/release/deploy.sh <tag>`.
4. **Load a copy of the live DB.**
   - Take a Python `sqlite3` backup of the live file into scratch, opening it as `file:…?mode=ro` (uri). Copy the
     config and `reports/` next to it.
   - Extract the release tarball and run `npm ci --omit=dev --ignore-scripts` in it. Then get the uranus counts
     with `node <extracted release>/dist/cli.js --dir <copy> --json db counts`.
   - Pack and send: `tar -C <copy> -cf load.tar pluto.sqlite pluto.config.json reports`, then
     `ssh … load <sha256> < load.tar`.
   - Compare the counts in Python.

   The read-only `db counts` leaves a `-wal`/`-shm` pair in the copy, so name only the three members in the tar.
5. **Verify.**
   - `status` must show `db_schema` and the timer disabled.
   - `sql-ro "'select integrity_check from pragma_integrity_check'"` must return `ok`.
   - `board --day <UTC day>` must deep-equal `pluto board --date` run on the copy. venus wraps the board as
     `{ok, result}`, so compare `result`.

   The first `board` after a load migrates an older DB to the release schema; that is expected.
6. **Clean up.** Delete the scratch copy, because it holds live data. Keep the JSON evidence in the SDD workspace
   copy.
7. **Credentials.** Mike fills in `install/.env` himself.
   - When he asks where the subscription token comes from: run `claude setup-token` on any machine with Claude
     Code, signed in to the subscription account. It prints a long-lived `sk-ant-oat…` token, which goes straight
     into `nano` on venus.
   - Recommend a token dedicated to Pluto, so it can be revoked on its own. It shares the subscription rate limit
     either way.
   - Verify with `probe`, a single small call that needs his go first. Expect `credential: "oauth"`, and scrub
     `sk-ant-` from any output you print.
8. **Cutover,** in the evening after Gordon's run shows `ok`.
   - Run `hermes --profile gordon cron pause <job id>`, then confirm the job shows `[paused]` in `cron list`.
   - Take a fresh copy of the live DB and load it as in steps 4 and 5. Stop if any table's count differs.
   - Run `board` right away. `load` takes no predeploy copy, and the first CLI call migrates an older loaded DB,
     so this surfaces a migration failure tonight instead of at 07:00.
   - Check that `timer.stamp` is false, then run `timer enable`, then confirm `next_elapse` is tomorrow at
     07:00 PT.
   - Give Mike the `pluto-host.sh … --enable-backups` command. Expect a net gain of 2 SELF-CHECK passes, not 3.
     The 3 backup checks are added, but once the timer is enabled `pluto-run.timer is disabled` turns into a
     `note:` line (`check_run_timer` in `lib.sh`).
   - **Fallback** at any failure before the cron is removed: run `timer disable`, then
     `hermes --profile gordon cron resume <job id>`.

9. **After cutover, in this order.**
   1. Check each day with `runs --day <UTC day>`. It must show `outcome: ok` and `posted: 1`; a normal run takes
      about 11–12 min.
   2. Backups: `pluto-backup` is a root system service, so `pluto-remote` can't see it. Ask Mike to confirm the
      `pluto/YYYY/MM/DD.tar.age` objects exist in the bucket.
   3. Run the restore drill, as in the runbook.
   4. Only after the restore drill passes, archive the cron's `cron list` entry and its `jobs.json` object to
      `workspace/pluto/RET-209-removed-cron.json`. Then run `cron remove`, and check the job is gone from both.
      Why this order: the paused cron is the only fallback until a backup has been proven restorable.
   5. Delete `agent/PROMPT.md` in its own PR. Update the docs test, the README, EXAMPLE and REVIEW, and the
      runbook's Fallback section, which is venus-only after the cron is removed.
10. **Spaces lifecycle rule for `pluto/`.** The DigitalOcean console has no lifecycle UI, so use the S3 API
    (`aws s3api … --endpoint-url https://sfo3.digitaloceanspaces.com`).
    - The keys are `repo1-s3-key` and `repo1-s3-key-secret` in venus's root-only `/etc/pgbackrest/pgbackrest.conf`.
      Have Mike run the commands on venus, loading the keys with `eval "$(sudo awk …)"`, so the secret never
      leaves the box.
    - `put-bucket-lifecycle-configuration` REPLACES the whole rule set. So `get` first, and merge the existing
      rules (Orion's `dumps/` retention) with
      `{"ID":"pluto-90d","Filter":{"Prefix":"pluto/"},"Status":"Enabled","Expiration":{"Days":90}}`.
      Uploading only the new rule wipes Orion's retention.
    - Pluto never needs its own bucket or extra permissions. If Mike creates a new bucket, it goes unused unless
      the design changes.

   Pushing a `load` onto the prod install can be held behind a Linear approval. If a command returns
   "approval is pending", end the turn and say which step is held and what follows. Re-run the identical
   command once it is approved.
