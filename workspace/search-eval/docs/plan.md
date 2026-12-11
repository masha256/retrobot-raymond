# search-eval Implementation Plan

Linear: RET-284

> **For agentic workers:** Execution is inline (superpowers:executing-plans), as Mike approved on
> 2026-12-09. There is no git repo: where a plan would commit, run the full suite instead and tick
> the step. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Build `search-eval`, a harness that sends Pluto-style queries to six search arms for 7 days.
It judges what they return and writes a scorecard: liveness, recall, precision, volume, latency,
errors and cost.

**Architecture:**
- `python3 -m seval`, a small CLI.
- Arm modules are pure: `build_request` and `parse`. A shared transport does the retries.
- A sweep runner writes raw files and SQLite rows as each call finishes.
- A judge calls Claude on the subscription token.
- Metrics and report modules are pure SQL plus Python over the DB.
- systemd --user timers drive the schedule. A one-shot Hermes cron runs the final report on day 8.

**Tech Stack:** Python 3.14 standard library only (`urllib.request`, `sqlite3`, `json`, `gzip`,
`concurrent.futures`, `fcntl`, `zoneinfo`, `unittest`). Runs under the system `python3`.

**Spec:** `~/.hermes/profiles/raymond/workspace/search-eval/docs/spec.md`. Section numbers below
(§n) refer to it.

## Global Constraints

- Root: `/home/hermes/.hermes/profiles/raymond/workspace/search-eval` (`$ROOT`). No git, no pip.
- Secrets come only from `~/.hermes/profiles/raymond/.env`. The parser takes the last non-comment
  assignment, strips an `export ` prefix and surrounding quotes, and ignores blank values. A secret
  value never appears in the DB, raw files, logs or stdout.
- Arms: `parallel_fast`, `parallel_advanced`, `exa`, `tavily`, `brave`, `anthropic`. Each call is one
  query with 10 results, no date, domain or recency filters, and a 30 s timeout.
- Concurrency: at most 4 calls in flight per arm; arms run concurrently.
- Retries: one retry after 2 s on a timeout, a connection error, 5xx or 429. For a 429, honour
  `retry-after` up to 10 s.
- `auth` is HTTP 401/402/403, plus the Anthropic identity 429 and the version-floor 400. After 3
  consecutive `auth` results, the arm's remaining calls in the sweep become `skipped_auth`.
- Call statuses: `ok`, `no_results`, `no_search`, `rate_limited`, `http_error`, `timeout`, `auth`,
  `skipped_auth`, `parse_error`.
- Cost per call: parallel_fast $0.001, parallel_advanced $0.005, exa `costDollars.total` (fallback
  $0.007), tavily $0.016, brave $0.005, anthropic $0.
- Anthropic metered equivalent: $10 per 1k searches, haiku $1/M input and $5/M output.
- Anthropic: model `claude-haiku-4-5`, `max_tokens` 300, tool
  `{type: "web_search_20250305", name: "web_search", max_uses: 1}`. Base URL pinned to
  `https://api.anthropic.com`. The first system block is exactly
  `You are Claude Code, Anthropic's official CLI for Claude.`
- Judge: `claude-sonnet-5` with thinking off, `max_tokens` 16000, at most 80 items per call, one retry
  on invalid output.
- Window: from `start_date` 07:30 PT to `start_date + 7 days` 07:30 PT, end exclusive. Time zone
  `America/Los_Angeles`.
- Timers (PT): full 07:30; news 01:30, 13:30, 19:30; judge+report 08:30; `Persistent=false`.
- Tests: `python3 -m unittest discover -s tests -t .` runs with no network. The guard in
  `tests/__init__.py` makes `urllib.request.urlopen` raise.

## Review Focus

1. **A provider returns HTTP 200 with an unexpected shape** (an `error` key, `results: null`, HTML).
   Expect `parse_error` with the first 300 chars in `error`, not a crash that kills the arm's other
   calls. Tested in Task 3 and Task 4.
2. **The same canonical URL is returned for two different symbols**, e.g. a market-wide article on
   both BTC and ETH. Expect separate `items` rows per (canon_url, symbol), each judged in its own
   symbol's context. Tested in Task 2 (store) and Task 6.
3. **Judge output with a duplicate, missing or unknown item id, or an event key that
   `new_events` never defines.** Expect the retry with the errors listed, then `invalid` with the
   items left unjudged. Tested in Task 6.
4. **A sweep starting while the previous one still holds the lock** (a slow 07:30 full sweep
   overlapping a judge at 08:30). Expect the judge to wait, then run. A second sweep exits 2 with
   `LOCKED` after 10 min. Tested in Task 5 with a short timeout.
