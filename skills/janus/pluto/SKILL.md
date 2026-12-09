---
name: pluto
description: Use when operating, debugging, or developing pluto.
version: 1.0.0
author: raymond
license: MIT
metadata:
  hermes:
    tags: [pluto, inertia, momentum, lighter, agent]
    related_skills: [orion, janus, linear:manage-superpowers]
---

# Pluto operations and development

## When to Use

Any Pluto ticket, the daily Pluto board/report, the Gordon-run harness, or porting Pluto's
judgement layer in-process.

Pluto is Mike's inertia (asset momentum) tracker: a Node 22 / TypeScript CLI over SQLite that stores
Lighter market data and daily research reads, computes inertia, and prints a ranked board. It never
places orders (trading was removed). Linear project: "Pluto" in team RET.

## Where things live

| What | Where |
|---|---|
| Dev clone (worktrees under `.worktrees/`) | `~/git/pluto`, origin `https://github.com/masha256/pluto` (HTTPS) |
| Live install (prod) | venus, user `pluto-prod`, `~/install` (sqlite, config, reports, `.env`). Releases are under `~/releases/<tag>` with a `~/current` symlink. `pluto-run.timer` runs `pluto run` at 07:00 PT and posts to Slack `C0CBLJ707L5`. Reach it with `ssh … pluto-prod@192.168.0.12 <verb>` (see "Operating the venus install"). |
| Retired (since the cutover) | Gordon's cron "pluto daily agent prompt" has been removed; its definition is archived in `workspace/pluto/RET-209-removed-cron.json`. `/home/hermes/pluto` and `~/.hermes/profiles/gordon/workspace/pluto` are frozen at the cutover day. Read them only as history, and never edit Gordon's cron, skills or workspace without Mike's explicit direction. |
| Agent contract | `agent/prompts/*.md`, `agent/EXAMPLE.md`, `agent/schemas/*.json` (regenerate with `pluto schema`). The legacy `agent/PROMPT.md` is deleted by the cutover PR. |

## Daily cycle (`pluto run` on venus)

The steps are: data fetch, brief, the regime run, one asset run per `missing_reads` symbol (concurrency 3),
compute, board, the report file `reports/YYYY-MM-DD.md`, and a Slack webhook post with fixed-width tables in code
fences. Reads are append-only and supersede per date. Every step is idempotent per day. A day covers about
49 markets and takes 11–12 min.

## Development workflow

1. `git fetch origin` and `git merge --ff-only origin/main` in `~/git/pluto` before branching: the
   local main is often behind merged ticket work, and checking files in a stale tree misleads you
   (e.g. `.hermes-linear.yaml` is already committed on main; Linear setup selects can be skipped).
2. Worktree `.worktrees/<ticket-lower>-<slug>` (`.worktrees` is git-ignored), `npm install`, then
   `npm test` for the baseline (vitest; ~7 s before the in-process agent layer, now 35-95 s,
   so give the terminal call a 400 s timeout). `npm install` touches `package-lock.json`;
   `git checkout package-lock.json` so install churn never lands in a ticket commit.
3. Tickets usually arrive as "Build with Hermes" → load `linear:manage-superpowers` and follow it,
   plus `linear-superpowers-operations` for the Hermes runtime notes.
4. Specs/plans go in `docs/superpowers/specs|plans/`; read the newest spec first, it supersedes
   older ones (the 2026-09 trading specs are historical after the inertia-only refactor).
5. `tests/agent/docs.test.ts` checks that `agent/prompts/*.md`, `agent/EXAMPLE.md` and
   `README.md` name only real CLI commands (`pluto <cmd> <sub>`) and real schema files. When
   renaming or adding a command, update all of them in the same change.
6. Production runs whatever release is deployed on venus, not main. A merge changes nothing live
   until it is tagged and deployed, so check `status`'s release tag before you attribute a prod
   behaviour to a commit.
