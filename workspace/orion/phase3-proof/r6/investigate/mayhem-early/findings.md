# PUMP Mayhem fee sweeps, 2026-10-16 .. 10-22 boundaries (read-only RPC; data in s3/s5/s7/s8 *.json)

## Plain answer

Nothing unusual happened on chain. Every day from 10-16 through 10-21 has exactly one SOL `SweepFees` and one USDC `SweepFees`. Both are signed by the agent `Gygj9QQ…`, both touch the same 8 reserved recipients plus their 8 WSOL ATAs, and each one drains the set to rent-exempt (0.024523522 SOL left). No day was skipped, no sweep happened at another hour, and there was no other signer. Day **2026-10-18** gave "no SOL sweep" because its SOL sweep landed **1 s early**: `5J6Nstq…` at **2026-10-18T23:59:59Z**, slot 458626069. That is one slot before the first block of 10-19 (458626070), so the window [B, B+60 s) misses it. Day **2026-10-16** has the same early timing (`2sgDXz7…` at 10-16T23:59:59Z, slot 457829280; boundary slot 457829281). Days **10-17, 10-19, 10-20 and 10-21** fit the daily-sweep model as written (00:00:00Z). The correct values are each sweep's SOL drop: **10-16 354.102606994**, **10-17 266.594920036**, **10-18 372.872563660**, **10-19 347.496366846**, **10-20 401.632638446**, **10-21 316.475594871** SOL. USDC values are in Table 1. An early sweep moves about 1 s of fees, roughly 0.004 SOL (<0.002 %), into the next day. That is immaterial, and the sweep-to-sweep numbers are still exact as "fees since the previous sweep". Fix: let the window start a few seconds before B, e.g. [B−10 s, B+60 s), or pair the SOL sweep with the USDC sweep that follows within seconds.

## Table 1: SweepFees near each boundary (all signer = Gygj9QQby4j2jryqyqBHvLP7ctv2SaANgh4sCb69BUpA, err = none)

| adapter day d | boundary B=(d+1)00:00Z (first slot) | kind | block time | slot | signature | reserved-set SOL drop (lamports) | USDC swept |
|---|---|---|---|---|---|---|---|
| 10-16 | 10-17 (457829281) | SOL | **10-16T23:59:59Z (early)** | 457829280 | 2sgDXz7VjfiSegvt7g4UZmCgrDEzMEp3KdkM86JqgseshyXfGacgofwPG9mihjZCx32hG6FD2isM4eunbv3xCSkS | 354102606994 | – |
| 10-16 | | USDC | 10-17T00:00:00Z | 457829284 | 3finxud5LTRNefLHDFQwJFyQf9g1KFVZufDFwy8TabdUKK9auVvsAbLRwGngj9fXR56XBiyuFsaj9fsFoHbdsNHi | 0 | 1566.739446 |
| 10-17 | 10-18 (458227565) | SOL | 10-18T00:00:00Z | 458227565 | 3E7QJ71uG9H5EwinPd2tT4WiW2sS96Q3nnujuhwTTE6gLV1svaMy87pdvpoUcsaPjCwSCTYC3cGN7NKXXaR132Fc | 266594920036 | – |
| 10-17 | | USDC | 10-18T00:00:01Z | 458227571 | 2bHT2hkdhSbmrJoHt7N9sVHHeWjJSmCorDyNG3uCHd4VScuPJ7npyHpoatyTAqyFmMKTiU9pQPqYB1o6fVnjE4XC | 0 | 1353.155668 |
| **10-18** | 10-19 (458626070) | SOL | **10-18T23:59:59Z (early)** | 458626069 | 5J6Nstq1X16Z4e4g26kLCPiB842ZbyeTyhYCokMKcdHrU15EaVwrYW6LnqtQ3dFLLpGzh7vfxB9rMaMFSaDiukJk | 372872563660 | – |
| 10-18 | | USDC | 10-19T00:00:01Z | 458626075 | 44HPfnDXTCSyXAvjVEbBXHyYooXSdekRaj1uE9mscx6Wx18qPaVLkUbHoqDCDANEygfrcsqxpW84qhJwRsXVehxg | 0 | 1019.270372 |
| 10-19 | 10-20 (459023996) | SOL | 10-20T00:00:00Z | 459023996 | 5o9rXeR866mwpi2sBWvoKbsgecEGmvFa1M9MCuAog8NbZjeRwzNPKRgdTgDDEVnWjqHkdeQWNhVB6avQXSgqfZuv | 347496366846 | – |
| 10-19 | | USDC | 10-20T00:00:00Z | 459023999 | 4PZH6Cu2dMHq6Ynvov77apia3aMH9QRvM7giUfHA8HRrQiKcCRohUoheticSbPvuzRn5eDDLSpvZBQpE3AdSygoL | 0 | 1581.585921 |
| 10-20 | 10-21 (459421249) | SOL | 10-21T00:00:00Z | 459421250 | 3WG13YFoBqgEDbQyLFiHiosWKTEgmN9tpzyz1LMpAELExeHAXArDtrFdq2XQnTovBQxWHRnTdEzEzQKC4bJob8rZ | 401632638446 | – |
| 10-20 | | USDC | 10-21T00:00:01Z | 459421257 | 2QZKdCWonJ8mDpEiiBASkwfQhZETEftkbsFJDS3m1yPrApemck4mZoJf57cf2K9dNLm4HYUjP7FmuVFBXcCvx7au | 0 | 1721.365330 |
| 10-21 | 10-22 (459823752) | SOL | 10-22T00:00:00Z | 459823753 | 63pHHMMyrzmNKHuoo7czV7tKnAxsNoL6HUmDpxgrZnmeCkjz24Mahus9ANcGn8LeaXhGpiQNXsNoJLqZqifbCELK | 316475594871 | – |
| 10-21 | | USDC | 10-22T00:00:01Z | 459823757 | FaT3u2zsESfbqtUXswf72DgwBM3BBLJ94xiS3N46fVq4VB2moD1nARHfFnj9RmpPh6GXYf9AXynVjw8x7cT3YuU | 0 | 809.304435 |