5. **A DST or month boundary inside the window.** The `<Mon YYYY>` text and the `pt_date` both come
   from PT local time, so a 01:30 PT sweep on the 1st carries the new month. Tested in Task 1.

---

### Task 1: Project skeleton, env, config, markets, seeds, query builder — RET-285

**Files:**
- Create: `seval/__init__.py`, `seval/__main__.py` (argparse skeleton; verbs added by later tasks),
  `seval/env.py`, `seval/config.py`, `seval/queries.py`
- Create: `config.json`, `markets.json`, `seeds.json`
- Create: `tests/__init__.py` (network guard), `tests/test_env.py`, `tests/test_config.py`,
  `tests/test_queries.py`

**Interfaces:**
- Produces:
  - `env.load_env(path: Path = ENV_PATH) -> dict[str, str]`
  - `config.ROOT: Path`, `config.PT = ZoneInfo("America/Los_Angeles")`, `config.load() -> Config`
    (a dataclass with `start_date: date | None`, `days: int`, `arms: list[str]`)
  - `config.window(cfg) -> tuple[datetime, datetime] | None` (UTC-aware)
  - `config.in_window(cfg, now: datetime) -> bool`
  - `config.pt_date(ts: datetime) -> str` (YYYY-MM-DD)
  - `queries.Query(id: str, symbol: str, template: str, text: str)` (a dataclass)
  - `queries.build(kind: "full" | "news", now: datetime, markets: list[dict], seeds: list[dict]) -> list[Query]`
  - `queries.load_markets() -> list[dict]`, `queries.load_seeds() -> list[dict]`

- [ ] **Step 1: Write the failing tests**
  - `test_env.LoadEnvTest`, from a temp file:
    - the last assignment wins;
    - `export K=v` is parsed;
    - quotes are stripped;
    - `# K=v` is ignored;
    - `K=` is absent from the result.
  - `test_config.WindowTest`, with `start_date=2026-12-11`, `days=7`:
    - window = (2026-12-11T15:30Z, 2026-12-18T15:30Z);
    - `in_window` holds at 15:30:00Z exactly and not at 2026-12-18T15:30Z;
    - `start_date: null` → `window()` is `None` and `in_window` is False;
    - `pt_date(2026-12-12T09:30Z) == "2026-12-12"` (01:30 PT) and `pt_date(2026-12-12T07:00Z) == "2026-12-11"`.
  - `test_queries`:
    - `len(load_markets()) == 49`, the symbols equal the spec §6.1 list, and the 13 equities have
      class `equity`;
    - `build("full", now)` returns 147 + len(seeds) queries with unique ids;
    - `build("news", now)` returns 49 queries, all with template `news`;
    - `AAPL:news` text == `"Apple (AAPL) stock news December 2026"` for `now` = 2026-12-10T16:00Z;
    - `BTC:reg` text == `"Bitcoin (BTC) exchange listing delisting regulatory"`;
    - month boundary: `now = 2027-01-01T09:30Z` (01:30 PT, Jan 1) gives `"... January 2027"`;
    - seed queries carry id `seed:<seed id>` and template `seed`.
  - `tests/__init__.py`: `urllib.request.urlopen` is replaced by a function that raises
    `RuntimeError("network disabled in tests")`.

- [ ] **Step 2: Run** `python3 -m unittest discover -s tests -t .`. Expected: the import errors and
  failures above.

- [ ] **Step 3: Write the data files**
  - `markets.json`: `{symbol, name, class}` for the 49 symbols. Names follow the pattern
    "<Common name> (<SYM>)", with these exceptions: STRC → "Strategy STRC preferred stock",
    MSTR → "Strategy (MSTR)", LIT → "Lighter (LIT)", SKY → "Sky (SKY)", POL → "Polygon (POL)",
    USELESS → "Useless Coin (USELESS)", VVV → "Venice AI (VVV)", PUMP → "Pump.fun (PUMP)".
  - `seeds.json`: the 4 seeds from §6.3. Each `event_time` is checked against the primary source
    with `web_search` while doing this step. Each `must_match` is a regex such as
    `(?i)bn254.*(lighter|insecure)|lighter.*bn254`.
  - `config.json`: `{"start_date": null, "days": 7, "arms": [six arms]}`.

- [ ] **Step 4: Implement** `env.py`, `config.py` and `queries.py` to the interfaces. The month text is
  `now.astimezone(PT).strftime("%B %Y")`. The templates are copied verbatim from §6.2.

