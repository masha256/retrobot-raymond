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
3. Tickets usually arrive as "Build with Hermes" → load `linear:manage-superpowers` and follow it.
4. Specs/plans go in `docs/superpowers/specs|plans/`; read the newest spec first, it supersedes
   older ones (the 2026-09 trading specs are historical after the inertia-only refactor).
5. `tests/agent/docs.test.ts` checks that agent docs name only real CLI commands: when renaming or
   adding a command, update `agent/PROMPT.md` and `agent/EXAMPLE.md` in the same change.

## Moving judgement into Pluto (Orion precedent)

Orion already runs its LLM agent in-process; reuse its shape rather than inventing one. Look at
`~/git/orion/src/agent/` (`model.ts` one-method `ModelClient` seam over `@anthropic-ai/sdk` with
streamed requests and server-side `web_search`/`web_fetch`; `loop.ts` manual tool loop with
request/token/search budgets; `cost.ts` price table applied at read time; scripted fake model in
tests, no live calls in CI) and the scheduling spec
`docs/superpowers/specs/2026-09-21-orion-scheduling-design.md` (daemon/systemd + Slack notify).
Orion split "agent runner" and "scheduling + delivery" into separate sub-projects; offer the same
split. Report tables are mechanical and belong in code; only rationales need the model.

Credentials facts (verified 2026-11-29, RET-208): the Hermes harness bills the Claude subscription
(`CLAUDE_CODE_OAUTH_TOKEN`, `sk-ant-oat…`); Orion bills a metered Console key (`ANTHROPIC_API_KEY`,
`sk-ant-api…`, in `~/git/orion/.env` on uranus and prod's venus env). When surveying keys, check app
`.env` files too, not just Hermes profile `.env`s. Compare key types by prefix only, never print them.
Since Orion Phase 1 its only AI run type is `disclosure`, started by the daemon's daily
`disclosure_watch` job when the LIT investor-update feed has a new post. The `jobs.result_json.posts`
field counts Slack posts, not disclosures found. Prod has had no agent run since Nov 2; that's by design.

Subscription OAuth through the raw SDK (probed 2026-11-29, Mike chose it for RET-208): `authToken` = the
`sk-ant-oat…` token, headers `anthropic-beta: claude-code-20250219,oauth-2025-04-20`,
`user-agent: claude-code/<`claude --version`> (external, cli)`, `x-app: cli`, and the FIRST system
block must be exactly "You are Claude Code, Anthropic's official CLI for Claude." Without that block
the API returns a bare 429 `rate_limit_error` (it looks like rate limiting but it's a rejection).
With it, server-side `web_search_20260209` (use `allowed_callers: ["direct"]`, or it burns
`max_uses` on code execution) and `web_search_20250305` both work on sonnet-5 and opus-5-5.
Hermes's adapter (`agent/anthropic_adapter.py` in the hermes install) is the reference for these quirks.
