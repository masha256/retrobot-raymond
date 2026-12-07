# Prod read-only SQL (sql-ro) pitfalls

- Access: `ssh -i ~/.ssh/orion-prod_ed25519 -o IdentitiesOnly=yes orion-prod@192.168.0.12 sql-ro '<query>'` (JSON out: `{rows,rowCount}` or `{error}`). Helper: `~/.hermes/profiles/raymond/workspace/orion/phase3-r6-scoping/raw/c/prod_ro.py`.
- The query is wrapped in single quotes on the remote side: never use '...' string literals inside it. Use dollar quoting: `metric_key=$$flow_tokens.buyback$$`.
- Schema: `observations` holds `metric_key` directly (there is no `metrics` table) and there is no `assets` table with `slug`. Filter an asset by e.g. `source_detail::text like $$%<mint or id>%$$`, or check `information_schema.columns` first.
- Live rows: `superseded_by is null`.
- Daily flow rows are stamped at the END of their day: the row for day D has `observed_at` = D+1 00:00Z. `data purge --until X` bounds on the observed_at day (inclusive), so it purges flow days up to X-1. Always dry-run and check the row count first.
- `source_detail` is per-run text (e.g. "N days from getTokenSupply readings; M days from DefiLlama"), not per-row provenance. Use the fetch time plus that run's counts to tell which rows came from which source.
