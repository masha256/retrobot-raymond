# Phase 4: orion-compare (internal comparison tool)

- Repo `RetrogradeCapital/orion-compare` (private), checkout `~/git/orion-compare` on uranus. Linear RET-206.
- Spec: `docs/superpowers/specs/2026-12-06-orion-compare-design.md` in that repo (design approved section by section 2026-12-06; written spec awaited Mike's review, then writing-plans).
- Shape (Mike's picks): standalone TypeScript CLI, run on demand (no cron/Slack), compares Orion's DAILY series only (prod `sql-ro`, stage `data show`, dev read-only Postgres) against DefiLlama `/summary/fees` on 7/30/91-day rolling sums; deterministic cause checks + per-asset `mapping.yaml`. Never writes to Orion.
- Licence: Mike accepted DefiLlama's free-API licence risk for this internal side tool only ("side project"). That does NOT relax the no-CoinGecko/DefiLlama rule for Orion live code.
- Single-day gaps are noise for lumpy flows (UNI daily median ±28% while 7d/30d agree within 1.5%); score windows, use days only to locate.
- Open findings at spec time (stage vs DefiLlama, 30d): CRV fees -68%, HYPE af_fee_buys -44%, CAKE burn -12%, LIT gross fees -41%, UNI 91d +14%. Wrappers (cvxCRV/sdCRV/yCRV) have no matching DefiLlama series; out of v1.
- Git identity is set in the repo itself (global identity is Val's); push over HTTPS and confirm with `git ls-remote`.
