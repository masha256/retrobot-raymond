# SDD ledger — plan: /home/hermes/.hermes/profiles/raymond/workspace/search-eval/docs/plan.md
Linear: RET-284
Executor: inline (executing-plans); no git, so "tests:" lines record `python3 -m unittest discover -s tests -t .` runs.
Pre-flight: interfaces checked. T2 store consumes T1 Query; T3/T4 consume T2 CallResult/Hit; T5 consumes T1–T4; T6 consumes T2/T4/T5 send; T7/T8 share fixture DB (tests/fixture_db.py). No conflicts found.
Ruling: no git → no task-start/task-done scripts; ledger lines are written by hand after a green suite run — cost if wrong: none (no history to cut ranges from).
Task 1: complete (tests: python3 -m unittest discover -s tests -t . → 11/11 OK) — RET-285
Task 1: Ruling: seed event_times taken from X snowflake ids / PRNewswire (BN254 14:12Z 6 Dec; Ankr 16:02Z 8 Dec; HOOD perps 17:30Z 8 Dec; LINK 14:00Z 9 Dec) — primary sources — cost if wrong: seeds only measure persistence, not liveness
Task 2: complete (tests: 15/15 OK) — RET-286
Task 3: Ruling: Brave answers a bad key with HTTP 422 SUBSCRIPTION_TOKEN_INVALID, not 401 — mapped to `auth` (http_status kept 422) — cost if wrong: none; otherwise a dead key would be retried as http_error every call
Task 3: Ruling: Brave description/extra_snippets/title have <strong> tags stripped before counting chars — volume should measure text, not markup — cost if wrong: Brave chars slightly understated vs raw
Task 3: Ruling: registry test asserts all 6 arms incl. anthropic; it goes green in Task 4 — cost if wrong: none
Task 3: complete (tests: 28/29, the 1 failing is the Task-4 registry check) — RET-287
Task 4: complete (tests: 39/39 OK) — RET-288; PINNED_VERSION=2.1.238 (local claude --version)
Task 5: Ruling: call_with_retry returns (CallResult, attempts, latency_ms, raw body, raw headers) — the raw file needs the rate-limit/cost headers (spec 4) — cost if wrong: none
Task 5: Ruling: run() takes env= and sleep= kwargs for tests — cost if wrong: none
Task 5: Ruling: each arm starts serially until its first non-auth result, then fans out to 4 workers — makes "3 consecutive auth then skip" exact (a dead key costs 3 calls, not 3+in-flight) — cost if wrong: first call of each arm runs alone (+~1 s per sweep)
Task 5: Ruling: --dry-run ignores the window (it makes no calls) — test pinned RED→GREEN — cost if wrong: none
Task 5: complete (tests: 57/57 OK; CLI dry-run full=151 queries est $5.13, news=49 est $1.67) — RET-289
Task 6: Ruling: event-time lowering only uses provider dates that carry a clock time (raw contains ':' and is not "N ago") — a date-only "2026-12-11" parses to 00:00Z and would fake minute precision and inflate lag — cost if wrong: fewer events reach minute precision
Task 6: Ruling: judge prompt also carries each item's first_seen and provider_dates list — helps the stale-as-new call — cost if wrong: a few more tokens
Task 6: Ruling: default_model_call retries once after 10 s on network/429/5xx (not on identity rejection); timeout 600 s — cost if wrong: one extra sonnet call
Task 6: complete (tests: 70/70 OK) — RET-290
Task 7: Ruling: day unit assigned per sweep by kind and PT clock (full → its PT date; news at/after 07:30 PT → next date) instead of raw (D-1 07:30, D 07:30] bounds — a full sweep that starts at 07:30:20 would otherwise fall into the next day; day_bounds() kept for display — cost if wrong: none
Task 7: Ruling: seeds count only hits returned for queries of the seed's own symbol — broad patterns ("perp") would otherwise match other markets' hits — cost if wrong: a seed found under another market's query is not credited
Task 7: Ruling: precision/rates use judged hits as the denominator; unjudged share reported separately — cost if wrong: none
Task 7: Ruling: the 429 count is calls whose final status was HTTP 429; a 429 that succeeded on retry shows up only under retries (the schema keeps the last attempt) — cost if wrong: transient 429s are under-counted
Task 7: complete (tests: 80/80 OK; one test regex fixed, url+title join) — RET-291
Task 8: complete (tests: 85/85 OK; final + daily rendered from fixture and read) — RET-292
Task 9: Ruling: timers carry AccuracySec=1s (systemd default 1 min would smear sweep start times and liveness) — cost if wrong: none
Task 9: fixed: judge unit logged only `report` output — test_units regex RED→GREEN, suite 87/87
Task 9: complete (tests: 87/87 OK; systemd-analyze calendar next elapse Sun 2026-12-13 15:30 UTC; systemd-analyze verify clean) — RET-293
Task 10: fixed: sonnet-5 thinks by default (5,040 thinking tokens for 10 items), so the first AAPL batch of 46 hit max_tokens twice and came back `invalid` — added judge_request with thinking disabled (spec 8 says off); test_judge_request_thinking_disabled RED→GREEN; re-run judged all 138 items ok (~34 s per symbol)
Task 10: fixed: units used sys.executable (an ephemeral Hermes venv) — install defaults to /usr/bin/python3 (3.12.3, suite green on it); test_system_python_default RED→GREEN
Task 10: acceptance: probe 6/6 ok; mini-sweep 18/18 calls ok; judge 3 symbols ok; secret scan 0 matches over 75 files + DB dump; acceptance data moved to scoping/acceptance-data/
Task 10: start_date=2026-12-13; timers installed (next: full Sun 2026-12-13 15:30Z); a hand-fired seval-news.service logged OUTSIDE_WINDOW via systemd; day-8 cron 1d5037365a14 at 2026-12-20 10:00 PT (origin)
Task 10: Ruling: the judge timer is not window-gated: before and after the window it runs on an empty backlog and writes an empty spot-check and report — harmless, and it lets day 8's 08:30 judge grade the last news sweeps — cost if wrong: a few empty files
Task 10: step 7 (the day-1 check line) is pending until after the first full sweep + judge on 2026-12-13
Final review: fresh reviewer subagent (opus-5-5), verdict "with fixes": 0 Critical, 10 Important, 10 Minor. All 10 Important re-graded as Important (each loses data or biases the scorecard during an unattended week). One fix pass, tests in tests/test_review_fixes.py:
Final: fixed I1 a malformed hit URL aborted the whole sweep — canon() never raises (falls back to the raw string); the drain records an insert failure as status store_error — test_canon_never_raises, test_bad_url_sweep_completes, test_store_failure_is_recorded_not_fatal RED→GREEN
Final: fixed I2 http.client errors and parse() exceptions killed an arm's thread with no record — send() catches Exception; call_with_retry wraps send and parse; one() always queues a result — test_send_catches_http_client_errors, test_parse_exception_is_parse_error, test_warmup_exception_still_records_all_calls RED→GREEN (also Parallel excerpts: None or str handled)
Final: fixed I3 ok-rate used recorded calls as the denominator — it now uses sweeps.n_queries; added completeness() (spec §1 ≥95% test) to daily and final — test_missing_calls_count_as_failures RED→GREEN
Final: fixed I4 recall ground truth now follows spec §9.1 (event-days: an event counts on every day new coverage first appears) — test_event_counts_on_each_day_it_gets_new_coverage RED→GREEN
Final: fixed I5 news-only day 8 excluded from the recall_full denominator (events vs events_any); the full-sweep flag is capped at start+days-1 — test_news_only_day_not_in_recall_full, test_no_full_sweep_flag_after_window RED→GREEN
Final: fixed I6 Exa placeholder midnights (T00:00:00.000Z) no longer count as clock times — test_midnight_is_date_only RED→GREEN
Final: fixed I7 lowering ratchet — events.judge_event_time keeps the judge's time; the 48 h test runs against it; connect() migrates old DBs — test_no_ratchet RED→GREEN
Final: fixed I8 misdated and stale-as-new are now over dated hits, with a per-arm "dated" share in the scorecard (Tavily general: 0% dated in acceptance) — test_dated_share RED→GREEN; test_metrics expectations updated to the new denominators
Final: fixed I9 judge unit TimeoutStartSec 5h; report runs as ExecStopPost (survives a judge failure or timeout) — test_judge_unit RED→GREEN; units reinstalled, systemd-analyze verify clean
Final: fixed I10 our own concurrency could trip Exa's 10 QPS (4 workers × 0.22 s ≈ 18 QPS) — per-arm pacer: exa 0.15 s, each parallel arm 0.25 s — test_min_interval RED→GREEN
Final: suite 104/104 on python3 3.14 and /usr/bin/python3 3.12; spec amended and re-synced; day-8 cron prompt updated with the dated-hits caveat; day-1 check cron scheduled for 2026-12-13 11:00 PT
Final: minor (deferred): a bare 429 "Error" mid-sweep is classified auth, not rate_limited (spec limits that to the first call)
Final: minor (deferred): judge `note` is not validated; a non-string note could half-apply a batch (no rollback in except)
Final: minor (deferred): judge output is not cross-checked (material with event none / off_topic attached to an event)
Final: minor (deferred): liveness counts new_events that no item references (inflates never_share)
Final: minor (deferred): a find before the judged event_time gets lag 0 but does not count as "first sweep"
Final: minor (deferred): the spec's per-hit p10 volume is missing
Final: minor (deferred): "an hour ago", "a day ago" and "yesterday" are not parsed
Final: minor (deferred): Anthropic web_search_tool_result_error (e.g. too_many_requests) is not retried and still carries the $0.01 metered-equivalent
Final: minor (deferred): on day 8, items first seen before ~10:00 Dec 13 fall outside the judge's 7-day lookback if still unjudged
Final: minor (deferred) — fixed in passing: a string `excerpts` from Parallel is no longer joined char by char (needed for the I2 test)
Final: Ruling: declined-to-judge "subscription quota for ~34M tokens/week" — the acceptance header showed 7d utilization 0.23; if the quota runs out, both the Anthropic arm and the judge stop, and the day-1 check will surface it — cost if wrong: lost judge days (the items stay queued and are judged on the next run within 7 days)
Mike (2026-12-12): Slack-notify him when subscription usage passes 80% so he can apply a reset. Added seval/quota.py and the `quota` verb: a 1-token haiku call reads the unified-5h/7d utilization headers; at >=80% and again at >=90% it posts to the Raymond bot's home DM (SLACK_HOME_CHANNEL, verified as an IM with Mike), once per window per step. State file: data/quota-alerts.json. New seval-quota timer runs every :00/:30 PT and is removed with the others. tests/test_quota.py (7) RED→GREEN; suite 111/111 on both interpreters. Live: 5h 3%, 7d 25% (resets Wed Dec 16 02:00 PT), no alert.
Mike (2026-12-12): asked for a test Slack DM through the scheduled path. Added a one-shot flag data/quota-test-request: the next seval-quota run posts a TEST DM with current usage, then deletes the flag (only on Slack ok:true). test_test_flag_sends_once_and_is_consumed RED→GREEN; suite 112/112. Flag armed for the 10:30 PT timer firing; cron e9f182b22199 checks it at 10:33 PT and reports to the thread.
Mike (2026-12-12): confirmed the TEST DM arrived (sent 10:18 PT by seval-quota.service, started from a transient systemd timer). Timer → quota check → Slack path verified end to end. Verify cron e9f182b22199 removed (no longer needed).
Day 1 (2026-12-13): sweep 906/906 calls ok, 0 429s. Judge: 95 ok, 5 invalid (GOOGL/PYTH no JSON; ICP missing id; POL label 'new:1'; STRC month-only true_published) -> 331 items unjudged, seval-judge.service failed (rc 1).
Day 1: fixed: normalise() coerces YYYY-MM / YYYY true_published to the first day; a batch still invalid after its retry is recorded 'split' and halved down to MIN_SPLIT=10 items; invalid replies are saved to data/judge-invalid/ — test_month_only_true_published_normalised, test_failed_batch_is_split_until_bad_items_isolated, test_split_all_ok_returns_zero, test_invalid_reply_saved RED→GREEN; suite 124/124 on both interpreters.
Day 1: catch-up via seval-judge.service at 20:49Z: all 331 judged (GOOGL and ICP split into 2x40 ok; POL/PYTH/STRC ok whole). 0 unjudged.
Mike (2026-12-13): watch Exa/Tavily API limits. Tavily GET /usage readable with the search key: Researcher plan, 312/1,000 plan credits, pay-as-you-go 0/2,000; advanced search = 2 credits/query (302 for day 1's 151). Exa balance needs the Team Management API (service key, by request), so Exa is tracked from our stored costDollars against a balance Mike supplies (config.json exa_balance_usd + exa_balance_at).
Added seval/usage.py (remaining_sweeps forecast, tavily_usage, exa_spent, check) run from the `quota` verb on the 30-min timer; alerts at 80%/90% and on forecast shortfall, once each (data/usage-alerts.json). tests/test_usage.py (6) RED→GREEN; suite 130/130.
Live 21:00Z: 1,935 queries left -> Tavily needs ~3,870 credits vs 2,688 left (short ~1,182) -> Slack alert sent; Exa spent $1.06, needs ~$13.54, balance unknown.
Mike (2026-12-13): Tavily pay-as-you-go limit raised to 4,000; Exa balance $18.91 -> config exa_balance_usd=18.91 at 2026-12-13T21:02:52Z. Live check: Tavily 4,688 left vs ~3,870 needed; Exa $18.91 vs ~$13.54 needed. No shortfall.
Mike (2026-12-13): wants each provider's cost to run Pluto normally on today's watchlist. Measured Pluto volume from agent_runs: venus prod (Anthropic native) 185.9 searches + 23.9 fetches/day over 9 full days (168–214); RET-248 seam shadow (Parallel) 101 + 24 over 1 day. Prices confirmed 2026-12-13 on the provider pricing pages: Parallel search $1–5/1k + extract $1/1k + $5/mo free; Exa contents $1/1k + $10/mo free; Tavily 2 credits/advanced search, extract basic 1 credit/5 URLs, paygo $0.008, Project $30/4k, Bootstrap $100/15k, Startup $220/38k, Growth $500/100k; Brave $5/1k + $5/mo free, no extract API.
Added seval/pluto_cost.py (estimate, aggregate, load_volume), a `pluto-volume` verb (venus sql-ro over ssh + the shadow DB -> config.json pluto_volume) and a "Cost to run Pluto (normal operation)" scorecard section; the old flat cost/Pluto day (200) columns were removed. tests/test_pluto_cost.py (8) RED→GREEN (one wrong expectation fixed: at 11.5k credits Tavily pay-as-you-go beats Bootstrap); suite 138/138. Day-8 cron prompt updated to refresh the volume and include the table.
Ruling: seam providers use the Parallel shadow volume as central and venus volume as high — the only measured seam volume is Parallel's; cost if wrong: a non-Parallel provider's monthly estimate is off by up to ~1.8x, which the high column bounds.
