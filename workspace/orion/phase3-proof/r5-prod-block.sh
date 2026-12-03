#!/bin/bash
# Phase 3 R5 PROD release block (docs/ops/deploy.md "Phase 3 R5 release", steps 2-5; step 1 before/ already saved).
# Mike's go: "Prod now" (RET-21, 2026-12-03). Exits at the first deviation.
set -u
TAG=orion-2026.12.01.1
T=/home/hermes/git/orion/.worktrees/rel-orion-2026.12.01.1
W=~/r5-prod; D=$(cat $W/day.txt)
K=(-n -i /home/hermes/.ssh/orion-prod_ed25519 -o IdentitiesOnly=yes orion-prod@192.168.0.12)
A="aero cake crv cvxcrv hype link lit pump sdcrv sky uni vvv ycrv"
stop() { echo "STOP: $*"; exit 1; }
cd $T || stop "no release worktree"
[ "$(git -C /home/hermes/git/orion rev-parse HEAD)" = 70d60cb1d4f08fd72e192aeb10ca1467629496ce ] || stop "main checkout not at 70d60cb (allowlist)"
[ "$(git rev-parse HEAD)" = "$(git rev-parse $TAG^{commit})" ] || stop "worktree not at $TAG"
[ -s ~/orion-releases/$TAG.tgz ] || stop "no release tarball ~/orion-releases/$TAG.tgz (build not done)"
[ $(ls $W/before/*.json | wc -l) -eq 13 ] || stop "before/ incomplete"
echo "== 2 deploy $(date -u +%T)"
scripts/release/deploy.sh prod $TAG > $W/deploy.log 2>&1 || stop "deploy.sh exit $? (see $W/deploy.log)"
sed -n '/== deploy report/,$p' $W/deploy.log | head -30
grep -q "migrations applied: none" $W/deploy.log || stop "deploy report does not say migrations applied: none"
ssh "${K[@]}" status > $W/status-after.txt; grep -q "current: releases/$TAG" $W/status-after.txt || stop "status current is not $TAG"
sleep 20; ssh "${K[@]}" logs 30 > $W/logs-after.txt
grep -q "release $TAG" $W/logs-after.txt || stop "no daemon line on $TAG in logs 30"
grep -q "ORION ALERT" $W/logs-after.txt && stop "ORION ALERT in logs 30"
grep "daemon started" $W/logs-after.txt | tail -1
echo "== 3 backfill, verify, purge $(date -u +%T)"
echo yes | $T/tools/phase3-proof/r5-backfill.sh prod --expect-purge 801 || stop "r5-backfill.sh exit $?"
echo "== 4 gate (D=$D) $(date -u +%T)"
mkdir -p $W/after $W/flatdiff; fail=0
for a in $A; do
  ssh "${K[@]}" report yield $a --day $D > $W/after/$a.json || stop "after report $a"
  python3 $T/tools/phase3-proof/flatdiff.py $W/before/$a.json $W/after/$a.json --allow /home/hermes/git/orion/tools/phase3-proof/r5-allowlist.json --asset $a > $W/flatdiff/$a.txt; rc=$?
  echo "$a exit $rc: $(tail -1 $W/flatdiff/$a.txt)"; [ $rc -eq 0 ] || fail=1
done
echo "== 5 hype anomalies $(date -u +%T)"
ssh "${K[@]}" data anomalies hype > $W/anomalies-hype.json; head -c 3000 $W/anomalies-hype.json; echo
[ $fail -eq 0 ] || stop "gate: a flatdiff failed (see $W/flatdiff)"
echo "PROD BLOCK DONE $(date -u +%T)"
