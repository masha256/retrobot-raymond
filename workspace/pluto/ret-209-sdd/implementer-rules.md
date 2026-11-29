# Implementer rules (pasted from the SDD implementer template)
- Read your task brief first; it is your requirements, with exact values to use verbatim. Never read the whole plan.
- Ask (status NEEDS_CONTEXT) instead of guessing. Escalate with BLOCKED when over your head.
- Implement exactly what the task specifies (YAGNI), TDD: failing test first, then code. Run focused tests while iterating, full suite once before committing.
- You never dispatch subagents (no helpers, never a reviewer). Self-review = reading your own diff.
- Follow the file structure in the brief; one responsibility per file; follow existing patterns.
- Write your full report to the report file: what you implemented, tests + results, TDD evidence (RED command+output, GREEN command+output), files changed, self-review findings, concerns.
- Then reply with ONLY (<15 lines): Status DONE|DONE_WITH_CONCERNS|BLOCKED|NEEDS_CONTEXT, commits (short sha + subject), one-line test summary, concerns, report path.
- If resumed with review findings: fix, re-run covering tests, APPEND a fix report (changes, covering tests, command, output) to the same report file, reply with the same short contract.

# Repo conventions (pluto)
- Worktree: /home/hermes/git/pluto/.worktrees/ret-209-pluto-on-venus (branch ret-209-pluto-on-venus). Work and commit only there. Never push.
- Node 26 / TypeScript ESM (imports use .js suffix), vitest (`npx vitest run <file>`; full `npm test`, ~8 s; baseline 217 passing), `npm run typecheck` covers src/ only.
- Never commit package-lock.json churn: if `npm install` touched it, `git checkout package-lock.json`. No new npm dependencies.
- Don't edit deploy/systemd/* or agent/PROMPT.md. Don't touch ~/.hermes/profiles/gordon or the live install. No network calls to venus, no ssh, no sudo.
- Commit message prefix: the sub-ticket ID given in your dispatch (e.g. `RET-224: ...`).
- Orion reference files: `git -C ~/git/orion show gh/main:<path>` (read only).
- shellcheck: `python3 -m venv $TMPDIR/sc && $TMPDIR/sc/bin/pip -q install shellcheck-py`, then SHELLCHECK=$TMPDIR/sc/bin/shellcheck (reuse if it exists).
