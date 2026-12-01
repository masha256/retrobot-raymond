#!/bin/bash
# One-asset revenue-source swap proof on a read-only prod copy (controller only). Copy to
# workspace/orion/phase3-proof/<release>/<release>-proof.sh and fill the CONFIG block.
# Order matters: reports old+newpre -> backfill the NEW series (reads stored history of the old series) ->
# purge the old series -> reports new -> flatdiff every asset (empty allowlist) -> dev-only acceptance.
# Lessons baked in:
#  - OLD = a fresh detached `proof-old-<sha>` worktree at the prod tag (npm ci && npm run build); never build in the
#    `rel-*` worktree deploy.sh uses. NEW = detached `proof-new-<sha>` at the branch head; rebuild it after every fix.
#  - Refuse prod's write slots (prod_copy.py is many READ ONLY txns, not a snapshot).
#  - Backfill BEFORE purge when the new adapters read the old series as history.
#  - Check `outcome` in the fetch JSON, not only the exit code (fetch exits 0 with outcome failed).
#  - Never pipe this script through head; log to a file and read it after. Move a finished run dir aside before re-running.
#  - When done: cleanup.py "$(cat $OUT/copy-dir.txt)" (drops the p2proof_* schema and the scratch dir).
set -u
stop() { echo "STOP: $*"; exit 1; }
# ---- CONFIG ----
ASSET=hype
NEWM="flow_usd.new_a flow_usd.new_b level_x"          # new series (+ raw-state levels)
OLDM="flow_usd.old_a flow_usd.old_b"                   # series to purge on the copy
HIST_START=2026-09-29                                   # first day the new series must cover
OUT=/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-proof/rN
OLD=/home/hermes/git/orion/.worktrees/proof-old-SHA
NEW=/home/hermes/git/orion/.worktrees/proof-new-SHA
ACCEPT=""   # optional: command line for the release's dev-only acceptance tool
# ---- guards ----
nowmin=$(( 10#$(date -u +%H) * 60 + 10#$(date -u +%M) ))
{ [ $nowmin -ge $((20*60+45)) ] || [ $nowmin -lt $((2*60+45)) ]; } && stop "inside the prod nightly window"
hm=$(TZ=America/Los_Angeles date +%H%M); [ "$hm" -ge 0500 ] && [ "$hm" -lt 0630 ] && stop "inside 05:00-06:30 PT"
mm=$(date -u +%M); [ "$mm" -ge 10 ] && [ "$mm" -lt 25 ] && stop "inside the hourly levels slot"
A="aero cake crv cvxcrv hype link lit pump sdcrv sky uni vvv ycrv"
[ -f $OLD/dist/cli/index.js ] && [ -f $NEW/dist/cli/index.js ] || stop "old or new dist missing"
[ -e $OUT/old ] && stop "$OUT already holds a run: move it aside first"
mkdir -p $OUT/old $OUT/newpre $OUT/new $OUT/diff $OUT/purge $OUT/fetch
P=${TMPDIR:?}/copy-$(date -u +%Y%m%dT%H%M%SZ); echo "$P" > $OUT/copy-dir.txt
P2_PROD_SSH='-i /home/hermes/.ssh/orion-prod_ed25519 -o IdentitiesOnly=yes orion-prod@192.168.0.12' \
  python3 $NEW/tools/phase2-proof/prod_copy.py "$P" $OLD $NEW > $OUT/prod_copy.log 2>&1 || stop "prod_copy (see log)"
o() { ORION_HOME=$P/old ORION_ENV_FILE=$P/old/.env node $OLD/dist/cli/index.js "$@"; }
n() { ORION_HOME=$P/new ORION_ENV_FILE=$P/new/.env node $NEW/dist/cli/index.js "$@"; }
n db migrate --json > $OUT/migrate-new.json 2>&1 || stop "new migrate"
# prices of off-chain venues need the Ethereum USD feed: copy the RPC URLs (never print them)
grep -E '^ORION_(ETH|BNB|BASE|SOL)_RPC_URL=' /home/hermes/git/orion/.env >> $P/new/.env || stop "rpc urls"; chmod 600 $P/new/.env
D=$(date -u -d '2 days ago' +%F); D91=$(date -u -d "$D -91 days" +%F); Y=$(date -u -d yesterday +%F)
for a in $A; do for d in $D $D91; do s=$([ $d = $D ] && echo "" || echo -91)
  o report yield $a --day $d --json > $OUT/old/$a$s.json || stop "old $a$s"
  n report yield $a --day $d --json > $OUT/newpre/$a$s.json || stop "newpre $a$s"; done; done
S=$(grep '^ORION_DB_SCHEMA=' $P/new/.env | cut -d= -f2)
Q() { psql 'postgresql://orion_dev@/orion_dev?host=/var/run/postgresql' -qAtF $'\t' -c "set search_path=$S; $1"; }
NDAYS=$(( ( $(date -u -d $Y +%s) - $(date -u -d $HIST_START +%s) ) / 86400 + 1 ))
MARGS=""; for m in $NEWM; do MARGS="$MARGS --metric $m"; done
n data fetch $ASSET $MARGS --backfill-days $NDAYS --json > $OUT/fetch/run.json 2> $OUT/fetch/run.stderr || stop "fetch exit"
oc=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('outcome'))" $OUT/fetch/run.json)
[ "$oc" = ok ] || stop "fetch outcome $oc"
# per-day basis counts: covered day = observed_at - 1 day for daily flow rows
Q "select metric_key, coalesce(coverage->>'basis','-'), count(*), min((observed_at - interval '1 day')::date), max((observed_at - interval '1 day')::date), round(sum(value)::numeric,2) from observations where asset_id='$ASSET' and superseded_by is null and period_days=1 group by 1,2 order by 1,2" > $OUT/new-counts.tsv
Q "select kind, dedupe_key, severity, left(detail_json::text,300) from anomalies where asset_id='$ASSET' and status='open' order by 1,2" > $OUT/anomalies-open.tsv
PARGS=""; for m in $OLDM; do PARGS="$PARGS --metric $m"; done
n data purge $ASSET $PARGS --json > $OUT/purge/dry.json 2>&1 || stop "purge dry"
n data purge $ASSET $PARGS --yes --json > $OUT/purge/yes.json 2>&1 || stop "purge --yes"
for a in $A; do n report yield $a --day $D --json > $OUT/new/$a.json && n report yield $a --day $D91 --json > $OUT/new/$a-91.json || stop "new $a"; done
echo '{"_comment": "empty: list every differing path"}' > $OUT/empty-allowlist.json
for a in $A; do for f in $a $a-91; do
  python3 $NEW/tools/phase3-proof/flatdiff.py $OUT/old/$f.json $OUT/new/$f.json --allow $OUT/empty-allowlist.json --asset $a --json > $OUT/diff/$f.json
done; done
[ -n "$ACCEPT" ] && eval "$ACCEPT"
echo "ALL DONE $(date -u +%T)"
