# orion-remote write verbs, and shipping releases to staging and prod

## Designing a new orion-remote verb that writes data
- **The semantic rule lives in the CLI, not in orion-remote.** That rule is which metrics, states or assets may be written. Put it in an opt-in CLI mode next to the asset config (e.g. `data set --manual-only`). orion-remote runs `python3 -I` with no YAML parser, so it can't apply the rule itself. orion-remote does only syntax checks (regexes, number/date/URL forms, text bounds, required flags, the `parse()` rules) and always passes the mode flag. A later config change then needs no `orion-host.sh` re-run. A release whose CLI lacks the flag fails safe with commander's unknown-option error.
- **Always pass `--by raymond`, or `<who> via raymond` with `--for <who>` (`by_of`).** Also give the CLI a `--dry-run` that runs every check, including the registry, and prints the row. The stage dry run is the first end-to-end check of the argv contract.
- **Look up any caller-named key in a config map with `Object.hasOwn(config.metrics, k)`.** `config.metrics[k]` returns Object.prototype members for `constructor` and `__proto__`. Both pass a truthiness check and orion-remote's `METRIC_RE`, so they would write rows over ssh.
- **Remote verb tests in `test_orion_remote.py`:**
  - the full passed-through argv, with and without each optional flag;
  - every refusal, with zero node calls asserted;
  - a quote containing `' " $ ; \` $(...)` and a newline, sent through `shlex.quote`, arriving as one identical argv element with the decoy marker untouched;
  - exactly one ` refused` line in `remote.log` per refused command, with no argument text.
- **Controller check before the final review.** Run the exact argv orion-remote builds through `buildProgram(testCliContext(...))` in a throwaway vitest file, both dry run and real, then delete the file. Per-task reviewers can't see the cross-task contract.
- **Test fixture pitfalls:**
  - An `http_json` source on a level metric fails config validation (`invalid_asset_config`). To make a metric "sourced" in a test, use a `constant` source.
  - Setting a registry row to `missing` also needs `paused_from = NULL`, or a CHECK constraint fails.
- **A manual disclosure row:** a metric counts as manual when it has no `source` (`type: derived` is a source) and isn't a flow. Recording the same `observed_at` again supersedes the earlier confirmed row. Ingest step 7 keys `revenue_disclosure_stale` on the latest confirmed revenue row's `observed_at`, so a new disclosure moves the dedupe key, but the old anomaly stays open until someone runs `resolve <id> <note>`.

## Shipping when staging already holds another session's tag
- **Mike wants both to soak together.** When staging is on another session's `.N` that hasn't reached prod:
  1. Branch from, or rebase onto, the latest GitHub main, which contains `.N`.
  2. After merging, cut `.N+1` from main. Check `git merge-base --is-ancestor <.N sha> <.N+1 sha>` first.
  3. `deploy.sh stage` it before that night's stage nightly.
  4. `.N+1` contains `.N`, so one `deploy.sh prod <.N+1>` ships both. Tell `.N`'s owner that `.N` needs no prod deploy of its own.
- **Never deploy a tag that lacks `.N`.** That voids `.N`'s soak, and `deploy.sh prod` then refuses `.N`.
- **Which nightly "tonight" means:** the stage nightly is 02:45Z, i.e. 18:45 PT the evening before. Read `status` for `next: nightly` and `last nightly` to see which slot is next.

## "If reviews pass, merge and deploy to stage"
- **When to merge:** only after the task reviews and the final whole-branch review are clean (one fix wave plus a scoped re-review), and the full suite is green (`npx vitest run --maxWorkers=2` plus `npm run typecheck`).
- **The merge is a fast-forward.** Push the branch head to `refs/heads/main` over HTTPS, and GitHub marks the PR merged. Confirm with `ls-remote`, `update-ref` origin/main, and ff the uranus checkout.
- **Opening the PR without `gh`:** use `POST https://api.github.com/repos/masha256/orion/pulls`, with the token from `git credential fill` (protocol=https, host=github.com).
- **Then:** create the annotated tag, push it, `ls-remote` it, and run `scripts/release/build.sh <tag>` in the background with `ORION_TEST_DATABASE_URL` set. Agent shells don't inherit it, so export it explicitly: `postgresql://orion_dev@/orion_test?host=/var/run/postgresql`. Log to `workspace/orion/<ticket>-sdd/`, then run `deploy.sh stage <tag>`.
- **The soak check:** if the `orion-stage-soak` cron is paused or delivers to a stale thread, run `scripts/orion-stage-soak.py` yourself after the first stage nightly on the new tag. The script is in the profile, `~/.hermes/profiles/raymond/scripts/orion-stage-soak.py`, not in the repo. It can run for more than 10 minutes, so run it in the background. Run it as soon as the nightly is done; don't wait for Mike to ask.
- **Root-installed parts:** a new orion-remote needs Mike to re-run `orion-host.sh` from a fixed `git archive` snapshot of the tag. The release soaks without it; only the new verb's stage test waits.

