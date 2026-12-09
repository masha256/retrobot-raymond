#!/bin/bash
# Stage step 3 (deploy.md R6 block) launched by the controller: waits for the stage backfill gate (04:45Z), then runs
# r6-backfill.sh stage from the release worktree. stdin is /dev/null: the purge's "Type yes" reads EOF => nothing purged;
# the purge runs in a separate attended call after Mike's orion-host.sh re-run.
cd /home/hermes/git/orion/.worktrees/rel-orion-2026.12.09.2
while [ $(date -u +%H%M) -lt 0446 ]; do sleep 30; done
echo "start $(date -u +%FT%TZ)"
tools/phase3-proof/r6-backfill-nomayhem.sh stage < /dev/null
echo "exit $?"