7. Leave the `pluto board` and `pluto brief` JSON shapes alone for report-only needs. The board's
   `schema_version` must be bumped on ANY shape change, additive or not, and downstream readers
   (Janus, coinrevs) depend on it. Read extra report fields from the DB tables instead.
8. `PlutoConfigSchema` is strict at the top level, with `defaults` (the per-market scoring) and
   `overrides`. Add an install-wide setting as a new top-level key that defaults to `{}`, never
   inside `defaults`: anything under `defaults` feeds `scoringView`, so it would change every
   market's `config_hash`. `pluto.config.defaults.json` is not generated from `DEFAULT_CONFIG`
   and has drifted from it. Treat `DEFAULT_CONFIG` in `src/config/schema.ts` as the truth. The
   agent defaults (model, effort, concurrency, per-run budgets) live in `DEFAULT_AGENT_CONFIG`.
   `DEFAULT_CONFIG.agent` is `{}`, so `pluto init` writes an empty block and later default changes
   still reach existing installs. Read the agent settings through `effectiveAgentConfig`. The
   `agent` block of `pluto.config.defaults.json` IS pinned to `DEFAULT_AGENT_CONFIG` by
   `tests/config/agent.test.ts`, so change both together. `README.md`'s agent section also lists the
   budgets by value and no test pins it, so update it in the same change or in that plan's docs task. Likewise a new `.env` key must be added to
   `scripts/provision/files/env.template` AND the exact key list in
   `scripts/provision/test/test_host_files.py`, or the provision suite fails.
9. Reports up to the cutover were written by Gordon's harness and reflect the code deployed then.
   From the cutover on, the format is `src/report/render.ts`, pinned by `tests/fixtures/report/`.
10. Proofs against live data: copy the live install into scratch with SQLite `.backup` plus the
   config, and never write to the live `pluto.sqlite`. To shadow a day that Gordon already ran,
   delete that day's `regime_reads`, `asset_reads` and `inertia_snapshots` rows from the COPY and run
   `pluto run --no-post` without `--force`. Do not use `--force` for this: the brief's `inertia`
   block is the latest snapshot, which on an already-computed day carries the other agent's
   same-day catalyst/technical/macro scores in its components, so the model sees them and the
   side-by-side agreement is inflated. `scripts/shadow.py` does it:
   - `prep <copy dir> <N> <day>` exports the other agent's rows to `gordon-N.json`, then strips them;
   - `compare <copy dir> <N> <day>` prints the side-by-side markdown after `pluto run`.

   Check `date -u` first: Pluto's day is the UTC date, not Pacific time. Run the probe
   (`pluto agent probe --dir <copy> --json`) before the full run. Write the copy's `.env` with
   `umask 077` and `printf` from the process env, and print only the key names.
11. `npm run typecheck` covers only `src/` (`tsconfig.json` includes `src`). Since RET-208,
   `npm run typecheck:tests` (`tsconfig.test.json`: src + tests, `rootDir: "."`, noEmit) checks the
   tests too; run both. On an older branch without it, use a throwaway tsconfig and don't commit it.
17. Never value-import `@anthropic-ai/sdk` outside `src/agent/model.ts`'s lazy `import()`: the
   deployed checkout updates by git pull + build without `npm install`, so a top-level SDK import
   breaks `brief`/`read`/`compute`/`board` there (ERR_MODULE_NOT_FOUND). Classify SDK errors
   structurally (`status` number, class name), not `instanceof`. `tests/agent/sdk-import.test.ts` pins it.
18. Anything a forced run shows the model must come from before today (`withPreviousRegime`,
   `withPreviousAssetRead`), and the dry run must apply the same substitutions, or `--dry-run`
   previews a context the real run never sends. The inertia snapshot is still today's under
   `--force`; that is harmless when Pluto re-reads its own day, not when shadowing another agent's
   (see 10).
