# R5 direct-inflow attribution (2026-12-01 ~06:35Z, read-only, api.hyperliquid.xyz/info)

All 20137 fund fills the API serves (2026-11-04T15:25Z .. 2026-12-01), every one @107 side B.
Each fill carries `startPosition` = the fund's HYPE balance just before it. Net non-fill change over the whole span:
startPosition(last) - startPosition(first) - sum(sz) = -23.20 HYPE on 803,454 HYPE bought (-0.0029%).
Per UTC day it is +-0..137 HYPE and cancels pairwise (fills sharing a timestamp listed out of order): no HYPE reaches
the fund except through its own fills.

=> The scoping's +5.2% "balance vs fills" (M6) was a measurement artifact, not direct inflow: it used the
total_supply rows' combined "fund + zero + dead" holding at ~00:45Z snapshots and a daily price_usd row instead of
fill prices. The balance path (af_fee_inflow) will track fee buys within ~0.01%; the two_path check will read ~0%.
Trading revenue therefore = fee buys / 0.99, ~24% below DefiLlama's holders revenue before burns.

Zero + dead addresses (final review recommendation): total_supply's recorded "less X at fund, zero, dead" minus the
fund's own balance at that moment (from fills' startPosition) is a constant 1,676.5 HYPE on every night 11-05..12-01
(dips of 20-100 are fills landing in the seconds between the two reads). No burn goes to zero/dead: gross
totalSupply's fall captures all burns.
