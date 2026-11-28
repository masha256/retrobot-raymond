# RPC error signatures (remote hosts)

- viem `JSON is not a valid request object.` = the provider returned JSON-RPC code -32600. On Alchemy, -32600 with HTTP 401 "Must be authenticated!" means a missing, wrong or garbled key (stray quote, nothing after `/v2/`); batch-size overflows (>1000) also use -32600. Orion's pool adapters don't name the chain in this error, so find the chain by elimination: which chain first enters the failing day range (e.g. Elysium 99901 starts 2026-11-08).
- Stage/prod `.env` can't be read through orion-remote. Probe with the local key by swapping subdomains (`base-mainnet` -> `elysium-mainnet` etc.) and curl `eth_chainId`. If local works and the remote fails, the remote `.env` value is wrong, and Mike has to check it.
- r4-backfill.sh can be resumed: re-running it skips the purge and continues from the days still missing.
