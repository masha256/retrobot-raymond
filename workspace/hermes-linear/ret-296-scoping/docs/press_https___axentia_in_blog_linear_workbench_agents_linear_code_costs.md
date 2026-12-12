Blog Post

# Linear Workbench Explained: Agents, Linear Code and Real Costs

Linear Workbench is Linear's new beta cloud IDE for coding agents. Which agents it runs, what Linear Code sandboxes cost per hour, how to set it up, and the catch.

December 10, 2026

Linear Workbench Explained: Agents, Linear Code and Real Costs: Blog post featured image

Linear Workbench is a cloud IDE for coding agents that Linear unveiled on December 9, 2026 at its Orbit event, and it is in beta now. You start, steer and review agent sessions from Linear Code, Codex, Cursor, Devin or an agent you built, in the cloud or on your own machine, with live previews and diffs sitting next to the conversation that produced them. The part that matters for engineering teams is where it puts the work: the issue tracker becomes the place agents get their context and the place their output gets judged.

Our read: if your team already lives in Linear and runs more than one coding agent, request beta access this week. Workbench is not a better editor and does not try to be one. It is a control room for agent sessions, and its bet is that the bottleneck in agentic coding is context and review, not code generation. Workbench itself is included on every Linear plan, Free included. The meters are on the agents, and they are easy to model but split across two bills.

_Sources checked December 10, 2026. We have not used the Workbench beta ourselves; everything below comes from Linear's pages, docs and changelog, plus the launch coverage we link._

## What is Linear Workbench?

