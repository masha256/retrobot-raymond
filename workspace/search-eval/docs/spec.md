# search-eval: one-week head-to-head of agentic search providers

Linear: RET-284

Status: approved design (Linear thread, 2026-12-09); spec awaiting review.

## 1. Purpose

Pluto's agent searches through a provider seam (RET-248), and the provider decides how fresh its
evidence is, whether it finds an item at all, and how much text it gets. This harness sends the same
Pluto-style queries to six search arms for 7 days. It then writes a scorecard of liveness, recall,
precision, evidence volume, latency, errors and cost, with a recommendation: keep Parallel, switch,
or mix. Changing Pluto's production provider is out of scope; that decision follows the scorecard.

Success: 7 days of complete sweeps (a day counts as complete when at least 95% of each arm's calls
return a parseable result), every day judged, and a scorecard posted to RET-284 on day 8 that
answers, per provider, the six measurements below with numbers.

## 2. Decisions taken in the thread

| # | Decision | Choice |
|---|---|---|
| 1 | Query source | A fixed, Pluto-style set: 3 queries per market × 49 markets, plus seeded events. The venus transcripts are not readable remotely and no prod change is allowed, so the queries Pluto really issued are not available. |
| 2 | Sampling cadence | A full sweep once a day at 07:30 PT, plus news-query sweeps at 13:30, 19:30 and 01:30 PT. That gives 6-hour liveness resolution. |
| 3 | Design sections 1–6 | Approved as presented (runtime, arms, queries, storage, grading, scorecard). |

## 3. Scoping evidence

The scoping files are `scoping/FINDINGS.md`, `scoping/probe.py` and `scoping/probes/*.json`. I sent
one live request per arm on 2026-12-09 for "Chainlink S&P Global DataLink". All of them returned
HTTP 200 with 10 hits:

| Arm | Latency | Text per call | Date field |
|---|---|---|---|
| Parallel fast | 0.7 s | 24.7k chars | `publish_date` (a date) |
| Parallel advanced | 1.3 s | 14.8k | `publish_date` (a date) |
| Exa | 2.6 s | 27.5k, $0.007 | `publishedDate` (ISO, often null) |
| Tavily advanced | 4.7 s | 12.1k | `published_date` |
| Brave | 0.6 s | 15.5k | `page_age` (ISO) |
| Anthropic | 5.1 s | encrypted, 11.3k input tokens | `page_age` (relative) |

## 4. Layout and runtime

Root: `~/.hermes/profiles/raymond/workspace/search-eval/`. There is no git repo. The code is Python 3
standard library only: `urllib.request`, `sqlite3`, `json`, `gzip`, `concurrent.futures` and
`unittest`. Nothing gets a pip install, and it runs under the system `python3` (3.14).

```
search-eval/
  seval/            package: __main__.py (CLI), config.py, env.py, queries.py, arms/*.py,
                    store.py, sweep.py, canon.py, anthropic_client.py, judge.py, metrics.py, report.py
  config.json       run window and arm settings (§5)
  markets.json      49 markets: symbol, name, class (crypto|equity)
  seeds.json        seeded events (§6.3)
  data/seval.db     SQLite store (§7)
  data/raw/<YYYY-MM-DD>/<sweep_id>/<arm>/<query_id>.json.gz
  spot-check/<D>.md 25 judged items a day for Mike
  reports/daily-<D>.md, reports/scorecard.md
  logs/<kind>-<UTC timestamp>.log
  systemd/          the unit and timer files, installed by `seval install-timers`
  tests/            unittest suite + tests/fixtures/ (recorded responses, do not regenerate)
  scoping/          the probe and findings above
  docs/spec.md, docs/plan.md
```

CLI (`python3 -m seval <verb>`, run from the root):