## Re-measuring a metric on a prod copy, and `data purge --until`
- **The copy's config is a snapshot.** `prod_copy.py` copies `assets/*.yaml` into `$P/new/assets/` at copy time. After a later code fix adds params, copy the new `assets/<a>.yaml` in before re-fetching, or the config check refuses the new params (`invalid_asset_config`).
- **Purging a still-configured metric on a copy takes three preconditions, in this order:**
  1. Resolve its open anomalies first (`data resolve <id> --note ...` locally), or the purge refuses with `purge_open_anomaly`.
  2. Pass `--source-type <its type>`. Check the type in `observations.source_type`; e.g. PUMP Terminal is `contract_state` and Mayhem is `log_scan`.
  3. Pass `--until <day>`. Check the dry run's count before `--yes`.
- **`--until` has no lower bound.** It deletes every row of that metric and source up to the day. On stage or prod that is the line's whole history, so there it is used only for a planned purge.
- **To redo one stored day on an env**, use `reject <obs_id>`, then a backfill over that day. This path is untested; try it on stage first.
- **Count a `--backfill-days n` window from the run date.** A run on day X with n=7 covers X-7..X-1, so it misses the first day of a window that ended earlier.

## The orion-host.sh handoff (give the whole block up front)
- **Take the run command from `platform-provisioning.md`, "Canonical venus RE-RUN".** Never take it from `docs/ops/deploy.md` or the provisioning README, which still show the old per-IP `--ssh-from` flags and the deploy-key flags.
- **Leave the deploy-key flags off a re-run.** With them on, Mike has to produce key files for a re-run that doesn't need them. Pass them only to change a key; see `platform-provisioning.md`, "Deploy keys".
- **Expected SELF-CHECK:** 61 passed, 0 failed, from the data-set-verb snapshot on. That file still says 57. The count grows as orion-remote gains checks, so a higher count with 0 failed is fine.

Give in one message:
1. **The snapshot.** `D=/home/hermes/orion-provision-<sha>; mkdir -p $D && git archive <tag> scripts/provision | tar -x -C $D --strip-components=1`. Include the sha256 of the new orion-remote.
2. **The copy.** `scp -r hermes@uranus:$D/provision /tmp/orion-provision`, then `cd` there.
3. **The canonical re-run line.** Ask him to paste the SELF-CHECK back.

**After the SELF-CHECK:** send an unknown sub-verb (e.g. `data frob`) to both envs. Its refusal message lists the sub-verbs, which proves the new orion-remote is live on both before you test anything.

## Recording a cited disclosure, and closing its stale anomaly
1. **Stage first, dry run first.**
   - Use the `data set ... --note '<where it came from; entered at the floor as earlier disclosures were; Mike approved <date>>' --for mike --dry-run`.
   - Check `approved_by`, `observedAt` and `status` in the output, then run it again without `--dry-run`.
   - The quote and note must be single-quoted inside the ssh command string.
2. **Exercise the refusals over ssh too.** Try a prototype name, a sourced metric, a flow, `1e8` and a future date. Orion's refusals exit 1; orion-remote's exit 64.
3. **Don't wait a nightly to check the stale-disclosure re-key.**
   - Run `job run-now refresh <a>` and wait about a minute.
   - In `sql-ro`, check that the job's `result_json->'report'->'ingest'->'anomalies_raised'` is empty.
   - Check that the old anomaly's `last_seen_at` didn't move.
   - Quote the usage_index move since the new date.
4. **Prod:**
   - `deploy.sh prod <tag>` from a detached worktree of the tag. Its soak gate prints `SOAK OK` by itself.
   - Do the same dry run and write.
   - `data show` must list the new row above the old one.
   - `resolve <id> '<superseded: ...; recorded as obs <new id> ...>'`, then the same run-now refresh check.
