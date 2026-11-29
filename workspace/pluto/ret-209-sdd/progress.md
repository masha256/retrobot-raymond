# SDD ledger — plan: docs/superpowers/plans/2026-11-29-pluto-on-venus.md
Linear: RET-209

Branch ret-209-pluto-on-venus, worktree ~/git/pluto/.worktrees/ret-209-pluto-on-venus, branched from main 38b7b39.
Baseline: npx vitest run = 217 passed (217). Spec 08b6aa6 (approved), plan b42bd96 (approved, subagent-driven, 2026-11-29).

Ruling: delegate_task has no per-dispatch model parameter, so the SDD model tiers can't be applied; every child runs on the session model — costs more per task, no quality risk.
Ruling: Phase A only (Tasks 1-8 code, then 9-11 controller/Mike). Phase B (12-16) waits for RET-208's merge and a re-check of the plan against merged code — dispatching earlier would build on unmerged interfaces.

## Pre-flight scan
| Pair / task | Produces vs consumes | Finding |
|---|---|---|
| T1 -> T4/T5 | db query-ro JSON {columns,rows,truncated}; db backup {path,bytes}; db counts {table:n} | consistent |
| T2 -> T3 | <tag>.tgz + .sha256 (sha256sum format), RELEASE keys tag/commit/schema/built_at/node | consistent |
| T3 -> T4/T5 | report reads switch keys schema_before/schema_after/predeploy, status timer.next_elapse | consistent |
| T2 -> T4/T7 | build.sh runs python unittest in scripts/provision/test only when the dir exists; pack skips scripts/provision when absent | consistent (T2 precedes T4) |
| T4 -> T5 | parse, lock_state, release, query, emit, user_systemctl, test hooks | consistent |
| T4/T6 -> T7 | installed files/modes; pluto-remote sha self-check vs snapshot dir | consistent |
| T6 | unit lines exact; step 5 is a controller systemd probe | controller runs it after T6 review |
| T1 self | counts excludes sqlite_% while spec says "every table in sqlite_master" | Ruling: exclude sqlite_% internal tables — they're bookkeeping, identical-or-meaningless for the cutover comparison — costs nothing if wrong (one key fewer) |
| T5 self | rollback rule RELEASE.schema < db_schema refuses | matches spec ("at least") |
| T7 self | Node install condition: install /opt/node-v26.13.0 only when both it and /opt/node-v26 absent | matches spec ("any other state refused") |
| T8 | docs only | consistent |

## Progress
Task 1: dispatched implementer sa-0-74651308, BASE b42bd96
Task 1: implementer DONE 10a000e (228 tests); dispatched reviewer sa-0-fbcdd79c, range b42bd96..10a000e
Task 1: review Approved, spec ✅ (reviewer sa-0-fbcdd79c)
Ruling: ⚠️ read-only open of a WAL DB needs -shm present or a writable dir — on venus install/ is pluto-prod 700 and pluto-remote runs as pluto-prod; pluto-backup runs as root — so the open always has a writable dir; the T10 dry install exercises sql-ro on the real file — costs a refused sql-ro until fixed if wrong.
Task 1: minor (deferred): db backup echoes an unresolved relative path (callers pass absolute paths; T5 uses absolute)
Task 1: minor (deferred): failed backup leaves a partial file that blocks retry at the same path (switch's predeploy names are timestamped)
Task 1: minor (deferred): counts double sort; NOT LIKE 'sqlite_%' wildcard/case; no safeIntegers/BLOB note; redundant query in test; afterEach cleanup not reset
Task 1: complete (commits b42bd96..10a000e, review clean)
Ruling: build.sh also refuses a tag commit not reachable from local refs/remotes/origin/main (early fail; deploy.sh re-checks against GitHub) — costs a needless git fetch if wrong.
Task 2: dispatched implementer sa-0-3732632c, BASE 10a000e
Task 2: implementer DONE_WITH_CONCERNS 0530536 (harness 62/0, npm test 228); dispatched reviewer sa-0-be1d5d0f, range 10a000e..0530536
Task 2: review Needs fixes (1 Important: build.sh:97 summary fallback aborts under pipefail after the tarball is written)
Ruling: the missing-summary fallback prints a placeholder and does not fail (the suite's exit code already gates) — costs a build that reports no count if wrong.
Task 2: fix round 1 dispatched (resume sa-0-3732632c), FIX_BASE 0530536; also m1 gzip/sort assertions, m2 ignore /RELEASE
Task 2: minor (deferred): build.sh uses the dev checkout's pack.sh, not the tag's (Orion parity); no <tag>/ dir entry; raw rev-parse error on a non-commit tag
Task 2: carry to T10: the real build must show the tests: line
Task 2: fix round 1 implementer DONE 0b24afa (harness 69/0); dispatched re-reviewer sa-0-a6f2f7b5, range 0530536..0b24afa
Task 2: fix round 1/5 (3 addressed, 0 open — summary fallback, gzip/sort assertions, ignore RELEASE; commits 0530536..0b24afa)
Task 2: minor (deferred): scripts/release/test/run.sh header still says 'never runs npm' though build-happy-path runs a fake npm
Ruling: build.sh does not run scripts/provision/test/run.sh (bash harness needs shellcheck, not part of the spec's build steps); Python unittests do run — final review to re-check — costs an unshellchecked release if wrong.
Task 2: complete (commits 10a000e..0b24afa, review clean)
Task 3: dispatched implementer sa-0-f838c952, BASE 0b24afa
Task 3: implementer DONE 5d2ac4e (harness 133/0); dispatched reviewer, range 0b24afa..5d2ac4e
Task 3: review Approved, spec ✅ (reviewer sa-0-9b050f8d)
Ruling: ⚠️ switch/status JSON keys vs real pluto-remote — pinned by the T4/T5 briefs' exact key lists (carry to T4/T5 dispatch) and exercised for real by the T10 deploy — costs a garbled deploy report if wrong.
Task 3: minor (deferred, final-review candidate): deploy.sh doesn't unset an ambient GH_PAT (ssh/git children inherit it; harness scrubs it)
Task 3: minor (deferred): status failure drops status.json stdout; parse failure after a good switch says 'no valid JSON' without 'switched'; bad-tag case lacks no_ssh; no --tarball-no-value / missing .sha256 cases
Task 3: complete (commits 0b24afa..5d2ac4e, review clean)
Ruling: runs/board/probe on a release lacking the subcommand exit 1 {ok:false,'<verb> not in this release'}, not 64 (64 = caller usage) — overrides the spec table's 'exit 64' for runs — costs a different exit code in a script if wrong.
Ruling: pluto-remote shebang '#!/usr/bin/python3 -I' and refuses any Unix user but pluto-prod (Orion parity) — costs nothing.
Task 4: dispatched implementer sa-0-5f50eaa3, BASE 5d2ac4e