| Verb | Effect |
|---|---|
| `probe [--arm A]` | One fixed query per arm. Prints status, latency, hits and chars per arm. Exit 0 if every arm is ok, 1 otherwise. Writes nothing to the DB. |
| `sweep --kind full\|news [--dry-run] [--limit N] [--ignore-window]` | Runs a sweep (§6). `--dry-run` prints the query list and the cost estimate and makes no calls. `--limit N` keeps only the first N queries, and `--ignore-window` skips the window check; both exist for the live acceptance run. Outside the run window it prints `OUTSIDE_WINDOW` and exits 0. |
| `judge [--day D]` | Grades the unjudged items (§8). D defaults to today's PT date. |
| `report [--day D \| --final]` | Writes `reports/daily-D.md` or `reports/scorecard.md` and prints its path. |
| `status` | Sweep counts per day and kind, per-arm ok rate of the last sweep, judge backlog. |
| `install-timers` / `remove-timers` | Writes or removes the systemd --user units and enables or disables them. |

Secrets come from `~/.hermes/profiles/raymond/.env`. The parser takes the last non-comment
assignment, strips an `export ` prefix and surrounding quotes, and ignores blank values. The keys are
`PARALLEL_API_KEY`, `EXA_API_KEY`, `TAVILY_API_KEY`, `BRAVE_SEARCH_API_KEY` and
`CLAUDE_CODE_OAUTH_TOKEN`. Key values never reach the DB, the raw files, the logs or stdout. A raw
file stores the response body and the rate-limit and cost headers, never the request headers.

Scheduling uses systemd --user timers on uranus (linger is on), with
`OnCalendar=*-*-* HH:MM:00 America/Los_Angeles` and `Persistent=false`. A missed slot stays missed
and is reported as missing; it is not caught up late.

| Unit | Time (PT) | Command |
|---|---|---|
| `seval-full` | 07:30 | `sweep --kind full` |
| `seval-news` | 01:30, 13:30, 19:30 | `sweep --kind news` |
| `seval-judge` | 08:30 | `judge` (TimeoutStartSec 5 h), then `report` as `ExecStopPost`, so it runs even if the judge fails or times out |

`config.json` holds `start_date` (PT, the first full sweep) and `days: 7`. A sweep whose PT time
falls before `start_date 07:30` or after `start_date + 7 days 07:30` is outside the window, which
stops the harness by itself. The window ends just before the day-8 full sweep. That gives 7 full
sweeps and 21 news sweeps (the last one at 01:30 on day 8). On day 8 at 10:00 PT, a one-shot Hermes
cron job (delivered to this thread) runs the final `judge`, then `report --final`. It writes the
recommendation section from the scorecard numbers, posts the scorecard to RET-284 and runs
`remove-timers`.

## 5. Arms

All arms: one query per call, 10 results, no date, domain or recency filters, a 30 s timeout, and at
most 4 calls in flight per arm (arms run concurrently with each other). Call starts are paced per arm:
Exa at least 0.15 s apart (its 10 QPS limit), and each Parallel arm 0.25 s apart (the two share one key's
600/min). Each arm's first calls run serially until one is not `auth`, so a dead key costs exactly 3 calls.

Retry once after 2 s on a timeout, a connection error, HTTP 5xx or HTTP 429. For a 429, honour
`retry-after` up to 10 s. Each call records its attempt count.

HTTP 401/402/403 is `auth`. After 3 consecutive `auth` results, the arm skips its remaining calls in
that sweep, and the skipped calls are recorded with status `skipped_auth`.

| Arm | Request | Hits | Text counted | Provider date | Cost per call |
|---|---|---|---|---|---|
| `parallel_fast` | `POST https://api.parallel.ai/v1/search`, `x-api-key`; `{objective: "Find recent news, announcements and filings relevant to: <q>", search_queries: [<q>], mode: "fast", advanced_settings: {max_results: 10}}` | `results[]` | joined `excerpts` | `publish_date` | $0.001 |
| `parallel_advanced` | same, `mode: "advanced"` | | | | $0.005 |
| `exa` | `POST https://api.exa.ai/search`, `x-api-key`; `{query, numResults: 10, type: "auto", contents: {text: {maxCharacters: 3000}}}` | `results[]` | `text` | `publishedDate` | `costDollars.total` from the response (fallback $0.007) |
| `tavily` | `POST https://api.tavily.com/search`, `Authorization: Bearer`; `{query, max_results: 10, search_depth: "advanced", topic: "news"}` (topic `general` until the 2026-12-13 13:30 PT sweep) | `results[]` | `content` | `published_date` | $0.016 (2 credits × $0.008) |
| `brave` | `GET https://api.search.brave.com/res/v1/web/search?q=&count=10&extra_snippets=true`, `x-subscription-token` | `web.results[]` | `description` + joined `extra_snippets` | `page_age` | $0.005 |
| `anthropic` | Messages API on the subscription token (§5.1) | `web_search_tool_result.content[]` | none (encrypted); volume = `usage.input_tokens` | `page_age` (relative, converted against the call time) | $0 cash; metered equivalent recorded (§9.6) |

