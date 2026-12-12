# search-eval (RET-284)

One-week head-to-head of agentic search providers on a fixed, Pluto-style query set.
The spec is in `docs/spec.md`, the plan in `docs/plan.md`, and the build ledger and rulings in `docs/progress.md`.

## Run window

`config.json` sets `start_date: 2026-12-13` and `days: 7`. The window runs from 2026-12-13 07:30 PT to
2026-12-20 07:30 PT; the end is exclusive. Sweeps outside the window print `OUTSIDE_WINDOW` and make no
calls.

systemd --user timers (installed with `python3 -m seval install-timers`) fire at these PT times:

| Timer | Time | Command |
|---|---|---|
| `seval-full` | 07:30 | `sweep --kind full`: 147 template queries plus 4 seeds × 6 arms |
| `seval-news` | 01:30, 13:30, 19:30 | `sweep --kind news`: 49 queries × 6 arms |
| `seval-judge` | 08:30 | `judge`, then `report` (ExecStopPost) |
| `seval-quota` | every :00 and :30 | `quota`: Slack-DMs Mike at 80% and 90% of the 5h or 7d Claude subscription window |

On 2026-12-20 at 10:00 PT, a one-shot Hermes cron (`1d5037365a14`) runs the final judge and
`report --final`, removes the timers and posts the scorecard to RET-284. A second one-shot
(`19d0cf1cf996`, 2026-12-13 11:00 PT) posts the day-1 health check there.

## Verbs (`/usr/bin/python3 -m seval <verb>`, run from this directory)

- `probe [--arm A]`: one live query per arm.
- `sweep --kind full|news [--dry-run] [--limit N] [--ignore-window]`
- `judge [--day D]`: sonnet-5 on the subscription token. It grades unjudged items and writes `spot-check/D.md`.
- `report [--day D | --final]`: writes `reports/daily-D.md` or `reports/scorecard.md`.
- `status`
- `install-timers`
- `remove-timers`: stops everything.

## Files

- `data/seval.db`: SQLite (sweeps, queries, calls, hits, items, events, judge_runs).
- `data/raw/<pt_date>/<sweep>/<arm>/<query>.json.gz`: raw responses (body, plus rate-limit and cost headers).
- `logs/`: one log per timer run.
- `spot-check/<D>.md`: 25 judged items a day. Mark `[x]` where you disagree.
- `scoping/`: the first probes, plus `acceptance-data/` from the 2026-12-12 live acceptance.

## Tests

`python3 -m unittest discover -s tests -t .` runs with no network. A guard in `tests/__init__.py` blocks
`urlopen`.
