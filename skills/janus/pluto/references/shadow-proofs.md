# Shadow proofs against live data

Use for any live proof of a Pluto branch: a shadow day that runs the branch on a scratch copy and
compares its reads with the live install's reads for the same day.

## Always

- Never write to a live `pluto.sqlite`. Copy with SQLite `.backup` plus the config into scratch
  under the profile workspace (not `$TMPDIR`, which is pruned).
- Pluto's day is the UTC date (`date -u`), and `pluto run` can only run TODAY: a shadow must run on
  the same UTC day as the live run it is compared with, after that run finishes.
- Run the probe (`pluto agent probe --dir <copy> --json`) before the full run.
- Write the copy's `.env` with `umask 077` and print only key names. Delete it after the run.
- Never use `--force` to shadow a day another agent already computed: the brief's `inertia` block is
  the latest snapshot, whose components carry the other agent's same-day scores, so the model sees
  them and agreement is inflated. Strip that day's `regime_reads`, `asset_reads` and
  `inertia_snapshots` from the COPY instead and run `pluto run --no-post` without `--force`.

## Against venus (the live install)

`~/.hermes/profiles/raymond/scripts/pluto-ret248-shadow.sh` is the working recipe. Copy it and
repoint `S` (scratch) and `WT` (the worktree it builds) for a new branch. It:
1. polls venus `status` until `last_run.day` is today with `ended_at` set (up to `WAIT_MIN`);
2. `.backup`s Gordon's frozen uranus DB (the pre-cutover base) and its config;
3. builds the branch and migrates the copy (`board --dir <copy>`) BEFORE importing: the frozen DB is
   an older schema and venus rows carry newer columns, so the insert fails otherwise;
4. imports venus's `regime_reads`, `asset_reads`, `inertia_snapshots` for each day since the
   cutover through yesterday via `sql-ro` (one query per table per day; the verb caps at 1,000 rows),
   then checks the copy's max read ids equal venus's;
5. probes, runs `pluto run --no-post`, exports venus's same-day reads and `runs`, and prints the
   side-by-side (`docs/superpowers/proofs/ret-208-compare.py`, relabelled), citation-rejection and
   `web_search failed:` counts from transcripts, and whether `config_hash` matches venus.

Before relying on the copy, check venus `watchlist` and `config_versions` counts equal the copy's;
a difference means markets or config drifted and the comparison is not like-for-like.
`MODE=prep` runs steps 2–4 plus the probe and exits: run it the night before.

- Pluto's agent queries can't be recovered after the fact. venus transcripts can't be read
  remotely, and the shadow script deletes its scratch transcripts at the start of the next day. If a
  later analysis needs the real queries (a provider eval, a replay), copy the transcripts out
  of scratch in the same run.
- The watchlist symbols: `select m.symbol from watchlist w join markets m on m.market_id =
  w.market_id where w.removed_at is null` (`markets` has no `id` column), with `sqlite3 -readonly` on
  any copy.

Cron follow-up agents cannot run `python3 -c`/heredocs, `execute_code`, or `rm <dir>/.env` (approval
guard blocks them unattended). Analyse `runs.json`/transcripts with `jq` and the copy with
`sqlite3 -readonly`, and have the pre-run script itself delete the scratch `.env` at the end of the run.

Parallel-provider shadow (2026-12-09, RET-281) baseline vs venus Anthropic tools: 166 requests vs 50,
~1.75 M cache-read + 1.45 M cache-write + ~0 uncached input vs 5.9 M uncached, 101 searches/36 fetches
vs 190/25, same wall time (~645 s), catalyst sign 33/49. A `fetch budget spent` tool result is
`is_error` but not a web failure.

Shadow day 2 (2026-12-10, RET-283, branch 8013931: one Parallel search per query, 8k excerpts) with
a same-day `provider: anthropic` copy as the noise floor:
- Catalyst sign vs venus: parallel 31/49, anthropic 34/49. Parallel vs anthropic: 27/49. The
  run-to-run noise floor is wide.
- Largest single-request context per asset run (median): parallel 50k, anthropic 92k, venus 122k.
- Parallel bills one search per `queries` entry: 288 per day (101 calls), about $0.31 per day in
  `fast` mode.
- Anthropic server tools go over 150k context per request on about 6 runs a day (max 236k). Parallel
  stayed under 146k.

Macro pitfall: macro_alignment is scored only on a regime-change day. When venus flips the regime and
the shadow, running about 45 minutes later, does not, macro sign agreement collapses on every copy
(6/49 and 7/49 that day). A 49/49 macro criterion therefore fails on run-time skew plus a borderline
regime call, not on the provider. Check the regime labels first, and check whether the control copy
fails it too.

## Diagnosing catalyst disagreements

When Mike asks why catalysts differ ("does provider X just have better information?"), answer
with evidence, case by case:
1. List the sign disagreements. For the largest gaps, read both `catalyst_rationale`s (the venus
   side comes from the `venus-<day>.json` export; venus transcripts can't be read remotely, there
   is no verb for them).
2. Classify each gap. Grep the branch transcript's `tool_result` text for the key term of the item
   venus scored. If the term is present, the branch saw the item and the gap is a weighting choice.
   If it is absent, the item was not retrieved. Also check whether venus's rationale mentions the
   branch's top item: venus misses items too.
3. Check the venus side's own history. Query the copy's earlier `asset_reads` for the item; if
   venus also missed it on earlier days, the gap is search variance, not a better index.
4. Separate the index from the query. Replay the branch's first `web_search` input (its objective
   and queries) directly against the vendor, with fast/advanced and 8/20 results, then run one
   targeted query for the missed item. Targeted query hits but the replay misses: the cause is
   query breadth and evidence volume, not the vendor. This costs a few cents.
5. Compare searches per run, queries per run and result chars per run with venus's
   `web_searches` and `input_tokens` per run (see `vendor-web-tools.md`, "Evidence volume").
6. Report the result as a table of the largest gaps, one column saying whose miss it was, then
   code-level fixes (result volume, searches per query), not prompt tuning. The noise floor
   between two Anthropic runs of the same day has not been measured. Offer to measure it by
   running the branch with `agent.web.provider: anthropic` beside the shadow on the same day,
   before attributing the whole gap to the provider.

## Against Gordon's harness (history only)

Gordon's cron was removed at the cutover, and his install is frozen. The older multi-day driver
`~/.hermes/profiles/raymond/scripts/pluto-ret208-shadow-day.sh [N] [date]` and `scripts/shadow.py`
(`prep` exports the other agent's rows to `gordon-N.json` and strips them; `compare` prints the
side-by-side) only work on pre-cutover days.

## Baseline to judge against

Technical, macro and inertia sign agree on all 49 markets between agents. Catalyst sign agrees on
65–80%, mostly Pluto scoring ±1/2 where the other holds 0; Mike accepted that, so it is reported,
not a pass criterion. The earlier in-process proof days had 0 rejected agent runs.
