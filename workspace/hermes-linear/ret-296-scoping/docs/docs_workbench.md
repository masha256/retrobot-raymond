> For agents: connect to the Linear MCP server at https://mcp.linear.app/mcp to read and change issues, projects, and documents. Setup guide: https://linear.app/docs/mcp.md. Index of all docs: https://linear.app/llms.txt.

# Workbench

## Overview

![workbench in orthographic view](https://webassets.linear.app/images/ornj730p/production/d99ec59b978f8c7d929ef3942bd942d48119dbdd-1059x575.png?q=95&auto=format&dpr=2)

Workbench is your place to start, track, and review work you do with agents in Linear. You can ask an agent to prepare for a project check-in or have a coding agent investigate a bug. While the agent works, you can move on. Come back to the same conversation to review the result, answer a question, or ask for a follow-up.

> [!NOTE]
> Workbench is available as an opt-in beta.

## Turn on Workbench

Turning on Workbench only changes your own preferences.

If you opted in from the launch screen, Workbench is already on. Select **Workbench** in the navigation to return to it.

If you skipped the launch screen and the beta is available to you:

1. Open the workspace menu and select **Preferences**
2. Select **Workbench**, then turn on **Enable Workbench**

![Workbench preferences with Enable Workbench turned on](https://webassets.linear.app/images/ornj730p/production/86aea2b3ce0febe21becef711fd9490142d45a24-2168x1422.png?q=95&auto=format&dpr=2)

To make Workbench your default **Home**, go to **Preferences → General → Default home view** and choose **Workbench**.

## Use Chat or Code

Whether you’re deciding what to tackle next or ready to turn an issue into a pull request, start in **Workbench → New chat…** and choose **Chat** or **Code**.

* **Chat.** Attach a project and ask what’s blocking a decision. Or add several related issues and ask which to tackle first.
* **Code.** Ask a coding agent to investigate a bug or implement a change and open a draft pull request. Review the diff and any test results alongside the conversation.

## Start your first chat

1. In **Workbench → New chat…**, choose **Chat**
2. Select **+ → Context**, then use **Search context…** to find and select an issue or project
3. Tell the agent what you want it to do, then send your message

To prepare for a check-in, attach one of your projects and ask the agent to prioritize the decisions your team needs to make. In the example below, we’re preparing for a launch check-in for a project called **Incident timeline**:

> The Incident timeline launch check-in starts in five minutes. Which decision should we discuss first, and what does it unblock?,  
,,  
,Give me a three-item numbered agenda in priority order. For each item, name the decision, explain what’s blocking it if anything, and put the issue link on its own line. No tables or team names. Don’t make any changes.

![Workbench chat composer with the Incident timeline project attached and a prompt asking for a prioritized launch check-in agenda.](https://webassets.linear.app/images/ornj730p/production/0fc414b95e813f1729cbc23e18636cdb1704bf5d-1828x928.png?q=95&auto=format&dpr=2)

## Return to your chat

Keep working on other tasks while the agent runs. You don’t need to keep the chat open or monitor its progress. Depending on your [notification settings](https://linear.app/docs/notifications), Linear can notify you when the chat needs your attention.

To come back later, open the chat’s **…** menu in **Workbench** and select **Snooze**.

When you’re ready, press **O**, then **B** to search for the chat and reopen it to review the results or answer a question.

![A Workbench chat shows Linear Agent confirming that a Linear Review finding still applies: the help page has no way to contact support.](https://webassets.linear.app/images/ornj730p/production/e62991adaf1a8857e55288b26dc2a9a2f8e0be4a-2048x1312.webp?q=95&auto=format&dpr=2)

If a chat shows **Needs input**, open it to see what the agent is waiting for. Answer its question or review the action it’s asking you to approve.

When the agent finishes, read its response and open any linked results without needing to switch context. 

![Workbench response with a prioritized Incident timeline launch agenda and links to the relevant issues.](https://webassets.linear.app/images/ornj730p/production/0fa3fe2abf1de749a9dbcb521eb6dde2ea2e1f6d-2330x1972.png?q=95&auto=format&dpr=2)

## Work on several issues at once

Use one chat to compare related issues or plan work across them. For unrelated work, start a new chat for each piece so you can follow its progress independently. 

1. In Workbench, press **B** or click **+** in the sidebar header
2. Select **Chat** or **Code** depending on your task
3. Type `@` followed by an issue ID or title, then select the matching issue. Repeat for each issue you want to include.
4. To reopen a chat or coding session, press **O**, then **B** to search by title and select the result. You can also search using **Find chat** (the magnifying glass) in the Workbench sidebar.

## Code in Workbench

Go from a Linear issue to a draft pull request in one conversation. Run a coding agent in the cloud or on your computer to investigate a bug or make a change. When it’s ready, review the diff and test results next to the conversation that started the work.

### Set up a coding chat

In **Workbench → New chat…**, select **Code** and open the **…** menu beside it. Under **Cloud**, use **Linear code** for cloud coding. Under **Devices**, select **Add device…** to start connecting a computer for local coding.

![The menu next to Code in the Workbench composer shows cloud coding agents and the Add device option.](https://webassets.linear.app/images/ornj730p/production/5ecc2e1d6ff156ccdb18786c6697f83d7beca34c-2166x1488.png?q=95&auto=format&dpr=2)

### Select or create a cloud coding environment

A cloud coding environment tells Linear which repository to use and how to set it up.

1. In **Workbench → New chat…**, select **Code**
2. Open the environment picker below the message field. It shows **No environment** when none is selected.
3. Select an existing environment, or choose **New environment…** to pick the GitHub repository you want to set up
4. For a new environment, review the settings beside the setup chat. Adjust the agent, model, or tools as needed, then select **Save changes**.
5. Return to the coding composer, open the environment picker, and select the new environment before sending your request

For details on preparation scripts, environment variables, and development servers, see the [Linear cloud coding agent](https://linear.app/docs/linear-cloud-coding-agent).

![Workbench Code composer with the No environment menu open and the option to create a new environment.](https://webassets.linear.app/images/ornj730p/production/b21b7fb15d5251c75f56407f6d8bdeaee9c5f8df-1726x1028.png?q=95&auto=format&dpr=2)

#### Choose a cloud coding model

In the **Code** composer, open the model picker next to the environment picker. Leave **Default** selected to use the model shown next to it. To choose a different model, use **Search models…** or open a provider submenu and select an available model.

When a coding chat links to a pull request, open it to review the diff alongside the agent’s summary of what changed and which tests passed.

![A Workbench coding chat shows a draft pull request link and 10 passing tests beside the pull request diff.](https://webassets.linear.app/images/ornj730p/production/bcb04740e6ac47efc003f3ce5b4f16ecaf8474eb-1565x1005.png?q=95&auto=format&dpr=2)

### Set up a local coding agent

Run Codex or Claude Code on your computer with your existing subscription. Open the Linear desktop app on the computer where you want the agent to run. Connect that computer to Linear, then sign in to your coding agent.

1. In Workbench, open the **…** menu next to the Workbench heading and select **Local agent settings**
2. In **Set up local agents**, follow the prompts under **This device** to connect the computer to your workspace
3. Select **Sign in** for the coding agent you want to use and follow its instructions
4. If you see **Next**, select it, then select **Add folder** to choose where you keep your code. A parent folder can cover multiple repositories. Select **Done** when you’re finished.

If you see **Done** instead of **Next**, select it to finish.

To start a local coding chat, open **Workbench → New chat… → Code**. Choose **Local**, then open the arrow beside it to select your device. Choose the repository and coding agent, then send your request.

#### Manage local agents on your device

In the Linear desktop app, open **Workbench → … → Local agent settings**. You can also find **Local agents** under **Code** in settings.

![Enabled agents settings with Claude Code turned on and sign-in buttons for other local agents.](https://webassets.linear.app/images/ornj730p/production/afe7e5cae20bb156445c1ee34c74add530929949-1838x1138.png?q=95&auto=format&dpr=2)

* If your device is connected to another workspace, select **Connect** under **Connect this workspace** to use it in the current workspace too
* Under **Enabled agents**, select **Sign in** next to the agent you want to use and follow its instructions
* If you’re already signed in, use the toggle next to the agent to turn it on or off on that device

### Add context to a coding chat

Select **+** in the composer to give the agent more to work with:

* **File** attaches a file, such as a screenshot that shows the behavior you want to change
* **Context** adds relevant work from Linear. Use **Search context…** to find and select an issue, project, or team.
* **MCP connectors** opens options for working with connected tools

To connect a tool from the composer, select **+ → MCP connectors → Add connector**. Search for the tool you want to connect, or select **Custom URL…** to enter an MCP server URL.

For more on connecting tools, see [MCP connectors](https://linear.app/docs/connect-mcp-servers).

## Menus and settings

### Manage a chat

Open the menu for the chat you want to manage in the Workbench sidebar.

![Menu for an individual chat in the Workbench sidebar, with options to pin, snooze, mark as done, and archive the chat.](https://webassets.linear.app/images/ornj730p/production/10c44f83a5659927ac6e23fc8fda3edeb6a9a893-1132x1182.png?q=95&auto=format&dpr=2)

* **Pin** keeps a chat easy to find when you return to it often
* **Snooze** sets a chat aside while you wait. Choose **Until attention is needed** to bring it back when there’s something for you to act on.
* **Wake** brings a snoozed chat back early when you’re ready to follow up
* **Mark as done** removes a chat from your active work once you’ve reviewed the result and have nothing left to do
* **Mark as unread** flags a chat you’ve opened so you can come back to it later
* **Rename…** gives a chat a title that’s easier to recognize in Workbench
* **Move to project** moves the chat to a different project. Search for and select a project, or choose **No project** to remove the chat from its current project.
* **Copy** gives you two options. Choose **Chat URL** to copy a link to the chat, or **Markdown** to copy the conversation as formatted text.
* **Open in new tab** opens the chat in a separate tab so you can keep your current view open
* **Hide agent steps** shows less detail about the agent’s work so you can focus on the conversation
* **Archive** moves a chat to the archive. To find it later, select **Open archive** in Workbench.

### Workbench settings

Open the **…** menu next to the **Workbench** heading:

![Workbench heading menu showing Agent personalization, Local agent settings, and Open archive.](https://webassets.linear.app/images/ornj730p/production/23ee9ee8fba9bfd42ffe9908ba890fa7e1322da2-1345x1170.png?q=95&auto=format&dpr=2)

* **Agent personalization** lets you tell Linear Agent how you prefer it to work and respond
* **Local agent settings** lets you connect a computer and manage the coding agents you use on it
* **Open archive** lets you find chats you’ve archived

### Customize your Workbench view

Select the sliders icon at the top of Workbench to change how chats appear in the sidebar.

![Workbench view settings menu with options for grouping, ordering, auto-archiving, and display properties.](https://webassets.linear.app/images/ornj730p/production/cff21e5ffd17197706ded2cc8ce3c1528d76a10d-908x930.png?q=95&auto=format&dpr=2)

* **Grouping** puts related chats together. Choose **Project** to group chats by project.
* **Ordering** changes the order of chats in the sidebar
* **Collapse running work** makes more room in the sidebar
* **Show suggestions** shows or hides suggestions in the sidebar
* **Auto-archive after** sets how long a chat or coding session can stay idle before Workbench archives it. Change the delay from the sliders menu in Workbench or under **Preferences → General → Auto-archive idle Workbench items**. To find archived chats, open the **…** menu next to the Workbench heading and select **Open archive**.
* **Display properties** lets you choose which details appear in the list: **Local**, **Summary**, **Timestamp**, or **SLA**

## Make room for what matters

When you’re reviewing a pull request, keep the agent’s summary next to the diff so you can see what changed and why. Need a closer look? Expand the diff, then return to split view when you’re ready to ask a follow-up.

* **Resize the split view.** Drag the divider between the chat and the right pane left or right
* **Expand the right pane.** Press `.` or select **Expand** in the upper-right corner. Press `.` again or select **Minimize** to return to split view.
* **Expand Workbench.** Press `]` to give the current Workbench view the full window
* **Hide the chat list.** Press `[` to collapse the Workbench chat list. Press it again to show the list.
* **Make the navigation rail more compact.** Drag its right edge left to show icons without labels. Drag it right to restore the labels.

## Keyboard shortcuts

Use these shortcuts in Workbench on desktop.

Action | macOS | Windows and Linux
--- | --- | ---
Open the chat picker | `O` then `B` | `O` then `B`
Snooze the selected chat until it needs attention | `Shift+H` | `Shift+H`
Archive the selected chat | `⌘` + `Backspace` | `Ctrl` + `Delete`

## FAQ

<details>
<summary>Does turning on Workbench cost anything?</summary>
No. Turning on Workbench doesn’t use [AI credits](https://linear.app/docs/ai-credits), and **Chat** is included in your plan. Cloud coding uses credits for model usage and sandbox runtime. If you connect your own provider credentials for cloud coding, your provider bills you for model usage, and Linear AI credits still cover the sandbox.
</details>

<details>
<summary>Who can see my Workbench chats?</summary>
New chats you start in Workbench are private by default. Moving a private chat into a project or copying its link doesn’t give anyone else access.
</details>

<details>
<summary>If I start coding from a shared issue, who can see the chat and the pull request?</summary>
A new coding chat you start with **Build** is private, even when other people can see the issue. People with access to the issue may see the linked pull request’s title, repository, and status in Linear. That doesn’t give them access to the full pull request or diff. In GitHub, access depends on the repository’s permissions.
</details>

<details>
<summary>Should I run a coding agent in the cloud or on my computer?</summary>
With **cloud coding**, Linear’s coding agent runs in a cloud environment, even when your computer is off. By default, your workspace’s [AI credits](https://linear.app/docs/ai-credits) cover model usage and sandbox runtime.

With **local coding**, Codex or Claude Code runs on your connected computer using the subscription you already pay for, not Linear AI credits. If your computer goes to sleep, the work pauses.
</details>

<details>
<summary>Does local coding use Linear credits?</summary>
No. Local coding doesn’t use Linear AI credits. You can use your existing Codex or Claude Code subscription when the agent runs on your computer. Your provider’s limits and charges still apply. These subscriptions don’t apply to cloud coding.
</details>

<details>
<summary>Why can I see Code but can’t start a coding chat?</summary>
Seeing **Code** in Workbench doesn’t mean cloud coding is set up for your workspace. If you can’t start a cloud coding chat, ask a workspace admin to check whether Linear Code is enabled.
</details>

<details>
<summary>What happens if I reach my usage limit during a cloud coding session?</summary>
The agent can finish its current turn. Once credits are available again, you can send another message in the same chat.
</details>

<details>
<summary>Can I use my mobile to start or resume a local coding chat?</summary>
Yes. Once you’ve connected a computer to Linear, you can start a new local coding chat or pick up an existing one from the Linear mobile app. The coding agent runs on your connected computer, not on your phone.
</details>

<details>
<summary>What happens if my computer goes to sleep during a local coding chat?</summary>
Local coding pauses when your computer goes to sleep. When it wakes, the agent reconnects and resumes. Closing a laptop lid can put it to sleep even while the agent is working. To keep the work running while you’re away, leave the computer awake.
</details>