- [ ] **Step 5: Run the suite.** Expected: all pass.

### Task 2: URL canonicalisation, date parsing, store — RET-286

**Files:**
- Create: `seval/canon.py`, `seval/dates.py`, `seval/store.py`
- Test: `tests/test_canon.py`, `tests/test_dates.py`, `tests/test_store.py`

**Interfaces:**
- Produces:
  - `canon.canon(url: str) -> str`
  - `dates.parse_provider_date(raw: str | None, call_ts: datetime) -> str | None` (UTC ISO `YYYY-MM-DDTHH:MM:SSZ`)
  - `store.connect(path: Path = ROOT/"data/seval.db") -> sqlite3.Connection` (WAL; creates the §7
    schema; `row_factory = sqlite3.Row`)
  - `store.Hit(rank: int, url: str, title: str, provider_date_raw: str | None, snippet: str)` (a dataclass)
  - `store.CallResult(status: str, http_status: int | None, n_hits: int, hits: list[Hit], text_chars: int, input_tokens: int | None, output_tokens: int | None, cost_usd: float, issued_query: str | None, error: str | None, web_search_requests: int | None = None)`
  - `store.insert_sweep(conn, kind, started_at, pt_date, n_queries, est_cost) -> int`
  - `store.finish_sweep(conn, sweep_id, ended_at)`
  - `store.insert_queries(conn, sweep_id, queries)`
  - `store.insert_call(conn, sweep_id, arm, query: Query, started_at, latency_ms, attempts, result: CallResult, raw_path: str | None) -> int`.
    It also writes the `hits` rows (computing `canon_url` and `provider_ts`), and upserts `items` by
    (canon_url, symbol). On a new item it sets `first_seen_at` to the call's `started_at`. On an
    existing one it keeps the earliest `first_seen_at`, and updates `best_title` if the stored one
    is empty and `best_snippet` if the new snippet is longer.

`items` needs a composite key, which §7 now records as `PRIMARY KEY(canon_url, symbol)`, with an
`id INTEGER UNIQUE` column (assigned on insert) for the judge's item ids.

- [ ] **Step 1: Write the failing tests**
  - `test_canon`:
    - `https://WWW.Example.com/a/?utm_source=x&b=2&a=1#frag` → `https://example.com/a?a=1&b=2`;
    - `https://twitter.com/chainlink/status/1` → `https://x.com/chainlink/status/1`;
    - `https://m.example.com/` → `https://example.com/`;
    - `?fbclid=..&gclid=..&mc_cid=..&ref=..` are all removed.
  - `test_dates` (call_ts = 2026-12-10T15:30Z):
    - `"2026-12-09"` → `2026-12-09T00:00:00Z`;
    - `"2026-12-09T14:00:00.000Z"` → `2026-12-09T14:00:00Z`;
    - `"Wed, 09 Dec 2026 14:31:51 GMT"` → `2026-12-09T14:31:51Z`;
    - `"2026-12-09T18:16:15"` (no tz) → treated as UTC;
    - `"3 days ago"` → `2026-12-07T15:30:00Z`;
    - `"0 days ago"` → `2026-12-10T15:30:00Z`;
    - `"5 hours ago"` → `2026-12-10T10:30:00Z`;
    - `"December 9, 2026"` → `2026-12-09T00:00:00Z`;
    - `None` and `"garbage"` → `None`.
  - `test_store`, on a temp DB:
    - insert a sweep, queries and one call with 2 hits: the hits rows have `canon_url` and
      `provider_ts`, and 2 items rows exist;
    - a second call at a later time returning one of the same URLs with a longer snippet: the item
      count is unchanged, `first_seen_at` is unchanged, and `best_snippet` is updated;
    - the same URL for symbol ETH creates a separate item with a different `id`.

- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** with `urllib.parse`, plus `email.utils.parsedate_to_datetime` for
  RFC-2822, `datetime.fromisoformat`, a regex for `N (minutes|hours|days|weeks) ago`, and
  `strptime("%B %d, %Y")`.
- [ ] **Step 4: Run the suite.** Expected: all pass.

### Task 3: HTTP arms (Parallel ×2, Exa, Tavily, Brave) — RET-287

**Files:**
- Create: `seval/arms/__init__.py` (the registry `ARMS: dict[str, ArmModule]` and the `Request`
  dataclass), `seval/arms/parallel.py`, `seval/arms/exa.py`, `seval/arms/tavily.py`,
  `seval/arms/brave.py`
