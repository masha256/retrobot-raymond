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
| Deployed checkout the harness runs | `/home/hermes/pluto` (has `dist/`) |
| Live install (sqlite, config, reports) | `~/.hermes/profiles/gordon/workspace/pluto` (backed up by Gordon's profile backup) |
| Daily judgement harness | Gordon's Hermes cron "pluto daily agent prompt", 07:00 PT, opus high effort, prompt = "run agent/PROMPT.md", delivers to Slack `C0CBLJ707L5` |
| Run transcripts | `~/.hermes/profiles/gordon/cron/output/<job id>/` |
| Agent contract | `agent/PROMPT.md`, `agent/EXAMPLE.md`, `agent/schemas/*.json` (regenerate with `pluto schema`) |

The harness and live install belong to Gordon's profile: read them freely, never edit Gordon's
cron, skills or workspace without Mike's explicit direction.

## Daily cycle (what the harness does)

`pluto data fetch` → `pluto brief` → regime read (`pluto read regime --file`) → one asset read per
`missing_reads` symbol (`pluto read asset SYM --file`) → `pluto compute` → `pluto board` → report
file `reports/YYYY-MM-DD.md` + a Slack message (fixed-width tables in code fences). Reads are
append-only and supersede per date; every step is idempotent per day. ~49 markets, ~17 min/run.

## Development workflow

1. `git fetch origin` and `git merge --ff-only origin/main` in `~/git/pluto` before branching: the
   local main is often behind merged ticket work, and checking files in a stale tree misleads you
   (e.g. `.hermes-linear.yaml` is already committed on main; Linear setup selects can be skipped).
2. Worktree `.worktrees/<ticket-lower>-<slug>` (`.worktrees` is git-ignored), `npm install`, then
   `npm test` for the baseline (vitest, ~7 s). `npm install` touches `package-lock.json`;
   `git checkout package-lock.json` so install churn never lands in a ticket commit.
3. Tickets usually arrive as "Build with Hermes" → load `linear:manage-superpowers` and follow it,
   plus `linear-superpowers-operations` for the Hermes runtime notes.
4. Specs/plans go in `docs/superpowers/specs|plans/`; read the newest spec first, it supersedes
   older ones (the 2026-09 trading specs are historical after the inertia-only refactor).
5. `tests/agent/docs.test.ts` checks that agent docs name only real CLI commands: when renaming or
   adding a command, update `agent/PROMPT.md` and `agent/EXAMPLE.md` in the same change.
6. Never delete or break `agent/PROMPT.md` or the `pluto read/brief/compute/board` CLI contract while
   Gordon's cron still runs. The cron reads them from `/home/hermes/pluto`, which tracks main, so a
   merge breaks the live harness on its next checkout update. Removing them belongs to the cutover
   that retires the cron.
7. Leave the `pluto board` and `pluto brief` JSON shapes alone for report-only needs. The board's
   `schema_version` must be bumped on ANY shape change, additive or not, and downstream readers
   (Janus, coinrevs) depend on it. Read extra report fields from the DB tables instead.
8. `PlutoConfigSchema` is strict at the top level, with `defaults` (the per-market scoring) and
   `overrides`. Add an install-wide setting as a new top-level key that defaults to `{}`, never
   inside `defaults`: anything under `defaults` feeds `scoringView`, so it would change every
   market's `config_hash`. `pluto.config.defaults.json` is not generated from `DEFAULT_CONFIG`
   and has drifted from it. Treat `DEFAULT_CONFIG` in `src/config/schema.ts` as the truth.
9. A Gordon cron output reflects the code deployed at that run's time. Check when
   `/home/hermes/pluto` was last updated before treating a day's report as the reference format.
10. Proofs against live data: copy the live install into scratch with SQLite `.backup` plus the
   config, and never write to the live `pluto.sqlite`. The copy already holds Gordon's reads for the
   day, so rerunning research on it needs a force flag that supersedes those reads.
11. `npm run typecheck` covers only `src/` (`tsconfig.json` includes `src`), so test files and
   shared test fixtures are never type-checked. After changing shared test helpers, type-check them
   with a throwaway tsconfig that includes `tests`, and don't commit it.
12. Agent-layer tests drive a scripted `ModelClient` (`tests/agent/scripted.ts`: `textMsg`,
   `toolUseMsg`, `searchMsg`, `fetchMsg`, `usage`). Extend those builders rather than hand-rolling
   message shapes; the builders match the SDK types.

## Brainstorming design options with Mike

- Before you present an option that rests on precedent ("like Orion does"), verify the precedent's
  real runtime state: its code, which credential its env files actually hold (checked by prefix),
  and its prod rows (`ssh orion-prod ... sql-ro`). Mike asks for that verification anyway, and a
  claim taken from docs alone has been wrong before.
- Spell out cost and billing consequences in the question itself, e.g. metered key vs subscription,
  and whether search is billed per use.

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

The subscription-OAuth request recipe and its pitfalls (identity block, the disguised 429, what
server tools need, a probe) are in `references/claude-subscription-oauth.md`.
