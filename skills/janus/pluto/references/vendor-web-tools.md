# Vendor web tools (client-side search/fetch) for an in-process agent

Use when an in-process agent (Pluto, Orion) should search through a vendor (Parallel, Exa, Tavily,
Brave) instead of Anthropic's server-side `web_search`/`web_fetch`, or when Mike asks MCP vs code.

## How it works and what it costs

- Custom tools executed locally work on the subscription OAuth token unchanged: the model emits
  `tool_use`, the app runs the vendor call and sends a `tool_result`. Pluto's `runLoop` already
  does this for the submit tool, so the change is a dispatch in `runTool`, not a new loop.
- Every client tool call is a round trip. A run needs about searches + fetches + 1 requests
  instead of ~1, so raise the `requests` budget (the approved design: asset 8 → 14, regime 12 → 20;
  search/fetch budgets unchanged).
- Enforce the search/fetch budget in the dispatcher: a call past the budget returns an `isError`
  result ("budget spent; submit your read now") and the run continues. Ending the run on it throws
  away the research already done. Invalid web-tool input is a fixable tool error that counts against
  neither the web budget nor the submit-rejection limit.
- `usage.server_tool_use` stays 0: count searches/fetches in the adapter, or budgets never trip.
- `citations.ts` only reads server-tool result blocks in assistant turns. Feed the retrieved-URL
  set from the adapter, or every high-catalyst rationale is rejected as uncited.
- Put an `ephemeral` `cache_control` on the last block of the last message each turn; later round
  trips then read the prefix from cache (measured: 5.2k cache_read vs 0.6k uncached input). Copy
  the request, never mark the caller's `messages` (transcripts are written from them). Walk back
  past `thinking`, `redacted_thinking` and empty `text` blocks to the nearest markable block, and
  send no marker if there is none. Why: on `pause_turn` the loop resends with the ASSISTANT turn
  last, and those block types reject `cache_control` with a 400 that kills a paid run. Don't
  assume "every request ends on a user turn".
- Cap tool-result text (~20k chars) like `MAX_FETCH_CONTENT_TOKENS`. Fetching through a vendor
  (not local `fetch`) avoids SSRF on the host.
- Cut vendor text surrogate-safe: after `s.slice(0, n)`, drop a trailing high surrogate
  (0xD800–0xDBFF). Every cut site needs it (excerpt cap, page cap, error-body snippet). Why: a
  plain slice splits emoji, `JSON.stringify` emits a lone `\ud83d`, and the API can reject the whole
  request. Excerpts are cut on nearly every hit, so this fires daily. Anthropic did this cutting
  for you with the server tools; moving to client tools makes it your job.
- Put both the URL the model asked to fetch and the URL the vendor returned into the retrieved
  set. Vendors canonicalise URLs, and the model cites the one it requested.
- Client tools named `web_search` and `web_fetch` are accepted on the subscription token: there is
  no clash with the server-tool names (one-request check: the model emitted `tool_use web_fetch`).
- `agent_runs.web_searches/web_fetches` then count TOOL CALLS, not billed vendor requests (a
  transport retry can bill twice). In a live proof, compare them with the vendor's usage dashboard.
- A vendor outage turns every search into a tool error, and reads still complete without
  research. Nothing alerts on that yet, so in a proof, count the `web_search failed:` tool results
  in the transcripts.
- The Pluto prompts say only "web search and fetch", so keep the tool names `web_search` and
  `web_fetch`; transcripts and docs stay comparable with the server-tool path.

## MCP vs coded adapters (the answer Mike got, with evidence)

- MCP standardises transport and discovery, not tool shapes. Parallel's hosted MCP exposes
  `web_search(objective, search_queries[])` and `web_fetch(urls[], …)`; other vendors pick their own
  names and args. Pluto's prompts, budgets, citation check and caps depend on fixed names and
  outputs, so a per-vendor mapping is needed either way.
- Recommended shape: a small `WebProvider` interface (`search({objective, queries, maxResults}) →
  [{url,title,published,excerpt}]`, `fetch(url) → {url,title,published,content}`) in
  `src/agent/web/`, one coded adapter per vendor over plain `fetch` (no new npm dependency, because
  the deployed checkout never runs `npm install`), and a config switch `agent.web.provider`;
  an MCP-backed adapter can implement the same interface later. Hermes's own
  `plugins/web/<vendor>/provider.py` is the precedent (Parallel's is ~90 lines).
- Anthropic's hosted MCP connector (`mcp_servers` + `mcp_toolset`, beta header
  `mcp-client-2025-11-20`) answered `400 … Error while communicating with MCP server` on the
  subscription token for every server tried, including a public no-auth one. Before designing on
  it, re-probe with `https://mcp.deepwiki.com/mcp` first: a failure there is the connector/billing
  path, not the vendor's auth.