Hits with an empty `url` are dropped. Each arm module exposes `build_request(query) -> (method, url,
headers, body)` and `parse(status, body, headers) -> CallResult`, so tests can drive `parse` from
fixtures with no network.

### 5.1 Anthropic arm

Model `claude-haiku-4-5`, `max_tokens` 300, tools
`[{type: "web_search_20250305", name: "web_search", max_uses: 1}]`. The system blocks are, in order:
(1) exactly `You are Claude Code, Anthropic's official CLI for Claude.`; (2) `Run exactly one
web_search with the user's text as the query, verbatim. Then reply OK.`. The user message is the
query.

Auth: `authorization: Bearer <oat>`, `anthropic-beta: claude-code-20250219,oauth-2025-04-20`,
`user-agent: claude-code/<v> (external, cli)` and `x-app: cli`, sent to `https://api.anthropic.com`
pinned. `<v>` is the newer of `claude --version` and the npm registry's
`@anthropic-ai/claude-code` latest (5 s timeout each). If neither answers, a pinned constant is used.
The version is resolved once per process.

The call records:
- `issued_query`: the `server_tool_use.input.query`, so a rewrite is visible;
- `input_tokens`, `output_tokens`;
- `web_search_requests`.

`web_search_requests == 0` is status `no_search`. A bare 429 with body message `Error` on the first
call of a process, or a 400 naming a Claude Code version floor, is `auth` (§5 rules apply).

### 5.2 Excluded arms

Perplexity Sonar, Linkup and You.com are excluded: no keys. There is no fetch arm, and no
agent-level arm (re-running Pluto reads per provider would need Exa/Tavily adapters inside Pluto).
Either can be a follow-up if the scorecard warrants it.

## 6. Queries

### 6.1 Markets

`markets.json` lists the 49 active watchlist symbols, taken from Pluto's `watchlist` on 2026-12-09:

AAPL AAVE ADA AMD AMZN APT ARB AVAX BTC CRO CRV DOGE DOT ETH FARTCOIN FIL GMX GOOGL HOOD HYPE ICP
INTC LDO LINK LIT META MSTR NEAR NVDA OP PLTR POL PUMP PYTH SEI SKY SNDK SOL STRC STRK SUI TRUMP
TRX TSLA UNI USELESS VIRTUAL VVV ZEC.

Each entry is `{symbol, name, class}`. `name` is the search name: "Lighter (LIT)", "Sky (SKY)",
"Strategy STRC preferred stock", "Sandisk (SNDK)". `class` is `equity` for AAPL, AMD, AMZN, GOOGL,
HOOD, INTC, META, MSTR, NVDA, PLTR, SNDK, STRC and TSLA, and `crypto` for the rest.

### 6.2 Templates

`<Mon YYYY>` is the PT month and year of the sweep, e.g. "December 2026". The query id is
`<SYMBOL>:<template>`, stable across days.

| Template | crypto | equity |
|---|---|---|
| `news` | `<name> crypto news <Mon YYYY>` | `<name> stock news <Mon YYYY>` |
| `ann` | `<name> announcement governance upgrade` | `<name> announcement product earnings guidance` |
| `reg` | `<name> exchange listing delisting regulatory` | `<name> SEC filing analyst price target` |

A full sweep runs all 147 template queries plus every seed query. A news sweep runs the 49 `news`
queries.