12. The in-process system prompts are `agent/prompts/regime.md` and `agent/prompts/asset.md`. They are
   the only copies of the regime labels, the score semantics and the catalyst rubric, and
   `tests/agent/prompts.test.ts` pins the rubric text, so edit the rubric there and in that test together.
   They never tell the model to use the CLI, files or schema paths: the run supplies the symbol and
   date and the model submits through a tool.
13. Agent-layer tests drive a scripted `ModelClient` (`tests/agent/scripted.ts`: `textMsg`,
   `toolUseMsg`, `searchMsg`, `fetchMsg`, `usage`). Extend those builders rather than hand-rolling
   message shapes; the builders match the SDK types. In a fake-timer test of the real client,
   `await import('@anthropic-ai/sdk')` BEFORE `vi.useFakeTimers()` and assert `vi.getTimerCount() > 0`
   before advancing: the client imports the SDK lazily and only arms its deadline timer after that
   import resolves, which under full-suite load can outlast a short `setImmediate` loop, so the test
   hangs on one run in two. Run the full suite at least twice before calling it green.
14. Every command that goes through `openInstall` (`board`, `config show`, and others) runs the
   migrations and needs `pluto.config.json`. `config check` opens no DB. A tool that has to read
   without side effects (forced-command verbs, comparing backups) opens the file directly with
   better-sqlite3 `{ readonly: true, fileMustExist: true }`, through `pluto db query-ro|counts|backup`.
   Going through `openInstall` would migrate an older DB, or fail on an install with no config yet.
15. At runtime Pluto reads `agent/prompts/*.md` relative to `dist/`, so a release must ship
   `agent/prompts/` next to `dist/`. better-sqlite3 13 is N-API and its npm tarball ships
   `prebuilds/linux-x64.node` (glibc 2.34 or newer), with no install script. So
   `npm ci --omit=dev --ignore-scripts` works on a host with no compiler, and one prebuild serves
   every Node version.
