> For agents: connect to the Linear MCP server at https://mcp.linear.app/mcp to read and change issues, projects, and documents. Setup guide: https://linear.app/docs/mcp.md. Index of all docs: https://linear.app/llms.txt.

# MCP connectors

![Datadog and Sentry MCP servers connected with Linear Agent to help analyze a bug report.](https://webassets.linear.app/images/ornj730p/production/6d2d932e315cb765849064516706e890592de509-705x930.png?q=95&auto=format&dpr=2)

## Overview

Linear Agent uses MCP connectors to access tools and data outside Linear.

This lets the agent bring external context into your workflows to investigate issues, plan projects, write specs, and draft updates grounded in your full context.

MCP connectors work across [Linear Agent chat](https://linear.app/docs/linear-agent#linear-agent-chat), [comments](https://linear.app/docs/comment-on-issues#post-a-comment), and [Automations (formerly Loops)](https://linear.app/docs/loops), and are enabled at the workspace level by admins. 

### Available MCP connectors

The following are examples, not a complete list. To browse connectors available to you, open **Settings → Agent personalization → MCP connectors** and select **+**.

* Amplitude
* Attio
* Better Stack
* Datadog
* GitHub
* Glean
* Granola
* HubSpot
* incident.io
* Intercom
* Jam
* Notion
* PostHog
* Sentry
* Slack
* Stripe

## Setup

A workspace owner or admin can enable or disable MCP connectors for the workspace, restrict usage to specific connectors, and manage or remove existing connectors.

Users inherit the workspace-level settings and can then choose which MCP connectors they’d like to use with Linear Agent.

### Workspace configuration

1. Open [**Settings → Administration → MCP connectors**](https://linear.app/settings/mcps)
2. Turn on **Enable connectors**
3. Under **Manage connectors**, choose **All connectors** or **Only connectors in directory**
4. To manage allowed connectors, use the **Connector directory**

Adding a connector to the workspace directory doesn’t connect users’ accounts. Each user must connect their account separately.

![Workspace MCP connector settings showing Enable connectors and Manage connectors set to Only connectors in directory](https://webassets.linear.app/images/ornj730p/production/3ab8ccb78ab82039ed88a1596bef59db53e01974-1856x1354.png?q=95&auto=format&dpr=2)

![Workspace Connector directory with the Search connectors picker open](https://webassets.linear.app/images/ornj730p/production/a7548eca4a766dd14ef1a505a39558582b1c087e-2224x1406.png?q=95&auto=format&dpr=2)
*Select available servers for the workspace including any custom servers using a URL*

### Connect your account

Connect your account to an available MCP connector:

1. Open [**Settings → Agent personalization → MCP connectors**](https://linear.app/settings/account/agents)
2. Under **MCP connectors**, select the **+** button
3. Search for a connector or select one from the list, then review its details. If a **Server** appears, select **Connect**.
4. Complete authentication with the provider
5. Return to Linear and confirm the server shows as connected

![MCP connector directory showing PostHog’s overview, use cases, and Connect button](https://webassets.linear.app/images/ornj730p/production/3702a8abadd02323ba56f73b4e92d92a63fb51c6-2090x1524.png?q=95&auto=format&dpr=2)

![Agent personalization settings showing MCP connectors, No connectors added, and the Add connector picker open](https://webassets.linear.app/images/ornj730p/production/72878c4a04353bbb74188ae1e5f1de5273e722b2-3452x2358.png?q=95&auto=format&dpr=2)

After connecting, select the connector in the directory to view its tools. Select **Show all** to expand the list.

![MCP connector directory showing GitHub connected, its available tools, and Show all](https://webassets.linear.app/images/ornj730p/production/a41ce963474675ea2119b4253af81b9fd2f0caf8-2070x1524.png?q=95&auto=format&dpr=2)

Once connected, ask [Linear Agent](https://linear.app/docs/linear-agent#linear-agent-chat) to use the service by name. The agent can retrieve information or perform actions supported by its MCP server.

![Prompt example for MCP server](https://webassets.linear.app/images/ornj730p/production/4580d98d798afe6b7449ea6d9d3357a9501a7614-1318x1694.png?q=95&auto=format&dpr=2)

### Custom MCP connectors

If your workspace restricts connectors, an admin must allow them first.

1. Open **Settings → Agent personalization → MCP connectors** and select **+**
2. Select **Add custom MCP…**
3. Enter the **Connector URL**. To add authentication headers, select **Advanced…**
4. Select **Add connector** and complete authentication if prompted

Custom MCP servers can use OAuth or authentication headers, depending on their configuration. Each user connects their own account.

![Add custom MCP connector dialog with a blank Connector URL field, Advanced options, Cancel, and Add connector buttons](https://webassets.linear.app/images/ornj730p/production/a8e53febbb2acacf586d301cd4aac8f061469ef9-1866x2088.png?q=95&auto=format&dpr=2)

### Connect Google Workspace

Connect Google Workspace to find files in Google Drive and summarize documents. To add these services as custom MCP connectors, set up a Google Cloud project in personal mode. The OAuth client works only with the Google Account you use to create it.

1. Follow Google’s [quick setup for personal use](https://developers.google.com/workspace/guides/configure-mcp-servers#quick-setup) and choose **Web application**
2. Under **Authorized JavaScript origins**, add `https://linear.app`
3. Under **Authorized redirect URIs**, add `https://linear.app/connect/mcp/callback`
4. Confirm **Use this client for an AI-powered agent** is selected, then create the client and copy its client ID and client secret

Follow the [custom connector steps above](https://linear.app/docs/connect-mcp-servers#custom-mcp-connectors). Enter the server URL for the service you want to connect, select **Custom OAuth**, and enter your client ID and client secret. Authorize with the same Google Account. Add one connector per service.

Service | Server URL
--- | ---
Google Drive | https://drivemcp.googleapis.com/mcp/v1
Google Docs | https://docsmcp.googleapis.com/mcp/v1
Google Sheets | https://sheetsmcp.googleapis.com/mcp/v1
Google Slides | https://slidesmcp.googleapis.com/mcp/v1
Google Calendar | https://calendarmcp.googleapis.com/mcp/v1
Google Chat | https://chatmcp.googleapis.com/mcp/v1
Google Tasks | https://tasksmcp.googleapis.com/mcp/v1

## Example prompts

> [Investigate this issue using Sentry and summarize the likely cause](https://linear.app/agent?prompt=Investigate%20this%20issue%20using%20Sentry%20and%20summarize%20the%20likely%20cause)

> [Check Datadog for recent errors related to this workflow](https://linear.app/agent?prompt=Check%20Datadog%20for%20recent%20errors%20related%20to%20this%20workflow)

> [Look up the latest notes about this customer in Intercom](https://linear.app/agent?prompt=Look%20up%20the%20latest%20notes%20about%20this%20customer%20in%20Intercom)

> [Search Notion for relevant documents and generate a guide ahead of launch](https://linear.app/agent?prompt=Search%20Notion%20for%20relevant%20documents%20and%20generate%20a%20guide%20ahead%20of%20launch)

> [Use GitHub to find the pull request that likely introduced this change](https://linear.app/agent?prompt=Use%20GitHub%20to%20find%20the%20pull%20request%20that%20likely%20introduced%20this%20change)

> [Find the project kickoff doc in Google Drive and summarize the decisions](https://linear.app/agent?prompt=Find%20the%20project%20kickoff%20doc%20in%20Google%20Drive%20and%20summarize%20the%20decisions)