## Parallel API (the vendor Hermes and Gordon already use)

- New code: `POST https://api.parallel.ai/v1/search` and `/v1/extract`, header `x-api-key`.
  v1 moves `max_results`/`fetch_policy` (search) and `full_content`/`excerpt_settings` (extract)
  inside `advanced_settings`; v1beta top-level shapes get a 422 on v1.
- Search needs `search_queries` (1–3 short keyword queries) plus a goal-style `objective`. Sending
  the raw question as both is the documented quality pitfall, so give the tool schema both fields
  (or derive keywords) rather than one `query` string copied twice.
- Modes: `turbo`/`fast` $1 per 1k (~0.2/0.7 s; `fast` is their agent default), `basic`/`advanced`
  $5 per 1k (`advanced` is the API default, ~3 s). Extract $1 per 1k URLs. Pluto's volume
  (~250 searches + ~75 extracts a day) is ~$0.33/day in fast mode.
- Response shapes: search `results[]` of `{url, title, publish_date (YYYY-MM-DD|null), excerpts[]}`
  (markdown); extract `results[]` of `{url, title, publish_date, excerpts[], full_content,
  acquired_at}` plus top-level `errors[]`/`warnings[]`. Record real responses into the scoping dir
  before writing a spec, and build test stubs from them.
- Map defensively: `title`/`publish_date` can be null, `excerpts` empty, `full_content` null or
  empty (fall back to joined excerpts). Match an extract's `errors[]` entry to the requested URL
  before falling back to `results[0]`, and drop search hits with an empty `url` (they are useless
  to the model and pollute the retrieved-URL set).
- Error semantics: an unfetchable URL is HTTP 200 with `results: []` and an `errors[]` entry
  `{url, error_type, http_status_code, content}`, so check `errors[]`, not only the status. A bad key
  is HTTP 401 `{"code":16,"message":"Invalid API key …"}`. Treat 401/402/403 as a credential
  rejection (an error with a recognisable `name` that `describeApiError` maps to
  `credentialRejected: true`, so the asset pool cancels like an Anthropic 401); retry 429/5xx/timeout
  once, then hand the model a tool error. A missing key fails preflight, never a silent fallback.
- venus `.env` comes from `scripts/provision/files/env.template` once and is never overwritten, so
  a new key (`PARALLEL_API_KEY`) needs a template line, the blank-key invariant (`nonBlank`), and a
  runbook step for Mike to add it by hand on the existing host. Put that step in the runbook's
  "Release and deploy" section, as a precondition of the FIRST release that needs the key, and not
  only in the provisioning checklist, which nobody re-reads. The precondition is:
  1. Mike adds the key.
  2. Deploy.
  3. Run the paid `probe` (ask first) and check `result.web.ok`.
  4. If it fails before 07:00 PT, roll back, or set `agent.web.provider: "anthropic"` in the install
     config.

  Repeat it in the PR body. Why: a default that needs a new key turns the next timer run into a
  preflight exit 2, which loses the day.

## Other vendors: measured request/response shapes

Each vendor was measured with one live call per arm (query "Chainlink S&P Global DataLink", 10 results). They are
the basis for any harness or adapter. All five use plain HTTPS JSON, so the stdlib `urllib` is enough.

| Vendor | Request | Hits / text | Date field | Price | Latency |
|---|---|---|---|---|---|
| Exa | `POST api.exa.ai/search`, `x-api-key`; `{query, numResults, type:"auto", contents:{text:{maxCharacters:N}}}` | `results[].text` | `publishedDate` ISO, often null for evergreen pages | the response carries `costDollars.total` (≈$0.007 for 10 hits with text); the list price starts at $4/1k | ~2.6 s |
| Tavily | `POST api.tavily.com/search`, `Authorization: Bearer <key>`; `{query, max_results, search_depth, topic}` | `results[].content` (~12k/10 hits) | `published_date` (RFC-2822 with a time) with `topic:"news"`; usually absent with `topic:"general"` | basic 1 credit, advanced 2 credits; $0.008/credit pay-as-you-go; 1k free credits a month | ~4.7 s advanced |
| Brave | `GET api.search.brave.com/res/v1/web/search?q=&count=&extra_snippets=true`, `x-subscription-token` | `web.results[].description` plus `extra_snippets` | `page_age` ISO | ≈$5/1k; up to $20 a month free | ~0.6 s |
| Anthropic server `web_search` | Messages API with `web_search_20250305`, `max_uses 1`, on haiku | `web_search_tool_result.content[]` of `{url, title, page_age, encrypted_content}` | `page_age` is RELATIVE ("0 days ago"); convert it against the call time | $10/1k on a metered key; on the subscription it counts against quota, ≈11k input tokens per search | ~5 s |

