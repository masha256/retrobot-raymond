# R5 HYPE scoping, 2026-12-01 (read-only; prod sql-ro + api.hyperliquid.xyz/info; DefiLlama DEV-REF only)

Row counts (prod, hype): flow_usd.af_buyback 310 rows (249 live) 2026-03-27..11-30; flow_usd.revenue_proxy 421 (416 live) 2025-10-11..11-30.
Ticket said 289 + 400. flow_usd.af_buys_direct (fills, first-party, monitor_only) 64 live rows 2026-09-29..12-01, gapless.
reserve_yield: 2 rows (14.58M paid 10-04, 15.92M paid 11-03).

Fills look-back: count-capped (10k most recent fills), not time-capped. On 2026-12-01 ~03:45Z earliest = 2026-11-04T15:25Z (~26 d).
~575-580 fills/day, all on @107 side B. API 429s after ~12 rapid calls.

Fund only buys on @107 (no other coin fills); non-HYPE spot balances at the fund are dust (USDC 4.6k, USDH 43k...).
Fills include the reserve-yield buys: 10-05/06 and 11-04 spikes ~ +$15M each = the 10-04 / 11-03 USDC payments.

23 days 11-08..11-30 (daily snapshot of fund+zero+dead from stored total_supply source_detail, ~00:45Z):
  DL dailyHoldersRevenue (== dailyRevenue for HYPE)  60.61M
  fills/0.99                                          45.99M (-24.1% vs DL)
  fund HYPE balance delta x px /0.99                  48.38M (-20.2%; +5.2% vs fills => direct HYPE inflows not via fills)
  total-supply drop (burns: priority fees, HIP-1)     8.38M (13.8% of DL)
  balance + burns                                     56.75M (-6.4%)
  DL methodology (hyperliquid-perps) ALSO includes AQAv2 reserve yield (90% share) and priority-fee burns.
  Orion's own reserve ledger ~0.53M/day => bal+burn+reserve ~69.0M vs DL 60.6M (+14%) -- unreconciled.
Typical day fills/0.99 vs DL: median -24%, drifting -10..-20% (early Oct) to -25..-35% (late Nov).
