> For agents: connect to the Linear MCP server at https://mcp.linear.app/mcp to read and change issues, projects, and documents. Setup guide: https://linear.app/docs/mcp.md. Index of all docs: https://linear.app/llms.txt.

# Documents

## Overview

Use documents to plan work, record progress, and take notes. Draft privately or collaborate with teammates, and keep documents alongside the work they inform.

## Create and find documents

To start a private document, open _Documents_ in the sidebar and create one from _My documents_. Documents others share with you appear in _Shared with me_.

You can also create a document alongside your work. Select `+` on the _Overview_ tab of a project or initiative, or on a team’s home page. In an issue, choose _Create document_ from the overflow menu. Once created, project and initiative documents appear on the _Overview_ tab. Team documents appear in the _Documents_ tab on the team’s home page. 

Create workspace documents for company-wide information, such as policies and onboarding guides. Find and organise them alongside useful links in your [workspace home](https://linear.app/docs/workspaces#workspace-home). 

## Importing documents 

![Import with Agent](https://webassets.linear.app/images/ornj730p/production/c804cd2d30c6e5282359f98bd8d6456b5ddfafa2-1444x816.png?q=95&auto=format&dpr=2)

Use Linear Agent to bring existing documents into Linear. From workspace home, select _Import with Agent_. In the chat that opens, tell the agent where your documents are, which ones you want to import, and where to put them. If prompted, connect your source account using an [MCP connector](https://linear.app/docs/connect-mcp-servers#available-mcp-connectors). See the import FAQs below for steps by source.

## Nested documents

Use nested documents to keep related content together, such as a project brief and its research notes. Select **Add page** beside the title to create a nested document, or use `/Page` in the editor. They appear below the title and you can nest documents up to five levels deep, including the top level.

To move an existing document under another, choose **Set parent document…** from its menu. To move it back to the top level, choose **Remove from parent document**.

## Sharing documents

A personal document starts out private. Open _Share_ in the top-right corner to invite someone directly or move the document to a project or team.

To add people individually, select _Share_ and enter their name. You can share with workspace members and guests. Sharing with someone gives edit access by default, however you can change this if necessary. 

To move a personal document, open _Share_, select _Private_, then search for and choose the project or team. Moving it can make it visible to people you haven’t added, including guests who have access to that project or team. When you move a document to a public team or project, edit access is granted to everyone in the workspace by default. You can change that access level if needed. On documents that they do not own, guests will not be able to make them public or manage the sharing on them.

![Sharing a document](https://webassets.linear.app/images/ornj730p/production/9537063580f5b3042e587c592b4a29f01d453f36-1600x1067.png?q=95&auto=format&dpr=2)

To make the document private again, open _Share_ and move it back to _My documents_. This removes access for people you invited directly and anyone who had access through the project or team.

New pages in a document inherit the parent document’s owner and sharing settings regardless of who created the document. Moving it to a different location can change who has access.

## Working with documents 

Type `/` in the document to see what you can add. Try `/page` to add a page within your document, `/collapsible section` to tuck away extra detail, or `/Date` to add a date. Changes save automatically, and teammates can see edits as they happen.

To add a table, type `/table`. To extend it, select _Add row_ at the bottom or _Add column_ on the right. To insert a row or column in the middle, open the menu for a nearby row or column and choose where to insert it. See the [Editor guide](https://linear.app/docs/editor) for more formatting options.

To ask Linear Agent to edit the document, press `⌘/Ctrl + J` and describe the change, or select text and choose _Add to chat._ When the document and chat are open side by side, blue lines mark the changes the agent made.

Open the document’s display options to find version history. From there, you can review or restore an earlier version, including versions saved when Linear Agent or an automation made a change. To see who wrote each part of the document, turn on _Show author names_ in display options or search for it in the command menu (`⌘ + K`).

To reference another document, type `@` and part of its name, then select it from the results. You can do this in documents, issue descriptions, comments, and agent guidance.

## Document templates

You can create document templates to write documents faster, and guide creators to share information effectively. These templates can be selected when creating a new document inside a project or issue.  
  
Create document templates from workspace settings or from a team’s settings. Once you’ve created the document template, press **save** to make the template available for your team and workspace members.  
  
To edit, duplicate or delete a template, go to the same page where you created the templates and then hover over the template name in order to show contextual controls. Click on the overflow menu and take the desired action.

## Subscribe to updates

Select the bell icon in the top-right corner of a document to subscribe yourself or a teammate. When you create a document, you’re subscribed automatically. Subscribers are notified about comments, replies, and significant changes to the document.

![Subscribe members to document](https://webassets.linear.app/images/ornj730p/production/c7378992d628c0b31a809268c31dfcd0b5b66da6-734x156.png?q=95&auto=format&dpr=2)

## Document comments

Select text and press the comment button, or use `Cmd` `Opt` `M` to leave an inline comment. Subscribed or mentioned members will receive notifications about comments and replies.

Reply to comments, or resolve them by clicking the check icon.

To view resolved comments, click “Show resolved comments” in the top-right corner of the document.

![Show resolved comments](https://webassets.linear.app/images/ornj730p/production/c39d9970861600b283695ab27eac139503d266f4-480x176.png?q=95&auto=format&dpr=2)

## Reference documents

Reference documents in issue descriptions, comments, agent guidance fields and even in other documents by typing `@` followed by part of the document’s name and selecting it from the results. 

If you mention a document in an agent guidance field, the agent can reference the instructions in that document before performing another action.

## Link to headers

To copy a URL to a specific header, click on the three dot menu on the left hand side and select the _Copy link_ prompt. Sharing this URL with a colleague in your workspace will direct them to this specific section.

![Copy link to header](https://webassets.linear.app/images/ornj730p/production/999bf50ac7fd54323f8309b265cd0798895d3b4e-998x594.png?q=95&auto=format&dpr=2)



## Importing FAQ

<details>
<summary>How do I import from Notion?</summary>
1. Importing from Notion requires the Notion MCP connector. Where you put the copies in Linear determines who can see them. Choose _My documents_ to review them privately first. Your original Notion pages and their sharing settings stay as they are.
2. In an Agent chat, ask to import from Notion. Name the pages or paste a link, and tell the agent where they should go.
3. If prompted, select _Connect and sign in to Notion_. The agent uses your existing connection when one is already set up.
4. Select Continue importing when prompted to bring over the next batch. The final report lists anything that didn’t come across.

If you don’t see the option to connect, ask a Linear workspace admin to check [Settings › Administration › MCP connectors](https://linear.app/settings/mcps). Guests can’t connect tools.

#### What changes when I import from Notion?

Notion databases, comments and covers don’t come across. Columns are stacked vertically. Uploaded images and files appear as links to the originals. Linear can keep up to five levels of pages, counting the main page as level one. Pages deeper than that move up to level five, and the final report tells you which ones moved.
</details>

<details>
<summary>How do I import from Confluence</summary>
To import from Confluence, ask Linear Agent to import your documents. If prompted, select _Connect_ on the Atlassian card in the chat and sign in. The destination you choose in Linear determines who can see the imported copies. Choose _My documents_ to review them privately first. Your original Confluence pages and their sharing settings stay as they are.

1. In an Agent chat, ask to import from Confluence. Name the pages or space, or paste a link, and tell the agent where they should go.
2. If prompted, select Connect on the Atlassian card and sign in. If you don’t see the pages you want in the list, name them in the chat.
3. Select Continue importing when prompted. If Atlassian rejects sign-in, ask an Atlassian organisation admin to add `https://linear.app/connect/mcp/callback` under Atlassian Administration › Connectors › Atlassian MCP server › Domains, then try again after a few minutes.

If you don’t see the option to connect, ask a Linear workspace admin to check [Settings › Administration › MCP connectors](https://linear.app/settings/mcps). Guests can’t connect tools.

Sections that sit side by side in Confluence are stacked vertically in Linear. Colours, labels and comments aren’t preserved, and images and attachments remain as links to the source. Linear can keep up to five levels of pages, counting the main page as level one. Pages deeper than that move up to level five, and the final report tells you which ones moved. Check the final report for anything that didn’t come across.
</details>

<details>
<summary>How do I import from Google Docs?</summary>
1. **Google Cloud:** open [Google's personal setup page](https://console.cloud.google.com/auth/overview/personal?apis=ws,wsmcp,tasksmcp&clientType=web&isAgent=true) with the Google account that owns the docs. Keep "Use this client for an AI-powered agent" ticked, add the redirect URI `https://linear.app/connect/mcp/callback`, create the client, and download the JSON. The secret only shows once.
2. **Linear (admin):** Settings › MCP connectors › **+**. Add `https://docsmcp.googleapis.com/mcp/v1` with **Custom OAuth** and the client ID and secret. Do the same for `https://drivemcp.googleapis.com/mcp/v1`.
3. **Connect:** Settings › Agent personalization › MCP connectors › **Connect** on both.
4. **Import:** paste a doc or folder link in an Agent chat and say where. You can import about 5 docs per reply. Google Docs tabs become pages under the imported document, and Drive folders become parent pages.

Where you put the copies in Linear determines who can see them. Choose _My documents_ to review them privately first. Your original Google Docs and their sharing settings stay as they are.

If you don’t see the option to connect, ask a Linear workspace admin to check [Settings › Administration › MCP connectors](https://linear.app/settings/mcps).  

Images, equations and comments don’t transfer, and Linear skips Sheets, Slides and PDFs in Drive folders. Check the import report for anything that didn’t come across. You can only import documents you own. For a shared document, choose _File → Make a copy_ in Google Docs if available, then import the copy you own.
</details>