19. Writing or reviewing `pluto-remote` or the release and provision scripts: follow
   `references/forced-command-verbs.md`. It covers argv and JSON rules, locks that fail closed,
   safe file reads, the install/switch/rollback/load order, the mutating-verb flock and the deploy
   window, the ping and backup helpers (secret URLs only through curl's stdin config), the `.env`
   blank-key invariant, and bash `pipefail` traps.
20. Planning a change that adds a dependency or a new default credential (e.g. a web provider):
   inject it through `RunDepsInput`/`RunDeps` (and an optional `runProbe` parameter) as a factory,
   and give the `tests/commands/run.test.ts` harness a null/no-op default. Why: a new default that
   needs a key makes every existing test on the default config fail preflight; a harness default
   keeps the 400+ existing tests unchanged and only the new tests use the production factory. Any
   new error class that carries a numeric `status` must be matched by `name` in `describeApiError`
   BEFORE the generic HTTP-status branch, which would otherwise claim it with the wrong detail.
16. The suites outside vitest are:
   - `SHELLCHECK=<bin> bash scripts/release/test/run.sh`, for the release scripts;
   - `python3 -m unittest discover -s scripts/provision/test -p 'test_*.py'`, for `pluto-remote` and
     the host files;
   - `SHELLCHECK=<bin> bash scripts/provision/test/run.sh`, for the provisioning dry runs.
   shellcheck comes from `pip install shellcheck-py` in a `$TMPDIR` venv, or the static release
   tarball (`github.com/koalaman/shellcheck/releases`, `shellcheck-vX.Y.Z.linux.x86_64.tar.xz`) copied
   to `~/.local/bin`, which survives scratch pruning. A run without it counts as a FAIL, not a valid
   baseline. A newer shellcheck can flag info-level findings (e.g. SC2317 in trap handlers) in files
   the branch never touches: confirm with `git diff --name-only <base>..HEAD` and ledger it as
   pre-existing in the SDD global constraints so reviewers don't chase it. `build.sh` runs vitest, typecheck and the Python tests; run the
   shell harnesses yourself. Python 3.12 and later's `unittest discover` exits 5 when it finds no
   tests. So an existing `scripts/provision/test/` holding no `test_*.py` fails the build. That is
   intended, because it means tests were lost. A harness fixture repo needs a trivial `test_ok.py`.

## Brainstorming design options with Mike

- Before you present an option that rests on precedent ("like Orion does"), verify the precedent's
  real runtime state: its code, which credential its env files actually hold (checked by prefix),
  and its prod rows (`ssh orion-prod ... sql-ro`). Mike asks for that verification anyway, and a
  claim taken from docs alone has been wrong before.
- Spell out cost and billing consequences in the question itself, e.g. metered key vs subscription,
  and whether search is billed per use.
- For a "how easy is X" research ticket, answer with a live one-request spike (scripts or probes,
  never docs alone) plus a table of measured requests/tokens/latency and the vendor's $/1k at Pluto's
  daily volume, then the concrete change list against the real files. Mike follows up with design
  questions and then says "build with superpowers" on the same ticket.
- Mike usually takes the recommended option and approves design sections as they are. So keep the
  number of questions small, about five decisions, and present the design in about three sections.
  Put any extras you added while writing the spec into the spec-review select as a short list, so
  he can veto each one.

## Production on venus (Orion's release pattern)

The design is `docs/superpowers/specs/2026-11-29-pluto-on-venus-design.md`, with its plan beside it,
split into Phase A (independent of the judgement-layer work) and Phase B (cutover). Read both before
any deploy work. The work runs on branch `ret-209-pluto-on-venus`. A copy of its SDD ledger is in
`workspace/pluto/ret-209-sdd/`. When resuming, check it against `git log` and a live `status`, because it can
lag behind work done in other sessions. Decisions Mike made:

- **Host:** user `pluto-prod` on venus, with one prod install and no staging.
- **Releases:** an annotated tag `pluto-YYYY.MM.DD.N` on main, built on uranus by `build.sh`, then
  `deploy.sh`, which streams it to the `pluto-remote` verbs `install`, then `switch`, with `rollback`
  available. venus runs `npm ci --omit=dev`.
- **Provisioning:** `scripts/provision/pluto-host.sh`, which Mike runs as root from a `git archive`
  snapshot of a merged sha. It reuses Orion's pinned Node at `/opt/node-v26` and never touches ufw,
  sshd or Postgres.
- **Remote verbs:** the full set, including `sql-ro`, `run-now`, `probe` and `timer enable|disable`.
  Ask in the thread before each paid verb (`probe`, `run-now`).
- **Backups:** a nightly age-encrypted tar of the DB, config and reports goes to the `orion-backups`
  Spaces bucket under `pluto/`. It reuses Orion's age recipient and the pgbackrest S3 credentials
  read-only, and a healthchecks dead-man watches it.
- **Run dead-man:** a healthchecks check set to timezone America/Los_Angeles, so DST needs no edit,
  pinged from the unit's `ExecStopPost`.
- **Claude Code version in the user-agent:** `.env` override, else the newer of `claude --version`
  and the npm registry's `@anthropic-ai/claude-code/latest`, else the pinned constant. venus has no
  `claude` CLI, and the API rejects a version below the model's floor. See
  `references/claude-subscription-oauth.md`.
- **Cutover (done):** the DB was loaded the evening after Gordon's morning run, and the next 07:00
  timer fire was the first venus run. Gordon's cron is now removed. The fallback for a failed day is
  venus-only: `runs`/`logs`, then `rollback` if a deploy caused it, then `run-now` (paid, ask first),
  then a restore from backup. See the runbook's Fallback section.
- **systemd behaviour,** checked on uranus with throwaway user units:
  - With `SuccessExitStatus=1`, an exit of 1 gives `ExecStopPost` the values `SERVICE_RESULT=success` and `EXIT_STATUS=1`.
    After that, `show -p ExecMainStatus` reads 0, so judge a day's outcome with `runs`, not the unit status.
  - A `Persistent=true` timer enabled for the first time does not fire for a slot that has already passed today. This holds only while it has no stamp file (`~/.local/share/systemd/timers/stamp-pluto-run.timer`). A timer that has ever fired catches up at once when it is re-enabled after its slot. So before `timer enable`, check `status`'s `timer.stamp`, not `timer.last_trigger`: after `timer disable` the unit can unload and `last_trigger` reads `n/a` even though the stamp exists.

## Moving judgement into Pluto (Orion precedent)

The in-process design is `docs/superpowers/specs/2026-11-29-pluto-in-process-judgement-design.md`,
with its plan beside it under `plans/`. Read both before touching this area. Decisions Mike made:

- Bill the Claude subscription OAuth token, with `ANTHROPIC_API_KEY` as an override.
- One regime run, then one small run per asset at concurrency 3.
- `pluto run` runs once per trigger, started by a systemd timer, and posts to a Slack incoming
  webhook. No daemon.
- Production runs on venus under its own user, on SQLite. That is a separate sub-project.
- Report tables are rendered in code; only the rationales need the model.

Reuse Orion's agent shape rather than inventing one: `~/git/orion/src/agent/`. Its `model.ts` is a
one-method `ModelClient` seam with server-side `web_search`/`web_fetch`, and `loop.ts` is a manual
tool loop with budgets. Tests use a scripted fake model and make no live calls. Since Orion's
Phase 1, its only AI run type is `disclosure`, started by the daemon's `disclosure_watch` job, so a
long gap in Orion's `agent_runs` is expected. In that job's `jobs.result_json`, `posts` counts Slack
posts, not disclosures found.

How `pluto run` behaves, so docs and operations describe it accurately:

- **Exit codes:** 0 ok, 1 partial (some reads failed, or the Slack post failed), 2 failed.
- **Dry run:** `--dry-run` makes no model calls, takes no lock, writes no `daily_runs` or
  `agent_runs` rows and no report. It still runs the data fetch, so it writes market-data rows and
  exits 2 when Lighter is down. Never document it as "always exits 0" or "writes no rows".
- **Retries:** the regime run and the asset runs each get one retry. A refusal is not retried. A
  rejected credential (401/403) is not retried; it cancels the queued asset pool and fails the day.
- **Resume:** without `--force`, a rerun on the same UTC day does only the missing reads. Compute,
  board, report and post always rerun. The day is computed once at start.

Submit-tool handlers must reject fields that the run sets itself. A tool's `input_schema` can omit
`date`, or omit `symbol`, but the API does not enforce that on non-strict tools. The model can
still send them, and `parseRegimeRead`/`parseAssetRead` accept any past date. So if the input
has its own `date` key, or a `symbol` that is not the run's market, reject it with a fixable
error (`DATE_SET_BY_PLUTO` / `SYMBOL_SET_BY_PLUTO` in `src/agent/`) before calling `runRead*`.
Without this, a run can backdate a read, supersede history, and still report `completed`. Apply
the same rule to any new submit tool. Keep every submit tool's input flat (scalar fields named like
the DB columns) and count rejections per response, not per call. Nested objects get garbled by
opus, and a per-call counter ends the run before the model sees the error.

