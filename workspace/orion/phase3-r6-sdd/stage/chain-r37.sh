#!/bin/bash
# Wait for the in-flight app job to end, deploy orion-2026.12.10.1 to stage, then the full runner (curve first, then app).
W=/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-sdd/stage
S="ssh -i /home/hermes/.ssh/orion-stage_ed25519 -o IdentitiesOnly=yes orion-stage@192.168.0.12"
while $S jobs 2>/dev/null | grep -q '"status": "running"\|"status": "queued"'; do sleep 60; done
echo "stage idle $(date -u +%T)"
cd /home/hermes/git/orion/.worktrees/rel-orion-2026.12.10.1 && scripts/release/deploy.sh stage orion-2026.12.10.1 > $W/../deploy-stage-2026.12.10.1.log 2>&1; rc=$?; echo "deploy exit $rc"; grep -A3 "== deploy report" $W/../deploy-stage-2026.12.10.1.log
[ $rc -eq 0 ] || exit 1
$S status | sed -n 5,6p
mv $W/r6-backfill-stage.log $W/r6-backfill-stage-run7.log
echo "full runner start $(date -u +%T)"
tools/phase3-proof/r6-backfill.sh stage < /dev/null > $W/r6-backfill-stage.log 2>&1; echo "runner exit $?"
tail -25 $W/r6-backfill-stage.log | cut -c1-400
