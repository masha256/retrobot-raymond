# PUMP revenue.annualized: stage $397.1M vs prod $594.3M (−33%)

Read-only analysis, 2026-12-12. Stage = release `orion-2026.12.10.2` (worktree `.worktrees/rel-orion-2026.12.10.2`, HEAD 62cb727).
Sources: stage `report yield pump` (day 2026-12-11), stage `sql-ro` over `orion.observations` (non-superseded rows; a daily
flow row's day = `observed_at − 1 day`), prod figure from `stage/before/pump.json` (old release, day 2026-12-08:
$594.26M = DefiLlama `llama_revenue` 91-day sum $148.16M × 365/91). Stage still holds the `flow_usd.llama_revenue` rows
(to day 12-08), which were used for the like-for-like comparisons below. All numbers were recomputed in Python from the rows.

## 1. How the code computes it (src/report/incomeStatement.ts)

- Window W = 91 days ending on the report day (here 2026-09-12..2026-12-11).
- Lines 364-376: each revenue line's days before its `started` are **zero-filled**.
- Lines 377-386 and 411: a line younger than the window gets the weight `youngWeight = W / n`, where
  `n = days from started through the report day` (`daysIn`). So `annualized = windowSum × (W/n) × 365/W = windowSum × 365/n`,
  which is **each line's own run rate**. The zero-filled days do not dilute the figure.
- `revenue.annualized` = the sum of the six per-line run rates (`annual()`, line 388).
- Caveat: `n` counts calendar days since `started`, not measured days. A missing day after `started` would count as 0 and
  understate the line without any warning. That has not happened yet: every line's row count equals `n`.

Reproduced exactly from the rows:

| line | started | n (days) | window sum | annualized |
|---|---|---|---|---|
| curve | 10-17 | 56 | $37.30M | $243.09M |
| pumpswap_sol | 11-26 | 16 | $2.87M | $65.58M |
| pumpswap_usdc | 11-26 | 16 | $0.16M | $3.65M |
| app | 10-22 | 51 | $7.21M | $51.58M |
| mayhem | 10-17 | 56 | $2.49M | $16.22M |
| terminal | 10-17 | 56 | $2.61M | $17.00M |
| **total** | | | | **$397.12M** |

**The suspected cause is not what happens:** PumpSwap and app are not counted as 0 before they start. They are already annualized
over their own days.

## 2. Where the −33% comes from (594.26 → 397.12, ratio 0.668)

The −33% splits into four multiplicative factors (their product is exactly 0.668):

| factor | value | what it is |
|---|---|---|
| Time window | **0.851 (−14.9%)** | Prod's DefiLlama window (09-09..12-08) includes 09-09..10-16, when DefiLlama averaged $1.8-2.2M/day. Stage's history starts 10-17, and activity has fallen since (DefiLlama: 10-17..31 $1.77M/day, November $1.29M/day, 12-01..07 $1.05M/day). DefiLlama's own run rate over 10-17..12-07 is $505.6M. |
| Coverage | **0.839 (−16.1%)** | First-party total vs DefiLlama over 10-17..12-07, with PumpSwap's pre-11-26 days and app's 10-17..21 imputed at each line's measured share of DefiLlama (PumpSwap SOL 16.7%, USDC 1.0%, app 10.7%; imputed +$10.4M PumpSwap, +$1.1M app). That gives $424.4M. Over 11-26..12-07, when all lines are live, coverage is 89.6% (12-01..07: 89.3%), so coverage was worse in Oct-Nov than the label's 89%. |
| Per-line windows | **0.950 (−5.0%)** | The six run rates cover different periods. PumpSwap's covers only the 16 quieter recent days, while curve/Mayhem/Terminal cover 56 days. The busier Oct-Nov PumpSwap volume is therefore not represented, so the mix is lower than a full-span figure. |
| Extra days | 0.985 (−1.5%) | Stage's report day is 12-11; the figure through 12-07 is $403.2M. |

Rough split in plain terms: about 15 points come from the period compared (Sept/early Oct is gone from stage's history), about
11-16 points from real coverage, and about 5 points from per-line window mixing. **Late-starting lines counted as 0
contribute nothing**, because the code doesn't do that.

## 3. Alternative figures (stage rows, day 12-11)

| basis | per-line run rate | zero-filled over the period |
|---|---|---|
| current (91d window, per-line) | $397.1M | — (a 91-day zero-fill would be ~$224M) |
| last 30 days (11-12..12-11) | $355.5M | $323.1M (PumpSwap has only 16 of the 30 days) |
| last 16 days (11-26..12-11, all lines live) | $354.1M | $354.1M |
| last 7 days (12-05..12-11) | $321.8M | $321.8M |

DefiLlama comparators: 30 days to 12-07 $431.8M, 7 days 12-01..07 $381.5M, 11-26..12-07 $401.3M (first-party $359.7M = 89.6%).
The −11% gap holds when both sides cover the same recent days. The −33% compares a 91-day DefiLlama window that still
contains September with a mostly-Oct-Dec first-party one.

## 4. What already tells the reader

- JSON `incomeStatement.window = {windowDays 91, daysMeasured 56, since 2026-10-17}`. The text report prints
  `window: 56 of 91 days (since 2026-10-17)` (src/cli/commands/report.ts:27).
- JSON per line: `started`, `daysMeasured` (56/16/16/51/56/56), `isNew: true`, and `windowSum`. The text report does **not**
  show per-line days or that each line is its own run rate. It prints only `id $xM measured`.
- Coverage: only in the curve line's `label` ("about 89% of DefiLlama's pump total over 2026-12-01..07"). The text
  report doesn't print labels.
- Growth: `n/m (prior window starts before 2026-10-17)`.
- Nothing states that the figure is a mix of different per-line periods, or that a comparison with the old 91-day figure is
  time-mismatched.

## 5. Side finding: the holders/payout window does not match

`flow_usd.buyback` has history back to 2025 and no `started`, so holders = $269.9M is a full 91-day figure (09-12..12-11)
that includes the busy September. Revenue covers 56/16 days. The payout ratio (269.9/397.1 = 68%) and `protocol` remainder
($127.2M) therefore mix windows. Over the common 16 days, buyback is $167.9M/yr against half of curve+PumpSwap+Terminal = $164.7M,
which is consistent. Buyback's 56-day run rate is $218.1M.

## When the window fills

The 91-day window ending on D starts at D−90.
- curve/Mayhem/Terminal (10-17): full at **2027-01-15**. window.daysMeasured reaches 91 then and the "N of 91" line disappears.
- app (10-22): **2027-01-20**.
- PumpSwap (11-26): **2027-02-24**. From then on every line covers the same 91 days.
- Growth (prior window from 10-17): 2027-04-16; PumpSwap's own prior window from 11-26: 2027-05-26.

## Recommendation

Accept it as it is. Don't change how late-starting lines are annualized: they already use per-line run rates, which is the
right choice. Most of the −33% is real (the time period compared and coverage) and the method does not cause it. The only
method effect is about −5% from mixing per-line windows, and it disappears by 2027-02-24. Cheap follow-ups worth doing
(none block the soak):
1. Tell the soak/parity gate that PUMP `revenue.annualized` is expected to differ from prod on this release, by about −33% now.
2. In the text report, print each young line's days (e.g. `pumpswap_sol $65.58M measured, 16d run rate`), and print the
   coverage note somewhere the text shows.
3. Consider a `started`/history_start for the holders buyback line, or a note on the payout ratio, so holders and revenue
   use the same days until 2027-01-15.
4. Optionally make `youngWeight` use measured days (or flag a gap) instead of calendar days since `started`.
