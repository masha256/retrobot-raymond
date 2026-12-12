> For agents: connect to the Linear MCP server at https://mcp.linear.app/mcp to read and change issues, projects, and documents. Setup guide: https://linear.app/docs/mcp.md. Index of all docs: https://linear.app/llms.txt.

# Linear cloud coding agent

![Linear's cloud coding agent isometric view](https://webassets.linear.app/images/ornj730p/production/8a76b1df14394ade7247c15a62d4bc2e69aedf46-2618x1092.png?q=95&auto=format&dpr=2)

## Overview

Linear Code is the cloud coding agent built into Linear. Start with a prompt or an issue, and Linear uses your workspace context and codebase to investigate, implement, and test changes in the same conversation. With a development server configured, you can run your application in a live preview and iterate with the agent before opening a pull request. Your repository’s existing permissions, checks, and review requirements still determine what ships.

**Use the cloud coding agent to:**

* Implement well-scoped features and fix bugs.
* Add tests, address review comments, rebase branches, or fix lint failures.
* Use [Automations](https://linear.app/docs/loops#investigate-and-delegate-bug-reports) to investigate incoming bugs in triage and delegate fixes automatically.

> [!NOTE]
> Linear cloud coding agent is available on all plans and requires [AI credits](https://linear.app/docs/ai-credits). Usage draws from your workspace’s shared credit balance. With your own provider connection, model usage is billed by your provider, while cloud environment runtime still uses Linear AI credits.
> 
> To review spending and manage spend limits, open _Settings → Usage & limits_. Learn more about [usage and spend limits](https://linear.app/docs/usage-and-limits).

## Setup

Linear Agent can walk you through setup. [Set up cloud coding with Linear Agent](https://linear.app/agent?skill=linear-code-setup), or follow the manual steps below.

---

To set up cloud coding manually, a workspace owner or admin can enable cloud coding from [_Settings → Linear Code_](https://linear.app/settings/ai/coding-sessions). Select _Enabled_, or use _Enabled for teams…_ where available to restrict access to selected teams.

![Enable Linear cloud coding agent](https://webassets.linear.app/images/ornj730p/production/3f5ff01081a59fee3dd8aca1eb2fa70ffd4ae772-1702x664.png?q=95&auto=format&dpr=2)

Your workspace’s GitHub integration must [grant Linear code access ](https://linear.app/docs/reviews#organization-setup)to the repositories you want to use. Members should connect their personal GitHub account in [Connected accounts](https://linear.app/settings/account/connections). Repository access determines which code each member can work with. Pushing changes or opening pull requests requires write access.

> [!NOTE]
> If your GitHub organization or services accessed by the agent use IP allow lists, allow the cloud coding agent IPs listed under GitHub Enterprise Cloud in the [GitHub integration documentation](https://linear.app/docs/github).

Once enabled, any workspace member with a GitHub account linked in [Connected Accounts](https://linear.app/settings/account/connections) can delegate coding work to Linear.

As a note, coding uses your workspace’s AI credits. See [Pricing](https://linear.app/docs/linear-cloud-coding-agent#pricing) below for model and cloud runtime charges.

### Manage coding models

Under _Models_ in [Linear Code settings](https://linear.app/settings/ai/coding-sessions), workspace owners and admins can set a default model, manage which models the team can use, and choose where cloud coding runs.

#### Set a default model

Choose a _Default model_ for your workspace. Linear uses it when someone starts coding, unless they select another model your workspace allows.

#### Manage model access

Open the menu next to a provider to choose which of its models your team can use. Turn on _Enable future models_ to make new models from that provider available to your team automatically. Leave it off to review new models before manually enabling them. This setting doesn’t change your default model or turn previously disabled models back on.

#### Choose where cloud coding runs

Use _Region_ to control where Linear runs models and coding sandboxes. Choose _Any_ to let Linear select a region, or restrict both to your workspace’s region. EU workspaces are restricted to _EU only_. Restricting the region may affect which models are available and may incur additional costs.

![Linear cloud coding agent model selection](https://webassets.linear.app/images/ornj730p/production/4f7223fb948d4f79a2370db2be87095dcdd7ee63-1564x1036.png?q=95&auto=format&dpr=2)

## Start coding with Linear

Start with an issue or a conversation. On an issue, select _Build_ or delegate it to Linear to use the context already there. To start a conversation instead, open _Agents_ in the sidebar and ask Linear to investigate a problem or make a change.

![Build from your Linear issue directly](https://webassets.linear.app/images/ornj730p/production/3fb172058e5604ed570d28be43a71e0a6fb32896-1055x1246.png?q=95&auto=format&dpr=2)

Say a form’s _Save_ button stays disabled after you edit a field: ask Linear to find out why, then ask it to fix the bug and add a regression test. Review the live diff and, with a development server configured, try the fix in _Preview_. Ask for adjustments or have Linear open a pull request from the same conversation.

### Write effective requests

The coding agent starts with your request, or maybe the issue you delegate. The more clearly that request defines the desired outcome, scope, and constraints, the less time Linear spends exploring the codebase or inferring requirements.

**Too ambiguous**

> Search is broken.

> Improve the search experience.

> Users can't find archived projects through search.,  
,This should respect the ,_Include archived_, toggle.

---

**Well-scoped**

> Issue search excludes issues from archived projects, even when Include archived is enabled.,  
,,  
,Update ,`issueSearch.ts`, so issue search respects the existing ,`includeArchivedProjects`, flag. When enabled, issue search should include issues from archived projects that match the search query. When disabled, existing behavior should remain unchanged.,  
,,  
,Reuse the existing ,`includeArchivedProjects`, filtering behavior used elsewhere in search rather than implementing archived project filtering independently.,  
,,  
,Do not modify search ranking, pagination, or project search behavior.

---

The well-scoped example above points Linear toward the relevant code, existing patterns, and expected behavior while defining what should not change. [Code Intelligence](https://linear.app/docs/code-intelligence) can also be a useful tool to help iterate on issue descriptions for optimization prior to delegation. 

Information that reduces ambiguity or codebase exploration helps Linear reach an implementation faster and use [AI credits](https://linear.app/docs/ai-credits) more efficiently. 

### Follow progress and iterate

Linear Agent can read and edit files, install dependencies, run tests, commit changes, push branches, and open pull requests.

Follow progress in the conversation and add context or redirect the approach as needed. Open the live diff alongside the conversation to inspect changes before a pull request exists. You can also open a terminal to work in the same cloud environment.

For applications that can run in the environment, the agent can use browser automation to verify changes and capture screenshots or recordings. Ask it to check a particular workflow or provide visual evidence of the result.

### Try changes with a live preview

For native cloud coding, configure a development server to run your application alongside the coding conversation. Try the implementation, describe what needs adjusting, and iterate with the agent before merging, without checking out its branch locally.

#### Configure a development server

In the coding environment’s development server settings, enter the command that starts your application, its working directory relative to the repository root, and the port serving the page you want to preview.

The command must keep running in the foreground. If the application calls APIs or other services on separate ports, add those to the exposed ports. Only the preview port and additional ports you explicitly expose are accessible through the preview.

You can also configure request headers when your development application requires them.

#### Open and use the preview

Open _Preview_ from the conversation header. Linear starts the configured development server and loads the application alongside the conversation.

Try the changed behavior and give the agent feedback in the same conversation. The agent can start, stop, restart, and check the configured server. Use the development server logs to investigate startup problems.

Previews run against the services, credentials, and data configured in your cloud environment. Use development data and appropriately scoped credentials.

Keeping a preview or terminal active keeps the cloud environment running and contributes to runtime usage.

### Review code changes

Ask the agent to open a pull request when the implementation is ready. Continue in [_Reviews_](https://linear.app/reviews) to inspect the diff, check CI results, and follow review discussions.

When the agent provides screenshots or recordings, use them alongside the code to understand and verify the change.

You can continue asking the agent to address review comments, add tests, rebase the branch, or fix lint and check failures. Existing repository permissions, required reviews, and branch protections continue to apply.

![Inspect Linear Agent's code change in your Reviews tab](https://webassets.linear.app/images/ornj730p/production/f95d33c6f3b7a1d0ffac9f64c9d89c167d674b78-2140x1488.png?q=95&auto=format&dpr=2)

### Guidance and skills

In the issue or conversation, tell Linear what you want to change and what it needs to preserve. Linear uses that context alongside your workspace guidance and the instructions in your repository.

Use `AGENTS.md` for conventions that apply across changes, such as how to build and test the project or which files are generated. Put it at the root for repository-wide instructions, or in a directory for guidance specific to that part of the codebase.

For a workflow the agent will repeat, like adding a migration, create a skill. Put its `SKILL.md` file in a folder under `.agents/skills` or `.claude/skills`. Linear can use relevant skills as it works, or you can choose one from the `/` menu in the conversation.

### Configure coding environments

Coding environments provide the repository-specific tools, dependencies, configuration, and resources Linear’s native cloud agent needs to build and test your code. 

> [!NOTE]
> An environment contains one primary repository, and a repository can belong to only one active environment. Archived environments cannot be used to start new coding work.

You can ask Linear to set up a coding environment for you or configure it manually using the steps below. To have Linear handle setup, copy the prompt below, replace `owner/repo-name` with your GitHub repository’s owner and name, and send it to Linear.

```md
@Linear Set up a coding environment for the GitHub repository owner/repo-name.
```

To create or manage a coding environment manually, go to [_Workspace settings → Linear Code → Environments_](https://linear.app/settings/ai/coding-sessions). To create one, select _New environment_ and choose your GitHub repository.

![Add new and edit your existing Linear coding environments](https://webassets.linear.app/images/ornj730p/production/094d1f81f4fd8cd0ada1761d64d779b86f2e70b9-1554x976.png?q=95&auto=format&dpr=2)

Creating an environment requires repository write access. Its owners can manage configuration and ownership, while workspace owners and admins can manage any environment.

#### Runtimes and tools

Choose the runtime versions and supporting services your project needs. Supported tools include Node.js, Bun, Deno, Python, Ruby, Go, Rust, Java, .NET, PHP, PostgreSQL, Redis, MongoDB, and ClickHouse.

Provide dependency installation, build, and test instructions so the agent can prepare and verify changes using your repository’s existing tools and configuration.

#### Environment variables and secrets

Use environment variables for runtime configuration. Ordinary variable names and values are visible to the agent.

To import variables, select _Import from .env_, paste the file contents, and review the imported values before saving.

Coding environments can securely store credentials for private registries and authenticated services outside your repository. This gives agents access to the private dependencies and services they need to build and test your code.

When creating a new environment variable for your environment, check the _Secret_ checkbox to denote this state:

![Environment secrets](https://webassets.linear.app/images/ornj730p/production/b042a8af867c561822c645359190a128032bc7a3-1500x566.png?q=95&auto=format&dpr=2)

Environment secrets are not visible to the coding agent by default, but are visible to anyone who can run a session in that environment. Treat them as development-time secrets, like a local .env file, not as values hidden from your team.

> [!NOTE]
> Variables marked _Secret_ are available only during sandbox preparation, not while the coding agent is running. If the agent needs a variable to run a command, save it without marking it secret. Note that this exposes its value to the agent, so only provide credentials you are comfortable sharing with it.

#### Preparation scripts and files

Use a _Prepare script_ for setup commands that should run when Linear prepares the environment.

Add configuration files, such as `.npmrc`, through _Files_. These paths are relative to the environment’s home directory, not the repository root.

#### Sandbox size

Choose the CPU and memory available to the environment. Larger sizes provide more resources and have higher runtime costs.

Save configuration changes, then use _Refresh environment_ to prepare an updated snapshot for future coding work. Changes to the environment configuration do not update an already-running sandbox in place.

For runtime cost, see [Pricing](https://linear.app/docs/linear-cloud-coding-agent#pricing) below.

#### Custom guidance

Use _Custom guidance_ to tell Linear how to work in this repository. For example, point it to a shared test command, explain which files are generated, or describe conventions it should follow. Put requirements for a specific change in the issue or conversation instead.

![Custom guidance for the agent to follow in each coding environment](https://webassets.linear.app/images/ornj730p/production/04a5afc70547c3e7ea243b961fe1b7f36b72da38-1596x962.png?q=95&auto=format&dpr=2)

### Agent automations

Once you’ve enabled Linear cloud coding agent, you can use Automations to delegate work automatically.

[Automations](https://linear.app/docs/loops) let you run agent behaviors, including coding work, each time an issue arrives in Triage. Optionally, filter to run only when an issue meets specific criteria, like a label, creator, or other filterable property.

Internally, our favorite way to use these automations has been to have Linear take the first pass at issues coming into Triage. Each time [Triage Intelligence](https://linear.app/docs/triage-intelligence) identifies a new issue in triage as a bug, this automation runs to investigate and draft a PR if called for. You can set up automations of your own in _Team settings → Triage → Triage automations → Automations_.

![Triage automations lets you kick-off Linear Agent's implementation automatically](https://webassets.linear.app/images/ornj730p/production/0b9bc1b157109715d3638d94da379768b48d17dc-2210x988.png?q=95&auto=format&dpr=2)

## Bring your own key (BYOK)

Coding sessions use Linear credits for model usage by default. To bill model usage to your own provider account instead, connect a provider API key, often called _bring your own key (BYOK)_, or an eligible Anthropic organization.

Your team can continue delegating work, following progress, and reviewing code in Linear as usual.

An admin configures the connection once for everyone in the workspace. Members don't need to enter their own API keys or sign in to the provider, and repository access and review requirements stay the same.

> [!NOTE]
> BYOK is available on Free, Basic, Business, and Enterprise plans. Legacy plans aren't supported.
> 
> Your provider bills you directly for model usage. Linear still bills for the cloud environment where the agent runs your code, so your workspace needs [AI credits](https://linear.app/docs/ai-credits) to run coding sessions even when using your own API key. 
> 
> See [sandbox runtime pricing](https://linear.app/docs/ai-credits) for rates by sandbox size.

### Set up your workspace

A workspace owner or admin with proper permissions can configure inference from [_Settings > Linear Code_](https://linear.app/settings/ai/coding-sessions). Find the _Inference_ section below _Agent configuration_.

The _Anthropic_ and _OpenAI_ rows control the connections for Codex and Claude Code, respectively. Configure either or both, or leave a row set to _Linear credits_ to have Linear handle model billing. Note that each connection is shared across the workspace.

#### Anthropic

Use your Claude organization or a cloud provider to bill Claude model usage to your own account instead of using Linear AI credits.

**Link your Claude organization**

Linking is available on all Linear plans that include the cloud coding agent and applies to your whole workspace. A Linear owner or admin can configure the organization for workspace usage.

Your Claude organization must be billed directly by Anthropic, not through AWS, Google Cloud, or Azure. The person approving the link needs the _Owner_, _Admin_, or _Billing_ role in that organization.

1. In the _Anthropic_ row under _Inference_, select _Anthropic organization_, then _Continue_.
2. Sign in to Claude and choose the organization you want to link.
3. Review and approve Linear’s permission to bill your organization for Claude API usage. You’ll return to Linear once the link is complete.

Model usage for Claude Code coding sessions, including sessions started by automations, is billed to your linked Claude organization. Automation usage and sandbox runtime still use Linear [AI credits](https://linear.app/docs/ai-credits), so your workspace will need an AI credit balance.

A Claude organization administrator can manage Linear’s spend limit or unlink Linear from [Connected platforms](https://platform.claude.com/connected-platforms) in Claude Console. There’s no automatic fallback to Linear credits: if Linear’s spend limit is reached, coding work stops until an administrator raises it.

**Use Amazon Bedrock or another provider**

Select _Cloud provider_, then choose _Amazon Bedrock_ in the _Provider_ dropdown and enter your _AWS region_ and _API key_.

For another service, choose _Custom endpoint_ and enter its _Endpoint URL_ and _API key_. The endpoint must support the Anthropic Messages API.

#### OpenAI

Use an OpenAI API key to bill model usage to your OpenAI account.

In the _OpenAI_ row, select _OpenAI API key_ to open _Add OpenAI API key_. Choose _OpenAI_ in the _Provider_ dropdown, enter your _API key_, then select _Save_.

To use another service instead of OpenAI, choose _Custom endpoint_ in the same dialog. Enter the service's _Endpoint URL_ and _API key_. The endpoint must support the OpenAI Responses API.

For API-key connections, select _Save_ to validate and save your credentials. You can also select _Test connection_ first.

![Connect your Anthropic organization or OpenAI API key](https://webassets.linear.app/images/ornj730p/production/35c2b3d9db77cf5bde48fc3b6c82c3b477bef169-1814x864.png?q=95&auto=format&dpr=2)

### Use and manage your connection

Once setup is complete, your team can continue delegating work to Linear as usual. New coding sessions use the connection configured for their agent, including sessions started through an automation. No additional setup is needed for individual members.

Admins can return to the same settings to manage their provider connection or switch back to _Linear credits_.

These changes apply to new sessions. Existing sessions continue using their original provider, so keep that provider connection valid to resume work.

## Pricing

Cloud coding agent usage includes model tokens and sandbox runtime, which are charged separately. With BYOK, your provider bills model usage directly. If you link a [Claude organization](https://linear.app/docs/linear-cloud-coding-agent#set-up-your-workspace), Claude Code model usage is billed to that organization. Sandbox runtime still uses Linear AI credits with either option.

Sandbox runtime is billed in 5-minute increments. See [AI credits](https://linear.app/docs/ai-credits#sandbox-runtime-pricing) for sandbox runtime pricing and how to review your usage.