Notes:
- **SOL drop.** This is the sum of the lamport decreases on the 8 reserved recipients and their 8 WSOL ATAs. In every SOL sweep, all 16 accounts change. The only other account that changes is the agent, which gains the drop minus the tx fee. Pre-sweep set totals were 354.127130516, 266.619443558, 372.897087182, 347.520890368, 401.657161968 and 316.500118393 SOL. Post-sweep was 0.024523522 SOL every time (8 PDA rent + 8 token-account rent), so each sweep is a full drain.
- **Tx shape.** Every SOL sweep has the same layout: ComputeBudget ×2, ATA create-idempotent, Mayhem program `MAyhSmzXzV1pTf7LsNkrNwkWKTo4ougAJ1PPg47MD4e` SweepFees, then Token. The USDC sweep moves only USDC (Σ reserved USDC ATAs → 65J3zU…), and its SOL changes on the agent are tx fees only.
- **Scan method.** Candidates were the txs that touch both GesfTA… and 4budyc… (a trade touches only one recipient), plus every tx on the agent USDC ATA. The window was [B−5 min, B+3 min). No other txs touched both reserved recipients except a few `DeFG8i…`-signed txs: a Sell with GetFeesWithQuoteMint, and txs with no logged instruction. None of these lowered the reserved set (each changes ≤5 lamport balances and is not a SweepFees).

## Table 2: other outflows between sweeps (Q2)

- The 8 reserved recipients are owned by the Mayhem program `MAyhSm…`, and their WSOL ATAs are owned by those PDAs. Only that program can debit them.
- **Continuity check (s7/s9).** Each of the 16 accounts' lamports was sampled every 2 h from 10-17T01:00Z to 10-21T23:00Z, using the latest tx touching the account before each hour mark (60 marks × 16 accounts). These samples were combined with the pre/post balances of the six SOL sweeps. Across 1152 points there were **0 decreases** other than the SweepFees txs themselves. The set total rose steadily within each day (e.g. 10-17: 14.8 → 251.5 SOL from 01:00 to 23:00) and dropped to 0.0245 SOL only at the sweeps in Table 1.
- **Result.** There was no sweep at another hour, no skipped day (each sweep ≈ one day of fees: 266–402 SOL), and no different signer.

## Q3: reserved list / agent / Mayhem age

- **Reserved set and signer.** All six SOL sweeps (10-16 … 10-21) touch exactly the 8 given recipients plus the same 8 WSOL ATAs (C93K8D…, Bckr4r…, 9tvBjC…, CoRuMW…, 21L1QB…, 2i3uCD…, BZeq7y…, ghSBUg…). The only signer is Gygj9QQ…, so neither the reserved set nor the agent changed in this period. The Global account's `reserved_fee_recipients` history was not decoded: Global is touched by every trade, and paging it is too costly. The account sets used by the sweeps are the evidence.
- **Mayhem is not new around 10-17.**
  - The agent USDC ATA 65J3zU… has 149 txs. It was created 2025-11-11, and its daily 00:00Z USDC SweepFees run without a gap from **2026-07-16** (16 in Jul, 30 Aug, 29 Sep, 31 Oct, 32 Nov, 9 Dec so far).
  - Two off-hour txs on that ATA, 2026-11-03T06:05:07Z and 2026-11-04T07:17:19Z, were not inspected (out of scope).
  - 10-17 is not a first-ever sweep date.

## Per-day verdict for the daily-sweep model ([B, B+60 s) as implemented)

| day | measurable as implemented? | correct SOL (lamports) | correct USDC |
|---|---|---|---|
| 10-16 | no: SOL sweep 1 s early (23:59:59Z) | 354102606994 | 1566.739446 |
| 10-17 | yes | 266594920036 | 1353.155668 |
| 10-18 | **no: SOL sweep 1 s early (23:59:59Z)** | **372872563660** | 1019.270372 |
| 10-19 | yes | 347496366846 | 1581.585921 |
| 10-20 | yes | 401632638446 | 1721.365330 |
| 10-21 | yes | 316475594871 | 809.304435 |

Scripts: s1 (boundary slots), s3 (boundary scan), s4 (ATAs, USDC-ATA history), s5 (classification), s7 (2-hourly balances), s8 (sweep pre/post), s9 (continuity check).