[Linear's Workbench page](https://linear.app/workbench) calls it "a cloud IDE for all your agents". Because sessions run in the cloud, a run you kick off at your desk can be checked from a phone and wrapped up in a browser. Sessions are filed under their Linear project, the ones waiting on a review or a decision are flagged, and you can snooze the rest.

While a session runs, you can redirect it, ask for a retry or drop into a terminal yourself. Every agent's session gets a clickable live preview before merge, and the diffs, code comments and screenshots appear beside the chat that produced them.

It shipped as one piece of what Linear's [announcement on X](https://launcharchive.ai/launches/linear-unveils-the-new-linear--x_2130790323647631450) (archived by Launch Archive) calls "the new Linear". Here is the lineup as [Linear's homepage](https://linear.app/) labels it on launch day.

|Product |Status |What it does |
| --- | --- | --- |
|Workbench |Beta, request access |One interface to start, steer and review agent sessions |
|Linear Code |No beta label |Linear's own cloud coding agent, working from issues and projects |
|Review Agent |Beta |Reviews changes against the original intent behind the work |
|Signals |Beta |Helps you understand what customers actually want |
|Autopilot |Coming soon |Prebuilt workflows for triage, project and review work |

Linear's own pitch is that customer feedback becomes working code, checked against the original problem, all inside Linear.

## How Linear Workbench fits around your agents

Workbench is not an agent. It is the layer that hands work to agents and collects what comes back, which is easier to see as a picture.

Linear Workbench architecture: Linear issues and projects give context to the Workbench session queue, where you steer runs and see live previews, diffs and screenshots; Workbench works with cloud agents (Linear Code in a Linear sandbox running Claude Code or Codex, plus Codex, Cursor, Devin or your own agent, built on Linear's Agents API) and local agents on your machine; finished work lands as a GitHub pull request, reviewed in Linear Reviews and by the beta Review Agent

The interesting design choice is that Linear says every agent starts with the issues and projects behind the work, and sessions waiting on review stand out. If your team uses Codex for some tickets and Cursor for others, today you watch those runs in two different apps. Workbench puts both in one list next to the issue that started them.

## Which agents work in Linear Workbench

**Cloud agents.** The Workbench page names Linear Code, Codex, Cursor, Devin and "an agent you built", and says they all work the same way. Linear's [agent integrations directory](https://linear.app/integrations/agents) lists more, including GitHub Copilot's coding agent, Factory and Sentry's Seer, but the Workbench page does not say whether those appear in Workbench during the beta.

**Local agents.** Linear says agents running on your own machine can use a subscription you already pay for. It does not name which local agents are supported or how they connect, so treat local support as unspecified until the docs catch up.

**Linear Code.** According to [Linear's cloud coding agent docs](https://linear.app/docs/linear-cloud-coding-agent) , it turns issues into draft pull requests using Claude Code or Codex underneath. The default model setting, Auto, currently tracks GPT-6 Sol. The supported list covers Claude Opus 5.5, Claude Fable 5, Claude Opus 5, Claude Opus 4.8 and Claude Sonnet 5, plus GPT-6 Sol, GPT-6 Luna, GPT-5.6 Sol, GPT-5.5 and GPT-5.4. Linear's [November 12 changelog](https://linear.app/changelog/2026-11-12-bring-your-own-key) also added Claude Fable 5.2 as a coding session model, so the docs' list has not fully caught up.

The [Linear Code page](https://linear.app/code) also promises open-weight models with adaptive routing, but the docs list none yet. Before you see a result, Linear Code runs relevant checks and tests visible changes in a browser. When we covered [Linear's first coding sessions](https://axentia.in/blog/linear-coding-sessions-from-bug-report-to-merged-pr) in June, the default was Claude Opus 4.8 and the agent was a feature of Linear Agent rather than a product of its own.

## Linear Workbench pricing and what Linear Code costs

Workbench costs nothing extra. On December 10, [Linear's pricing page](https://linear.app/pricing) lists it as included on Free, Basic, Business and Enterprise, matching what [Sulat's launch write-up](https://news.sulat.com/2026/12/10/linear-workbench/) reported. Plans are Free, Basic at $10 per user per month, Business at $16 per user per month (both billed yearly) and custom Enterprise.

The money is in three usage-based lines that appear on every plan: the cloud coding agent, BYOK and Automations. The Review Agent is usage-based too, but only on paid plans.

A Linear Code session bills two things from a prepaid workspace balance, per [Linear's AI credits docs](https://linear.app/docs/ai-credits) :

* Model tokens at the provider's published rates, with no markup.
* Sandbox runtime, billed in 5-minute increments, priced by sandbox size.

|Size |CPU and memory |Per 5 minutes |Per hour |
| --- | --- | --- | --- |
|Small |1 vCPU, 8 GB |$0.03125 |$0.375 |
|Medium |2 vCPUs, 16 GB |$0.0625 |$0.75 |
|Large |4 vCPUs, 32 GB |$0.125 |$1.50 |
|XL |8 vCPUs, 64 GB |$0.25 |$3.00 |

Some quick math with those rates:

* A 6-minute job on Small, assuming partial increments round up, is two increments, so $0.0625 of sandbox time.
* A 40-minute session on Medium is eight increments, or $0.50.
* A team that delegates 200 issues a month, averaging 30 minutes each on Medium, spends about $75 a month on sandboxes, before tokens.

That is the predictable part of the bill. Token spend depends on the model you pick and how long the agent works, so the model setting deserves as much attention as the sandbox size.

A few billing rules are easy to miss. The ad-hoc top-up minimum is $10, automatic reload starts at $50, only workspace admins (owners on Enterprise) can add funds, and credit cards are the only payment method. Funds expire 12 months after purchase. Failed runs, retries and partial completions are billed for the resources they used.

### BYOK, subscriptions and the second meter

With bring your own key, the November 12 changelog lists OpenAI, Anthropic, AWS Bedrock, Azure OpenAI, Claude in Microsoft Foundry, OpenRouter, Vercel and any gateway that speaks the OpenAI Responses or Anthropic Messages API. Your provider bills the tokens, but sandbox runtime still draws Linear credits, so you need a balance either way.

Here is the catch that will trip up teams on Claude Max or ChatGPT Pro seats. By default, cloud tokens come out of Linear credits. If you want them billed to your own provider instead, the changelog says that takes an API key, not a ChatGPT or Claude subscription. Linear's docs also allow linking a Claude organization that Anthropic bills directly, which is still API billing. Your consumer subscriptions only come into play for local agents.

A linked Claude organization also has no automatic fallback to Linear credits. If the spend limit set for Linear in your Claude organization is reached, coding work stops until a Claude organization admin raises it.

## How to set up Linear Workbench and Linear Code

Workbench access goes through the "Join the beta" button on the Workbench page. The cloud agent underneath is set up in workspace settings, following Linear's docs:

1. An owner or admin who is also a GitHub organization owner goes to Settings → Features → AI & agents → Linear Agent → Cloud coding agent, and sets it to Enabled. On Enterprise, you can enable it for specific teams only.
2. If your GitHub org uses IP allow lists, add the cloud coding agent IPs listed in Linear's GitHub integration docs.
3. Add AI credits under Settings → Workspace → Billing → AI Usage and credits, then set spend limits under Settings → Usage & limits, before anyone delegates work.
4. Each member who wants to delegate links a GitHub account under Connected Accounts.
5. Create an environment under Workspace settings → Linear Code → Environments. Pick runtimes (Node.js, Python, Ruby, Go, PostgreSQL, Redis), add environment variables, a prepare script, files such as `.npmrc` , custom guidance, the agent and model, and a sandbox size.
6. Optionally, connect your own key under Settings → Linear Code → Inference.

Two limits shape how you lay out environments. Each environment holds exactly one repository, and a repository can only belong to one active environment. Values marked as secrets are only available while the sandbox is being prepared, not while the agent runs, and anyone who can start a session in that environment can see them.

## Bring your own agent to Linear Workbench

The line in the launch that interests us most is "an agent you built". Linear's [Agents API docs](https://linear.app/docs/agents-api) describe how that works today:

* Create an OAuth app with agent session webhooks enabled and install it with `actor=app` , which needs an admin.
* Request `app:assignable` so issues can be delegated to it, and `app:mentionable` so people can mention it. Delegation sets the agent as the delegate while a human stays the assignee.
* Your webhook receives a `created` event when the agent is delegated or mentioned, and a `prompted` event when someone replies in the session.
* Per the [agent interaction docs](https://linear.app/developers/agent-interaction) , the webhook must respond within 5 seconds, and the agent should send its first activity (or set an external URL) within 10 seconds, or the session may show as unresponsive. Activities are typed: thought, action, elicitation, response and error.
* Installed agents do not count as billable users.

The docs predate Workbench and do not mention it, so how a custom agent's session renders there is not yet documented. The contract is the useful part anyway. If your company has an internal agent that knows your codebase, your deploy process or your data, this API is the documented way for it to receive delegated Linear work today.

## Linear Workbench vs the agents' own apps

Codex, Cursor and Devin each already ship their own interface for cloud runs, so the question is whether a neutral layer on top earns its keep.

|Your situation |Better fit |Why |
| --- | --- | --- |
|One agent, small team |The agent's own app |One queue already exists; Workbench adds a layer |
|Two or more agents in use |Workbench |One list, one review flow, same issue context for each |
|PMs and designers check agent work |Workbench |Live previews and screenshots beside the issue they wrote |
|Work spans several repos per change |Wait and see |Linear Code environments hold one repo each |
|Tracker is Jira or GitHub Issues |The agent's own app |Workbench's value is Linear's context |

For deep edits you will still open a real editor. Cursor giving its [cloud agents full dev environments](https://axentia.in/blog/cursor-just-gave-cloud-agents-a-real-dev-enivornment) is the same trend from the other side, with the IDE reaching toward the queue while the tracker reaches toward the IDE.

## Limits and open questions

* **Beta with no dates.** There is no general availability date, and nothing says Workbench stays included once the beta ends.
* **Local agents are vague.** Which ones and how they connect is not documented.
* **Review Agent claims are Linear's own.** [Linear's Reviews page](https://linear.app/reviews) prices the Review Agent at $0.98 per Standard review and $2.60 per Deep review. It also publishes a November 2026 benchmark on 3,913 PRs merged in customer workspaces: 85% of its findings were missed by third-party agents run on the same PRs, 97% were confirmed valid and 72% were fixed before merge. Those are vendor-reported numbers with no public method beyond that summary.
* **Review is still on you.** A live preview makes review faster, not optional. Linear Code drafts PRs, and your GitHub rules still decide what merges, which is exactly where something like [/ultrareview in Claude Code](https://axentia.in/blog/what-is-ultrareview-in-claude-code-and-why-should-developers-care) earns its place.

## What to do this week

If you are on Linear, request Workbench access, then set a workspace spend limit before you enable the cloud agent. Build one environment for your most boring repository, pick five small, well-written issues and delegate them across two agents. Track three numbers per issue: time to a reviewable PR, sandbox plus token cost, and how many review rounds it took. That tells you more than any launch post, including this one.

If you are building an internal agent and want it in that same queue, the Agents API is the integration to scope now. It is the kind of work our [AI agent development](https://axentia.in/services/ai-agent-development) team does, from the webhook loop to guardrails and evals. [Book a call](https://axentia.in/book) and bring the workflow you want to hand off.

Linear spent years making issues pleasant to write. Workbench is a bet that well-written issues are now the most valuable prompt your team produces.

## FAQ

### Is Linear Workbench free?

Yes, for now. Linear's pricing page lists Workbench as included on Free, Basic, Business and Enterprise, and it is currently in beta. The agents you run from it are not free: Linear Code bills sandbox time to AI credits and tokens to credits or your own key, and the Review Agent costs $0.98 or $2.60 per review on paid plans.

### What is the difference between Linear Workbench and Linear Code?

Workbench is the interface where you start, steer and review sessions from any supported agent. Linear Code is Linear's own cloud coding agent, which runs Claude Code or Codex underneath and is one of the agents you can use inside Workbench.

### Can I use my Claude or ChatGPT subscription with Linear Workbench?

For local agents, yes: Linear says they can use a subscription you already pay for. Cloud runs bill tokens to Linear credits by default, and to bill them to your own provider instead, Linear's changelog says you need an API key rather than a ChatGPT or Claude subscription, or a linked Claude organization billed directly by Anthropic. Sandbox time always bills to Linear credits.

### What model does Linear Code use?

The default setting, Auto, currently tracks GPT-6 Sol. Admins can switch the workspace model to options including Claude Opus 5.5, Claude Sonnet 5, GPT-6 Luna and older GPT-5 models, and each environment can set its own agent and model.

Built by Axentia

## Want this shipped for your business?

Axentia is an AI development company that builds [custom AI agents, generative AI apps, and full-stack SaaS](https://axentia.in/services) . We turn ideas like the one in this article into production systems, or [deploy sovereign OpenClaw agents](https://axentia.in/openclaw) on your own infrastructure.

[Book a free call](https://axentia.in/book) [Explore our services](https://axentia.in/services)

## Explore More Articles

Discover other insightful articles and stories from our blog.

[View All Articles](https://axentia.in/blog)

Axentia

Axentia builds custom AI agents, generative AI applications, and full-stack SaaS products, and provides penetration testing for teams worldwide. India-based, shipping daily.

[](https://twitter.com/axentiatech) [](https://www.linkedin.com/company/axentiai) [](https://github.com/axentiatech) [](mailto:info@axentia.in)

Services

* [AI Agents Development](https://axentia.in/services)
* [Generative AI & LLM Apps](https://axentia.in/services)
* [AI Integration Services](https://axentia.in/services/ai-integration)
* [AI Chatbot Development](https://axentia.in/services/ai-chatbot-development)
* [Full-Stack SaaS Development](https://axentia.in/services)
* [Penetration Testing](https://axentia.in/services/penetration-testing)
* [AI SEO & Search Visibility](https://axentia.in/services/ai-seo)
* [OpenClaw Deployment](https://axentia.in/openclaw)

Resources

* [Projects](https://axentia.in/projects)
* [Blog](https://axentia.in/blog)
* [Careers](https://axentia.in/careers)

Company

* [About](https://axentia.in/about)
* [Privacy Policy](https://axentia.in/privacy)
* [Terms & Conditions](https://axentia.in/terms)
* [Contact](mailto:info@axentia.in)

Crafted with expertise, delivered with speed

Made with ❤ by Axentia