### 6.3 Seeds

`seeds.json` entries are `{id, symbol, query, event_time (ISO UTC), must_match (regex over url+title,
case-insensitive), note}`. The initial set comes from RET-248, with timestamps checked against the
primary source while the build runs:

1. The Ethereum Foundation's BN254 warning, affecting LIT (6 Dec 2026).
2. S&P Global stablecoin assessments on Canton via Chainlink DataLink, LINK (PRNewswire, 9 Dec 2026, 14:00 UTC).
3. Robinhood's US perpetuals launch, HOOD.
4. Ankr's DOT wind-down, DOT.

These events predate the window, so seeds measure persistence and recall of known material items,
not liveness. A seed counts as found by an arm in a sweep when any hit matches `must_match`.

## 7. Storage (`data/seval.db`)

```
sweeps(id, kind, started_at, ended_at, pt_date, n_queries, est_cost)
queries(id TEXT, sweep_id, symbol, template, text)  PK(sweep_id, id)
calls(id, sweep_id, arm, query_id, started_at, latency_ms, attempts, http_status, status,
      n_hits, text_chars, input_tokens, output_tokens, cost_usd, issued_query, raw_path, error)
hits(id, call_id, rank, url, canon_url, title, provider_date_raw, provider_ts, snippet)
items(id INTEGER UNIQUE, canon_url, symbol, first_seen_at, best_title, best_snippet, judged_at,
      label, true_published, event_id, judge_note, PRIMARY KEY(canon_url, symbol))
events(id, symbol, headline, event_time, time_precision, magnitude, created_day)
judge_runs(id, day, symbol, started_at, model, n_items, input_tokens, output_tokens, status, error)
```

`status` is one of `ok`, `no_results`, `no_search`, `rate_limited`, `http_error`, `timeout`, `auth`,
`skipped_auth`, `parse_error` or `store_error`. `store_error` means the response could not be stored, e.g. a
hit URL that breaks the store; it never aborts the sweep. Any exception in a worker is recorded as a call. `no_results` means HTTP 200 with zero hits. It counts as ok for the
error rate and as zero for recall.

`provider_ts` is UTC ISO. Date-only values become 00:00Z. A relative value ("3 days ago") is taken
against the call time.

`snippet` holds the first 600 chars of the hit's counted text (empty for Anthropic). `text_chars`
counts in Python `len()` code points.

`items` is keyed by canonical URL and symbol. Canonicalisation (`canon.py`) does the following:
- lowercases the scheme and host, drops `www.` and `m.`, and drops the fragment;
- removes the `utm_*`, `ref`, `fbclid`, `gclid` and `mc_cid` query params and sorts the remaining params;
- strips a trailing slash, except on the root;
- maps `x.com` and `twitter.com` to `x.com`.

## 8. Judge

`judge [--day D]` covers every item with `judged_at IS NULL` whose `first_seen_at` is within 7 days
before the judge time. It makes one call per symbol that has items, on the subscription token with
the §5.1 auth. Model: `claude-sonnet-5` (checked by the build probe; if the API rejects it, the plan
names the fallback). Thinking is off and `max_tokens` is 16000. If a symbol has more than 80 items,
they are split into batches of 80.

Prompt input:
- the symbol, its name and class;
- the judge time;
- Pluto's catalyst rubric table, copied from `agent/prompts/asset.md` at build time into
  `seval/rubric.md`;
- this symbol's events from the last 14 days (`id`, `headline`, `event_time`);
- the items, each with: id, url, `best_title`, all provider dates seen, `best_snippet` (600 chars; the
  longest snippet across arms), and the list of arms that returned it.

The output is one JSON object in a fenced block, of this shape:

```
{"items": [{"id", "label": "material|relevant|off_topic|seo_filler",
            "true_published": "YYYY-MM-DD[THH:MMZ]|null", "event": "<existing event id>|new:<n>|none",
            "note": "<= 120 chars"}],
 "new_events": [{"key": "new:<n>", "headline", "event_time": "ISO", "time_precision": "minute|hour|day",
                 "magnitude": 0..10}]}
```

