[Sulat.com](https://sulat.com/) / Writing on AI Thursday, December 10, 2026

[**SULAT** AI + Tech / News](https://news.sulat.com/)

[](https://news.sulat.com/archive/)

Giveaway [**Win one of three $200 Devin vouchers**](https://news.sulat.com/promotions/devin-200-voucher-giveaway/) Closes 15 Dec

[Enter →](https://news.sulat.com/promotions/devin-200-voucher-giveaway/) Details ×

[Agent Engineering](https://news.sulat.com/category/agents/agent-engineering/) / 10 December 2026

# Linear launches the Workbench, a cloud IDE for coding agents

Linear's Workbench runs cloud and local coding agents in one interface. It's in beta and included on every plan. Here's what else launched at Orbit, what agent runs cost and how it compares.

By **JP Caparas** · 10 Dec 2026 · 5 minute read · Source / Linear

3D Linear logo on a desk among floating code-diff panels and agent orbs in clouds

Illustration: Sulat, featuring the Linear logo

At a glance

* Linear's Workbench is a cloud IDE that runs coding agents in the cloud or on your own machine, with live previews, diffs and review in one place.
* It's in beta and included on every Linear plan, Free included. Cloud coding agent runs are billed by usage.
* Bringing your own API key moves the model bill to your provider, but the sandbox still draws Linear credits.
* Linear lists Codex, Cursor, Devin or your own agent for cloud work, and Linear Code is its own agent.
* I haven't used the Workbench: the beta needs a Linear sign-in. Autopilot is still marked coming soon.

Linear has launched the Workbench, a cloud IDE for coding agents. It runs agents in the cloud or on your own machine, shows a live preview of what they build, and keeps the diffs and review in the same window. It’s in beta and included on every Linear plan.

Linear announced it at Orbit, its event in San Francisco, as the first of six pieces of what it calls [the new Linear](https://linear.app/releases/2026) . Its post sums up the pitch in four lines: live previews with Linear Code, agents that run locally or in the cloud, your own API key or an existing subscription, and picking the work up from your phone.

> Meet the Workbench.  
> A cloud IDE for all your agents.  
>   
> Plan the work, build with agents, and review code in one focussed interface.  
>   
> ⏵ Build with Linear Code in the cloud with live previews  
> ⏵ Run coding agents locally or in the cloud  
> ⏵ Bring your own API key or use an existing… <https://t.co/qG3BFvFmU2>
> 
> — Linear (@linear) [December 9, 2026](https://x.com/linear/status/2130802499007488290?ref_src=twsrc%5Etfw)

Linear’s Workbench announcement.

## What the Workbench does

[Linear’s page](https://linear.app/workbench) calls it a cloud IDE for all your agents. Sessions live in the cloud, so you can start one on desktop, check in from your phone and finish on the web. Each agent starts with the issues and projects behind the work, and sessions are organised by project. The ones waiting on you stand out, and you can snooze the rest.

You can steer an agent mid-run or take over in the terminal. Any session from any agent gets a live preview, and diffs, code comments and screenshots sit next to the conversation.

The agent list is open. Linear Code is Linear’s own coding agent, and the page says to “Bring Codex, Cursor, Devin, or an agent you built” for cloud work. Local agents run on the subscription you already pay for.

Infographic: cloud agents Codex, Cursor, Devin or your own, plus local agents, all previewed and reviewed in the Workbench Cloud or local, every agent session lands in the same desk. Illustration: Sulat

Screenshot of Linear’s Workbench page showing an agent session with a risk label and Linear review panel The Workbench mock on Linear’s own page puts the agent session and review side by side. Screenshot: Linear’s website

## Linear Code, review and the rest of the launch

The Workbench sits in the middle of a bigger set. [Linear Code](https://linear.app/code) is the cloud coding agent: send it a fix or automate one, and it tests changes in a live preview, running relevant checks and trying visible changes in the browser itself. The Review Agent checks pull requests against product plans and past decisions. Signals shows where customers get stuck, drawn from support and sales channels. Documents had already shipped on every plan, and keeps plans and decisions with the work they shape.

Linear’s release page marks Autopilot as coming soon. It’s meant to move triage, projects and pull requests along without manual follow-ups.

Flow of the new Linear: Signals, plans and issues, Workbench, review agent, then Autopilot marked coming soon The Workbench sits in the middle of Linear’s new flow, between planning and review. Illustration: Sulat

Linear Code runs Claude Code or Codex underneath. Its default model setting, Auto, uses GPT-6 Sol, and the supported list also includes Claude Opus 5.5, Fable 5 and Sonnet 5 alongside other GPT-6 and GPT-5 models, according to [Linear’s docs](https://linear.app/docs/linear-cloud-coding-agent) . Repository access follows your GitHub permissions, and reviews sync both ways with GitHub.

**The Sulat briefing.** Stories like this, in one email, on your schedule.

Email address Subscribe Leave this empty

## What it costs

The Workbench itself is included on every plan, Free included. The agents are what you pay for.

Infographic: Linear Workbench is included on every plan while agent runs are billed by usage Even the Free plan gets the desk, and the agent runs are what you pay for. Illustration: Sulat

|Plan |Price per user per month |Cloud coding agent |Review agent |
| --- | --- | --- | --- |
|Free |$0 |Usage-based |Not included |
|Basic |$10, billed yearly |Usage-based |Usage-based |
|Business |$16, billed yearly |Usage-based |Usage-based |
|Enterprise |Custom |Usage-based |Usage-based |

Plans from [Linear’s pricing page](https://linear.app/pricing) . The Workbench is included on all four.

Cloud coding runs draw on Linear credits, and that includes the sandbox they run in. [Linear’s credits docs](https://linear.app/docs/ai-credits) bill sandboxes in five-minute steps across four sizes, from Small at 1 vCPU and 8 GB to XL at 8 vCPU and 64 GB. Worked up to an hour, Small comes to about $0.38 and XL to $3. Top-ups start at $10, funds expire after 12 months and failed runs still bill.

Bar chart of Linear sandbox cost per hour: small $0.38, medium $0.75, large $1.50, extra large $3.00 An hour in the biggest sandbox costs eight times the smallest. Illustration: Sulat

Your own key doesn’t remove the Linear bill. With a key from Anthropic, Bedrock, a custom endpoint or OpenAI, your provider bills the model usage, but the sandbox still draws Linear credits. Linear’s changelog says the cloud agent needs an API key, not a ChatGPT or Claude subscription. Subscriptions are for the local agents, which run on your own machine.

Diagram: default sessions bill model and sandbox to Linear credits; with your own key the model bills your provider Your own key still needs a credit balance, because the sandbox always bills Linear. Illustration: Sulat

## What I ran

I haven’t used the Workbench. The beta needs a Linear sign-in, and I wasn’t signed in. What I did run was against Linear’s public side. Linear serves Markdown versions of its pages, and the Workbench page returned its copy as text/markdown on request. The MCP server at mcp.linear.app answers an unauthenticated request with a 401 and an OAuth challenge, so it’s sign-in only and I went no further.

## How it compares

The other trackers and code hosts have moved the same way, from different starting points.

|Product |Where agents run |How you start one |
| --- | --- | --- |
|Linear Workbench |Linear’s cloud, or your own machine |Linear Code, Codex, Cursor, Devin or your own agent, managed from one desk |
|Jira |Depends on the agent you assign |Assign work items to Claude, Cursor, Codex, GitHub Copilot or the Jira Coding Agent; some parts are on a waitlist |
|GitHub Copilot cloud agent |A GitHub-hosted cloud sandbox or an Actions runner |Start from GitHub, mobile, the CLI or an IDE; from Linear it opens a pull request directly |
|Cursor Cloud Agents |Isolated cloud VMs |Start from Cursor, Slack, GitHub, an API, or with @cursor in Linear |

Sources: [Atlassian](https://www.atlassian.com/software/jira/dev) , [GitHub](https://docs.github.com/en/copilot/concepts/agents/cloud-agent/about-cloud-agent) , [Cursor](https://cursor.com/docs/cloud-agent) .

Jira and GitHub start from the tracker or the repository and hand a task to an agent. The Workbench is the desk where sessions from several agents are managed. Cursor shows the overlap, because you can delegate to its cloud agents from Linear’s assignee field and still watch the work in the Workbench.

## How Linear got here

Linear put its agent in beta in March under the headline “Issue tracking is dead”, and said coding agents were already in more than 75% of its enterprise workspaces. Coding sessions and a Diffs view followed in June, environments and browser use in August, bring-your-own-key in November and Documents in early December. The Workbench pulls those threads into one interface.

Linear’s pages don’t give a date for the Workbench leaving beta, and Autopilot is still to come. You can join the beta at [linear.app/workbench](https://linear.app/workbench) , and the full release notes are at [linear.app/releases/2026](https://linear.app/releases/2026) .

_Disclosure: I’m an OpenAI, Firecrawl and Devin ambassador._

[\#AI agents](https://news.sulat.com/tag/ai-agents/) [\#Coding agents](https://news.sulat.com/tag/coding-agents/) [\#Cursor](https://news.sulat.com/tag/cursor/) [\#Developer tools](https://news.sulat.com/tag/developer-tools/) [\#GitHub Copilot](https://news.sulat.com/tag/github-copilot/) [\#Linear](https://news.sulat.com/tag/linear/)

Sulat / Briefing

## Keep up without keeping tabs.

New stories from Sulat AI & Tech, gathered into one email as often as you like. Free; confirm once by email.

Email address How often Twice a day Once a day Twice a week Once a week Subscribe Topics Every topic Just Agents Leave this empty

Pick a delivery time and more topics on the [newsletter page](https://news.sulat.com/newsletter/) . Unsubscribe in one click.

Primary source

## Linear

This briefing is based on the original reporting or technical write-up.

[Read the complete source](https://x.com/linear/status/2130802499007488290)

Share this story

[](https://twitter.com/intent/tweet?url=https%3A%2F%2Fnews.sulat.com%2F2026%2F12%2F10%2Flinear-workbench%2F&text=Linear%20launches%20the%20Workbench%2C%20a%20cloud%20IDE%20for%20coding%20agents "Share on X") [](https://www.facebook.com/sharer/sharer.php?u=https%3A%2F%2Fnews.sulat.com%2F2026%2F12%2F10%2Flinear-workbench%2F "Share on Facebook") [](https://www.linkedin.com/sharing/share-offsite/?url=https%3A%2F%2Fnews.sulat.com%2F2026%2F12%2F10%2Flinear-workbench%2F "Share on LinkedIn") [?subject=Linear%20launches%20the%20Workbench%2C%20a%20cloud%20IDE%20for%20coding%20agentsbody=https%3A%2F%2Fnews.sulat.com%2F2026%2F12%2F10%2Flinear-workbench%2F](mailto:?subject=Linear%20launches%20the%20Workbench%2C%20a%20cloud%20IDE%20for%20coding%20agents&body=https%3A%2F%2Fnews.sulat.com%2F2026%2F12%2F10%2Flinear-workbench%2F)

## More / Agent Engineering

[Explore the topic →](https://news.sulat.com/category/agents/agent-engineering/)

[3D teal glass Devin logo ringed by floating cards, one glowing with a checkmark and pull-request branch icon](https://news.sulat.com/2026/12/10/devin-updates/)

[Agent Engineering](https://news.sulat.com/category/agents/agent-engineering/) / Devin Developers

## [Devin adds auto-remediation, automation templates and a plugin upload API](https://news.sulat.com/2026/12/10/devin-updates/)

Devin Developers posted eight updates on 9 December. Threat scans can now start their own fixes, automations come with templates, and plugins can…

10 Dec 2026 · 8 min read [Read story ↗](https://news.sulat.com/2026/12/10/devin-updates/)

[The Convex swirl logo on a glossy 3D disc, joined by red lines to chat, receipt and search icons](https://news.sulat.com/2026/12/10/convex/)

[Agent Engineering](https://news.sulat.com/category/agents/agent-engineering/) / Convex

## [Convex in real apps, built with Codex](https://news.sulat.com/2026/12/10/convex/)

Convex 1.51.2 now writes agent instructions into every project. I had Codex build a chat app, an expenses workflow and a recipe search…

10 Dec 2026 · 11 min read [Read story ↗](https://news.sulat.com/2026/12/10/convex/)

[3D Amp app icon and Google G logo joined by a glowing blue ribbon through a glass key card, for Amp Google AI Ultra sign-in](https://news.sulat.com/2026/12/10/amp-google-ai-ultra/)

[Agent Engineering](https://news.sulat.com/category/agents/agent-engineering/) / Google AI Studio

## [Amp adds Google AI Ultra sign-in](https://news.sulat.com/2026/12/10/amp-google-ai-ultra/)

Amp now accepts a Google AI Ultra sign-in, so Gemini requests run on your plan. Here is how to connect it, who can,…

10 Dec 2026 · 10 min read [Read story ↗](https://news.sulat.com/2026/12/10/amp-google-ai-ultra/)

[Glossy 3D OpenAI logo beside a silver car shape with teal airflow streamlines sweeping over its roof](https://news.sulat.com/2026/12/10/openai-mazda-astra/)

[Agent Engineering](https://news.sulat.com/category/agents/agent-engineering/) / OpenAI

## [OpenAI and Mazda put Astra to work on car design](https://news.sulat.com/2026/12/10/openai-mazda-astra/)

OpenAI and Mazda used Astra in Codex to design a crash can and cut car drag. I rebuilt the drag work as a…

10 Dec 2026 · 17 min read [Read story ↗](https://news.sulat.com/2026/12/10/openai-mazda-astra/)

[← Previous dispatch **Devin adds auto-remediation, automation templates and a plugin upload API**](https://news.sulat.com/2026/12/10/devin-updates/)

Sulat .

Writing down what matters in AI and technology—the signal and the longer view.

\+ Subscribe