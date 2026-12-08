#!/bin/bash
# Phase 3 R6 proof (plan Task 10 / RET-273, controller): read-only prod copy -> old (orion-2026.12.07.1, 6066d48) vs new
# (e98d8cc, proof-new-e98d8cc) reports at D (today-2 UTC) and D-91 for all 13 assets; on the COPY only: backfill PUMP's six
# first-party revenue lines over 2026-12-01..yesterday (ruling R28; Solana RPC live, read-only), refill the burn pair over
# 9 days (repairs the 11-30T06:00Z price hour), purge flow_usd.llama_revenue and the 363+363 DefiLlama-filled burn rows
# (--until 2026-10-17, R13), re-run reports, flatdiff with an empty allowlist, the DEV-ONLY DefiLlama acceptance table.
# RESUME variant: reuses the copy and the old/newpre reports from run 1; prod is not touched.
# Prod is only read (prod_copy.py via sql-ro), and only in the first step, which refuses inside 20:45Z-02:45Z.
set -u
stop() { echo "STOP: $*"; exit 1; }
A="aero cake crv cvxcrv hype link lit pump sdcrv sky uni vvv ycrv"
NEWM="flow_usd.mayhem_fees flow_usd.terminal_fees flow_usd.pumpswap_fees_sol flow_usd.pumpswap_fees_usdc flow_usd.curve_fees flow_usd.app_fees"
OUT=/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-proof/r6
OLD=/home/hermes/git/orion/.worktrees/proof-old-6066d48
NEW=/home/hermes/git/orion/.worktrees/proof-new-e98d8cc
[ -f $OLD/dist/cli/index.js ] && [ -f $NEW/dist/cli/index.js ] || stop "old or new dist missing"
[ -f $OUT/copy-dir.txt ] || stop "no copy"
P=$(cat $OUT/copy-dir.txt); [ -d $P/new ] || stop "copy $P gone"
mkdir -p $OUT/fetch-r1 && mv $OUT/fetch/* $OUT/fetch-r1/ 2>/dev/null
echo "== RESUME on copy $P with new=$(git -C $NEW log --oneline -1) $(date -u +%T)"
n() { ORION_HOME=$P/new ORION_ENV_FILE=$P/new/.env node $NEW/dist/cli/index.js "$@"; }
D=$(python3 -c "import json;print(json.load(open('$OUT/days.json'))['D'])"); D91=$(python3 -c "import json;print(json.load(open('$OUT/days.json'))['D91'])"); Y=$(python3 -c "import json;print(json.load(open('$OUT/days.json'))['yesterday'])")
S=$(grep '^ORION_DB_SCHEMA=' $P/new/.env | cut -d= -f2)
Q() { psql 'postgresql://orion_dev@/orion_dev?host=/var/run/postgresql' -qAtF $'\t' -c "set search_path=$S; $1"; }
echo "== stored-row counts before (kept from run 1 if present) $(date -u +%T)"
Q "select metric_key, source_type, (superseded_by is null) active, count(*), min(observed_at), max(observed_at) from observations where asset_id='pump' and metric_key in ('flow_usd.llama_revenue','flow_usd.buyback','flow_tokens.buyback') group by 1,2,3 order by 1,2,3" > $OUT/counts-before-resume.tsv || stop "counts"
Q "select ref, count(*) from price_hours where hour >= '2026-11-30' and hour < '2026-12-01' group by 1" > $OUT/price-hours-1130-before.tsv 2>/dev/null || true
echo "== DefiLlama dev-only reference pull $(date -u +%T)"
[ -s $OUT/dl-revenue.json ] || curl -sf 'https://api.llama.fi/summary/fees/pump?dataType=dailyRevenue' -o $OUT/dl-revenue.json || stop "DL pull"
NDAYS=$(( ( $(date -u -d $Y +%s) - $(date -u -d 2026-12-01 +%s) ) / 86400 + 1 ))
echo "== backfill $NDAYS days (2026-12-01..$Y) per line $(date -u +%T)"
for m in $NEWM; do
  s=$(date +%s)
  n data fetch pump --metric $m --backfill-days $NDAYS --json > $OUT/fetch/$m.json 2> $OUT/fetch/$m.stderr; rc=$?
  oc=$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d.get('outcome'))" $OUT/fetch/$m.json 2>/dev/null)
  echo "$m exit $rc outcome $oc $(( $(date +%s)-s ))s"
  [ $rc -eq 0 ] && [ "$oc" = "ok" ] || stop "$m fetch failed (see fetch/$m.*)"
done
echo "== burn pair 9 days (11-30 price hour repair) $(date -u +%T)"
s=$(date +%s)
n data fetch pump --metric flow_usd.buyback --metric flow_tokens.buyback --backfill-days 9 --json > $OUT/fetch/buyback.json 2> $OUT/fetch/buyback.stderr; rc=$?
echo "buyback exit $rc $(( $(date +%s)-s ))s"; [ $rc -eq 0 ] || stop "buyback fetch failed"
Q "select metric_key, count(*), min((observed_at - interval '1 day')::date), max((observed_at - interval '1 day')::date), round(sum(value)::numeric,2), round(sum(amount)::numeric,4) from observations where asset_id='pump' and metric_key like 'flow_usd.%' and superseded_by is null and observed_at > '2026-11-28' group by 1 order by 1" > $OUT/new-counts.tsv
Q "select kind, dedupe_key, severity, occurrences, left(detail_json::text, 300) from anomalies where asset_id='pump' and status='open' order by 1,2" > $OUT/anomalies-pump-open.tsv
echo "== purge on the copy $(date -u +%T)"
n data purge pump --metric flow_usd.llama_revenue --json > $OUT/purge/llama-dry.json 2>&1 || stop "llama dry exit $?"
n data purge pump --metric flow_usd.llama_revenue --yes --json > $OUT/purge/llama-yes.json 2>&1 || stop "llama --yes exit $?"
for m in flow_usd.buyback flow_tokens.buyback; do
  n data purge pump --metric $m --source-type contract_state --until 2026-10-17 --json > $OUT/purge/$m-dry.json 2>&1 || stop "$m dry exit $?"
  n data purge pump --metric $m --source-type contract_state --until 2026-10-17 --yes --json > $OUT/purge/$m-yes.json 2>&1 || stop "$m --yes exit $?"
done
Q "select metric_key, count(*), min(observed_at) from observations where asset_id='pump' and metric_key in ('flow_usd.llama_revenue','flow_usd.buyback','flow_tokens.buyback') group by 1 order by 1" > $OUT/purge/after.tsv
echo "== reports new (after) $(date -u +%T)"
for a in $A; do
  n report yield $a --day $D --json > $OUT/new/$a.json || stop "new $a"
  n report yield $a --day $D91 --json > $OUT/new/$a-91.json || stop "new $a-91"
done
n report yield pump --day $Y > $OUT/new/pump-yesterday.txt 2>&1
n report yield pump --day $Y --json > $OUT/new/pump-yesterday.json 2>&1
echo '{"_comment": "empty: list every differing path"}' > $OUT/empty-allowlist.json
for a in $A; do for f in $a $a-91; do
  python3 $NEW/tools/phase3-proof/flatdiff.py $OUT/old/$f.json $OUT/new/$f.json --allow $OUT/empty-allowlist.json --asset $a --json > $OUT/diff/$f.json
  python3 $NEW/tools/phase3-proof/flatdiff.py $OUT/old/$f.json $OUT/newpre/$f.json --allow $OUT/empty-allowlist.json --asset $a --json > $OUT/diff/pre-$f.json
done; done
echo "== acceptance (dev-only) $(date -u +%T)"
SQL=$(python3 $NEW/tools/phase3-proof/r6_acceptance.py --print-sql | sed 's/\$\$/'"'"'/g')
Q "select coalesce(json_agg(t), '[]') from ($SQL) t" > $OUT/rows.json || stop "rows export"
python3 $NEW/tools/phase3-proof/r6_acceptance.py $OUT/rows.json $OUT/dl-revenue.json 2026-12-01..$Y --json > $OUT/acceptance.json; echo "acceptance exit $?"
python3 $NEW/tools/phase3-proof/r6_acceptance.py $OUT/rows.json $OUT/dl-revenue.json 2026-12-01..$Y > $OUT/acceptance.txt
echo "ALL DONE $(date -u +%T)"
