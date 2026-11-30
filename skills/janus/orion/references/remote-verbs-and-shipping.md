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
- **Then:** create the annotated tag, push it, `ls-remote` it, and run `scripts/release/build.sh <tag>` in the background with `ORION_TEST_DATABASE_URL` set. Log to `workspace/orion/<ticket>-sdd/`, then run `deploy.sh stage <tag>`.
- **The soak check:** if the `orion-stage-soak` cron is paused or delivers to a stale thread, run `scripts/orion-stage-soak.py` yourself after the first stage nightly on the new tag.
- **Root-installed parts:** a new orion-remote needs Mike to re-run `orion-host.sh` from a fixed `git archive` snapshot of the tag. The release soaks without it; only the new verb's stage test waits.
