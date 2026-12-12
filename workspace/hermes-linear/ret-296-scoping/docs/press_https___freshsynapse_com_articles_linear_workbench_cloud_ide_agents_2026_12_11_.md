[Fresh _Synapse_](https://freshsynapse.com/)

AI trends & daily updates, in plain English

Search articles Search

Advertisement

[AI Tools](https://freshsynapse.com/categories/ai-tools/)

# Linear Workbench: A Cloud IDE for All Your Coding Agents, Free on Every Plan

By [Muhammad Arshad](https://freshsynapse.com/author/) · 11 December 2026 · 8 min read

Share: [X](https://twitter.com/intent/tweet?url=https%3A%2F%2Ffreshsynapse.com%2Farticles%2Flinear-workbench-cloud-ide-agents-2026-12-11%2F&text=Linear%20Workbench%3A%20A%20Cloud%20IDE%20for%20All%20Your%20Coding%20Agents%2C%20Free%20on%20Every%20Plan) · [Facebook](https://www.facebook.com/sharer/sharer.php?u=https%3A%2F%2Ffreshsynapse.com%2Farticles%2Flinear-workbench-cloud-ide-agents-2026-12-11%2F) · [LinkedIn](https://www.linkedin.com/sharing/share-offsite/?url=https%3A%2F%2Ffreshsynapse.com%2Farticles%2Flinear-workbench-cloud-ide-agents-2026-12-11%2F)

## Key takeaways

* Linear announced Workbench at its Orbit event on 9 December 2026: an opt-in beta cloud IDE for starting, steering and reviewing coding agents, included on every Linear plan including Free.
* Workbench runs Linear Code, cloud agents such as Codex, Cursor and Devin, and local agents on subscriptions you already pay for — with sessions organised by project and live previews before you merge.
* The interface is free, the cloud work is not: model tokens bill at provider rates with no markup, sandbox runtime runs from $0.03125 to $0.25 per five minutes, and Linear Review costs $0.98 standard or $2.60 deep.

A laptop in a dark room with two side-by-side panes of colourful programming code filling the screen above a backlit keyboard

_Photo: Hippopx (public domain). Illustrative image._

**The short version.** Linear, the issue tracker beloved by product teams, used its Orbit event on 9 December 2026 to unveil what it calls the new Linear — and the centrepiece is Workbench, a cloud IDE for coding agents. The idea is simple and overdue: instead of ten agent sessions scattered across ten browser tabs and terminal windows, you start, steer and review every agent in one place, attached to the issues and projects the work belongs to. Workbench is in opt-in beta and included on every Linear plan, Free included. It runs Linear Code, Linear’s own cloud coding agent, alongside cloud agents such as Codex, Cursor and Devin, and local agents running on your own machine on subscriptions you already pay for. The interface costs nothing; the cloud execution does, billed from a prepaid balance of AI credits. For teams already planning work in Linear, this is the first serious attempt to make the tracker the control room for agentic development.

## Why this matters: agents without the tab sprawl

The problem Workbench attacks is real. Coding agents have multiplied faster than the tools for managing them, and most teams now run several at once — one fixing a bug, one writing tests, one exploring a refactor — each in its own window, each needing its context pasted in by hand. Linear’s pitch, in its own words, is that agents start with the issues and projects behind the work, so nobody copy-pastes prompts; sessions sit under the project they belong to, so ten agents never become ten loose tabs; and sessions waiting on a review or a decision stand out while the rest can be snoozed.

An agent dispatched from an issue inherits the discussion and documents behind the request, rather than a prompt typed from memory. Whether that beats a well-written prompt is a claim only usage will settle. Our [guide to what an AI coding agent is](https://freshsynapse.com/articles/what-is-an-ai-coding-agent-2026-12-06/) covers the basics Workbench orchestrates.

## Bring any agent: three ways to run

Workbench accepts three kinds of agent, and the openness is the point. Linear Code is Linear’s own cloud coding agent, built to work from your issues and projects, running in isolated cloud environments configured once per repository. Cloud agents are the third parties — Codex, Cursor, Devin, or an agent your team built — all working the same way inside Workbench. Local agents run on your own machine, on the subscription you already pay for, which means your existing Claude Code or Codex plan keeps billing where it always did while Linear provides the cockpit.

Sessions live in the cloud — start on desktop, check in from your phone, finish on the web. You can steer mid-run, ask for another pass, or take over in the terminal. Live previews, diffs, comments and screenshots sit beside the conversation, so review happens without switching tabs.

## Review Agent: checking code against the plan

Alongside Workbench, Linear is pushing its Review Agent, which checks pull requests against product plans, past decisions and customer requests rather than only against the code itself. A standard review checks how the code change behaves; a deep review, the default, adds research into product history, codebase conventions, performance and shared code, and runs your workspace’s custom review criteria. Re-reviews that only check whether earlier findings were addressed are free, and failed or cancelled reviews are not charged.

Linear reports strong results from its own November benchmark across 3,913 merged pull requests in customer workspaces, with figures such as 97% valid findings quoted in launch coverage. Treat those numbers as the vendor’s claim from its own test, not independent verification — Linear chose the pull requests, the criteria and the definition of valid. The idea, though, is sound: as agents write more code, review that understands why a change was requested is worth more than review that only checks syntax. Our [head-to-head of Copilot, Claude Code and Codex](https://freshsynapse.com/articles/copilot-fusion-max-vs-claude-code-vs-codex-2026-12-08/) shows how crowded the generation side already is; review is where the gap is.

## What it costs: free interface, metered cloud

Workbench itself is included on Free, Basic, Business and Enterprise. Cloud work draws on AI credits — a prepaid, workspace-wide balance — and the billing splits into two parts. Model usage is charged at the provider’s published token rates with no markup. Sandbox runtime is billed in five-minute increments by machine size. Bringing your own API key moves model billing to your provider, but sandbox runtime still consumes Linear credits. Prices below are Linear’s published rates in December 2026; re-check them on Linear’s pricing and AI credits pages before you budget, because usage pricing changes often.

|Sandbox size |CPU / memory |Per 5 minutes |Per hour |
| --- | --- | --- | --- |
|Small |1 vCPU / 8 GB |$0.03125 |$0.375 |
|Medium |2 vCPUs / 16 GB |$0.0625 |$0.75 |
|Large |4 vCPUs / 32 GB |$0.125 |$1.50 |
|XL |8 vCPUs / 64 GB |$0.25 |$3.00 |

Linear Review is priced per published review that performs research: $0.98 for a standard review and $2.60 for a deep review, with trial credits for eligible workspaces that expire after 30 days. Review is available on paid plans, not Free. The underlying Linear plans are unchanged: Free at $0 with two teams and 250 issues, Basic at $10 per user a month billed yearly, Business at $16 per user a month billed yearly, and Enterprise custom. Credit top-ups start at $10 and purchased funds expire after 12 months, so the meter is worth watching: a team running several XL sandboxes all day, plus deep reviews on every pull request, will spend real money on top of seats. Admins can set workspace-wide and per-user spend limits, and they should, before the first enthusiastic week.

## Availability and the honest caveats

Workbench is an opt-in beta, enabled through personal preferences rather than appearing for everyone at once, and Linear has given no date for leaving beta. Other pieces of the Orbit announcement are at earlier stages still: Signals, for customer feedback, has a waitlist, and Autopilot, meant to advance triage and pull requests on its own, is marked coming soon. This is a staggered launch, not one big switch, and teams should plan around the pieces that exist today — Workbench, Linear Code and Review — rather than the full vision.

Open questions remain. Linear has not fully documented which local agents Workbench supports, so test the bring-your-own-subscription promise against your setup. And the proposition assumes your planning already lives in Linear. Compare it with the standalone options in our [round-up of the best AI coding agents](https://freshsynapse.com/articles/best-ai-coding-agents-december-2026-2026-12-06/) before committing.

## Our verdict

Workbench is December’s most interesting developer-tool launch, not because Linear built another coding agent, but because it built the dispatch desk for all of them where the work is already described. Free-plan inclusion and transparent five-minute runtime pricing are the right calls; the risks are beta ones, plus a meter that can surprise you.

If your team already lives in Linear, turn Workbench on this week: run one cloud agent and one local agent side by side on real issues, watch the credit balance, and judge the live previews and review flow on your own pull requests. If you do not use Linear, watch from a distance — the idea of an agent control room attached to the tracker is likely to be copied, and you may get it where you already work.

## Sources

* Linear — Workbench product page (cloud IDE for all your agents; Linear Code, cloud agents such as Codex, Cursor and Devin, local agents on existing subscriptions; sessions organised by project, live previews, diffs beside the conversation): <https://linear.app/workbench>
* Linear — AI credits documentation (cloud coding on Free, Basic, Business and Enterprise; model tokens at provider rates with no markup; sandbox runtime $0.03125 to $0.25 per five minutes; Review $0.98 standard and $2.60 deep; BYOK still uses credits for runtime): <https://linear.app/docs/ai-credits>
* Linear — Review Agent documentation (standard and deep review pricing, trial credits expiring after 30 days): <https://linear.app/docs/review-agent>
* AI Primer — “Linear launches Workbench cloud coding agents with live previews” (9 December 2026; Orbit announcement, opt-in beta, Signals and Autopilot status, November benchmark of 3,913 pull requests as Linear’s claim): <https://www.ai-primer.com/engineer/stories/linear-workbench-release>
* Jiazhuang AI — “Linear Turned Its Issue Tracker Into an Agent Hub” (December 2026; 9 December Orbit launch, Workbench on every plan, sandbox hourly maths, plan prices Free $0, Basic $10, Business $16 billed yearly): <https://www.jiazhuangai.com/articles/linear-workbench-cloud-ide-agents-2026-en>
* SD Times — “Linear Unveils AI-Agent Platform Linking Customer Feedback to Code Review” (December 2026; Orbit event, Documents, Signals, Workbench and Review positioning): <https://sdtimes.com/ai-agents/linear-unveils-ai-agent-platform-linking-customer-feedback-to-code-review/>
* FreshSynapse — “Best AI Coding Agents, December 2026” (6 December 2026): <https://freshsynapse.com/articles/best-ai-coding-agents-december-2026-2026-12-06/>
* FreshSynapse — “What Is an AI Coding Agent?” (6 December 2026): <https://freshsynapse.com/articles/what-is-an-ai-coding-agent-2026-12-06/>
* FreshSynapse — “Copilot Fusion Max vs Claude Code vs Codex” (8 December 2026): <https://freshsynapse.com/articles/copilot-fusion-max-vs-claude-code-vs-codex-2026-12-08/>

Advertisement

* Linear Workbench
* Linear Code
* cloud IDE
* AI coding agents
* code review agent

Muhammad Arshad — Founder & Editor

Muhammad Arshad founded FreshSynapse and edits every story it publishes: each
article is checked against its primary source, company claims are labelled as
claims, and unconfirmed figures are flagged. Read [how we source our stories](https://freshsynapse.com/how-we-source/) or [meet the team](https://freshsynapse.com/author/) .

## The week's AI news, in one email

FreshSynapse reads the daily flood of AI announcements so you don't have to. Every
week we send one digest: the stories that genuinely matter, in plain English, with
company claims labelled as claims. Free — no spam, unsubscribe any time.

Email address

Subscribe

We only email you the weekly digest. See our [privacy policy](https://freshsynapse.com/privacy/) .

## Related articles

[](https://freshsynapse.com/articles/anthropic-self-hosted-claude-managed-agents-2026-11-13/)

[AI Tools](https://freshsynapse.com/categories/ai-tools/)

### [Anthropic Lets Companies Run Claude Managed Agents on Their Own Servers — in Private Beta](https://freshsynapse.com/articles/anthropic-self-hosted-claude-managed-agents-2026-11-13/)

Anthropic opened a private beta on 12 November 2026 for self-hosted Claude Managed Agents: enterprises can run the whole agent service — harness, sandboxes, credentials and session history — inside their own cloud or data centre, while model calls still go to a provider they choose.

13 November 2026 · Anthropic, Claude Managed Agents, AI agents, enterprise AI, self-hosted

[](https://freshsynapse.com/articles/antigravity-vs-copilot-vs-claude-code-2026-11-16/)

[AI Tools](https://freshsynapse.com/categories/ai-tools/)

### [Google Antigravity vs GitHub Copilot vs Claude Code: Which AI Coding Agent Should You Pick?](https://freshsynapse.com/articles/antigravity-vs-copilot-vs-claude-code-2026-11-16/)

Three coding agents, three philosophies: Antigravity scripts a team of agents, Copilot lives inside your editor and GitHub workflow, Claude Code owns the terminal. Pricing, strengths and who each one is for.

16 November 2026 · Google Antigravity, GitHub Copilot, Claude Code, AI coding agents, comparison, developer tools

[](https://freshsynapse.com/articles/antigravity-dynamic-workflows-coding-agents-2026-11-16/)

[AI Tools](https://freshsynapse.com/categories/ai-tools/)

### [Google Antigravity Dynamic Workflows: Run a Team of Coding Agents From One Script](https://freshsynapse.com/articles/antigravity-dynamic-workflows-coding-agents-2026-11-16/)

Google shipped Dynamic Workflows in Antigravity v2.32.0 on 13 November 2026: the /run-workflow command lets one agent write a Python script that coordinates many agents — and you approve the script before it runs.

16 November 2026 · Google Antigravity, Dynamic Workflows, AI coding agents, Gemini, developer tools

Fresh _Synapse_

FreshSynapse tracks new AI trends and daily AI updates — new models, tools,
research, and business moves — and explains what they actually mean.

## Categories

* [AI News](https://freshsynapse.com/categories/ai-news/)
* [AI Models](https://freshsynapse.com/categories/ai-models/)
* [AI Tools](https://freshsynapse.com/categories/ai-tools/)
* [AI Business](https://freshsynapse.com/categories/ai-business/)
* [AI Research](https://freshsynapse.com/categories/ai-research/)
* [Guides](https://freshsynapse.com/categories/guides/)

## FreshSynapse

general information only.