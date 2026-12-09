#!/bin/bash
# After the no-Mayhem runner exits: deploy .3 to stage (daemon idle only), then the full runner from .3 once the window is open.
W=/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-sdd/stage
S="ssh -i /home/hermes/.ssh/orion-stage_ed25519 -o IdentitiesOnly=yes orion-stage@192.168.0.12"
while kill -0 1984597 2>/dev/null; do sleep 30; done
echo "runner exited $(date -u +%T)"; tail -3 $W/r6-backfill-stage.log | cut -c1-300
mv $W/r6-backfill-stage.log $W/r6-backfill-stage-run3.log
for i in $(seq 1 60); do $S jobs 2>/dev/null | grep -q '"status": "running"' || break; echo "job running, wait"; sleep 60; done
cd /home/hermes/git/orion/.worktrees/rel-orion-2026.12.09.3 && scripts/release/deploy.sh stage orion-2026.12.09.3 > $W/../deploy-stage-2026.12.09.3.log 2>&1; rc=$?; echo "deploy exit $rc"; grep -A3 "== deploy report" $W/../deploy-stage-2026.12.09.3.log
[ $rc -eq 0 ] || exit 1
$S status | sed -n 5,6p
# quiet window 13:00-14:30Z: wait it out
while h=$(date -u +%H%M); [ $h -ge 1300 ] && [ $h -lt 1432 ]; do sleep 60; done
echo "full runner start $(date -u +%T)"
tools/phase3-proof/r6-backfill.sh stage < /dev/null > $W/r6-backfill-stage.log 2>&1; echo "runner exit $?"
tail -25 $W/r6-backfill-stage.log | cut -c1-400
