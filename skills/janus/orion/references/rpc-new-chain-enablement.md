# RPC: new chains must be enabled per Alchemy app

Alchemy does NOT auto-enable newly added networks on existing apps. Elysium (99901) was off on the stage app on 2026-11-28, though Mike had assumed it was on.

Symptom on stage/prod: `adapter pool.tape_fees_daily: JSON is not a valid request object.`
- That is viem's text for provider code -32600.
- orion's `clean()` drops the provider's wording and the chain, so the failing chain is not named.
- A wrong or missing key gives a different viem text: "An unknown RPC error occurred" (HTTP 401). Don't diagnose a -32600 as a bad key.

Rule: before a release that adds a chain, have Mike confirm the network is enabled on BOTH the stage and the prod Alchemy apps. A local proof with Raymond's key does not prove this.

Check tool: `~/.hermes/profiles/raymond/workspace/orion/phase3-r4-sdd/rpc-check.sh <env-file>`, run on venus as the env user. For each `ORION_*_RPC_URL` it prints, with no secrets:
- the host and the line length;
- an 8-character sha256 of the key;
- CR/quote/space warnings;
- raw answers to chainId, a 2-call batch and a 5,000-block eth_getLogs.
