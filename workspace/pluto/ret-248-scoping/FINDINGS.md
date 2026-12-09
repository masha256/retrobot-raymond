# RET-248 scoping findings (2026-12-01)

Linear: RET-248

## Spikes (throwaway, Python, in cache/scratch)

- Client-side tools on the subscription OAuth token, opus-5-5, Parallel /v1beta backing: 3 requests
  (search → extract → answer), 1 search 4.1 s (agentic mode), 1 extract 0.2 s, input 622 /
  cache_read 5,232 / cache_write 8,685 / output 628 tokens, 11 s wall. Cited URL was retrieved.
- Anthropic MCP connector (`mcp_servers`, beta `mcp-client-2025-11-20`) on the OAuth token:
  `400 mcp_servers[0]: Error while communicating with MCP server` for search.parallel.ai/mcp
  (with and without key), mcp.parallel.ai/mcp, and the public no-auth mcp.deepwiki.com/mcp.
  Not tested on a metered key.
- Our own MCP client to search.parallel.ai/mcp: initialize + tools/list + tools/call web_search
  worked (0.8 s). Tools: web_search(objective, search_queries[]), web_fetch(urls[], ...), send_feedback.
  Exa (403) and Tavily (401) need keys to list.

## Parallel /v1 shapes (live, this dir)

- `search.json`: POST /v1/search, header `x-api-key`, body
  `{mode:"fast", objective, search_queries:[...], advanced_settings:{max_results:3}}` → 200 in 0.85 s.
  Top level: search_id, results[], warnings (null), usage [{name:"sku_search",count:1}], metadata, session_id.
  Result: url, title, publish_date ("YYYY-MM-DD" or null), excerpts: string[] (markdown).
- `extract.json`: POST /v1/extract `{urls:[u], advanced_settings:{full_content:true}}` → 200 in 0.4 s.
  Top level: extract_id, results[], errors[], warnings[], usage, metadata, session_id.
  Result: url, title, publish_date, excerpts[], full_content (markdown), acquired_at.
  A warning is returned when neither objective nor search_queries is given.
- `extract-error.json`: an unreachable URL is HTTP 200 with results [] and
  errors [{url, error_type:"connect_error", http_status_code:null, content:null}].
- `search-401.json`: bad key → HTTP 401 `{"code":16,"message":"Invalid API key (C.1)"}`.

## Pricing (docs.parallel.ai, 2026-12-01)

Search: turbo/fast $1 per 1k, basic/advanced $5 per 1k (10 results included). Extract $1 per 1k URLs.
Gordon's and Raymond's Hermes `web.backend` is parallel (Hermes plugin uses /v1beta, mode agentic).
