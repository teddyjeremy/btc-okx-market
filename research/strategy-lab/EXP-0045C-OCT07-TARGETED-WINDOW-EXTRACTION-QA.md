# EXP-0045C — First October 7 targeted extraction: invalid fixture audit

**Status:** first pilot invalidated; superseded by corrected extraction and reconciliation.  
**Invalid workflow:** [50113164868](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50113164868)  
**Invalid artifact:** 17147180049.

The submitted fixture for this first run did not reproduce the October 7 rejection events in the original EXP-0043 opportunity catalogue. Only 23/42 rows matched on exact timestamp, family and direction; 18 fixture timestamps were not catalogue events, 18 actual events were omitted, and one overlapping timestamp carried the wrong family/direction label.

The correct October 7 cohort is **18 high-rejection shorts and 24 low-rejection longs**. The first artifact's 42-window event analysis, family counts, book-change totals and any derived interpretation are invalid and must not be used.

The full-day raw L2 replay itself was independently validated in EXP-0041C. The failure was event selection, not evidence that the October 7 source archive was corrupt.

## Correction

The fixture was regenerated directly from the EXP-0043 catalogue and an exact ordered timestamp/family/direction regression test was added. Corrected fixture commit 1d014eed91fb5e394af1feaac3b867ec004afc21; regression test commit 06cc5ca394d186cb13765c0a359495e82d0dabbe.

The corrected extraction completed successfully in [workflow 50119274786](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50119274786), artifact 17146119991. Direct join against the catalogue produced 42/42 exact matches, zero missing or extra timestamps, 18 high-rejection shorts and 24 low-rejection longs. It replayed 86,400 raw L2 messages and emitted 5,082 state rows and 1,954,730 selected-window update rows.

The corrected independent extraction reproduces the EXP-0045B gross near-touch totals to rounding when the same midpoint and phase convention is applied. Full results are in `EXP-0045C-OCT07-CORRECTED-EXTRACTION-RECONCILIATION.md`.

**Research decision:** discard artifact 17147180049; use corrected artifact 17146119991 for October 7. The one-day ask-add/bid-reduce pattern remains a hypothesis only. No matched-control effect, cancellation rate, replenishment proof, participant identity, institutional intent or strategy edge is established. November remains frozen.
