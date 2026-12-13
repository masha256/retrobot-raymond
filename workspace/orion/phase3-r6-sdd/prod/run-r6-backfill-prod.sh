#!/bin/bash
# Prod step 3 (deploy.md R6 block), controller-run after Mike's "Go for prod" (2026-12-13).
# Runs r6-backfill.sh prod from the release worktree with stdin /dev/null, so the purge's "Type yes" reads EOF and
# NOTHING is purged here: the purge is a separate attended call after Mike's orion-host.sh re-run (--until verb).
# A timing STOP (backfill gate / RPC quiet window / fit) waits until r4_check.py says the window is open, then reruns
# (the script resumes per step). Any other STOP ends the loop for a human. The purge decline also ends it.
cd /home/hermes/git/orion/.worktrees/rel-orion-2026.12.12.1 || exit 2
DIR=/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-r6-sdd/prod
n=0
while :; do
  n=$((n+1)); L=$DIR/r6-backfill-prod-run$n.log
  until python3 tools/phase3-proof/r4_check.py window prod "$(date -u +%FT%TZ)" >/dev/null 2>&1; do sleep 300; done
  echo "run $n start $(date -u +%FT%TZ)" | tee -a $DIR/runner.log
  tools/phase3-proof/r6-backfill.sh prod < /dev/null > "$L" 2>&1
  rc=$?
  last=$(grep -E "STOP" "$L" | tail -1)
  echo "run $n exit $rc $(date -u +%FT%TZ): $last" | tee -a $DIR/runner.log
  [ $rc -eq 0 ] && break
  if echo "$last" | grep -qiE "gate|quiet window|window|fit|ends after|opens"; then sleep 300; continue; fi
  break
done
echo "runner done $(date -u +%FT%TZ)" >> $DIR/runner.log