- Create: `tests/fixtures/` from `scoping/probes/*.json`: `parallel_fast.json`, `exa.json`,
  `tavily.json`, `brave.json`, `anthropic.json`, each trimmed to 3 hits; plus `<arm>_auth.json`
  recorded live with a deliberately bad key (step 1). Add `tests/fixtures/README.md` saying "recorded
  2026-12, do not regenerate".
- Test: `tests/test_arms_http.py`

**Interfaces:**
- Consumes: `store.CallResult`, `store.Hit`, `env.load_env`
- Produces:
  - `arms.Request(method: str, url: str, headers: dict, body: bytes | None)`
  - each module exposes `build_request(query_text: str, env: dict) -> Request` and
    `parse(status: int, body: bytes, headers: dict) -> CallResult`
  - `parallel.py` exposes two module-like objects, `FAST` and `ADVANCED`
  - `ARMS` keys are exactly the six arm names (anthropic is registered in Task 4)
  - `parse` maps any status ≥ 400 to the status table (401/402/403 → `auth`, 429 → `rate_limited`,
    else `http_error`) with `error = body[:300]`. A 200 that can't be parsed into the expected
    list → `parse_error`. A 200 with zero hits → `no_results`.

- [ ] **Step 1: Record the auth fixtures.** For each of the 4 HTTP providers, make one live call with
  the key replaced by `"invalid"` and save the status and body. (This is the only network use
  outside acceptance; Parallel and Brave cost nothing for a rejected call.)
- [ ] **Step 2: Write the failing tests**, per arm:
  - `build_request("q", env)`:
    - method and URL as in the §5 table;
    - the auth header holds the env value;
    - the body JSON matches §5 exactly (Parallel `objective` ==
      `"Find recent news, announcements and filings relevant to: q"`, `mode` fast/advanced,
      `advanced_settings.max_results == 10`; Exa `contents.text.maxCharacters == 3000`; Tavily
      `search_depth == "advanced"`, `topic == "general"`; Brave URL query has `count=10&extra_snippets=true`).
  - `parse(200, fixture)`:
    - `status == "ok"`, `n_hits == 3`;
    - the first hit URL equals the fixture's;
    - `text_chars` equals the sum of the counted-text lengths, computed in the test from the
      fixture by the §5 rule;
    - `snippet` is ≤ 600 chars;
    - `cost_usd` (Exa from `costDollars.total`; the others are constants).
  - `parse(401|403, auth fixture)` gives `auth`.
  - `parse(200, b'{"error":"x"}')` gives `parse_error`.
  - `parse(200, b'<html>')` gives `parse_error`.
  - `parse(200, results=[])` gives `no_results`.
  - A hit with an empty url is dropped.
  - `build_request` never puts the key anywhere except the headers. Assert that the key string is
    not in `url` or `body`.
- [ ] **Step 3: Run.** Expected: FAIL.
- [ ] **Step 4: Implement** the four modules.
- [ ] **Step 5: Run the suite.** Expected: all pass.

### Task 4: Anthropic client and arm — RET-288

**Files:**
- Create: `seval/anthropic_client.py`, `seval/arms/anthropic.py`
- Test: `tests/test_anthropic.py`

**Interfaces:**
- Consumes: `arms.Request`, `store.CallResult`
- Produces:
  - `anthropic_client.claude_code_version() -> str`. The newer of `claude --version` and the npm
    registry's latest (5 s each); otherwise `PINNED_VERSION = "2.1.0"`. Cached per process.
  - `anthropic_client.headers(token: str, version: str) -> dict`
  - `anthropic_client.messages_request(token, body: dict) -> Request` (POST
    `https://api.anthropic.com/v1/messages`, `anthropic-version: 2023-06-01`)
  - `anthropic_client.IDENTITY = "You are Claude Code, Anthropic's official CLI for Claude."`
  - `arms/anthropic.py`: `build_request(query_text, env) -> Request` and `parse(status, body, headers) -> CallResult`
  - `anthropic_client.is_auth_rejection(status: int, body: bytes) -> bool`: a 429 whose
    `error.message == "Error"`, or a 400 whose message contains `does not support this model`.

