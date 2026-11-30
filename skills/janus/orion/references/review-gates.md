# Orion review gates

Hermes kanban is no longer used for Orion (Mike, 2026-11-29). The `orion` board was empty when it was retired, with no notify subscriptions. Never create Orion cards on any board. Work runs interactively or through subagents (`references/subagent-execution.md`), and Linear tracks it (`references/linear.md`).

## Review gates
- Mike reads specs and plans on GitHub (2026-10-28). Once a spec/plan branch's diff vs main is docs-only and has no secrets, push it over HTTPS (`<b>:<b>`, recipe in SKILL.md "Pushing to GitHub") without asking, and give him the blob links. This is separate from the rule against pushing `main` before merge.
- An approval covers the next step only. Merge, live build, live backfill, pushing main, paid analyst runs, config-proposal approvals and cron changes stay interactive under the live-install rules.
- Put open decisions to Mike in the thread where the work lives, one line each with the recommendation first, and accept "as recommended". "As recommended" can point at recommendations made in another conversation: find them with session search and copy them verbatim, rather than re-deriving them from the spec.
- When Mike changes direction while several spec branches await review: record the change as numbered decisions in the umbrella roadmap and commit it, amend each affected branch, then push every touched branch and send the links.
- Before resuming a branch that sat for days, re-check its base (SKILL.md, "Pick the base branch"): the code may now live on an unmerged stack, not main. Rebase onto the real base first, so the merge stays a fast-forward. A docs-only branch already on GitHub is re-pushed with `push --force-with-lease=<b>:<old sha>`; tell him the sha changed.
- At merge time, `git log main` again. If the branch is no longer a fast-forward, rebase it and rerun the full suite and typecheck. Two branches that each bump `TOOL_LAYER_VERSION` conflict: resolve to the next version above both (1.1.1 + 1.2.0 -> 1.2.1) and add a note commit.
- Verify every subagent/worker summary yourself before reporting: rerun its tests in your own `git worktree add --detach $TMPDIR/... main`, and diff against a pre-snapshot.
