> For agents: connect to the Linear MCP server at https://mcp.linear.app/mcp to read and change issues, projects, and documents. Setup guide: https://linear.app/docs/mcp.md. Index of all docs: https://linear.app/llms.txt.

# Reviews

![Review your delegated agent's code changes](https://webassets.linear.app/images/ornj730p/production/e6108a650d6fd66011fbde5cbb8446ec2b46cd9a-3330x2194.png?q=95&auto=format&dpr=2)

## Overview

Reviews brings pull requests, code changes, and feedback together in Linear. Open _Reviews_ in the sidebar to see what needs your attention, track pull requests you’ve opened, or return to reviews you’ve participated in. Links to related issues and projects help you understand why a change was made before you review it.

Open a pull request to inspect code changes in the _Diff_ tab, check CI results, leave comments, or submit a review. For larger changes, the _Guide_ tab moves you through how related changes all fit together to breakdown that larger PR more clearly and easily. 

_Linear Review_ is a platform for building automated code reviews around how your team works. Start with built-in checks that draw on your codebase and product decisions in Linear, then add custom criteria for your team’s own requirements. Work through the findings in Reviews alongside feedback from teammates.

Press _G_ then _R_ to open Reviews, or _O_ then _R_ to open a specific review.

## Setup

### Organization setup

A pull request can appear in Reviews even if Linear doesn’t have access to its repository code. To view its diff, grant Linear code access to the repository through your workspace’s GitHub integration.

If your workspace hasn’t connected GitHub yet, a Linear owner or admin can [configure the GitHub integration](https://linear.app/docs/github#enable-the-github-integration) to enable code access for the repositories you selected.

If your workspace has already connected GitHub, a GitHub organization owner can enable code access for the selected repositories by updating the integration in your [GitHub integration settings](https://linear.app/settings/integrations/github).

Your current GitHub integration settings and any existing pull request links and history in Linear are preserved—enabling code access simply adds permissions so Linear can display diffs and file contents for the repositories you select.

<details>
<summary>GitHub organizations using IP allow lists</summary>
GitHub enforces your organization’s IP allow list for review actions performed as the authenticated GitHub user, even when the Linear GitHub App is installed.

To allow Linear to load pull request diffs and perform review actions, add Linear’s IP addresses listed under **GitHub Enterprise options → GitHub Enterprise Cloud** in the [GitHub integration documentation](https://linear.app/docs/github).
</details>

![Enable your code reviews for your Github organization](https://webassets.linear.app/images/ornj730p/production/072dab8e645b2c0c53ba1f8e665658828090ddea-1694x1212.png?q=95&auto=format&dpr=2)

### Personal account setup

[Connect your personal GitHub account](https://linear.app/enable-reviews) to access pull requests, repository code, and review activity associated with your account.

> [!NOTE]
> If you don't see the Reviews tab in your sidebar, navigate to [Settings → Code & reviews](https://linear.app/settings/account/code-and-reviews) and confirm the _Enable code reviews_ toggle is switched on.
> 
> If a pull request appears but you can’t view its diff, ask your GitHub organization owner to check whether Linear has code access to that repository.

## Link or create Linear issues

Connect pull requests to Linear issues to keep code changes alongside the work they relate to. Include an existing issue identifier in your branch name or pull request title, or use a linking keyword in the pull request description.

You can also create a new issue from a pull request by adding a team identifier followed by `-NEW` to its description, for example `Fixes LIN-NEW`. Replace `LIN` with your team’s identifier.

With automatic linking and creation enabled in your workspace’s GitHub integration, Linear can match pull requests to existing issues and create issues for unlinked pull requests when they merge.

See the [GitHub integration guide](https://linear.app/docs/github#linking-linear-issues-to-github-prs) for linking keywords, issue creation, and automatic linking settings.

## Display and grouping

At the top of Reviews, switch between the **Created** and **To Review** tabs to browse pull requests you’ve authored or focus on those awaiting your review. You can reorder the tabs to suit your workflow.

Organize reviews into groups and subgroups by status, author, repository, team, size, priority, and other properties. To keep done or merged reviews separate from actionable work, right-click a group and pin it to the bottom of the list.

You can also sort and filter reviews, choose whether to display draft or closed pull requests, and show additional fields such as repository, failed checks, or preview links where available.

When a review doesn’t need your attention right away, snooze it for a set period, until a new comment, or until a re-review.

![Display options for your Reviews](https://webassets.linear.app/images/ornj730p/production/b97f537dd9bbf787aaf7b9d7e54c70b9e000e595-1032x580.png?q=95&auto=format&dpr=2)

If your workspace uses GitHub team reviewers, display options  let you control whether team-level review requests appear in your Reviews list and whether they count toward the Reviews badge, which can help reduce noise when you’re part of larger review groups.

To filter pull requests by GitHub labels, open **Reviews**, select the filter button, and choose **GitHub labels**. Select the labels you want to filter by:

![Filtering GH Labels](https://webassets.linear.app/images/ornj730p/production/6c24f98f96091a1cb8968b17cd19c23edd0ee00e-1688x1324.png?q=95&auto=format&dpr=2)

## Code review

### Review a pull request in Linear

Open a pull request in _Reviews_ to see its checks, comments, and review activity. Use the _Diff_ tab to inspect file changes and comment on specific lines.

Line counts in pull request diffs show implementation changes by default, excluding things like tests and documentation. When this implementation count differs from the total changed lines, Linear shows a `[*]` indicator next to the count. Hover over it to see the full total line count.

Comments appear inline alongside the relevant sections of code and you can start new threads, reply to existing ones, or react with emoji.

You can complete your review directly from Linear. Approving a pull request, requesting changes, or submitting a review comment updates the review state and syncs with GitHub.

Once a pull request is ready and you have permission, you can merge it directly from Linear.

If your GitHub permissions and repository rules allow bypassing branch protection, click **Bypass & merge**. Review the unmet requirements, then click **Bypass & merge** again to confirm.



![Linear Code](https://webassets.linear.app/images/ornj730p/production/3d63a6ce70f4556fdac04c678575c37f0774b958-2450x1024.png?q=95&auto=format&dpr=2)

### GitHub labels

To add or remove GitHub labels, open the ••• menu at the top of a pull request and select **Labels**.

Applied labels appear in the **Labels** section of the pull request’s **Overview** tab. You can also select the plus button beside **Labels** to edit them.

To filter your Reviews list by label, see [Display and grouping](https://linear.app/docs/diffs#display-and-grouping).

![Github Labels](https://webassets.linear.app/images/ornj730p/production/61b7928cabf02888d56bab9eb38eb3c176123cdb-1798x1392.png?q=95&auto=format&dpr=2)

### Guides

Guided reviews help you understand large pull requests faster by organizing related changes into structured sections with explanations of their purpose and impact.

> [!NOTE]
> Guides is available on Basic, Business and Enterprise plans.

Instead of working through files one-by-one to piece together what changed, Guides surface the core parts of an implementation first while grouping supporting or lower-signal changes separately. Each section pairs a high-level explanation of _why_ a part of the change exists alongside the relevant diffs, making it easier to understand the intent behind the implementation before diving into the code itself.

Guided reviews appear in a dedicated **Guide** tab alongside the diff view, with direct links into the relevant parts of the pull request so you can move naturally between the guide and the underlying code.

![Guided review to help you understand large pull requests faster](https://webassets.linear.app/images/ornj730p/production/c6edafc1dde5f8863154ef98bb879ec5492bbc4e-2648x1914.png?q=95&auto=format&dpr=2)

![Disable guided reviews](https://webassets.linear.app/images/ornj730p/production/c46e1c258d3a708c9c29b1643147755c7a8a956e-1456x418.png?q=95&auto=format&dpr=2)

### Linear Review agent

Linear Review is a platform for building automated code reviews around how your team works. Start with built-in checks that draw on your codebase and product context in Linear, then add custom criteria for your team’s requirements. Work through findings in Reviews alongside feedback from teammates.

> [!NOTE]
> Linear Review is available on Business and Enterprise plans.

[**See the Linear Review guide for setup, custom criteria, and pricing.**](https://linear.app/docs/review-agent)

### Diff view options

#### Display options

In the _Guide_ tab, open _Display options_ to control which files and diffs are shown.

* **Minimize tests** collapses test diffs in the Guide until expanded. Leave it off to keep test diffs visible without expanding them.
* **Test files** controls how test files are rendered. Set it to "Source" instead of "Preview" to review the test code itself.
* **Hide generated** hides generated files from the file list.
* **Hide reviewed** hides files marked as reviewed from the file list.

#### Unified and split view

Linear supports both _Unified_ and _Split_ diff views when reviewing a pull request.

Unified shows changes in a single column, while Split shows the before and after side-by-side to make comparisons easier. You can switch between Unified and Split from the pull request display options, and you can also toggle between Split and Unified view with `Ctrl` or `⌘` + `B`. 

Note that on smaller screens, Split view may be unavailable if there isn't enough horizontal space.

#### Stacked PRs 

Stacked PRs let you split a larger change into smaller, dependent pull requests, with each building on the one before it. Linear displays the stack’s order and your current position, so you can move between pull requests while reviewing. Each member’s review, check, and merge status helps you understand what’s ready and what still needs attention.  
  
Linear supports [GitHub-native stacks](https://docs.github.com/en/pull-requests/get-started/about-stacked-prs) and linked pull requests inferred from their branch relationships. For native stacks, merging a pull request also merges every pull request below it, leaving those above it open. Linear shows how many pull requests the action affects and tracks GitHub’s asynchronous merge progress. Linked branch chains merge individually, not as a single stack.

  
Stacks are created and managed outside Linear; Linear doesn’t create, reorder, rebase, or restack them, however you can ask your agent to use stacks.

#### Structural highlighting

When structural highlight is disabled, the diff uses a standard line-based comparison, so added and removed lines are emphasized. When it’s on, Linear uses syntax-aware highlighting to better understand the structure of the code and highlight the specific parts of a line that changed, such as renamed variables, edited expressions, or moved code blocks.

![Unified and Split diff view options](https://webassets.linear.app/images/ornj730p/production/7d0e5b91472e0fb3962333a783d41a951429298f-788x900.png?q=95&auto=format&dpr=2)

### Open GitHub PR URLs in Linear

If you have an existing GitHub pull request URL, you can also open that same pull request in Linear by replacing `github.com` in your URL with `linear.review`. 

**Original Github URL**: `github.com/owner/repo/pull/123`

**New Linear URL**: `linear.review/owner/repo/pull/123`

With this pattern, Linear will redirect you to the matching pull request review page in your Linear workspace automatically.

### Organize files with ,`.gitattributes`

Use `.gitattributes` to organize files in pull request diffs by review category. This helps reviewers focus on implementation changes while keeping tests, documentation, generated files, and other supporting changes easy to find. 

Add rules to your repository’s `.gitattributes` file:

```sh
tests/** review-test
docs/** review-documentation
generated/** linguist-generated=true
*.stories.tsx -review-test
```

Use `.gitattributes` to group pull request files by type. Linear supports `review-implementation`, `review-test`, `review-documentation`, `review-generated`, `review-agent-guidance`, `review-localization`, and `review-assets`. GitHub-compatible `linguist-generated` and `linguist-documentation` work too.

Add a category with `attribute` or `attribute=true`; remove one with `-attribute` or `attribute=false`. In a pull request, choose **File type** grouping to browse the resulting categories.

### Pull request preview links

If your PR contains one or more preview links, this will add a preview link shortcut to the Linear issue. More details on this feature [here](https://linear.app/docs/github#pull-request-preview-links).

![Preview links on a Linear issue](https://webassets.linear.app/images/ornj730p/production/a5b099a909766d6a2718826182155ba372563cf2-2140x1105.png?q=95&auto=format&dpr=2)

## Notifications

When _Enable code reviews_ is on, Linear can notify you about pull request activity in your inbox and through push notifications. Choose which activity you’re notified about in your [Reviews settings](https://linear.app/settings/reviews):

* **Comments & reviews** covers comments, mentions, and submitted reviews, and you can choose whether to include all activity or exclude activity from bot actors. **Review requests** controls requests for your personal review. 
* **Team review requests** controls review requests that come through your GitHub teams, which apply when a pull request is assigned to a GitHub team you belong to rather than directly to you. Note that team review requests are only sent for GitHub teams with 10 or fewer members.
* **Checks & merge queue** controls notifications about failed checks and merge queue updates. 

## Additional settings

Navigate into [Code & reviews settings](https://linear.app/settings/account/code-and-reviews) for additional preferences to the Reviews experience within Linear. These settings are personal, so they only affect your own workflow.

### Auto-convert draft PRs

When enabling the **Auto-convert draft PRs** toggle, this setting automatically moves a draft pull request into a ready-for-review status once a review is requested or when the pull request is approved. 

### Code theme

You can control the appearance of code while manually reviewing the diff or following a guided review. This includes separate themes for light and dark mode, along with display settings that provide control over the font size and line height.

![Code theme settings](https://webassets.linear.app/images/ornj730p/production/d66cca37e485c7d374d410f394bf50fcf452c439-1184x744.png?q=95&auto=format&dpr=2)

### Move issues to start

Save yourself a few steps by toggling on the automation that moves a Linear issue into a started status when you copy the git branch name. To set up this automation, refer to the _On git branch copy, move issues to a started status_ toggle in your [Code & reviews settings](https://linear.app/settings/account/code-and-reviews).

Extend this further by enabling automation within your [Preferences](https://linear.app/docs/account-preferences#auto-assign-to-self) that assigns the issues you move to a started status to yourself. 

## Agent attribution and risk scores

Connected tools can add context to pull requests in Reviews. Agent attribution shows who an agent acted on behalf of, while risk scores help you decide which changes need closer review.

### _On behalf of_, attribution

Pull request activity can show when a comment was made by an AI coding agent on behalf of a person. This attribution makes it clear which agent produced the comment and, when available, the model it used.

You’ll see the agent’s name and avatar alongside the comment, helping reviewers understand the source of the feedback or update. Supported agents include Claude Code, Codex, Linear, Pi, and OpenCode.

<details>
<summary>On behalf of attribution example</summary>
![on behalf of example](https://webassets.linear.app/images/ornj730p/production/4fbc8b2de3968efe9e9c8201d923b051d3d70b21-1778x548.png?q=95&auto=format&dpr=2)
</details>

```json
<!-- linear:extension {
  "version": 1,
  "plugins": [
    {
      "plugin": "onBehalfOf",
      "agent": "codex",
      "model": "gpt-5"
    }
  ]
} -->
```

* `agent` is required. Supported values are `claude`, `codex`, `linear`, `pi`, and `opencode`; other values are shown as a generic agent.
* `model` is optional and can be up to 200 characters.

Multiple plugins can be included in the same block. Extension-only comments are hidden from Linear by default. Add `"visible":true` to preserve the GitHub comment in the activity feed. On-behalf-of blocks are visible by default unless `"visible":false` is set.

### Risk score

![high risk issue for payment integrity area](https://webassets.linear.app/images/ornj730p/production/876122c1e062ddda4417b3d55e8f15827e37b1f0-1402x856.png?q=95&auto=format&dpr=2)

Linear Review and connected tools can add a risk score to a pull request. Use the score to decide which changes need a closer look. To turn on or customize how Linear rates risk, see [_Risk assessment_](https://linear.app/docs/review-agent#risk-assessment) in the _Linear Review Agent_ guide.

When a connected provider supplies a score, Linear displays one of four levels:

`Low risk`, `Typical risk`, `High risk`, `Very high risk`

The score may also include an explanation, along with who reported it and when it was last updated. Use this context to prioritize review attention, it complements, rather than replaces, your team’s normal review process.

The score may also include up to 8 risk areas, each with a name, its own level (Low, Typical, High, or Very high), and an optional explanation. In the pull request sidebar, risk areas appear as a tree under the main score, ordered highest-risk first. Areas with the same level retain their supplied order. Hover over an area to see its explanation.

In narrow windows, an “N areas” pill appears next to the score in the status row. Hover over it to see every area, or click, tap, or press Enter to open the list in a popover.

```json
<!-- linear:extension
{
  "version": 1,
  "plugins": [
    {
      "plugin": "riskScore",
      "sha": "0123456789abcdef0123456789abcdef01234567",
      "level": 1,
      "override": true,
      "explanations": ["Contained change that is easy to revert"],
      "areas": [
        { "name": "Verification", "level": 2, "explanation": "Rendering has not been checked" },
        { "name": "Impact", "level": 1, "explanation": "No runtime behavior changes" },
        { "name": "Rollback", "level": 1, "explanation": "Reverting restores the previous behavior" }
      ]
    }
  ]
}
-->
```

* `level` is required and must be an integer from `1` (low risk) to `4` (very high risk).
* `override` is optional and defaults to `false`. Set it to `true` to keep the supplied overall `level` instead of promoting it to the highest area level.
* `sha` is optional and must be a 40-character hexadecimal commit SHA. Include it to apply the score only to that revision, or omit it to apply the score across revisions.
* `explanations` is optional: up to 8 non-empty strings, each up to 200 characters.
* `areas` is optional: up to 8 objects, each with a required `name` and `level`, and an optional `explanation`. `name` must be a single line of up to 60 characters. `level` must be an integer from `1` (low risk) to `4` (very high risk). `explanation` can be up to 200 characters. Names and explanations are trimmed and must be non-empty when provided.

By default, the overall risk level is the higher of the supplied `level` and the highest area level. Set `override: true` in the `riskScore` block to use the supplied overall `level` instead. 

The example above shows `Low risk` overall while Verification remains `Typical risk` in the area tree. If `override` is omitted or set to `false`, the existing area-based promotion remains unchanged.

Risk score entries and individual risk areas do not allow unknown fields. If an entry or area includes a field Linear does not recognize, or any area fails validation, Linear ignores the whole score.

### Add data from GitHub

Connected tools can add this metadata in an HTML comment on a GitHub pull request, review, or review comment. Use a `linear:extension` block with version `1` and one or more plugins:

```json
<!-- linear:extension {"version":1,"plugins":[...]} -->
```

## FAQ

<details>
<summary>AI Privacy</summary>
Linear does not utilize your data to train its own AI models. Any data processed to enable Linear's AI features is shared with our trusted partners (AI subprocessors, see our DPA) exclusively to deliver those AI functionalities to you without permission to train on provided data.

To provide features powered by AI and large language models (LLMs), Linear utilizes voluntary data provided by the user in terms of labeling feature outputs (thumbs up/down) or in other opt-in ways. If you have any questions or concerns, please let us know at security@linear.app.

For further information, please see AI Security FAQ in our [Trust Center](https://trustcenter.linear.app/).
</details>

<details>
<summary>How do I update a PR that is showing the wrong state?</summary>
This can happen sometimes if a webhook is missed between Linear and GitHub and we fail to capture the change in PR state automatically.   
  
You can trigger an update to the PR state shown in Linear by making a small edit to the PR description in GitHub — for example adding and removing a space.
</details>

<details>
<summary>Why didn't someone get notified on GitHub when I mentioned them from Linear?</summary>
GitHub only recognizes mentions for users it can map to a GitHub identity. If you mention someone in Linear who hasn't connected their personal GitHub account (or otherwise isn't mapped), GitHub won't treat it as a real @mention — so they won't get a GitHub notification. The fix is for that person to connect GitHub in Linear so mentions can resolve correctly.
</details>

<details>
<summary>Can I view and review a pull request commit by commit in Linear?</summary>
Yes. You can view a pull request’s changes commit by commit by selecting individual commits to filter on in the diff. Reviews are still submitted at the pull request level rather than as separate per-commit reviews, and you can comment on specific lines or changes.

![View a PR's changes filtered by individual commits.](https://webassets.linear.app/images/ornj730p/production/8a8c5d79abb2c12f2da54d91ee2e952fb2f5dfc6-1332x734.png?q=95&auto=format&dpr=2)
</details>

<details>
<summary>Why can’t I always create or view inline comments in a diff?</summary>
With GitHub’s current API, some inline comments can’t always be shown in Linear or created from Linear in the same way they appear in GitHub. 

We’re tracking improvements to make this experience more consistent.
</details>

<details>
<summary>Do you show check annotations or rich external status details (like inline CI annotations)?</summary>
Not yet. Linear shows overall check status and basic details, but doesn't currently sync or display rich check-run annotations (for example, inline failure locations or detailed external tool output).
</details>

<details>
<summary>Why don't draft/unfinished reviews sync between GitHub and Linear?</summary>
Draft reviews that are started in GitHub but not submitted don't sync into Linear today. Linear syncs review state when a review is actually submitted, and it doesn't mirror GitHub's draft review state due to API limitations.
</details>