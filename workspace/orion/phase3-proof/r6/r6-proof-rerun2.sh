#!/bin/bash
# R6 proof rerun 2 (copy only): re-measure terminal (R31 USDC leg, dc0a230) and mayhem (R29 minors / R18 inflow check, 25896b3)
# over 2026-12-01..yesterday on the existing copy; rebuild the PUMP reports and acceptance. Prod is not touched.
set -u
stop() { echo "STOP: $*"; exit 1; }
OUT=/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-proof/r6
NEW=/home/hermes/git/orion/.worktrees/proof-new-e98d8cc
P=$(cat $OUT/copy-dir.txt); [ -d $P/new ] || stop "copy gone"
n() { ORION_HOME=$P/new ORION_ENV_FILE=$P/new/.env node $NEW/dist/cli/index.js "$@"; }
S=$(grep '^ORION_DB_SCHEMA=' $P/new/.env | cut -d= -f2)
Q() { psql 'postgresql://orion_dev@/orion_dev?host=/var/run/postgresql' -qAtF $'\t' -c "set search_path=$S; $1"; }
Y=$(python3 -c "import json;print(json.load(open('$OUT/days.json'))['yesterday'])"); D=$(python3 -c "import json;print(json.load(open('$OUT/days.json'))['D'])"); D91=$(python3 -c "import json;print(json.load(open('$OUT/days.json'))['D91'])")
mkdir -p $OUT/rerun2/fetch $OUT/rerun2/new $OUT/rerun2/diff
echo "(copy pump.yaml refreshed to dc0a230)"; echo "== new=$(git -C $NEW log --oneline -1) $(date -u +%T)"
for ms in flow_usd.terminal_fees:contract_state flow_usd.mayhem_fees:log_scan; do
  m=${ms%%:*}; st=${ms#*:}
  for id in $(Q "select id from anomalies where asset_id='pump' and status='open' and metric_key='$m'"); do
    n data resolve $id --note "R6 proof copy: re-measuring $m with dc0a230 (R31/R29)" > /dev/null || stop "resolve $id"; echo "resolved anomaly #$id"
  done
  n data purge pump --metric $m --source-type $st --until $(date -u -d "$Y +1 day" +%F) --json > $OUT/rerun2/purge-$m-dry.json 2>&1 || stop "$m dry"
  python3 -c "import json,sys; d=json.load(open(sys.argv[1])); n=sum(x['observations'] for x in d['perMetric']); print('purged',n); sys.exit(0 if n==7 else 1)" $OUT/rerun2/purge-$m-dry.json || stop "$m purge count != 7"
  n data purge pump --metric $m --source-type $st --until $(date -u -d "$Y +1 day" +%F) --yes --json > $OUT/rerun2/purge-$m-yes.json 2>&1 || stop "$m purge"
  s=$(date +%s)
  n data fetch pump --metric $m --backfill-days 7 --json > $OUT/rerun2/fetch/$m.json 2> $OUT/rerun2/fetch/$m.stderr; rc=$?
  oc=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('outcome'))" $OUT/rerun2/fetch/$m.json 2>/dev/null)
  echo "$m exit $rc outcome $oc $(( $(date +%s)-s ))s"
  [ $rc -eq 0 ] && [ "$oc" = "ok" ] || stop "$m fetch failed"
done
Q "select kind, dedupe_key, left(detail_json::text, 400) from anomalies where asset_id='pump' and status='open' and (dedupe_key like '%terminal%' or dedupe_key like '%mayhem%') order by 2" > $OUT/rerun2/anomalies.tsv
Q "select (observed_at - interval '1 day')::date, round(value::numeric,2), round(amount::numeric,4), left(source_detail,0) from observations where asset_id='pump' and metric_key in ('flow_usd.terminal_fees') and superseded_by is null order by 1" > $OUT/rerun2/terminal-rows.tsv
for f in pump pump-91; do :; done
n report yield pump --day $D --json > $OUT/rerun2/new/pump.json || stop "report"
n report yield pump --day $D91 --json > $OUT/rerun2/new/pump-91.json || stop "report91"
n report yield pump --day $Y > $OUT/rerun2/new/pump-yesterday.txt 2>&1
SQL=$(python3 $NEW/tools/phase3-proof/r6_acceptance.py --print-sql | sed 's/\$\$/'"'"'/g')
Q "select coalesce(json_agg(t), '[]') from ($SQL) t" > $OUT/rerun2/rows.json || stop "rows"
python3 $NEW/tools/phase3-proof/r6_acceptance.py $OUT/rerun2/rows.json $OUT/dl-revenue.json 2026-12-01..$Y > $OUT/rerun2/acceptance.txt; echo "acceptance exit $?"
echo "ALL DONE $(date -u +%T)"
