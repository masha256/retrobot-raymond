# PUMP curve live-sweeper check failure on stage (2026-12-10 run): findings

**Answer: (a) a race in our check, not a second signer.** The 43,279,470 lamports are exactly one
SweepBuyback tx **by the configured sweeper 4zmJQ6…**, at slot **479692705**, two slots before the end read's
slot 479692707. It falls inside `(start.slot, end.slot]`, but the run's `signaturesInSlots` listing did not
return it.

## Evidence (re-read 2026-12-09 PST, finalized, our RPC; `c1_sweeper.py`, data `c1_sweeper_479680800_479692800.json`)

- The sweeper's finalized txs in slots 479680800..479692800: 72, all `SweepBuyback` (some with `TransferChecked`), all signed only by
  4zmJQ6…, all sweeping to destination 2ifjKjqtETDeHXKsrRxeKWUuwUtXxNS4HepT6eftj6Qz.
- 66 of them sit in `(479680900, 479692707]` (the check's bounds). Their SweepBuyback sol_amounts sum to
  **94,097,969,459** = the run's Δtotal_claimed **to the lamport**. Nothing is left over for another signer.
- The run counted 94,054,689,989. The difference is 43,279,470, which equals the sol total of one tx:
  `2WKusyDYMSdcjQLL3Rophnp4F3WzT9P5TEcd7TRjv1Fjt8YNv4k1VQeuCNWJHzPM1bprbGZEkR7aF2LTeN997ty3`
  at slot 479692705, 2026-12-10T06:06:50Z. Its four SweepBuyback events, all to 2ifjKj…:
  5YxQFd 19,947,509 + 5cjcW9 7,897,008 + EHAAiT 5,100,599 + A7hAgC 10,334,354 = 43,279,470.
- The next sweeper tx is at slot 479692715, after the end slot. The sweeper sweeps every ~2 s at that hour (06:06:39Z–06:07:01Z: 10 txs).

## Why it was missed

- Bounds are right. `getMultipleAccounts` is read at finalized, and its context slot is the bank the state comes from. So a sweep
  in the start slot is already in startTotals and is correctly excluded (`> afterSlot`), and a sweep in the end slot is in
  endTotals and is correctly included (`<= throughSlot`). An off-by-one would be a tx *in* slot 479680900 or 479692707, and there is none.
- Both calls use `commitment: 'finalized'`, so this is not a commitment-level mismatch. The account read and the
  signature listing come from different backends, which can be at different heights:
  - the account read comes from the finalized bank;
  - the signature listing comes from the address-signature (tx-status) index, which can trail the bank by a few slots.
  - Or, behind a load-balanced RPC URL, the two calls hit different nodes.
  The listing was made right after the end read, while 479692705 was the newest finalized slot. The index or node did not
  yet hold the 2WKusy… row, and `signaturesInSlots` cannot tell "no tx" from "not indexed yet".
- It needs a sweep within the last few slots before the end read. Earlier runs got lucky. It gets more likely when the sweeper is busy
  (here a burst every ~2 s at 06:06Z).

## (b) Ruled out for this window

Δtotal_claimed over the window is fully explained by the sweeper's own SweepBuyback events. No other signer moved
vault lamports here. The vaults' `authority` is checked = 4zmJQ6… at the start read, and SweepBuyback requires it.
I did not run a historical vault-side scan back to 10-17: each vault gets a tx on every curve trade, so that scan is
expensive, and this evidence makes it unnecessary.

## Stored days 11-18..12-08

Not affected. Day values use `signaturesBetween(sweeper, B(d), B(d+1))` and `lamportsAt` over boundaries that were hours to
days old (long indexed). The race only affects the live check's last few slots before the end read. A failed check
also writes nothing, because the throw aborts the run.

## Recommended fix (pump.ts curveFeesDaily step 3; reader.ts)

1. **Wait for the signature index to cover end.slot before listing.** After `readVaults` (end), poll
   `getSignaturesForAddress(<busiest vault, e.g. 5YxQFd…>, {limit: 1, commitment: 'finalized'})` every ~2 s, up to
   ~60 s, until its newest row's slot ≥ `end.slot`. Vaults are written on every curve trade, so this resolves within seconds. A cleaner
   alternative: list the sweeper itself and require a row with slot > end.slot, with the vault probe as the fallback
   when the sweeper is quiet. Only then call `signaturesInSlots(sweeper, start.slot, end.slot)`. Optionally also pass
   `minContextSlot: end.slot` to getSignaturesForAddress (it guards the bank slot, not the index, so it is not enough alone).
2. **Re-list before failing.** If `between.lamports < counted`, wait ~10–20 s and repeat the listing up to 3 times
   before throwing. Throw only if the gap persists. A real second signer would persist; index lag would not.
   `between.lamports > counted` should still fail at once.
3. Put the slot of the newest sweeper row seen and the number of re-lists in the error/detail, so a recurrence is
   diagnosable from the log.

Keep the bounds `(start.slot, end.slot]` and the finalized commitment as they are.
