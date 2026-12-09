# RET-284 scoping findings (2026-12-09)

## Live probes: one request each, query "Chainlink S&P Global DataLink" (`probe.py`, raw in `probes/`)

| Provider | HTTP | ms | hits | text chars | date field | found today's PRNewswire item |
|---|---|---|---|---|---|---|
| Parallel fast | 200 | 736 | 10 | 24,728 (excerpts) | `publish_date` YYYY-MM-DD | yes (#1) |
| Parallel advanced | 200 | 1,258 | 10 | 14,752 | same | yes |
| Exa (auto, text 3k + highlights) | 200 | 2,597 | 10 | 27,465 | `publishedDate` ISO (often null) | yes (#1); `costDollars.total` = $0.007 |
| Tavily (advanced, topic=news) | 200 | 4,717 | 10 | 12,139 | `published_date` RFC-2822 with time | yes (#1) |
| Brave web (extra_snippets) | 200 | 605 | 10 | 15,474 | `page_age` ISO | yes (#2) |
| Anthropic web_search (haiku-4-5, subscription OAuth, max_uses 1) | 200 | 5,065 | 10 | encrypted, 11,274 input tokens | `page_age` relative ("0 days ago") | related same-day items, not the PR itself in top 5 |

All five keys/credentials work today (Exa 403 / Tavily 401 from RET-248 are fixed by the new keys).

## Constraints found

- Anthropic `web_search` result text is `encrypted_content`: unreadable to us. Its evidence volume can
  only be measured as input tokens, and its items are graded on url + title + page_age.
- Anthropic arm bills the Claude subscription (shared with venus Pluto and every bot): ~11k input
  tokens per query on haiku. 200 queries/day ≈ 2.3 M haiku input tokens/day.
- venus transcripts cannot be read remotely (no `pluto-remote` verb), and the RET-248 shadow script
  deletes its transcripts after each day. "The queries Pluto actually issued that day" has no source
  after the RET-283 shadow day (2026-12-10) unless prod code changes (out of scope).
- Parallel returns one result set per call for all `search_queries`; harness calls one query per request.
