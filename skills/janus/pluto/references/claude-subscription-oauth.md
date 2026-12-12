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
- The API enforces a minimum Claude Code version per model. A stale one gets
  `400 ... Claude Code <v> does not support this model; version <min> or newer is required`.
  A locally installed `claude` CLI is often behind, so never trust `claude --version` alone. Resolve
  the version as: an explicit env override, else the NEWER (numeric x.y.z compare) of
  `claude --version` and `GET https://registry.npmjs.org/@anthropic-ai/claude-code/latest` →
  `.version` (5 s timeout each), else a pinned constant you keep current. Treat that 400 like
  the identity rejection: fail the whole run at once, because every later request fails the same
  way. Run the one-request probe before any batch so a version floor costs one request, not fifty.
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

Client-side vendor search tools (Parallel etc.) also work on the subscription token; their design,
costs and the MCP question are in `vendor-web-tools.md`.

## Usage quota watch (subscription utilization)

Mike has spare usage resets: any long-running job that spends the subscription (a multi-day eval,
shadow runs, a judge) must Slack-DM him when usage reaches 80% so he can apply one, instead of
letting the job hit the limit.

- Every OAuth response (even a 1-token haiku call, and 429s) carries
  `anthropic-ratelimit-unified-{5h,7d}-utilization` (0..1), `-{5h,7d}-reset` (unix s) and
  `anthropic-ratelimit-unified-status` (`allowed`/`rejected`). One `max_tokens: 1` call with the
  identity system block reads both windows for almost nothing.
- Run that check on its own timer (every 30 min) rather than only inside the job: usage is shared
  with every bot on the token, and jumps during big batches.
- Alert on either window at 80% and again at 90%, once per window keyed by its reset timestamp
  (state file), so a new window can alert again and nothing repeats every 30 min. Name the window,
  the %, the other window's %, and the reset time in PT; say "exhausted" when status is rejected.
- Post with the profile's `SLACK_BOT_TOKEN` via `chat.postMessage` to `SLACK_HOME_CHANNEL` (Raymond's
  is the DM with Mike), tagging Mike's user ID. Verify once with `auth.test` and `conversations.info`
  (`is_im`, `user`) instead of sending a test alert.
- Remove the watch timer together with the job's other timers at the end of the run.

## Custom submit tools (the model hands back structured output)

- Keep a submit tool's `input_schema` FLAT: scalar properties only (`catalyst_score`,
  `catalyst_rationale`, ...), all required, `additionalProperties: false`. Map them to the nested
  domain shape in the handler. With nested object properties (`catalyst: {score, rationale}`),
  opus at high effort garbles a large share of calls. It leaks tool-call markup into a string
  value (`"catalyst": "\n<parameter name=\"score\">0"`), or splits one submission into several
  parallel calls, one per nested field. A flat sibling tool in the same runs stayed clean.
- Count rejections per RESPONSE, not per tool call. One response can carry several broken calls.
  A per-call counter hits a "two rejections" limit inside the first response and stops the run
  before the model ever sees the errors. The tell: every rejected run has `requests = 1`.
- Validation errors returned to the model must name the fields as the model sent them.
- sonnet-5 thinks by default when the request has no `thinking` field. For a batch
  structured-output call (a judge grading dozens of items into JSON), send
  `thinking: {type: "disabled"}` explicitly. Otherwise thinking takes most of `max_tokens`
  (~500 thinking tokens per item) and the JSON comes back truncated or missing. The tell:
  `output_tokens` equals `max_tokens` and `usage.output_tokens_details.thinking_tokens` is large
  (diagnose with one direct call and check the content block types, `thinking` vs `text`).
  Pin the request body (model, max_tokens, thinking) in a unit test, because fixture-driven tests
  never see this.
- To diagnose a batch of failed runs, walk every transcript and count the failure modes: clean
  single call, multi-call response, markup leak, rejection detail. Do this before ruling on a fix.
  The counts show whether it is the model, the schema or the loop.

## Cost shape to expect

An agent run that searches 4–5 times and fetches 0–2 pages ran about 1 request and 110–160k input
tokens on opus-5-5. Server-tool results are carried inside that one request, and `cache_read`
was 0 without explicit cache breakpoints. Report token totals with any live proof. On the
subscription they count against the rate limit shared with every other bot on the token.

## Cheap live probe (one request per variant)

Use the Python `anthropic` package from the Hermes venv and send one short prompt that forces a
search ("Search the web for X, answer in one sentence with the source name"). Run it:

- with the identity block: expect `server_tool_use` + `web_search_tool_result` blocks and
  `usage.server_tool_use.web_search_requests: 1`
- without the identity block: expect the 429

Read the token from the environment and never print it.
