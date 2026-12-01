#!/bin/bash
# Phase 3 R5 proof (plan Task 7 / RET-255, controller): read-only prod copy -> old (orion-2026.11.30.2, 38f159c) vs new
# (046c799, dir proof-new-21702bb) reports at D (today-2 UTC) and D-91 for all 13 assets; on the COPY only: backfill HYPE's three new flows +
# two levels from 2026-09-29 (Hyperliquid info API live, read-only), purge af_buyback / revenue_proxy / af_buys_direct,
# re-run reports, flatdiff with an empty allowlist, and the DEV-ONLY DefiLlama acceptance table.
# Prod is only read (prod_copy.py via sql-ro). Refuses inside the prod nightly window (20:45Z-02:45Z), 05:00-06:30 PT and
# 16:30-17:15 PT. Stops at the first failure.
set -u
stop() { echo "STOP: $*"; exit 1; }
nowmin=$(( 10#$(date -u +%H) * 60 + 10#$(date -u +%M) ))
{ [ $nowmin -ge $((20*60+45)) ] || [ $nowmin -lt $((2*60+45)) ]; } && stop "inside the prod nightly window 20:45Z-02:45Z"
hm=$(TZ=America/Los_Angeles date +%H%M); [ "$hm" -ge 0500 ] && [ "$hm" -lt 0630 ] && stop "inside 05:00-06:30 PT"
[ "$hm" -ge 1630 ] && [ "$hm" -lt 1715 ] && stop "inside 16:30-17:15 PT"
mm=$(date -u +%M); [ "$mm" -ge 10 ] && [ "$mm" -lt 25 ] && stop "inside the hourly levels slot (:10-:25)"
A="aero cake crv cvxcrv hype link lit pump sdcrv sky uni vvv ycrv"
NEWM="flow_usd.af_fee_buys flow_usd.af_fee_inflow flow_usd.hype_burned af_hype_balance hype_supply_gross"
OLDM="flow_usd.af_buyback flow_usd.revenue_proxy flow_usd.af_buys_direct"
OUT=/home/hermes/.hermes/profiles/raymond/workspace/orion/phase3-proof/r5
OLD=/home/hermes/git/orion/.worktrees/proof-old-38f159c
NEW=/home/hermes/git/orion/.worktrees/proof-new-21702bb
[ -f $OLD/dist/cli/index.js ] && [ -f $NEW/dist/cli/index.js ] || stop "old or new dist missing"
[ -e $OUT/old ] && stop "$OUT already holds a run: move it aside first"
mkdir -p $OUT/old $OUT/newpre $OUT/new $OUT/diff $OUT/purge $OUT/fetch
P=${TMPDIR:?}/r5copy-$(date -u +%Y%m%dT%H%M%SZ)
echo "$P" > $OUT/copy-dir.txt
echo "== prod copy $(date -u +%T)"
P2_PROD_SSH='-i /home/hermes/.ssh/orion-prod_ed25519 -o IdentitiesOnly=yes orion-prod@192.168.0.12' \
  python3 $NEW/tools/phase2-proof/prod_copy.py "$P" $OLD $NEW > $OUT/prod_copy.log 2>&1 || stop "prod_copy exit $? (see prod_copy.log)"
o() { ORION_HOME=$P/old ORION_ENV_FILE=$P/old/.env node $OLD/dist/cli/index.js "$@"; }
n() { ORION_HOME=$P/new ORION_ENV_FILE=$P/new/.env node $NEW/dist/cli/index.js "$@"; }
n db migrate --json > $OUT/migrate-new.json 2>&1 || stop "new migrate exit $?"
# HYPE's price = Hyperliquid candle x the Chainlink USDC/USD feed on Ethereum: the new home needs the RPC URLs (never printed)
grep -E '^ORION_(ETH|BNB|BASE|SOL)_RPC_URL=' /home/hermes/git/orion/.env >> $P/new/.env || stop "rpc urls"
chmod 600 $P/new/.env
D=$(date -u -d '2 days ago' +%F); D91=$(date -u -d "$D -91 days" +%F); Y=$(date -u -d 'yesterday' +%F)
printf '{"D": "%s", "D91": "%s", "yesterday": "%s"}\n' $D $D91 $Y > $OUT/days.json
echo "== reports old + new (before backfill/purge) D=$D D91=$D91 $(date -u +%T)"
for a in $A; do
  o report yield $a --day $D --json > $OUT/old/$a.json || stop "old $a"
  o report yield $a --day $D91 --json > $OUT/old/$a-91.json || stop "old $a-91"
  n report yield $a --day $D --json > $OUT/newpre/$a.json || stop "newpre $a"
  n report yield $a --day $D91 --json > $OUT/newpre/$a-91.json || stop "newpre $a-91"
done
S=$(grep '^ORION_DB_SCHEMA=' $P/new/.env | cut -d= -f2)
Q() { psql 'postgresql://orion_dev@/orion_dev?host=/var/run/postgresql' -qAtF $'\t' -c "set search_path=$S; $1"; }
echo "== stored-row counts before $(date -u +%T)"
Q "select metric_key, source_type, (superseded_by is null) active, count(*), min(observed_at), max(observed_at) from observations where asset_id='hype' and metric_key in ('flow_usd.af_buyback','flow_usd.revenue_proxy','flow_usd.af_buys_direct','total_supply') group by 1,2,3 order by 1,2,3" > $OUT/counts-before.tsv || stop "counts"
echo "== DefiLlama dev-only reference pull $(date -u +%T)"
curl -sf 'https://api.llama.fi/summary/fees/hyperliquid?dataType=dailyHoldersRevenue' -o $OUT/dl-holders.json || stop "DL pull"
NDAYS=$(( ( $(date -u -d $Y +%s) - $(date -u -d 2026-09-29 +%s) ) / 86400 + 1 ))
MARGS=""; for m in $NEWM; do MARGS="$MARGS --metric $m"; done
echo "== backfill $NDAYS days (2026-09-29..$Y), history read before the purge $(date -u +%T)"
for i in 1 2 3; do
  s=$(date +%s)
  n data fetch hype $MARGS --backfill-days $NDAYS --json > $OUT/fetch/run-$i.json 2> $OUT/fetch/run-$i.stderr; rc=$?
  oc=$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d.get('outcome'))" $OUT/fetch/run-$i.json 2>/dev/null)
  echo "run $i exit $rc outcome $oc $(( $(date +%s)-s ))s"
  [ $rc -eq 0 ] && [ "$oc" = "ok" ] && break
  [ $i -eq 3 ] && stop "fetch failed 3 times (see fetch/run-*)"
  sleep 20
done
daycount() { Q "select count(distinct (observed_at - interval '1 day')::date) from observations where asset_id='hype' and metric_key='$1' and superseded_by is null and period_days=1 and (observed_at - interval '1 day')::date between '$2' and '$Y'"; }
NB=$(daycount flow_usd.af_fee_buys 2026-09-29); NI=$(daycount flow_usd.af_fee_inflow 2026-09-29); NBU=$(daycount flow_usd.hype_burned 2026-10-03)
EXPB=$NDAYS; EXPU=$(( NDAYS - 4 ))
echo "days stored: af_fee_buys $NB/$EXPB af_fee_inflow $NI/$EXPB hype_burned $NBU/$EXPU"
Q "select metric_key, coalesce(coverage->>'basis','-'), count(*), min((observed_at - interval '1 day')::date), max((observed_at - interval '1 day')::date), round(sum(value)::numeric,2), round(sum(amount)::numeric,4) from observations where asset_id='hype' and metric_key in ('flow_usd.af_fee_buys','flow_usd.af_fee_inflow','flow_usd.hype_burned') and superseded_by is null group by 1,2 order by 1,2" > $OUT/new-counts.tsv
Q "select kind, dedupe_key, severity, occurrences, left(detail_json::text, 300) from anomalies where asset_id='hype' and status='open' order by 1,2" > $OUT/anomalies-hype-open.tsv
[ "$NB" = "$EXPB" ] && [ "$NI" = "$EXPB" ] && [ "$NBU" = "$EXPU" ] || stop "backfill incomplete"
echo "== purge dry + --yes on the copy $(date -u +%T)"
PARGS=""; for m in $OLDM; do PARGS="$PARGS --metric $m"; done
n data purge hype $PARGS --json > $OUT/purge/dry.json 2>&1 || stop "purge dry exit $? (see purge/dry.json)"
n data purge hype $PARGS --yes --json > $OUT/purge/yes.json 2>&1 || stop "purge --yes exit $?"
left=$(Q "select count(*) from observations where asset_id='hype' and metric_key in ('flow_usd.af_buyback','flow_usd.revenue_proxy','flow_usd.af_buys_direct')"); echo "old-series rows after: $left"
[ "$left" = "0" ] || stop "old-series rows remain: $left"
echo "== reports new (after) $(date -u +%T)"
for a in $A; do
  n report yield $a --day $D --json > $OUT/new/$a.json || stop "new $a"
  n report yield $a --day $D91 --json > $OUT/new/$a-91.json || stop "new $a-91"
done
echo '{"_comment": "empty: list every differing path"}' > $OUT/empty-allowlist.json
for a in $A; do for f in $a $a-91; do
  python3 $NEW/tools/phase3-proof/flatdiff.py $OUT/old/$f.json $OUT/new/$f.json --allow $OUT/empty-allowlist.json --asset $a --json > $OUT/diff/$f.json
  python3 $NEW/tools/phase3-proof/flatdiff.py $OUT/old/$f.json $OUT/newpre/$f.json --allow $OUT/empty-allowlist.json --asset $a --json > $OUT/diff/pre-$f.json
done; done
echo "== acceptance (dev-only) $(date -u +%T)"
SQL=$(python3 $NEW/tools/phase3-proof/r5_acceptance.py --print-sql | sed 's/\$\$/'"'"'/g')
Q "select coalesce(json_agg(t), '[]') from ($SQL) t" > $OUT/rows.json || stop "rows export"
python3 $NEW/tools/phase3-proof/r5_acceptance.py $OUT/new/hype.json $OUT/dl-holders.json $OUT/rows.json --window 2026-11-08..$D --json > $OUT/acceptance.json; echo "acceptance exit $?"
python3 $NEW/tools/phase3-proof/r5_acceptance.py $OUT/new/hype.json $OUT/dl-holders.json $OUT/rows.json --window 2026-11-08..$D > $OUT/acceptance.txt
echo "ALL DONE $(date -u +%T)"
