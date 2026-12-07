# Validating Orion against third-party data (orion-compare)

orion-compare is an internal, private TypeScript CLI that checks Orion against DefiLlama. It lives in RetrogradeCapital/orion-compare and is checked out at `~/git/orion-compare`.
- It reads Orion read-only and pulls DefiLlama's free API.
- It reports gaps over 7, 30 and 91-day rolling sums, and gives each gap a cause or marks it UNEXPLAINED.
- **Licence rule:** DefiLlama figures are for internal checks only. Never republish them on the site and never store them in Orion.

## Running it

```
./bin/orion-compare <asset|all> --env stage|prod|dev [--from D] [--to D] [--json] [--days] [--prices] [--mapping FILE]
```

- **Setup:** `.env` at the repo root (gitignored) holds `ORION_PROD_SSH_KEY`, `ORION_STAGE_SSH_KEY`, `ORION_HOST` and `ORION_DEV_DATABASE_URL`. Writing it trips the dangerous-command approval, so ask first.
- **Exit codes:** 0 when every pair is OK or EXPLAINED, 1 when any pair is UNEXPLAINED, 2 on an ERROR, a usage error or a crash.
- **Prod window:** prod reads are refused from 05:00 to 06:30 America/Los_Angeles, which is Orion's maintenance window.
- **Triage on complete days:** pass `--to <yesterday-1>`. The default `--to` is yesterday, which is often still partial on one side and skews the 7-day window.
- **Assets with short history:** the 91-day window flips to INSUFFICIENT when fewer than half of its days have data. That is expected for those assets.

## Triage procedure for an UNEXPLAINED pair

1. **Get the per-day data.** Run `--json --days` and sum both sides by half-month. A stable ratio points to a definition difference. A ratio that breaks at a date points to an event or a bug. Runs of exact zeros on one side point to an ingest bug.
2. **Read both definitions before changing anything.**
   - **Orion:** the comment above the metric in `~/git/orion/assets/<asset>.yaml`.
   - **DefiLlama:** `api.llama.fi/summary/fees/<slug>?dataType=...` returns `childProtocols[].methodology` and `breakdownMethodology`, which say exactly what each figure includes.
3. **Test mapping variants without editing the repo.** Copy `mapping.yaml` to the scratch directory, add alternative pairs (another `vendor` type, `children`, extra Orion metrics), then run `--mapping <scratch>`. Only commit a variant that lands within tolerance.
4. **Classify the gap:**
   - **Mapping error:** fix the pair.
   - **Known definition difference:** add a `boundary: {text, expect: above|below}` so the result reads EXPLAINED.
   - **Orion bug:** file a ticket with the evidence query. Do not paper over it in the mapping.

## Reading Orion prod directly

- **Quoting:** `sql-ro` takes exactly one argument, and ssh re-joins argv into a remote shell command. Wrap the whole query in single quotes and write SQL literals as `$$...$$`. In Python: `["ssh", ..., "sql-ro", "'" + q + "'"]`.
- **Current rows only:** `observations` keeps every re-read. Filter with `superseded_by is null and status <> $$rejected$$`, or you will sum superseded rows.
- **Spotting overwrite bugs:** query without that filter and order by `observed_at, fetched_at`. You can then see a later nightly run replacing a real value with 0.
- **Prices are levels:** `price_usd` has about one row per UTC day. The day is the UTC date of `observed_at`, with no −1 day shift and no summing.

## DefiLlama semantics and quirks

- **The three series:**
  - `dailyFees`: everything users pay, often including liquidation fees and LP/LLP children.
  - `dailyRevenue`: the protocol's share.
  - `dailyHoldersRevenue`: often adds bribes, burns or reserve yield on top of the protocol's share.
- **Pick the series that matches Orion:** match the dataType to Orion's definition, not to the metric's name. For example, an Orion "fees" metric that excludes liquidation fees matches `dailyRevenue`, not `dailyFees`.
- **`children`:** keeps only the named childProtocols, summed across chains. A day with none of them present is absent, not 0.
- **Price timestamps:** `coins.llama.fi/chart/...?period=1d` stamps some points at 23:56–23:59 of the previous day instead of 00:00. Assign each point to the **nearest** UTC midnight. Flooring puts the point on the wrong day and creates false price gaps of 20% or more.
- **Newest day:** the vendor's newest day is usually partial. Fee timestamps are exact midnights.

## Settled pair decisions (rationale lives in mapping.yaml comments)

- **LIT:** `fees_core + fees_rh` is compared with `dailyRevenue`. Orion's figure is maker, taker, transfer and withdraw fees, and has no liquidation fees.
- **CRV:** the `fees` pair has a `below` boundary. DefiLlama's holders revenue includes every veCRV bribe, while Orion counts admin fees only and books bribes below the line.
- **AERO:** the holders pair has a boundary because DefiLlama includes bribes and the MEV tax.
- **HYPE:** `af_fee_buys` leaves out burns and reserve yield, so it should not be expected to match holders revenue exactly. Check `af_fee_inflow + hype_burned` before calling a gap a bug.