Measured live behaviour (opus-5-5, 49 markets), the baseline to judge prod days against:
- With the flat submit schema, the 5-minute per-request deadline (`REQUEST_TIMEOUT_MS`) and the npm-version
  lookup in place, a day runs in about 10 min. Each asset run takes 1 request (35–55 s, 3–5 searches). A day
  costs about 6 M input tokens (no caching is possible, mostly search results), 170 k output, 200 searches.
  A day far over that means a stalled request or retries: read `pluto runs --date`.
- The SDK's own timeout does not bound a stalled stream. Keep the per-request deadline on any new model call.
- Against Gordon's harness: technical, macro and inertia sign agree on every market. Catalyst sign
  agrees on 65–80% of markets, and almost every gap is Pluto scoring ±1/2 on a small item Gordon holds at 0.
  Mike accepted that, so don't tune the prompt to close it.
- Pluto has only web_search/web_fetch, no on-chain RPC. It misses governance or contract events that
  only show on-chain (it holds 0 until news reports them). That is the known capability gap; surface it
  rather than calling it a judgement error.
- Multi-day shadow proofs are driven by `~/.hermes/profiles/raymond/scripts/pluto-ret208-shadow-day.sh [N] [date]`
  (scratch under `workspace/pluto/ret208-shadow`; it aborts before touching anything if Gordon's run for the
  day is missing), scheduled as one-shot crons after Gordon's 07:00 run. It hardcodes `S` (scratch dir) and
  `WT` (the worktree it builds and runs); for a new branch run a copy with both repointed, never the original,
  or it shadows the old branch's code. Gordon's install is frozen at the cutover, so shadow a pre-cutover
  day (or the venus copy) and say which in the proof.