Bad-key responses (to map to `auth` and not retry): Parallel 401 `{"code":16,...}`, Exa 401, Tavily
401 `{"detail":{"error":...}}`, and Brave **HTTP 422** `{"error":{"code":"SUBSCRIPTION_TOKEN_INVALID"}}`.
Treat Brave's 422 as auth, because a generic 4xx mapping would call a dead key a plain error
every call. Brave's `title`, `description` and `extra_snippets` carry `<strong>` tags, so strip
them before counting characters. Brave omits the `web` key entirely when there are no results
(`type: "search"` only), which is a no-results reply, not a parse error.

Rate limits and quota, measured under a sustained multi-arm sweep:
- Exa `/search` allows 10 QPS on the default plans and answers in about 0.2 s, so 4 concurrent workers reach
  about 18 QPS. Space Exa call starts at least 0.15 s apart. Parallel's fast and advanced modes share one
  key's 600/min. Brave's headers advertise 50 QPS.
- Tavily: `GET api.tavily.com/usage` with the search key (Bearer) returns
  `account.{current_plan, plan_usage, plan_limit, paygo_usage, paygo_limit}` exactly, so poll it.
  Advanced depth costs 2 credits per query, so the free 1k credits cover only about 500 queries a month.
  Forecast credits for the whole run before starting one.
- Exa: the balance (`GET admin-api.exa.ai/team-management/credits`) needs a Team Management service key,
  which Exa support enables on request; the search key cannot read it. Instead, sum the `costDollars.total`
  stored per call, and compare it with a balance Mike reads from dashboard.exa.ai. The free tier is $10 a
  month plus a one-time $10.
- Exa returns `publishedDate` `YYYY-MM-DDT00:00:00.000Z` for date-only pages. Treat a midnight timestamp as
  date-only, never as a clock time.
- Tavily with `topic:"general"` returned no dates on any hit. Any "misdated" or "stale" metric must use
  dated hits as its denominator and report each arm's share of dated hits.

For seed events with a known timestamp, an X/Twitter status id encodes its post time:
`ms = (id >> 22) + 1288834974657`. That is often the earliest primary timestamp for an exchange or
protocol announcement.

The Anthropic result text is encrypted. Only the model can read it, so you can't grade its snippets
or count its characters. Compare it on the URL, title and page_age, and measure its evidence volume as
`usage.input_tokens`. The model may also rewrite the query, so record `server_tool_use.input.query`.

## Probing

`scripts/web_tools_probe.py` (Hermes venv python: it has `anthropic` and `parallel`):
- `loop` runs one client-tool search/extract loop on the subscription token and prints requests,
  cache tokens, tool timings and whether the cited URL was retrieved;
- `list <mcp url>` does raw MCP JSON-RPC (`initialize` → reuse the `mcp-session-id` header →
  `tools/list`), accepting JSON or SSE bodies. Exa/Tavily hosted MCPs refuse without a key.
It parses the profile `.env` itself (lines may be `export`-prefixed) and never prints secrets.

## Evidence volume: match what the server tools gave the model

A client-tool agent sees far less raw text than the same agent on Anthropic's server tools, and it
searches less, which shows up as missed catalysts. Size the provider to close that gap:
- Anthropic's server `web_search` injects page content and gives EACH query its own result set.
  Measured on venus: about 4 searches and about 119k input tokens per asset run.
- Parallel `/v1/search` returns ONE result set of `max_results` for all of a call's `search_queries`
  together, so a 3-query call still yields 8 hits. To keep per-query breadth, call Parallel once
  per query.
- Parallel trims excerpts to a total budget per call: about 27–30k chars in `fast` and 17–20k in
  `advanced`, whether `max_results` is 8 or 20. A larger `max_results` adds hits but not text.
- A per-hit excerpt cap of 2000 chars is binding, because 8 hits then carry about 15k chars, half
  of what Parallel sent. Let Parallel's total budget govern, or raise the cap well above 2000.
- With little evidence per call the model stops after one search on quiet assets. Count searches
  per run (median and minimum) in every proof, not just the total.