What the labels mean:
- `material`: the item reports an event about this asset with magnitude ≥ 3 on the rubric.
- `relevant`: about the asset, but below 3, or background.
- `off_topic`: not about this asset.
- `seo_filler`: a price-prediction, aggregator or auto-generated page with no new facts.

Validation: every input id appears exactly once, labels and dates parse, and every `event` refers to
a known id or a `new_events` key. On failure, one retry with the validation errors appended; a second
failure records `judge_runs.status = 'invalid'` and leaves those items unjudged for the next run.

Material events are those with magnitude ≥ 3. An event's `event_time` is the earliest credible
publication time, as the judge reads it from the items; it is also kept unchanged as `judge_event_time`.
The harness then lowers `event_time` to the earliest `provider_ts` among the event's items that is
earlier than `judge_event_time` and within 48 h of it, and the precision becomes `minute`. Only provider
dates with a real clock time count: date-only values, relative values ("3 days ago") and placeholder
midnights (`T00:00:00`) do not.

Spot check: after judging, `spot-check/<D>.md` lists 25 random items judged that day, with url,
title, label, true date, event headline and magnitude. It draws 10 from `material` and 15 from the
rest, or as many as exist. Mike marks disagreements in the file, and the final report counts them if
any are marked (`[x]` = disagree).

## 9. Metrics

The unit of a day D is the 24 h ending at the D 07:30 PT full sweep. News sweeps belong to the next
day's unit. Each metric is per arm, per day and over the week.

1. **Recall.** Ground truth for day D is the material events (magnitude ≥ 3) with at least one item
   first seen in D's sweeps.
   - `recall_full`: the share of those events the arm returned in D's full sweep.
   - `recall_any`: the share it returned in any of D's sweeps.

   An event can be ground truth on several days, once for each day new coverage of it first appears.
   Week totals sum the event-days. `recall_full` only sums days that had a full sweep: day 8 has news
   sweeps only.

   Also reported: seeds found per full sweep, and recall split by template.
2. **Precision.** Over the arm's hits on D, scored per hit:
   - 1 for material or relevant, provided the hit is not misdated and not stale-as-new;
   - 0 otherwise.

   The `off_topic` and `seo_filler` rates and the share of unjudged hits (expected 0) are reported
   separately. Misdated and stale-as-new are rates over hits that carry a provider date, shown beside each
   arm's share of dated hits. An arm that returns no dates, like Tavily with `topic: general`, cannot be
   caught misdating, and the dated share makes that visible.
3. **Liveness.** Only events with `event_time` on or after the window start and a precision of
   `minute` or `hour` count. For each event and arm, the lag is the `started_at` of the arm's first
   sweep that returned any item of the event, minus `event_time`. Reported: median and p75 lag in
   hours, the share found in the first sweep after `event_time`, and the share never found in the
   window. Events with only a `day` precision are reported separately in day units.
4. **Stale-as-new and misdated.**
   - A hit is misdated when it has a `provider_ts` and that date is more than 2 days from
     `true_published`.
   - A hit is stale-as-new when `provider_ts` is within 72 h of the call while `true_published` is
     more than 7 days before the call.
   - Also reported: the stale-coverage share, which is hits on `news` queries whose true date is
     more than 7 days old, whatever the provider claimed.
5. **Volume.** `text_chars` per call and per hit: median and p10. For Anthropic, input tokens per
   call instead, flagged as not comparable.
6. **Latency, errors, cost.**
   - Latency: p50 and p95 of `latency_ms` over the calls that ended `ok`.
   - Errors: the error rate (status not `ok` or `no_results`), the 429 count, and retries
     (attempts > 1).
   - Cost: cash per query (the mean of `cost_usd`) and per Pluto day at 200 searches. The Anthropic
     arm also gets a metered-equivalent figure: $10 per 1k searches plus haiku tokens at $1/M input
     and $5/M output. The subscription quota it actually used is shown in tokens. The judge's tokens
     are reported separately.

