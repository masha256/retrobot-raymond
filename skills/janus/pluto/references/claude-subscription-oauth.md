# Calling Claude from app code on the subscription OAuth token

Use this when an in-process agent (Pluto, Orion, anything built on `@anthropic-ai/sdk`) has to bill
the Claude subscription instead of a metered Console key.

## Telling credentials apart

- `sk-ant-oat…` is a subscription OAuth token. Hermes uses one as `CLAUDE_CODE_OAUTH_TOKEN`.
- `sk-ant-api…` is a metered Console key (`ANTHROPIC_API_KEY`). Orion uses one.
- Compare by prefix with a `case` test, and print only the verdict, never the value.
- To find every key on a box, check app `.env` files (e.g. `~/git/<app>/.env`) as well as the
  Hermes profile `.env` files. Checking only the profiles misses app keys, and then you'll report
  "no key exists" when one does.

## Required request shape (subscription mode)

- Pass `authToken: <oat token>` and `apiKey: null`. The null stops the SDK from also picking up
  `ANTHROPIC_API_KEY` from the environment.
- Headers:
  - `anthropic-beta: claude-code-20250219,oauth-2025-04-20`
  - `user-agent: claude-code/<version> (external, cli)`, with the version from `claude --version`
  - `x-app: cli`
- The FIRST system block must be exactly `You are Claude Code, Anthropic's official CLI for Claude.`.
  Put the app's own system prompt in a second block.
- If the identity block is missing, the API answers with a bare `429 rate_limit_error` (body message
  `Error`). That is a rejection, not rate limiting, so report it as one rather than retrying it.
- A user-agent version far behind the current Claude Code release is also rejected. Make the
  version configurable and auto-detect it from the CLI when the CLI is installed.
- The reference implementation of these quirks is Hermes's `agent/anthropic_adapter.py` in the
  hermes install.

## In the TypeScript SDK (`@anthropic-ai/sdk` 0.127)

- The non-beta `client.messages.stream(...).finalMessage()` already accepts `thinking: {type:
  'adaptive'}`, `output_config: {effort}` and the `*_20260209` server tools with `allowed_callers`.
  No casts and no beta API are needed.
- Never pass the SDK's `betas` parameter in OAuth mode. Set `anthropic-beta` through
  `defaultHeaders` instead, because a per-request `betas` overrides that header and drops the OAuth
  betas.
- In API-key mode, pass `authToken: null` the same way. The SDK reads a credential from the
  environment only when its option is `undefined`.
- The SDK still honours `ANTHROPIC_BASE_URL` and `ANTHROPIC_CUSTOM_HEADERS` from `process.env`. Pin
  `baseURL` explicitly in app code so a stray variable can't redirect the token to another host.
- With `maxRetries > 0`, the disguised identity 429 is retried before it surfaces. Map it to
  "identity rejection" only when it comes on a run's first request.
- Test against the real SDK by passing a stub `fetch` in the constructor options and returning a
  canned SSE stream (`message_start` … `message_stop`). Header merging, auth injection and stream
  assembly are then exercised for real, with no network.

## Server-side tools

- `web_search` and `web_fetch` are Anthropic server tools. They work the same under the
  subscription token and a metered key; the auth choice has no bearing on whether search works.
- On a metered key, searches are billed at $10 per 1,000. On the subscription they count against
  plan usage.
- On `web_search_20260209`, always set `allowed_callers: ["direct"]`. Without it the model can spend
  `max_uses` on code-execution calls and never actually search.
- Both `web_search_20260209` and `web_search_20250305` work on sonnet-5 and opus-5-5.

## Cheap live probe (one request per variant)

Use the Python `anthropic` package from the Hermes venv and send one short prompt that forces a
search ("Search the web for X, answer in one sentence with the source name"). Run it:

- with the identity block: expect `server_tool_use` + `web_search_tool_result` blocks and
  `usage.server_tool_use.web_search_requests: 1`
- without the identity block: expect the 429

Read the token from the environment and never print it.