- [ ] **Step 1: Write the failing tests**
  - `build_request`:
    - body `model == "claude-haiku-4-5"`, `max_tokens == 300`;
    - tools as in Global Constraints;
    - `system[0].text == IDENTITY`;
    - `system[1].text` is the §5.1 instruction;
    - the user content is the query.
  - Headers:
    - `authorization == "Bearer <tok>"`;
    - `anthropic-beta == "claude-code-20250219,oauth-2025-04-20"`;
    - `x-app == "cli"`;
    - `user-agent` starts with `claude-code/`;
    - there is no `x-api-key`.
  - `parse(200, fixture)`:
    - `ok`, 3 hits, `text_chars == 0`;
    - `input_tokens` and `output_tokens` from usage;
    - `issued_query` == the `server_tool_use.input.query`;
    - `web_search_requests == 1`;
    - `provider_date_raw == page_age`.
  - A response with no `web_search_tool_result` and `web_search_requests: 0` gives `no_search`.
  - `parse(429, {"error":{"type":"rate_limit_error","message":"Error"}})` gives `auth`.
  - `parse(429, {"error":{"message":"Rate limited"}})` gives `rate_limited`.
  - `claude_code_version` with stubbed `subprocess.run` and `urlopen`: `"2.0.9"` vs `"2.1.3"` gives
    `"2.1.3"`, and both failing gives `PINNED_VERSION`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** Register `anthropic` in `ARMS`.
- [ ] **Step 4: Run the suite.** Expected: all pass.

### Task 5: Transport, sweep runner, lock, `probe` / `sweep` / `status` verbs — RET-289

**Files:**
- Create: `seval/transport.py`, `seval/sweep.py`, `seval/lock.py`
- Modify: `seval/__main__.py` (the `probe`, `sweep` and `status` verbs)
- Test: `tests/test_transport.py`, `tests/test_sweep.py`, `tests/test_lock.py`

**Interfaces:**
- Consumes: everything from Tasks 1–4
- Produces:
  - `transport.send(req: Request, timeout: float = 30) -> tuple[int | None, bytes, dict, str | None]`
    returns (status, body, headers, net_error). It wraps `urlopen` and turns `HTTPError` into a
    (status, body) result.
  - `transport.call_with_retry(arm_mod, query_text, env, send=transport.send, sleep=time.sleep) -> tuple[CallResult, int attempts, int latency_ms, bytes raw]`.
    Retries once per Global Constraints. Latency is the last attempt's.
  - `sweep.run(kind, *, now=None, limit=None, ignore_window=False, dry_run=False, arms=None, send=transport.send, conn=None, root=ROOT) -> int`
    returns the exit code: 0, or 1 if every arm failed.
  - `lock.hold(path=ROOT/"data/.lock", wait_s=600)`, a context manager raising `lock.Locked`

Each arm gets its own `ThreadPoolExecutor(max_workers=4)`, and each arm's loop runs in its own
thread. Writes go through one writer: a `queue.Queue` drained by the main thread, so each call's
raw file and DB row are written as it completes. The raw path is
`data/raw/<pt_date>/<sweep_id>/<arm>/<query_id with ':' → '_'>.json.gz`, holding
`{status, headers (filtered to ratelimit|cost|credit|retry), body}`.

- [ ] **Step 1: Write the failing tests**, with a fake `send` that returns canned fixtures per arm:
  - **retry:**
    - 500 then 200 → `ok`, attempts 2, and the fake `sleep` called with 2;
    - 429 with `retry-after: 30` then 200 → the sleep is capped at 10;
    - two timeouts → `timeout`, attempts 2;
    - 401 → `auth`, attempts 1 (no retry on auth).
  - **auth cutoff:** a fake brave returns 401 every time, in a sweep of 10 queries. Brave gets 3
    `auth` rows and 7 `skipped_auth` rows, and its `send` is called exactly 3 times. The other arms
    are unaffected.
  - **one arm all failing:** exit 0. **All arms failing:** exit 1.
  - **window:** with `start_date` null, `run` returns 0, prints `OUTSIDE_WINDOW` and makes no
    calls; `ignore_window=True` makes calls.
  - **`--limit 3`:** each arm gets 3 calls.
  - **`dry_run`:** prints the count and `est_cost` (= n_queries × the sum of the paid per-call
    constants, with exa at $0.007) and makes no calls or rows.
  - **storage:** after a 2-query sweep with all arms ok, there are 12 `calls` rows, every
    `raw_path` exists and gunzips to JSON, and `sweeps.ended_at` is set. Grep every raw file and the
    DB dump for the fake key strings: no match.
  - **lock:** `lock.hold(wait_s=0.2)` while the lock is held raises `Locked`; it succeeds once
    released.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** the modules and the verbs.
  - `sweep` wraps `run` in `lock.hold()`. On `Locked` it prints `LOCKED` and exits 2.
  - `probe` uses the query `"Chainlink S&P Global DataLink"` and prints one line per arm:
    `arm status ms hits chars`.
  - `status` prints the sweeps per pt_date and kind, the per-arm ok rate of the last sweep, and the
    count of unjudged items.
  - Each verb's stdout and stderr go to the console. The timers redirect them to `logs/`.
