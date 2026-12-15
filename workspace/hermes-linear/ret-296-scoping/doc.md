## Decomposition and build order

| # | Ticket | Sub-project |
|---|---|---|
| 1 | RET-308 | B. Workbench session presentation: title, plan, PR link, continue, dismissal |
| 2 | RET-309 | A. Accept agent sessions with no issue (Workbench chats) and read their chat context |
| 3 | RET-310 | C. Documents: every container, nested docs, document comments and mentions |
| 4 | RET-311 | D. Files on session prompts, guidance on every turn, initiatives |

Each sub-project runs its own spec → plan → build in its own session, once it is delegated to Raymond.

What we measured in our own setup (2026-12-12, hermes-linear 11f3b55):
- `router.py:179` drops agent sessions that have no issue, and logs this only at DEBUG.
- Of the 24 most recent sessions, 24 have an empty `context`, a `plan` of null, and a title Linear generated automatically. Only 5 have links.

---

# Linear Workbench and related launches: what they mean for a third-party Agent API app (hermes-linear)

Research date: 2026-12-12. Sources: linear.app docs and marketing pages fetched as `.md` (raw copies are in `ret-296-scoping/docs/`), the local public schema (`schema.graphql`), the Apollo Studio Linear-API changelog (Nov 9 – Dec 10, 2026, saved as `docs/apollo_changelog.txt`), and press coverage (secondary sources, labelled as such).

Legend: **[CONFIRMED-DOC]** = stated in Linear docs or a Linear page. **[CONFIRMED-SCHEMA]** = present in `schema.graphql` or the Apollo changelog. **[INFERRED]** = my reading, with no explicit statement behind it. **[UNKNOWN]** = no source found.

---

## TL;DR

