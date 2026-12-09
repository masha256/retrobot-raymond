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
Task 4: implementer DONE_WITH_CONCERNS 01e55a3 (54 unittests, py3.12+3.14)
Ruling: runs/board take --day from the caller and pass --date to the child (the real CLI flag, board.ts/RET-208 runs.ts); runs/board/probe call 'cli.js --json <cmd>' — costs a wrong flag at T13 if RET-208 renames, re-checked in Phase B.
Ruling: lock_state's DB half needs a release; with no current release only unit state counts — no run can hold the DB lock without a release ever having run — costs nothing.
Task 4: dispatched reviewer, range 5d2ac4e..01e55a3
Task 4: review Needs fixes (1 Important: lock_state allow-lists locked states -> deactivating/empty count as unlocked)
Ruling: lock unlocked only on ActiveState exactly inactive|failed; anything else locked — costs a refused deploy while a unit is in an odd state if wrong.
Ruling: ⚠️ query-ro refuses ATTACH (not a reader), load_extension (not authorized), readfile (no such function), 2nd statement — verified by controller against the real CLI.
Ruling: ⚠️ test hooks unreachable in prod — carry to T7: authorized_keys line has no environment=, and pluto-host.sh SELF-CHECK asserts sshd PermitUserEnvironment no and no AcceptEnv matching PLUTO_* (sshd -T).
Ruling: wrong Unix user = refusal exit 1 (global rule), not 64.
Task 4: fix round 1 dispatched (resume sa-0-5f50eaa3), FIX_BASE 01e55a3; minors m1-m7 included
Task 4: fix round 1 implementer DONE 5bc2c3b (64 tests); dispatched re-reviewer, range 01e55a3..5bc2c3b
Task 4: fix round 1/5 (8 addressed, 0 open — fail-closed lock, m1-m7; commits 01e55a3..5bc2c3b)
Task 4: minor (deferred): open_plain leaks the fd if fstat raises; deploys tail may drop one line / no capped signal; reports dir symlink not refused (only last component O_NOFOLLOW; load (T5) refuses links); Env() failure not logged to remote.log
Task 4: complete (commits 5d2ac4e..5bc2c3b, review clean)
Ruling: switch reads schema_before via the TARGET release's query-ro; order lock -> predeploy -> repoint -> migrate -> schema_after; on migrate failure repoint back, log switch_failed, exit 1, name the predeploy copy (no auto DB restore) — costs a manual restore after a failed migration if wrong.
Ruling: load requires an installed release (query-ro/counts run through it) — costs one extra deploy before a load; the plan's order already deploys first.
Ruling: install cap 200 MiB (plan) over T4's 300 MiB placeholder.
Task 5: dispatched implementer sa-0-c0e844ac, BASE 5bc2c3b
Task 5: implementer DONE_WITH_CONCERNS 8d1ebf8 (102 tests)
Ruling: load refuses any timer UnitFileState starting 'enabled' (incl enabled-runtime) — stricter than 'enabled', fail-closed — costs nothing.
Ruling: rollback refuses 'already on <target>' (prevents double restore-predeploy); DB-without-config switch takes predeploy + reads schema, no migrate; post-commit read failures keep the change, log null, exit 1 — accepted.
Task 5: carry to T8: load tar members must be bare names (tar -C <dir> -cf - pluto.sqlite pluto.config.json reports)
Task 5: dispatched reviewer, range 5bc2c3b..8d1ebf8
Task 5: review Needs fixes (1 Important: same-tag switch poisons rollback target)
Ruling: mutating verbs take a non-blocking flock ~/.pluto-remote.lock; the systemd timer can't take it, so the 07:00 race is a runbook rule (deploy outside 06:45-09:00 PT) — carry to T8 — costs a migration racing a run if someone deploys at 07:00.
Ruling: ⚠️ EXDEV — install/, incoming/, install.replaced-*, predeploy/ all under /home/pluto-prod (one fs).
Task 5: fix round 1 dispatched (resume sa-0-c0e844ac), FIX_BASE 8d1ebf8; minors m1-m10 included
Task 5: fix round 1 implementer DONE_WITH_CONCERNS 2ff2d4b (120 tests)
Ruling: mutating-verb flock taken before arg parsing (usage error under contention reports 'another operation running') — accepted, harmless.
Task 5: dispatched re-reviewer, range 8d1ebf8..2ff2d4b
Task 5: fix round 1/5 (11 addressed, 0 open — same-tag switch, m1-m10; commits 8d1ebf8..2ff2d4b)
Task 5: minor (deferred): load move-back catches OSError only (SIGTERM mid-move leaves half-moved install, no load_failed); schema_after-failure path's deploy_log isn't quiet; m6 window: old DB visible without -wal between link and replace (op lock + run lock make it unlikely); empty install.replaced dir left after a full move-back
Task 5: complete (commits 5bc2c3b..2ff2d4b, review clean)
Ruling: pluto-ping passes the URL to curl via --config on stdin (Orion parity), overriding the brief's argv form — URL is a credential visible in ps — costs nothing.
Task 6: dispatched implementer sa-0-8e725bd2, BASE 2ff2d4b (steps 1-4,6; step 5 is controller)
Task 6 step 5 (controller, uranus systemd 255 user manager, 2026-11-29): exit 1 + SuccessExitStatus=1 -> ExecStopPost sees SERVICE_RESULT=success EXIT_CODE=exited EXIT_STATUS=1, unit Result=success (show ExecMainStatus reads 0 afterwards); exit 2 -> SERVICE_RESULT=exit-code EXIT_STATUS=2, Result=exit-code; Persistent=true timer enabled with OnCalendar 2h in the past today -> did NOT fire on first enable (LastTriggerUSec empty, next = tomorrow). Both as the spec assumes. Throwaway units and stamp removed.
Task 6: note for T8 runbook: status.service.exec_main_status can read 0 after a partial (exit 1) run; use runs for the outcome.
Task 6: implementer DONE_WITH_CONCERNS 25fc6f3 (135 tests, shellcheck clean)
Ruling: blank KEY= lines in env.template are safe — RET-208 treats blank as unset (nonBlank() for API key/OAuth token/version, trim()||null for the webhook) — verified in ret-208 src/agent/model.ts:37-39,62 and src/commands/run.ts:138.
Note for Phase B T12: RET-208's resolveClaudeCodeVersion returns source 'fallback' (not 'pinned' as the plan says) — re-check names at the Phase B gate.
Task 6: dispatched reviewer, range 2ff2d4b..25fc6f3
Task 6: review Approved (reviewer sa-0-e3f8fa8a); ⚠️ root mode=ro open of the WAL DB can create -wal/-shm in install/ — if root-owned 600 the next pluto run fails
Ruling: treat the WAL-sidecar ⚠️ as Important and fix now (chown/chmod --reference to pluto.sqlite after .backup and on the trap path) rather than defer — a broken 07:00 run is the cost if wrong; verify ownership on venus after the first real backup (carry to T15).
Ruling: ⚠️ /etc/pluto/run-deadman-url readable by pluto-prod (root:pluto-prod 640) and timer-enable rules — carry to T7 dispatch; systemd-analyze verify on venus — carry to T9 handoff.
Task 6: fix round 1 dispatched (resume sa-0-8e725bd2), FIX_BASE 25fc6f3: WAL sidecar owner guard, ping --output/--proto, stray .partial
Task 6: fix round 1 implementer DONE 9a53864 (139 tests); dispatched re-reviewer, range 25fc6f3..9a53864
Task 6: fix round 1/5 (3 addressed, 1 new Important — root chown/chmod --reference symlink TOCTOU in pluto-prod's dir; also root mode=ro sqlite open creates/follows -shm there; commits 25fc6f3..9a53864)
Ruling: redesign the backup read — root never opens/stats/chowns under /home/pluto-prod; a fixed SNAP script runs as pluto-prod via runuser (.backup into a private incoming/backup.XXXXXX, tar DB+config+reports to stdout); root validates members, integrity_checks its own -xO copy, encrypts, uploads. Deviates from the spec's literal step 1 (root sqlite3 .backup) for a root-escalation fix; bundle layout unchanged — costs a spec wording update (carry to final review / spec edit).
Task 6: fix round 2 dispatched (resume sa-0-8e725bd2), FIX_BASE 9a53864
Task 6: fix round 2 implementer DONE_WITH_CONCERNS 4511c31 (141 tests); dispatched re-reviewer, range 9a53864..4511c31
Task 6: fix round 2/5 (1 addressed, 0 open — runuser snapshot redesign; commits 9a53864..4511c31)
Task 6: minor (deferred): SNAP stdout is a direct fd to root's bundle.tar (ptrace_scope=0 could rewrite after the check; harden with '| cat >'); tar -xOf failure exits 2 not 1; no stream size cap; integrity_check accepts a tiny hostile DB; a symlink under reports/ fails every backup (by design)
Task 6: carry to T9/T10: verify on venus runuser PATH resolves sqlite3/tar and the backup bundle is pluto-prod-sourced; systemd-analyze verify the units
Spec amended for the backup read step (Backups steps 1-3) and committed; re-sync pending.
Task 6: complete (commits 2ff2d4b..4511c31, review clean)
Spec re-synced after the backup amendment (718d990).
Ruling: pluto-host.sh SELF-CHECK adds sshd -T permituserenvironment=no, no acceptenv matching PLUTO*/*, authorized_keys one restrict,command= line with no environment=, run-deadman-url root:pluto-prod 640 — closes T4's test-hook reachability ⚠️ — costs nothing.
Task 7: dispatched implementer sa-0-6f0286c5, BASE 718d990
Task 7: implementer DONE_WITH_CONCERNS e51c4c2 (harness 282/0 incl. 141 py, npm 228)
Ruling: URL files accepted without --enable-backups — intended (T11 stores both URLs before cutover while backups stay off).
Ruling: pgbackrest.conf presence check requires key=<non-blank> with no spaces — Orion's template and pluto-backup's ini() use that form — costs a refused --enable-backups if Mike hand-edited with spaces.
Task 7: dispatched reviewer, range 718d990..e51c4c2
Task 7: review Needs fixes (2 Important: REPLACE_ME pgbackrest values pass --enable-backups; root path-ops (chmod/chown/mktemp) inside pluto-prod's home follow symlinks / race)
Ruling: root never path-ops inside /home/pluto-prod; under-home dirs/files are created as pluto-prod via runuser (mktemp+chmod+mv in the target dir); any symlink among managed under-home paths refused in preflight; root keeps only the home dir itself (parent /home root-owned, chown -h) and paths outside the home — costs a refused re-run if a managed path was replaced by a link (correct).
Ruling: --enable-backups refuses any REPLACE_ME in pgbackrest.conf (Orion parity).
Task 7: carry to T9: Mike pastes the full first real-run output; check every SELF-CHECK PASS line against the spec list.
Task 7: fix round 1 dispatched (resume sa-0-6f0286c5), FIX_BASE e51c4c2; minors m1-m5 included
Task 7: fix round 1 implementer DONE_WITH_CONCERNS 938d6ba (harness 356/0); dispatched re-reviewer, range e51c4c2..938d6ba
Task 7: fix round 1/5 (7 addressed, 0 open — REPLACE_ME refusal, runuser-only under-home writes + symlink preflight, m1-m5; commits e51c4c2..938d6ba)
Task 7: minor (deferred): read-side TOCTOU — root cmp/diff/self-check reads follow a parent swapped after preflight (dry-run show_diff could print another file's lines for authorized_keys/units; writes stay pluto-prod); lib.sh:7 contract comment stale; user_ensure_dir lacks umask 077 (cosmetic); REPLACE_ME test uses hand-written lines; write_file_once unused
Task 7: complete (commits 718d990..938d6ba, review clean)
Task 8: dispatched implementer sa-0-814f1713, BASE 938d6ba (carries: deploy window, runs-not-status, load tar recipe, sql-ro quoting)
Task 8: implementer hit HTTP 429 after writing docs/ops/venus.md (uncommitted); resumed sa-0-814f1713 to finish README, verification, report, commit
Task 8: implementer DONE_WITH_CONCERNS bc53e1f (npm 228; verbs verified against fakes)
Finding (T8, against T5 code): load fails on a real WAL-mode .backup copy — read-only integrity_check leaves -shm (32K) + empty -wal in the work dir -> ENOTEMPTY; controller reproduced with python sqlite3.
Ruling: fix in v_load (refuse non-empty -wal, unlink empty sidecars after integrity_check), not a runbook journal_mode step — the cutover load is one-shot — costs a failed cutover load if left to docs.
Ruling: T8 concerns 2-4 — runbook uses select ... from pragma_integrity_check (fine); runs-missing exit 1 already ruled; timer-after-07:00-doesn't-fire proven by the T6 step 5 probe.
Task 5 follow-up dispatched (resume sa-0-c0e844ac), BASE bc53e1f; T8 review waits for it
Task 5 follow-up: DONE eccd498 (143 py, npm 228); dispatched T8+follow-up reviewer, range 938d6ba..eccd498
Task 8 + T5 follow-up: review Approved (reviewer sa-0-08a1fc09), spec ✅; ⚠️ provisioning README step 5 said URL files with --enable-backups at cutover (conflicts with plan/spec)
Ruling: fix the provisioning README run order + minors 2-5 (first-enable last_trigger pre-check, restore transfer steps, deploy-key wording, --out/--tarball) in a docs-only round now — Mike follows these docs at T9/T11/T14.
Task 8: minor (deferred): non-regular-sidecar refusal in drop_ro_sidecars has no test
Task 8: docs fix round dispatched (resume sa-0-814f1713), FIX_BASE eccd498
Task 8: docs fix round DONE 1dbcc16 — controller read the diff (README run order split 5/6, deploy-key wording, last_trigger pre-check, restore steps, --out/--tarball); no re-review dispatched for a docs-only diff whose items were all reviewer-specified
Task 8: complete (commits 938d6ba..1dbcc16, review clean)
Phase A code complete at 1dbcc16. Controller verification: vitest 228/228, typecheck ok, provision harness 356/0 (incl. 143 py), release harness 133/0, /usr/bin/python3 unittest OK. 31 files, +8029.
Final whole-branch review: dispatched sa-0-a142c76b, range 38b7b39..1dbcc16
Final review (sa-0-a142c76b): Ready with fixes. 0 Critical; 2 Important (I1 Task 9 snapshot path wrong + 3 inconsistent procedures; I2 no self-check for python3 tarfile.data_filter); 8 Minor. Real-CLI end-to-end Phase A flow passed on a scratch .backup of the live 30 MB DB (counts equal, board byte-equal). All ledger deferred minors triaged 'can wait'.
Ruling: canonical snapshot = uranus git archive | tar --strip-components=2 into /home/hermes/pluto-provision-<sha>; Mike scp -r to venus /tmp/pluto-provision; run from there.
Ruling: fix all 8 minors in the one fix wave (m1 deploy retry->switch, m2 plan text, m3 status timer.stamp for the pre-check, m4 emit BrokenPipe, m5 load schema compare refusing newer, m6 backup reports/ rule = load's, m7 runuser children off Mike's tty, m8 timer.enabled enabled*).
Final fix wave: dispatched sa-0-1345c15c, FIX_BASE 1dbcc16
Final fix wave: DONE_WITH_CONCERNS abe1bf9 (vitest 228, provision 386/0, release 145/0, py 152); dispatched scoped re-review, range 1dbcc16..abe1bf9
Final re-review (sa-0-e20b54b3): all 10 findings ADDRESSED, no new Critical/Important. Verified live reports/ = 74 flat .md regular files (m6 safe for tonight).
Task final: parked — deploy.sh <older installed tag> now switches (switch has no schema-downgrade guard; rollback has one) — Ruling: forward deploys only in Phase A/B and the runbook routes going back through rollback; carry a downgrade guard to the Phase B T13 re-check — costs an unguarded downgrade if someone deploys an old tag by hand.
Task final: parked — lib.sh:259-262 comment says HOME_USER children never hold Mike's terminal; runuser without --pty may not setsid, so /dev/tty stays openable — Ruling: fds are detached and Ubuntu sudo use_pty is on; soften the comment in Phase B — costs a misleading comment.
Ruling: SDD workspace is kept (not deleted) — Phase B Tasks 12-16 continue under this plan and ledger after RET-208 merges.
Task 9 step 1: PR https://github.com/masha256/pluto/pull/3 opened at abe1bf9 (branch pushed over HTTPS). Awaiting Mike's merge.
Task 9 (2026-12-04): PR #3 merged as 4b7d7fb (with RET-208 merged into main first). Snapshot /home/hermes/pluto-provision-4b7d7fb (pluto-remote sha256 ce633afb…963f); deploy key ~/.ssh/pluto-prod_ed25519 (SHA256:I7YDj6Nx…fXs) already created.
Task 9: Mike ran pluto-host.sh (first run, no --deploy-key/URL files): SELF-CHECK 33 passed, 0 failed — controller recount of the self-check for that flag set = 33 exactly. ssh with the deploy key: Permission denied (expected, key not yet installed). Next: Mike re-runs with --deploy-key.
Carry: systemd-analyze verify of the user units after the first deploy (ExecStart needs %h/current).
Task 9: Mike re-ran with --deploy-key; ssh status over the key OK (release null, timer disabled, stamp false); forced command refused 'cat install/.env' (not an allowed verb).
Task 10 (2026-12-04 13:20 PST, after Gordon's 07:16 run): tag pluto-2026.12.04.1 (annotated, 4b7d7fb, pushed HTTPS, ls-remote ok). build.sh rc 0: vitest 433, py 152, sha256 a05d97d3…9926, RELEASE schema 7. deploy.sh: from none, schema none -> none, timer disabled.
Task 10: load of scratch .backup of Gordon's live DB (33 MB tar, sha 653f3666…d124): ok, counts == uranus db counts on all 11 tables (Python), db_schema 6, release_schema 7. status: db_schema 6, timer disabled. sql-ro integrity_check ok. board --day 2026-12-04 result == pluto board on the scratch copy (deep-equal). board migrated venus DB 6->7 as documented (m5). Scratch deleted; JSON evidence in workspace ret-209-sdd/.
Task 10: complete. Task 11 waits on Mike (webhook + healthchecks URLs; he has no secrets handy 2026-12-04). Carry: systemd-analyze verify (Mike, any time).
Task 11: Mike steps done 2026-12-04 (webhook ok, SELF-CHECK 38/0). Pending: lifecycle confirmation, OAuth token before T13.
T13 early check (2026-12-04): Mike added OAuth token; pluto-remote probe on pluto-2026.12.04.1 -> ok, credential oauth, model claude-opus-5-5, 743 ms. Version source = pinned fallback until T12.
Phase B (2026-12-04, Mike: go). Worktree .worktrees/ret-209-phase-b on origin/main 4b7d7fb.
Ruling: T12 (RET-232) superseded by RET-208's RET-223 (6127475, merged): resolver already takes the higher of claude --version and npm latest (5 s, x.y.z only), fallback 2.1.332, lazily per factory (once per process), never under --dry-run, and a 400 version rejection is classified with the sent version + 'set PLUTO_CLAUDE_CODE_VERSION'. Only the stderr/transcript source line is missing — cosmetic, since the failure detail names the version. Close T12 without code — costs a less obvious log line if a version rejection ever happens.
Ruling: T13 (RET-237) satisfied by the T10 deploy: pluto-2026.12.04.1 = main HEAD 4b7d7fb, includes pluto run/runs/agent probe; probe ok (oauth, opus-5-5). The 'schema 6 -> 7 + predeploy' expectation is moot (venus DB was test data); at cutover the loaded schema-6 DB is migrated by an immediate board call tonight, not at 07:00.
Ruling: Mike's 'go' answered a message listing T12->T16 in order, so it covers the T14 cutover; Gordon's cron pause is reversible (fallback in T15).
T14 (2026-12-04 ~14:00 PST): Gordon cron 6444460eebe6 paused (listed [paused]). Fresh .backup of Gordon live DB + config + 79 reports (flat .md), tar sha 65f7346c…2f2f. load ok: counts == source on all 11 tables, db_schema 6, release 7; test data moved to install.replaced-20261204T220131Z. board --day 2026-12-04 ok (49 markets) migrated DB to 7; integrity ok; max(schema_migrations)=7.
T14: timer enable ok -> enabled, active, next_elapse Sat 2026-12-05 15:00 UTC (07:00 PST), no catch-up (service inactive, last_run null). stamp now true. Pending: Mike --enable-backups; lifecycle confirmation.
T14: Mike ran --enable-backups: SELF-CHECK 40/0. 40 not 41 because 'pluto-run.timer is disabled' becomes a note once the timer is enabled (lib.sh:475); 38 - 1 + 3 = 40, correct. T14 complete except lifecycle confirmation.
T15 (2026-12-09): venus runs 12-05..12-08 all ok, posted 1. Gordon cron 6444460eebe6 archived (RET-209-removed-cron.json) + removed on Mike's go; gone from cron list and jobs.json. Note: removed before the restore drill (runbook had said drill first); Gordon's workspace copy (frozen 12-04) remains a last-resort fallback.
T16 RET-233: PR #4 324b0b7 (PROMPT.md deleted, docs test/README/EXAMPLE/REVIEW/render comment, runbook cutover done + venus-only fallback). vitest 433, typecheck ok. RET-209 -> In Review.
Open: backups in bucket (Mike), restore drill, lifecycle rule; parked: switch downgrade guard, lib.sh comment.