`report --day D` writes a short table of these metrics for D, plus missing sweeps and errors. It also
reports per-arm complete sweeps: a sweep is complete for an arm when at least 95% of the queries it
SENT (`sweeps.n_queries`) ended `ok` or `no_results`, so missing calls count as failures. This is the
§1 success test. Two failed sweeps in a row are flagged.
`report --final` writes `reports/scorecard.md`, which contains:
- the week table per arm;
- the per-day recall table;
- a seed table;
- the 10 material events with the largest spread across arms (who found each one, and when);
- the spot-check disagreement count;
- the spend: cash per provider, Anthropic tokens and judge tokens;
- an empty `## Recommendation` section, which the day-8 cron agent fills from the numbers. Its
  options are: keep Parallel (fast or advanced), switch to a named arm, or a mix (e.g. a fresher arm
  for news queries).

## 10. Budget

| Item | Per day | Week |
|---|---|---|
| Paid arms | full sweep ~165 queries × $0.034, plus 3 news sweeps × 49 × $0.034 ≈ $10.6 | ≈ $75 |
| Anthropic arm, on the subscription | ~312 haiku requests, ~3.5 M input tokens | ~24 M tokens |
| Judge, on the subscription | ~49–100 sonnet calls, ~1–2 M tokens | ~10 M tokens |

A sweep logs its estimated cash cost before it starts. `sweep --dry-run` prints it.

## 11. Errors and safety

- An arm failing never fails the sweep. Each call is recorded with its status, and the sweep exits
  0 if at least one arm completed. It exits 1 if every arm failed, which shows in `systemctl --user
  status` and in `status`.
- One process runs at a time: `data/.lock` (flock). A sweep that finds the lock held waits up to
  10 min, then exits 2 with `LOCKED`.
- SQLite in WAL mode. Each call is written when it completes, so a crash keeps every finished call.
- Raw files are written before the DB row that points at them.

## 12. Testing

`python3 -m unittest discover -s tests` must pass with no network. A test-only guard replaces
`urllib.request.urlopen` with one that raises.

Fixtures live in `tests/fixtures/`. They are the six scoping probe bodies, trimmed to 3 hits, plus one
recorded error body per arm where obtainable (bad-key 401/403). Mark them "do not regenerate".

Covered:
- each arm's `parse` on its success and error fixtures;
- `canon.py` cases;
- the relative and absolute date parsing;
- the query builder (147 + seeds; equity and crypto templates);
- the window rules;
- the retry and auth-cutoff logic, through a fake transport;
- store writes;
- judge prompt building and output validation, including the retry path, through a fake model;
- every metric, on a small hand-built DB whose expected values are worked out by hand in the test;
- report rendering.

Before the timers are enabled, a live acceptance runs: `probe` (all 6 ok), one `sweep --kind news`
restricted by `--limit 3` to 3 queries, and one `judge` over its items.

## 13. Rollout

1. Build and test.
2. Live acceptance (§12). Its rows are deleted, and the DB is recreated.
3. Set `start_date` to the next PT day, then `install-timers`.
4. Schedule the day-8 Hermes cron.
5. Daily reports stay in `reports/`; nothing is posted daily. The thread gets the day-1 check (Raymond
   reads the first full sweep, judge and daily report by hand on the next human turn after day 1 and
   posts one line) and the final scorecard. An arm that fails two sweeps in a row is flagged at the
   top of the daily report, and the day-8 job surfaces every flag.


## Amendment 2026-12-13: Tavily topic switch (Mike)

From the 2026-12-13 19:30 PT news sweep on, Tavily runs with `topic: "news"`. Before that it ran with `topic: "general"`.
Search depth stays `advanced` (2 credits). No arm is added. Every call records its arm settings in `calls.variant`;
earlier Tavily rows were backfilled as `topic=general`. The scorecard adds a "Tavily: topic general vs news" section.
It compares only days on which every Tavily call used one topic: general covers day 2026-12-13; day 2026-12-14
is mixed and excluded; news covers 2026-12-15 onward. It also shows Tavily's full-sweep recall relative to Parallel
advanced and Exa on the same days, which controls for how hard each day was. The week-wide Tavily numbers mix the
two topics.