- [ ] **Step 4: Run the suite.** Expected: all pass.

### Task 6: Judge and spot-check — RET-290

**Files:**
- Create: `seval/judge.py`, `seval/rubric.md` (the catalyst rubric table, copied from
  `~/git/pluto/agent/prompts/asset.md` on main)
- Modify: `seval/__main__.py` (the `judge` verb)
- Test: `tests/test_judge.py`

**Interfaces:**
- Consumes: `store.connect`, `anthropic_client.*`, `transport.send`, `queries.load_markets`
- Produces:
  - `judge.build_prompt(symbol, market: dict, judge_ts, events: list[Row], items: list[dict]) -> str`
  - `judge.validate(output: dict, item_ids: set[int], event_ids: set[int]) -> list[str]` (errors;
    empty means valid)
  - `judge.extract_json(text: str) -> dict | None` (the first fenced ```json block, else the first
    `{`…last `}`)
  - `judge.apply(conn, symbol, output, day)`: inserts `new_events` (mapping `new:<n>` to real ids),
    updates the items, and applies the §8 event-time lowering rule
  - `judge.run(day: str | None = None, *, now=None, model_call=None, conn=None) -> int`
    `model_call(prompt: str) -> tuple[str text, int in_tokens, int out_tokens]` defaults to a
    sonnet request through `anthropic_client` with `system=[IDENTITY, judge system text]`.
  - `judge.write_spot_check(conn, day, rng=random.Random(day)) -> Path`

Each item's prompt data: `id`, `url`, `best_title`, `provider_dates` (the distinct
`provider_date_raw` values), `snippet` (`best_snippet`) and `arms` (distinct arms that returned it,
from hits joined to calls).

- [ ] **Step 1: Write the failing tests**
  - `build_prompt` contains: the rubric text; the symbol; each item id and url; each event id and
    headline; and the output-shape instruction.
  - `validate`:
    - valid output → `[]`;
    - a missing id → an error naming that id;
    - a duplicate id → an error;
    - an unknown id → an error;
    - label `"great"` → an error;
    - `event: "new:2"` with no `new_events` key `new:2` → an error;
    - `event: 99` (not a known id) → an error;
    - magnitude 11 → an error;
    - an unparseable `true_published` → an error.
  - `run` with a fake `model_call`:
    - Valid output: the items are judged (`judged_at` set), events are created, and `judge_runs` has
      status `ok` and token counts.
    - Invalid output, then valid: the second prompt contains the first round's error strings, and
      the final status is `ok`.
    - Invalid output twice: the status is `invalid` and the items stay unjudged.
    - 85 items for one symbol: two `model_call`s, of 80 and 5 items.
    - Items first seen 8 days ago are not sent.
  - Event-time lowering:
    - judge `event_time` 2026-12-10T12:00Z, earliest item `provider_ts` 2026-12-10T09:00Z →
      stored 09:00Z with precision `minute`;
    - a `provider_ts` 3 days earlier → unchanged.
  - `write_spot_check`: 30 judged items, of which 12 are material → the file has 25 rows (10
    material, 15 other) with `- [ ]` checkboxes. The same `day` seed gives the same selection.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
  - The judge system text states the four labels and their meanings verbatim from §8, plus the
    output JSON shape.
  - On HTTP or auth errors, `run` records `judge_runs.status = 'error'` for that symbol and goes on
    with the other symbols.
  - Exit code: 0 if every symbol ended `ok`, else 1.
- [ ] **Step 4: Run the suite.** Expected: all pass.

### Task 7: Metrics — RET-291

**Files:**
- Create: `seval/metrics.py`
- Test: `tests/test_metrics.py` (a hand-built DB fixture with expected values worked out in the test)

**Interfaces:**
- Consumes: the `store` schema
- Produces (`day=None` means the whole window; each returns `dict[arm, dict]`):
  - `metrics.day_bounds(day: str) -> tuple[str, str]`: UTC ISO for (day−1 07:30 PT, day 07:30 PT],
    with the full sweep at day 07:30 included in day D
  - `metrics.recall(conn, day=None)`: `{arm: {events, found_full, found_any, recall_full, recall_any, by_template: {...}}}`
  - `metrics.seeds(conn)`: `{seed_id: {arm: [pt_date found ...]}}`
  - `metrics.precision(conn, day=None)`: `{arm: {hits, precision, off_topic, seo_filler, misdated, stale_as_new, stale_coverage, unjudged}}`
  - `metrics.liveness(conn)`: `{arm: {n, median_h, p75_h, first_sweep_share, never_share}, "_day_precision": {...}}`
  - `metrics.volume(conn, day=None)`: `{arm: {chars_per_call_p50, chars_per_call_p10, chars_per_hit_p50, tokens_per_call_p50}}`
  - `metrics.ops(conn, day=None)`: `{arm: {calls, latency_p50, latency_p95, error_rate, n_429, retries, cost_per_query, cost_per_pluto_day, metered_equiv_per_query}}`
  - `metrics.judge_usage(conn, day=None)`: `{runs, input_tokens, output_tokens, invalid}`

Percentiles use the nearest-rank method (sorted list, index `ceil(p*n)-1`). A day D's events are
the material events (magnitude ≥ 3) with at least one item whose `first_seen_at` falls in D's
bounds.

The definitions are §9 verbatim:
- misdated: |provider_ts − true_published| > 2 days;
- stale-as-new: provider_ts within 72 h before the call while true_published is more than 7 days
  before the call;
- stale coverage: `news`-template hits whose true date is more than 7 days before the call.

- [ ] **Step 1: Write the failing tests** on a fixture DB built in `setUp`.
  - The fixture: 2 arms (A, B), 2 days, 3 events (two material, one magnitude 2), and hits
    constructed so that:
    - A finds both material events in the full sweep;
    - B finds one, and only in a news sweep;
    - B returns one seo_filler hit;
    - A returns one hit misdated by 5 days;
    - B returns one stale-as-new hit;
    - latencies for A are [100, 200, 300, 400, 1000].
  - Assert:
    - A `recall_full` 1.0; B `recall_full` 0.0 and `recall_any` 0.5;
    - the magnitude-2 event is excluded from the denominators;
    - precision values computed by hand;
    - A `latency_p50 == 300`, `latency_p95 == 1000`;
    - liveness: event at 10:00Z, A's first sweep at 15:30Z → 5.5 h; B's first find at 21:30Z →
      11.5 h; `first_sweep_share` for A 1.0 and for B 0.0;
    - an event with `time_precision = "day"` is only in `_day_precision`;
    - `cost_per_pluto_day == 200 * cost_per_query`;
    - Anthropic `metered_equiv_per_query == 0.01 + in/1e6*1 + out/1e6*5`, averaged.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the suite.** Expected: all pass.

### Task 8: Reports and the `report` verb — RET-292

**Files:**
- Create: `seval/report.py`
- Modify: `seval/__main__.py` (the `report` verb)
- Test: `tests/test_report.py`

**Interfaces:**
- Consumes: `metrics.*`, `store.connect`
- Produces:
  - `report.daily(conn, day) -> str`
  - `report.final(conn) -> str`
  - `report.flags(conn, day) -> list[str]`: arms that failed two sweeps in a row. A sweep counts as
    failed for an arm when fewer than 95% of its calls are `ok` or `no_results`. Also flags missing
    expected sweeps (fewer than 1 full or 3 news in the day's bounds, once the window has started).
  - `report.spot_check_disagreements(root) -> tuple[int marked, int total]` (counts `- [x]` vs
    `- [ ]` across `spot-check/*.md`)

`daily` writes, in order: the flags at the top; one markdown table with a row per arm (recall_full,
recall_any, precision, chars/call, latency p50/p95, error rate, cost); the counts of sweeps, calls
and items; and the judge usage.

`final` writes the §9 contents in this order:
1. summary week table;
2. per-day recall;
3. liveness;
4. stale/misdating;
5. volume;
6. ops and cost (with the Anthropic metered-equivalent and token lines);
7. seeds;
8. top-10 spread events (who found each one and the first pt_date+time);
9. spot-check disagreements;
10. total spend;
11. `## Recommendation` with the placeholder line `_To be written from the numbers above._`

- [ ] **Step 1: Write the failing tests**, on the Task 7 fixture DB (factored into
  `tests/fixture_db.py` and imported by both):
  - `daily` contains a header row with every arm name, and the recall value `1.00` for A;
  - `flags`: with B ok-rate 0.5 in two consecutive sweeps, it contains `"B failed 2 sweeps in a row"`;
  - `final` contains all eleven section headings, in order;
  - `spot_check_disagreements` over a temp dir with one file holding 2 `[x]` and 23 `[ ]` gives (2, 25).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** The `report` verb writes `reports/daily-<D>.md` or `reports/scorecard.md`
  and prints the path. D defaults to the PT date now.
- [ ] **Step 4: Run the suite.** Expected: all pass.

### Task 9: Timers — RET-293

**Files:**
- Create: `seval/timers.py`
- Modify: `seval/__main__.py` (the `install-timers` and `remove-timers` verbs)
- Test: `tests/test_timers.py`

**Interfaces:**
- Produces:
  - `timers.units(root: Path, python: str) -> dict[str filename, str content]`
  - `timers.install(root, python=sys.executable, unit_dir=~/.config/systemd/user, systemctl=run_systemctl)`
  - `timers.remove(...)`

Units:
- `seval-full.service`, `seval-news.service` and `seval-judge.service`. Each is
  `Type=oneshot`, with `WorkingDirectory=<root>` and
  `ExecStart=/bin/sh -c '<python> -m seval <verb> >> <root>/logs/<kind>-$(date -u +%%Y%%m%%dT%%H%%M%%SZ).log 2>&1'`.
  The judge's ExecStart runs `judge; <python> -m seval report` (report runs even if judge exits 1).
- `.timer` files with the §4 `OnCalendar` lines (news has three `OnCalendar=` lines), each ending
  in ` America/Los_Angeles`, with `Persistent=false`.

`install` writes the files, then runs `daemon-reload` and `enable --now` on the three timers.
`remove` runs `disable --now`, deletes the files and runs `daemon-reload`.

- [ ] **Step 1: Write the failing tests**
  - `units()`:
    - has exactly 6 files;
    - `seval-news.timer` contains three `OnCalendar` lines for 01:30, 13:30 and 19:30;
    - every timer has `Persistent=false` and `America/Los_Angeles`;
    - every service has the right `WorkingDirectory`.
  - `install` with a fake `systemctl` recorder and a temp `unit_dir`: the files are written and the
    calls are `[["daemon-reload"], ["enable", "--now", "seval-full.timer", "seval-news.timer", "seval-judge.timer"]]`.
  - `remove` reverses it.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the suite.** Expected: all pass. Also run
  `systemd-analyze calendar "*-*-* 07:30:00 America/Los_Angeles"`; expected: the next elapse is
  printed.

### Task 10: Live acceptance, rollout, day-8 job — RET-294

**Files:**
- Create: `README.md` (verbs, layout, how to stop it, where the reports are)
- Modify: `config.json` (`start_date`)

- [ ] **Step 1: Probe.** Run `python3 -m seval probe`. Expected: 6 lines with status `ok`, exit 0.
- [ ] **Step 2: Judge model check.** Make one `model_call("Reply with {\"ok\":true} in a json fence")`
  with `claude-sonnet-5`. If the API rejects the model name, use `claude-sonnet-4-5`, edit
  Global Constraints and §8 to name it, and re-sync the spec.
- [ ] **Step 3: Live mini-sweep.** Run
  `python3 -m seval sweep --kind news --limit 3 --ignore-window`, then `python3 -m seval judge`,
  then `python3 -m seval report`. Expected:
  - 18 calls, at least 15 `ok`;
  - the items are judged with `judge_runs` status `ok`;
  - the daily report renders;
  - `grep -rF` of each secret value (read inside the script, never printed) across `data/` and
    `logs/` finds 0 matches.
- [ ] **Step 4: Reset.** Move `data/` to `scoping/acceptance-data/` (kept as evidence), and remove
  `reports/` and `spot-check/` from the acceptance.
- [ ] **Step 5: Start.** Set `start_date` to the next PT date whose 07:30 is still ahead. Run
  `python3 -m seval install-timers`, then `systemctl --user list-timers 'seval-*'`. Expected:
  three timers with the right next elapse.
- [ ] **Step 6: Day-8 job.** Create a one-shot Hermes cron at `start_date + 7 days` 10:00 PT,
  delivering to this Linear thread (origin). Its prompt (self-contained):
  1. `cd $ROOT`, then `python3 -m seval judge`, `python3 -m seval report --final`, and
     `python3 -m seval remove-timers`.
  2. Read `reports/scorecard.md` and fill `## Recommendation` from its numbers: keep Parallel
     (fast or advanced), switch to a named arm, or a mix. Name the deciding metrics, and list any
     flags from the daily reports.
  3. Attach `reports/scorecard.md` to RET-284 and post the summary with the recommendation.
- [ ] **Step 7: Day-1 check (next human turn after the first full sweep plus judge).** Run
  `python3 -m seval status`, read `reports/daily-<start_date>.md`, and post one line to the
  RET-284 thread: per-arm ok rate, items judged, any flags.
