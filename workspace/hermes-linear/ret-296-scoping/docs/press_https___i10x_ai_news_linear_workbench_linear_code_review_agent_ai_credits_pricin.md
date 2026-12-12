[News](https://i10x.ai/news) › [Agents](https://i10x.ai/news/category/agents) › [Enterprise & Work](https://i10x.ai/news/category/business/enterprise-work) › **Linear Workbench and Linear Code: Reviews Cost $2.60,…**

[Enterprise & Work](https://i10x.ai/news/category/business/enterprise-work)

# Linear Workbench and Linear Code: Reviews Cost $2.60, and Credits Are Shared

Linear turned its issue tracker into a home for coding agents: Workbench (beta), the Linear Code cloud agent and a review agent. We read the docs: reviews cost $0.98 or $2.60, sandboxes bill in 5-minute steps, and any member can spend the shared credit balance. Plus a cost check against Copilot code review.

Christopher Ort

By [i10X News Desk](https://i10x.ai/news/about) · Reviewed by [Christopher Ort](https://i10x.ai/news/author/christopher-ort) Dec 12, 2026, 12:12 CET · 7 min read

Share [](https://x.com/intent/post?url=https%3A%2F%2Fi10x.ai%2Fnews%2Flinear-workbench-linear-code-review-agent-ai-credits-pricing&text=Linear%20Workbench%20and%20Linear%20Code%3A%20Reviews%20Cost%20%242.60%2C%20and%20Credits%20Are%20Shared) [](https://www.linkedin.com/sharing/share-offsite/?url=https%3A%2F%2Fi10x.ai%2Fnews%2Flinear-workbench-linear-code-review-agent-ai-credits-pricing) [](mailto:?subject=Linear%20Workbench%20and%20Linear%20Code%3A%20Reviews%20Cost%20%242.60%2C%20and%20Credits%20Are%20Shared&body=https%3A%2F%2Fi10x.ai%2Fnews%2Flinear-workbench-linear-code-review-agent-ai-credits-pricing)

A developer seen from behind at a desk with two blurred monitors, illustrating Linear Workbench and its coding agents. Image: AI-generated, i10X On this page

1. What is live in Linear Workbench and what is still beta
2. How Linear Code works on your repository
3. Linear AI credits pricing: one balance for every agent
4. One step further: what a month of AI code review costs a 20-person team
5. How to test Linear Code without surprise bills
6. i10x Perspective

Linear has rebuilt its issue tracker around coding agents. At its Orbit conference on December 9, the company [unveiled “the new Linear”](https://linear.app/releases/2026) : Linear Workbench, a cloud workspace where you start, steer and review agent sessions, plus Linear Code, its own cloud coding agent, a review agent, Signals for customer feedback and an Autopilot for routine coordination. Not everything is switched on yet. Linear Code and Documents are live, Workbench is an opt-in beta, the review agent is in beta, Signals has a waitlist and Autopilot is listed as coming soon. The part most teams will feel first is the bill: coding sessions, automations and reviews all draw from one prepaid credit balance that the whole workspace shares.

## What is live in Linear Workbench and what is still beta

|Part |What it does |Status (Dec 12, 2026) |
| --- | --- | --- |
|Workbench |Start, steer and review chats and coding sessions with Linear, cloud and local agents |Opt-in beta |
|Linear Code |Cloud coding agent that works from issues, projects or Slack and opens pull requests |Available |
|Review agent |Reviews pull requests against code, past decisions and linked work |Beta |
|Documents |Specs and plans kept next to the projects they belong to |Live |
|Signals |Groups customer feedback from support and sales |Waitlist |
|Autopilot |Triage, project updates and pull requests that progress on their own |Coming soon |

_Source: Linear release page for Orbit 2026 and Linear documentation, checked December 12, 2026. Compiled by i10x News._

i10x Newsletter

## Sign up to our newsletter for the latest AI news

The most important AI stories, studies and launches, straight to your inbox.

Email address Subscribe

Website

By subscribing you agree to receive our newsletter and accept our [Privacy Policy](https://i10x.ai/privacy-policy) . You can unsubscribe at any time.

Workbench is the new front end. According to Linear’s Workbench documentation, it is a per-person setting: you turn it on under Preferences, Workbench, Enable Workbench, and it does not change anything for colleagues. From there, a new chat can be a plain Chat (ask about a project or a set of issues) or Code (have an agent investigate a bug or open a draft pull request). Sessions are filed under the project they belong to, can be snoozed, and show “Needs input” when the agent is waiting for an answer or an approval.

Workbench is not limited to Linear’s own agent. Linear says teams can bring cloud agents such as Codex, Cursor or Devin. Local coding runs Codex or Claude Code on your own computer with the subscription you already pay for; the docs route that setup through the Linear desktop app. New Workbench chats are private by default, and turning Workbench on uses no credits.

## How Linear Code works on your repository

Linear Code is the cloud coding agent behind the Code option. You can hand it an issue, tag Linear in a Slack thread, or let an automation pass it incoming bugs. Per the [cloud coding agent documentation](https://linear.app/docs/coding-sessions) , it works in an isolated sandbox built from an environment you configure once (runtime, services such as PostgreSQL or Redis, install and test commands). With a development server configured, you get a live preview of the change and can iterate before a pull request exists.

Three setup details matter more than the marketing suggests:

* **Repository access follows GitHub.** Members link their own GitHub accounts, and pushing or opening pull requests needs write access. Your existing checks and review rules still decide what merges.
* **Secrets are only half secret.** Variables marked Secret are hidden from the agent but visible to anyone who can run a session in that environment, and they are available only while the sandbox is prepared, not while the agent works. Anything the agent must use at run time is exposed to it.
* **EU workspaces stay in the EU.** A Region setting controls where models and sandboxes run. EU workspaces are restricted to EU only, which Linear says can limit model choice and add cost.

The agent can use Claude Code, Codex and open weight models with adaptive routing. Admins pick a default model, decide which models from each provider are allowed, and can bring their own API key (BYOK).

## Linear AI credits pricing: one balance for every agent

The seat plans stay as they were (Free, Basic at $10 and Business at $16 per user per month, billed yearly; Enterprise on request), and Workbench itself is included in all of them. Agent work is billed separately from Linear’s [AI credits balance](https://linear.app/docs/ai-credits) :

|What uses credits |How Linear bills it |Price |
| --- | --- | --- |
|Linear Code session |Model tokens at provider rates, no markup, plus sandbox runtime |Tokens vary; sandbox from $0.03125 (Small) to $0.25 (XL) per 5 minutes |
|Review, Standard |Per published review; checks how the code change behaves |$0.98 |
|Review, Deep (default) |Standard plus product history, conventions, performance and custom criteria |$2.60 |
|Automation run |Per run, without a coding session |Typically $0.07 to $0.20 |
|BYOK coding session |Your provider bills tokens; sandbox still uses Linear credits |Sandbox rates as above |

_Source: Linear AI credits and review agent documentation, December 12, 2026. Minimum top-up $10, minimum automatic reload $50, credits expire after 12 months. Review agent requires a Basic, Business or Enterprise plan._

Two rules in the credit docs deserve attention before anyone tops up. First, there is no per-person control: if credits are enabled, anyone with access to features that use them can spend from the shared balance. The only lever is a toggle that keeps guests away from agents. Second, failed runs and retries are billable for the resources they used, except reviews, where failed or canceled runs are free. Funds are non-refundable and expire 12 months after purchase.

## One step further: what a month of AI code review costs a 20-person team

Why now: Linear is following the usage model GitHub already uses for Copilot code review, where each review draws on AI credits instead of a flat seat fee. Linear’s pitch is that its reviewer knows things a generic one does not: past decisions, linked projects and conventions in the codebase. That context is exactly what makes the Deep review more expensive.

Here is what that means for a team of 20 developers that opens 200 pull requests a month (our assumption, roughly ten per person), by our calculation:

* **Linear seats:** 20 Business seats at $16 come to $320 a month.
* **Linear reviews:** at Deep, the default, 200 reviews cost $520 a month; at Standard, $196. On the default setting, review spend alone is about 1.6 times the seat bill. Failed or canceled reviews are not charged, per Linear’s [review agent docs](https://linear.app/docs/review-agent) , and the credit docs add that re-reviews which only check earlier findings are free.
* **GitHub for comparison:** GitHub’s documentation estimates [an average of $0.25 per Copilot code review at Lite, $1.50 at Balanced and $10 at Max](https://docs.github.com/en/copilot/concepts/agents/code-review) , with Balanced as the default (we looked at [what the Max tier runs on](https://i10x.ai/news/copilot-code-review-max-tier-models-cost-per-review) last week). The same 200 reviews would cost about $50, $300 or $2,000 on average, before GitHub Actions minutes, which GitHub bills on top. Linear’s price is fixed per review, GitHub’s is an estimate with wide ranges ($0.25 to $5 at Balanced).
* **Sandbox time:** by our calculation, a Medium sandbox costs $0.75 per hour and an XL one $3 per hour, before model tokens. An open preview or terminal keeps that meter running.

Who else this touches: engineering managers now own a variable AI budget that any member can draw on, so the spend limits under Settings, Usage and limits are the real control. Security teams get a new place where development credentials live, since environment secrets are visible to everyone who can start a session, and agent configs are already a target, as the [AI Hulud worm showed with Claude Code and Cursor](https://i10x.ai/news/ai-hulud-worm-claude-code-cursor-gemini-cli-config-credential-stealer) . And competing reviewers face a public scoreboard: Linear’s Reviews settings compare how many findings from each review tool were addressed on merged pull requests. Still open: whether Linear adds per-team or per-person spend caps, and how good the reviews are. Linear publishes no accuracy figures, and our earlier look at [how often AI review agents miss planted vulnerabilities](https://i10x.ai/news/veilprbench-ai-code-review-agents-miss-vulnerable-pull-requests) is a reminder to measure before trusting auto approval.

How we checked

Checked on 12 December 2026, 10:56 CET.

* Linear’s release page for Orbit 2026 and the Workbench, cloud coding agent, AI credits and review agent documentation
* Linear’s pricing page for seat prices
* GitHub’s Copilot code review documentation for per review estimates
* The monthly costs for a 20-person team, the 200 PR assumption and the hourly sandbox rates are our own calculations from published rates; we did not run Linear Code or the review agent ourselves

## How to test Linear Code without surprise bills

If your team wants to try it, a careful order helps:

1. Turn on the Workbench beta for one or two people first. It changes only their own preferences and costs no credits.
2. Before adding funds, set spend limits under Settings, Usage and limits, and switch on the toggle that prevents guests from interacting with agents.
3. Build one cloud environment for a single repository with development data and narrowly scoped credentials, since preview and agent see what you configure.
4. Start the review agent in Standard mode on selected repositories and compare its findings with your current reviewer for a few weeks. Use auto approval in Observe mode first; Linear then shows what it would approve without approving anything.

## i10x Perspective

Linear is betting that the tracker, not the editor, is the natural home for agents, because that is where the context lives: the issue, the spec, the earlier decision. That bet is plausible, and letting Codex, Cursor or Devin run inside Workbench is a smart hedge against having to win the model race. The pricing is the weak spot. A fixed $2.60 per Deep review is easy to understand, but a shared balance that any member can spend, with no per-person cap, is an awkward design for companies that already struggle to budget AI. We expect per-team or per-user limits to follow quickly; until then, start small and watch the usage page weekly.

How this article was made

i10X News is run by people. Our editorial team decides what we cover, sets the sourcing standards and is accountable for what we publish. AI tools assisted with research and drafting; selection, fact-checking and final editing were done by the i10X editorial team. The title image is AI-generated. The facts come from the sources linked in the article. This article was reviewed by [Christopher Ort](https://i10x.ai/news/author/christopher-ort) .

[AI Use Policy](https://i10x.ai/news/ai-use-policy) [Editorial Policy](https://i10x.ai/news/editorial-policy) [Request a correction](https://i10x.ai/news/contact)

Christopher Ort

[Christopher Ort](https://i10x.ai/news/author/christopher-ort)

Christopher Ort is the editor of i10X News at i10x.ai. He has worked hands-on with AI tools, models and agent workflows for years and leads i10X’s coverage of AI launches, funding and research. He is the author of “The Style Penalty”, an SSRN study on how frontier AI models judge AI-written CVs, covered by heise online and t3n.

[Profile on i10x.ai](https://i10x.ai/blog/author/christopher-ort) [SSRN paper](https://papers.ssrn.com/abstract=7426699)

[Agents](https://i10x.ai/news/category/agents) [Coding](https://i10x.ai/news/category/coding) [Enterprise & Work](https://i10x.ai/news/category/business/enterprise-work) News

## Related coverage

[Illustration of an automated robotic arm reaching into an open bank vault filled with glowing data records, symbolising Group-IB's finding of AI attack agents breaching financial firms Agents Group-IB: AI attack agents reached 54 financial firms, one stayed 54 hours Dec 12, 2026](https://i10x.ai/news/group-ib-ai-attack-agents-54-financial-firms-54-hours-logs-banks-payment) [Toy robot sorting sticky notes on a family calendar next to a soccer ball, pill organizer and thermostat, illustrating Meta's PSIVal test of personal AI agents over months Agents Meta PSIVal: Best Muse Agent Passes 27.6% of Months-Long Tests, $83 per Success Dec 12, 2026](https://i10x.ai/news/meta-psival-benchmark-muse-agents-months-long-tests-27-percent-cost-per-success) [Toy robot holding a brass key in front of an open server rack, illustrating an AI agent that leaked a Power BI Report Server machine key Agents Power BI Report Server Zero-Day Found by an AI Agent: No CVE Yet, What to Check Dec 12, 2026](https://i10x.ai/news/power-bi-report-server-zero-day-ai-agent-cairn-machine-key-no-cve-what-to-check)

On this page

1. What is live in Linear Workbench and what is still beta
2. How Linear Code works on your repository
3. Linear AI credits pricing: one balance for every agent
4. One step further: what a month of AI code review costs a 20-person team
5. How to test Linear Code without surprise bills
6. i10x Perspective

Share [](https://x.com/intent/post?url=https%3A%2F%2Fi10x.ai%2Fnews%2Flinear-workbench-linear-code-review-agent-ai-credits-pricing&text=Linear%20Workbench%20and%20Linear%20Code%3A%20Reviews%20Cost%20%242.60%2C%20and%20Credits%20Are%20Shared) [](https://www.linkedin.com/sharing/share-offsite/?url=https%3A%2F%2Fi10x.ai%2Fnews%2Flinear-workbench-linear-code-review-agent-ai-credits-pricing) [](mailto:?subject=Linear%20Workbench%20and%20Linear%20Code%3A%20Reviews%20Cost%20%242.60%2C%20and%20Credits%20Are%20Shared&body=https%3A%2F%2Fi10x.ai%2Fnews%2Flinear-workbench-linear-code-review-agent-ai-credits-pricing)

### Try the models in i10X

Compare it side by side with GPT, Gemini and Grok in one workspace.

[Try the models in i10X ›](https://i10x.ai/ai-chat)

### Editor's picks

1. [161 Cryptographers Ask OpenAI and Anthropic to Lift AI Cryptanalysis Limits](https://i10x.ai/news/cryptographers-open-letter-openai-anthropic-cryptanalysis-restrictions-who-signed)
2. [Dorothy 3 AI Data Center Lease: $1.05B, but Applied Digital Is on Both Sides](https://i10x.ai/news/dorothy-3-ai-data-center-lease-chronoscale-applied-digital-soluna)
3. [ACE Music v1 Flash: Open Music AI Runs on 8 GB GPUs, Free Under $500K Revenue](https://i10x.ai/news/ace-music-v1-flash-open-source-local-music-model-license)
4. [Linear Workbench and Linear Code: Reviews Cost $2.60, and Credits Are Shared](https://i10x.ai/news/linear-workbench-linear-code-review-agent-ai-credits-pricing)
5. [AI Diabetic Retinopathy Screening Passes 1 Million: What Google Learned](https://i10x.ai/news/google-ai-diabetic-retinopathy-screening-one-million-india-thailand-australia)

**i10X News** AI news, models and research, analysed daily by the i10X newsroom.

[Cookie preferences](https://i10x.ai/cookie-preferences)