- **No Workbench-specific developer API exists.** The developer docs (agents, agent-interaction, signals, best-practices) never mention Workbench, Chat, Code, or "cloud agents". I scanned the Apollo API changelog for Nov 9 – Dec 10, 2026 and found no new agent-session APIs around the Dec 9–10 launch. The agent-related entries were: a Nov 24 type change on `AgentSession.context/plan/sourceMetadata` and `AgentActivity.sourceMetadata` to `JSONObject`, description edits on Nov 9, and `UsageSessionSpend.agentSession` on Dec 3. **[CONFIRMED-SCHEMA]**
- Marketing says third-party cloud agents work in Workbench: "Bring Codex, Cursor, Devin, or an agent you built. They all work the same way here." (https://linear.app/workbench.md) **[CONFIRMED-DOC]** The Workbench help doc only documents **Linear Code** (cloud) and **local Codex/Claude Code** in the Code picker. There is no documented way to pick a third-party app in a new Workbench chat. **[CONFIRMED-DOC: absence]**
- The schema already models chat-style sessions: `AgentSession.issue` is nullable, `AgentSession.context` holds "issues or projects referenced in chat", and `url` is "Null when no issue is associated". The **webhook payload (`AgentSessionWebhookPayload`) has no `context` or project field**, and **no mutation creates a session without an issue or comment**. **[CONFIRMED-SCHEMA]**
- What already pays off in Workbench (inferred): sessions organised and listed, Needs input (elicitation → awaitingInput), plan, summary/title, externalUrls/PR URL, the stop signal and `stopping`, and the `continue` signal. Snooze, Mark as done, Move to project, and Pin are per-user UI with no agent-facing API. **[INFERRED from doc + schema]**
- Guidance reaches third-party agents through the webhook (`guidance`, `promptContext`). **Skills, Agent personalization, personal guidance, and MCP connectors are documented as Linear Agent-only.** **[CONFIRMED-DOC]**
- Automations (formerly Loops) **can** delegate issues to third-party agents. An assignee must be set first, and the session `creator` is that assignee. **[CONFIRMED-DOC + SCHEMA]**

---

## 1. Can a third-party agent be chosen in a Workbench Chat or Code session?

| Fact | Status | Source + quote |
|---|---|---|
| Workbench offers Chat or Code | CONFIRMED-DOC | https://linear.app/docs/workbench.md: "start in **Workbench → New chat…** and choose **Chat** or **Code**." |
| The Code picker lists Linear Code (cloud) and devices (local) only | CONFIRMED-DOC | Same page: "Under **Cloud**, use **Linear code** for cloud coding. Under **Devices**, select **Add device…** to start connecting a computer for local coding." |
| Local agents are Codex and Claude Code via the desktop app | CONFIRMED-DOC | Same page: "Run Codex or Claude Code on your computer with your existing subscription. Open the Linear desktop app…" |
| Chat runs Linear Agent | CONFIRMED-DOC (screenshot caption and settings) | Same page: "A Workbench chat shows Linear Agent confirming…"; "**Agent personalization** lets you tell Linear Agent how you prefer it to work and respond" |
| Marketing claims third-party cloud agents | CONFIRMED-DOC (marketing) | https://linear.app/workbench.md: "#### Cloud agents — Bring Codex, Cursor, Devin, or an agent you built. They all work the same way here." Also "Open a live preview of any session, from any agent". |
| How a third-party app is selected in Workbench | **UNKNOWN** | Not documented in the help docs or developer docs. Press (secondary): axentia.in: "The docs predate Workbench and do not mention it, so how a custom agent's session renders there is not yet documented." Sulat (secondary): "you can delegate to its [Cursor's] cloud agents from Linear's assignee field and still watch the work in the Workbench." |
| Likely mechanism today | INFERRED | Third-party sessions are created the usual way, by delegation or @mention on an issue or comment, and then show up in the Workbench list ("Sessions sit under the project they belong to", https://linear.app/workbench.md). Nothing shows a third-party app being invoked from the Workbench composer. |
| Does a third-party app get a normal `created` webhook? | CONFIRMED-DOC (for mention and delegation only) | https://linear.app/developers/agent-interaction.md: "`created` A new Agent Session has been created (triggered by a user mention or delegation)." No other trigger is documented. |
| Issue-less session shape | CONFIRMED-SCHEMA | `AgentSession.issue`: "The issue the agent is working on. Null for sessions not associated with an issue." `AgentSession.context: JSONObject!`: "JSON array of entity references supplied as context to the session, such as issues or projects referenced in chat. These provide additional context beyond the session's primary issue or comment. An empty array means no such entity context is recorded." `AgentSession.url`: "Null when no issue is associated." `AgentSession.comment`: "Null for sessions without a comment thread." |
| JSON shape of `context` entries | **UNKNOWN** | Untyped `JSONObject`. Changed type on Nov 24, 2026 (Apollo changelog: "AgentSession … context: JSONObject! field changed type"). |
| New webhook fields (context, project, sourceMetadata) | CONFIRMED-SCHEMA | `AgentSessionWebhookPayload` contains `issue`/`issueId`, `comment`/`commentId`, `sourceCommentId`, `sourceMetadata` ("Metadata about the external source that created this agent session"), `creator`/`creatorId`, `summary`, `status`, `url`, `type`. **It has no `context` field and no project field.** `AgentSessionEventWebhookPayload` adds `guidance`, `promptContext`, `previousComments`, and `agentActivity`. To read `context`, the agent must query `agentSession(id){ context }` (INFERRED workaround). |
| Keys inside `sourceMetadata` | UNKNOWN | Schema: "Available keys depend on the source type; agentSessionMetadata.sourceCommentId can identify the comment that converted an existing thread into a session." |

## 2. "Cloud agents: bring Codex, Cursor, Devin, or an agent you built": requirements

- **No documented requirements.** No docs page describes how a third-party cloud agent provides a diff, live preview, environment, or terminal in Workbench. **[UNKNOWN]**
- **PR linkage:** the only documented mechanism is putting the PR URL in `externalUrls`. https://linear.app/developers/agent-interaction.md: "Your agent can inform the user that it has published a GitHub pull request by adding the pull request URL to the `externalUrls` field … This will unlock additional features related to pull requests in the future." **[CONFIRMED-DOC]** Workbench shows a PR diff next to the chat for coding chats ("When a coding chat links to a pull request, open it to review the diff alongside the agent's summary", docs/workbench.md). Whether an `externalUrls` PR link on a third-party session enables that split diff view is **[INFERRED-plausible, unverified]**.
- **Coding Sessions trusted source:** `oauthApplicationCodingSessionTrustedSource` and `CodingSessionsDisabledReason { APP_NOT_TRUSTED, CODING_SESSIONS_DISABLED, TRUSTED_EXTERNAL_SOURCES_UNAVAILABLE }`. Enum description: "A reason the workspace cannot trust content from the authenticated OAuth application for Coding Sessions." The type description says it "does not grant permissions or account for team and repository access." **[CONFIRMED-SCHEMA]** My reading: this controls whether **Linear's own** Coding Sessions/Automations will act on content authored by your app (a prompt-injection gate). It does not let your agent run inside Workbench as a cloud agent. **[INFERRED]** Supporting evidence: the automations doc lists "untrusted external sources" as a common run-failure cause, and templates "do not copy … trusted external sources" (https://linear.app/docs/automations.md). **[CONFIRMED-DOC]**
- **Review attribution:** Linear Reviews accepts an HTML-comment extension in GitHub comments: `"plugin": "onBehalfOf", "agent": "codex"`. "Supported values are `claude`, `codex`, `linear`, `pi`, and `opencode`; other values are shown as a generic agent." (https://linear.app/docs/reviews.md) **[CONFIRMED-DOC]** This only matters if Hermes posts PR comments.
- **Repository selection:** `issueRepositorySuggestions` (agent-interaction.md) still applies. **[CONFIRMED-DOC]**

## 3. Session-level features in Workbench and how an agent drives them

| Workbench feature | Agent-side lever | Status / source |
|---|---|---|
| Plan checklist | `agentSessionUpdate(input:{plan:[{content,status}]})`, with 1–100 entries and statuses pending/inProgress/completed/canceled. "Entering error or stale status clears the plan." | CONFIRMED-SCHEMA; doc says "technology preview" (agent-interaction.md) |
| Title / "Summary" display property | `agentSessionUpdate.summary`: "The session title, displayed as its summary … Updating only this field does not acknowledge the session. Only updatable by the OAuth application that owns the session or by the user who created the session." Auto-generated if null. The Workbench **Rename…** action sets the same value (INFERRED). | CONFIRMED-SCHEMA; docs/workbench.md lists "**Summary**" as a display property |
| Links | `externalUrls` / `addedExternalUrls` / `removedExternalUrls`. The read field `externalLinks` replaces the deprecated `externalUrls` JSON. | CONFIRMED-SCHEMA (`externalUrls: JSON! @deprecated(reason: "Use externalLinks instead.")`) |
| **Needs input** | Emit an `elicitation` (optionally with `select`/`auth`) → status `awaitingInput`. "If a chat shows **Needs input**, open it to see what the agent is waiting for." | Doc CONFIRMED; the mapping to awaitingInput is INFERRED |
| Snooze "Until attention is needed" | Works off session state; no agent API | CONFIRMED-DOC (UI); no AgentSession field (schema) |
| Stop | A user `prompt` with `signal: stop`; status `stopping` exists ("pending, active, stopping, awaitingInput, complete, error, or stale"). The agent should halt and emit `response` or `error`. | CONFIRMED-DOC (agent-signals.md) + SCHEMA |
| Keep turn open | `signal: continue` on a `response`: "a response completes the turn unless it has the continue signal" | CONFIRMED-SCHEMA (not in agent-signals.md docs yet) |
| Dismissal | `dismissedAt`/`dismissedBy`: "Dismissal stops its work and removes the issue delegate if no other active session needs it." No webhook action for dismissal is documented. | CONFIRMED-SCHEMA; notification mechanism UNKNOWN (likely the Inbox `issueUnassignedFromYou`, INFERRED) |
| Mark as done / Pin / Archive / Move to project / Mark unread | Per-user Workbench chat management; the AgentSession type has no corresponding field | CONFIRMED-DOC (UI list) + SCHEMA (absence) |
| Grouped by project | "Grouping … Choose **Project**". For issue sessions this presumably derives from issue.project; for chats from "Move to project". | Doc CONFIRMED; derivation INFERRED |
| Files uploaded in chat | Changelog: "files that aren't images or videos can now be attached to agent session messages". `AgentActivityPromptContent` has only `body` and `title`, so files most likely arrive as Markdown links in `body`. `AgentActivityCreateInput.contextualMetadata`: "Metadata about user-provided contextual information for this agent activity." | Changelog + SCHEMA CONFIRMED; delivery format INFERRED; contextualMetadata semantics UNKNOWN |
| MCP connectors in the composer | Configured for Linear Agent: "Linear Agent uses MCP connectors to access tools and data outside Linear … configured at the workspace level by admins." No sign they are passed to third-party agents. | CONFIRMED-DOC (docs/linear-agent.md); third-party relevance: none documented |
| Live preview / terminal takeover | Marketing only ("See it running", "take over in the terminal"). No API. | UNKNOWN for third-party |
| Privacy | "New chats you start in Workbench are private by default." | CONFIRMED-DOC |
| Unresponsive / stale timers | 10 s to the first activity or externalUrl; 30 min before stale (recoverable) | CONFIRMED-DOC (agent-best-practices.md) |

## 4. Can an agent create sessions outside an issue?

- **No.** The only creation mutations are `agentSessionCreateOnIssue` ("Starts an active session … and creates its comment thread on the issue") and `agentSessionCreateOnComment` ("on an existing issue comment thread … root comment"). There is no project-scoped, document-scoped, or chat session create. **[CONFIRMED-SCHEMA]**
- `AgentSession.creator` is "Null … such as a session started by an agent user." **[CONFIRMED-SCHEMA]**
- Read side: `agentSessions(...)` and `agentSession(id)` (by UUID or slug), plus a client subscription `agentSessionCreated`, which is internal sync. **[CONFIRMED-SCHEMA]**

## 5. Documents launch (Dec 3, 2026)

- Changelog: "work with Linear Agent or your own agent through MCP"; "Set up automations to update plans, specs, and summaries as work changes." (https://linear.app/changelog.md, Linear Documents entry) **[CONFIRMED-DOC]**
- Document containers (schema): `issue`, `project`, `initiative`, `team`, `cycle`, `release`, `personalUser`, workspace-level (`isWorkspaceLevel`), plus `parentDocument` (pages, up to 5 levels per the docs). `DocumentCreateInput` accepts `issueId` / `projectId` / `teamId` / `cycleId` / `releaseId` / `initiativeId` / `parentDocumentId` / `parentOrganizationId` / `personalUserId`, with "Cannot be combined with another parent resource". `ownerId` "Defaults … to no owner for app-authored requests." **[CONFIRMED-SCHEMA]**
- `Document.content` is Markdown. `documentContentId` is used "for document-content history or comments attached to the content". `Document.comments` covers inline threads. Dec 10 added `Document.sharedWith` and `DocumentSharedUser`. **[CONFIRMED-SCHEMA + Apollo changelog]**
- API changelog note: "Document and issue description patches made with API keys and app tokens now keep the formatting of unchanged content, such as table column widths and lists." (changelog.md) **[CONFIRMED-DOC]**
- Document @mentions of an agent: the `app:mentionable` scope covers "issues, documents, and other editor surfaces" (developers/agents.md). However, AgentSession can only attach to an issue or comment. `OtherNotificationType` includes `documentMention`, `documentCommentMention`, and `documentContentChange`. **Whether a document mention creates an AgentSession: UNKNOWN.** More likely it arrives as an Inbox `AppUserNotification`. **[INFERRED]**
- Webhook resource type "Documents" exists (developers/webhooks.md). **[CONFIRMED-DOC]** Automations (Linear Agent) can trigger "when … a document's content changes" (changelog). **[CONFIRMED-DOC]**
- Guidance can @mention documents: "If you mention a document in an agent guidance field, the agent can reference the instructions in that document" (docs/documents.md). **[CONFIRMED-DOC]** So guidance rules may carry document links Hermes should resolve. **[INFERRED]**

## 6. Skills, guidance, and personalization

- **Guidance IS delivered to third-party agents.** "Agent guidance lets you provide instructions that agents will automatically receive" … "All guidance is passed to the agent, but how it is interpreted … depends on the specific agent integration." (docs/agents-in-linear.md) Delivery is through the webhook `guidance: [GuidanceRuleWebhookPayload!]` and `<guidance>` inside `promptContext`. Team guidance outranks workspace guidance. **[CONFIRMED-DOC + SCHEMA]**
- **Skills are Linear Agent-only.** `AgentSkill`: "Reusable instructions that guide the Linear Agent when a user selects the skill." `agentSkillCreate`: "Creates reusable Markdown instructions for the Linear Agent". Third-party apps can CRUD and read skills through the API, but no webhook field delivers them. **[CONFIRMED-SCHEMA]** A user invoking `/skill` in a third-party session: **UNKNOWN**.
- **Agent personalization / personal guidance** apply to Linear Agent (Workbench menu: "Agent personalization lets you tell Linear Agent how you prefer it to work"; docs/linear-agent.md: "Personal guidance lets an individual tailor how Linear responds for them"). Linear Agent's workspace guidance is **separate** from the third-party "Settings > Agents > Additional guidance". **[CONFIRMED-DOC]**

## 7. Loops / Automations / Autopilot

- Automations run **Linear Agent**: "Automations (formerly Loops) use Linear Agent to drive your work forward automatically." (docs/automations.md) **[CONFIRMED-DOC]**
- They **can delegate to third-party agents**: "**Automations (formerly Loops):** Assign the issue to an active teammate before delegating to a third-party agent." (docs/assigning-issues.md). Session `creator` "When an automation such as a Loop or a triage rule delegates an issue to a third-party agent, this is the issue assignee". **[CONFIRMED-DOC + SCHEMA]** Best practice for automation-delegated sessions: "If an automation has delegated to an agent, keep it in triage state and leave assignment up to a human actor" (agent-best-practices.md). **[CONFIRMED-DOC]**
- `WorkflowTriggerType` includes `agentSession`, `chat`, and `aiConversation`, and `WorkflowTrigger` includes `chatMessagePosted`. Whether an automation can be *triggered by* a third-party session event: **UNKNOWN**; not in the docs.
- "Autopilot": the only trace is `ViewPreferencesValues.reviewFieldAutopilot` (added Dec 7, Apollo changelog), a Reviews UI preference. No third-party relevance found. **[CONFIRMED-SCHEMA; semantics UNKNOWN]**
- Webhook triggers let external systems start automations (Standard Webhooks signatures, `202 Accepted`). This is a possible path for Hermes to kick off Linear Agent work, not the reverse. **[CONFIRMED-DOC]**

## Implications for hermes-linear (recommendations, INFERRED)

1. Keep the existing mention/delegation flow; it is still the only documented entry point. Make the receiver tolerate `issue == null` / `comment == null` anyway, since the schema allows it.
2. On `created`, query `agentSession(id){ context sourceMetadata summary plan externalLinks issue{ project{ id } } }` and pull referenced projects and issues into the prompt. The webhook payload does not include `context`.
3. Set `summary` (title) early, keep `plan` updated, and put the PR URL in `externalUrls` so Workbench can show PR and diff affordances.
4. Handle `stop` within seconds and finish with `response`/`error`. Use `continue` on interim responses. Treat dismissal (`dismissedAt`) or delegate removal as a stop.
5. Parse Markdown file links in `prompt` bodies, and log `contextualMetadata` and `sourceMetadata` to learn their real shapes.
6. Honour the `guidance` webhook field, including document mentions inside guidance. Do not expect skills, personalization, or MCP connectors to be passed through.
7. Optionally query `oauthApplicationCodingSessionTrustedSource` so the README can tell admins whether Linear Code and Automations will trust issues created by Hermes.
8. Verify empirically in a beta workspace: does Hermes appear anywhere in the Workbench New-chat or Code pickers? Does a delegated Hermes session appear in Workbench, and does "Move to project" fire any webhook?