## Operating the venus install

The runbook is `docs/ops/venus.md` and the spec and plan are the `2026-11-29-pluto-on-venus` docs. Mike runs
`scripts/provision/pluto-host.sh` as root; Raymond deploys over the `pluto-prod` forced-command key with
`scripts/release/deploy.sh`.

The step-by-step procedure is in `references/venus-operations.md`, and every step in it has been verified. It
covers:
- reaching venus over the key;
- checking the SELF-CHECK count Mike reports, and building his copy/paste `pluto-host.sh` commands;
- tagging, building and deploying a release;
- loading a copy of the live DB and verifying it;
- getting and probing the OAuth token;
- the cutover with its fallback, and how to handle an approval-gated `load`.

Read it before any venus operation.

Rules:

- Root code on venus never opens, stats, chmods or chowns anything under `/home/pluto-prod`. Do the work as
  `runuser -u pluto-prod --` instead, and refuse symlinks in preflight. Why: `pluto-prod` owns that tree, so it can
  swap a file for a symlink and turn a root `chown` or SQLite open into a root escalation. Two review rounds
  caught this, in `pluto-backup` and in `lib.sh`.
- Opening a WAL-mode DB read-only, even a `.backup` copy, leaves a 32 KB `-shm` and an empty `-wal` beside it.
  Code that copies, checks or cleans up a DB directory must handle those two files.
- A run's outcome comes from `runs`, not `status`: after a partial run (exit 1 with `SuccessExitStatus=1`),
  systemd shows `ExecMainStatus=0`.

Before dispatching a planned task that follows a merge of related work, read the merged code and `git log --grep`
for the task's subject. Work like the npm version lookup can land in the other ticket first. When it has, close
the task without code: record a ruling naming the commit that did it and any small remaining gap, then move on.
Don't rebuild it to match the plan's wording. Re-check the plan's expected outputs against the real state, too.
An earlier test load can already have migrated the venus DB, which makes a planned `schema 6 -> 7` deploy check moot.

When Mike answers "go" to a message that lists a sequence of steps, the go covers the whole sequence through to
the next step that needs him. Paid verbs he has already been told about are included.

Searching through a vendor (Parallel) instead of Anthropic's server tools, MCP vs coded adapters, and
Parallel's API/pricing/error shapes: `references/vendor-web-tools.md`, with `scripts/web_tools_probe.py`. The
approved design is `docs/superpowers/specs/2026-12-01-pluto-vendor-web-tools-design.md` (default provider
`parallel`, Anthropic server tools as the config fallback); read it before touching `src/agent/web/`.

The subscription-OAuth request recipe and its pitfalls are in `references/claude-subscription-oauth.md`.
It covers the identity block, the disguised 429, the per-model version floor, what server tools
need, submit-tool design, the cost per run, and a probe.
