# Phase 4: orion-compare (internal comparison tool)

- Repo `RetrogradeCapital/orion-compare` (private), checkout `~/git/orion-compare` on uranus; feature work in
  `.worktrees/<branch>`. Linear RET-206 (built through the linear superpowers flow: spec + plan documents, T1-T7
  sub-tickets). Spec `docs/superpowers/specs/2026-12-06-orion-compare-design.md`, plan
  `docs/superpowers/plans/2026-12-06-orion-compare.md`.
- Shape (Mike's picks): standalone TypeScript CLI, run on demand (no cron/Slack), compares Orion's DAILY series only
  (prod `sql-ro`, stage `data show`, dev read-only Postgres) against DefiLlama `/summary/fees` on 7/30/91-day rolling
  sums; deterministic cause checks + per-asset `mapping.yaml`. Never writes to Orion; imports no Orion code.
- Licence: Mike accepted DefiLlama's free-API licence risk for this internal side tool only ("side project"). That
  does NOT relax the no-CoinGecko/DefiLlama rule for Orion live code; its figures are never republished.

## Running it

- `bin/orion-compare <asset|all> --env prod|stage|dev [--from D] [--to D] [--days] [--prices] [--json]`
  (sh wrapper exec'ing the repo's tsx on `src/cli.ts`). `.env` at the repo root: `ORION_PROD_SSH_KEY`,
  `ORION_STAGE_SSH_KEY`, `ORION_HOST`, `ORION_DEV_DATABASE_URL` (only the chosen env's keys are required).
- Exit 0 = all OK/EXPLAINED, 1 = any UNEXPLAINED/INSUFFICIENT, 2 = any ERROR or usage error.
- Prod reads are refused 05:00-06:30 PT (nightly maintenance window).
- DefiLlama replies are cached per UTC day under `~/.cache/orion-compare/<day>/`; re-runs the same day hit no network.

## Data facts the tool depends on (measured)

- `sql-ro` prints `{"rows": [...], "rowCount": n}`; a refused statement exits 1 with `{"error": {code, message}}`
  ("cannot execute DELETE in a read-only transaction"). Pass the query as ONE argv element wrapped in single quotes,
  `$$...$$` literals, no backslash.
- Daily FLOW rows are stamped 00:00Z of D+1 and carry `source_detail.day` = D when source_detail is JSON; HYPE flows
  have plain-text source_detail, so fall back to stamp − 1 day. `period_days > 1` rows cover several days.
- LEVEL rows (e.g. `price_usd`) are ~1 per day stamped ~00:48Z with plain-text source_detail: day = UTC date of
  observed_at, last row wins. Applying the flow rule (−1 day, summing) corrupts them. Orion's price for day D lines
  up with DefiLlama's `coins.llama.fi` 00:00Z point for D.
- Orion's `coverage` column is a basis label (`{"basis": "fills" | "history" | "fills_only" | "measured" |
  "spread"}`), not a completeness fraction; `data show` on stage omits it. Exclude days by basis only where a mapping
  pair lists it in `exclude_basis`.
- DefiLlama: `totalDataChart` = `[[unixSeconds, usd]]`, floor timestamps to the UTC day in code; the newest day is
  partial (exclude it). `&excludeTotalDataChartBreakdown=true` cuts the reply ~17x. Unknown slug = HTTP 400
  "Fees for <slug> not found". Working slugs: aerodrome, chainlink, lighter, pump, sky, uniswap, venice,
  pancakeswap, curve-finance, hyperliquid, convex-finance, stake-dao, yearn-finance. Coin ids: coingecko:uniswap,
  venice-token, pancakeswap-token, pump-fun, lighter, sky, chainlink, aerodrome-finance, curve-dao-token, hyperliquid.

## Findings and coverage

- Single-day gaps are noise for lumpy flows (UNI daily median ±28% while 7d/30d agree within 1.5%); score windows,
  use days only to locate.
- Aligned pairs at spec time (7d/30d within ~2%): AERO voter_fees+vote_incentives, LINK reserve, LIT buyback, PUMP
  buyback, SKY buyback+stakers, UNI burn, VVV burn.
- Open findings to triage in the live-run task (stage vs DefiLlama, 30d): CRV fees -68%, HYPE af_fee_buys -44%,
  CAKE burn -12%, LIT gross fees -41%, UNI 91d +14%. Each is a mapping fix (`children`/`ratio`/`boundary`) or an
  Orion question for Mike.
- Out of v1: cvxCRV/sdCRV/yCRV (DefiLlama has only whole-protocol series, off by 25-500%); PUMP
  `flow_usd.llama_revenue` (DefiLlama-sourced, comparing it is circular).
- Git identity is set in the repo itself (global identity is Val's); push over HTTPS and confirm with `git ls-remote`.
