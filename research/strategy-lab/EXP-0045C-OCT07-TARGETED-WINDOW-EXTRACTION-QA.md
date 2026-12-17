# EXP-0045C — October 7 targeted event-window extraction QA

<badge>INVALIDATED — incorrect event fixture</badge>

**Workflow:** [50113164868](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50113164868)  
**Artifact:** 17147180049 (exp0045c-oct07-event-windows-50113164868).  
**Disposition:** Do not use its event-window rows or derived cohort/book-change summaries.

## Failure discovered during source reconciliation

The fixture used by workflow 50113164868 did not reproduce the October 7 rejection-event rows in the original EXP-0043 opportunity catalogue.

A direct join of the extracted artifact's event timestamps and family/direction labels against EXP-0043 showed:
- 42 rows in the submitted fixture and 42 actual catalogue events.
- Only 24 timestamps overlapped.
- 18 fixture timestamps were not catalogue events.
- 18 actual catalogue events were omitted.
- Of the 24 overlapping timestamps, one had the wrong family/direction label.
- Only 23 of 42 fixture rows matched the catalogue on timestamp, family and direction.

The true October 7 catalogue counts are **18 high-rejection shorts and 24 low-rejection longs**. The fixture submitted to run 50113164868 incorrectly contained 24 high-rejection shorts and 18 low-rejection longs and several incorrect timestamps.

## What is invalidated

The artifact's 42-window event analysis, family counts, dynamic-band gross additions/reductions, midpoint-return summaries and any interpretation derived from those selected timestamps are invalid. The 2,078,718 update rows describe the selected windows but cannot be attributed to the intended EXP-0043 rejection cohort.

The full-day raw L2 replay itself was already independently validated in EXP-0041C for October 7. This failure is in the event selection/fixture, not evidence that the source-day L2 archive is corrupt.

## Corrective action

The fixture has been regenerated directly from the EXP-0043 opportunity catalogue using the October 7 UTC date filter and the two frozen rejection families. The corrected manifest contains the exact 42 catalogue rows: 18 high-rejection shorts and 24 low-rejection longs. A regression test now asserts the full ordered list of timestamp/family/direction tuples, not merely the row count.

The corrected fixture commit is 1d014eed91fb5e394af1feaac3b867ec004afc21. The manifest regression test commit is 06cc5ca394d186cb13765c0a359495e82d0dabbe. Corrected workflow run 50119201960 passed validation and its Oct7 extraction is in progress.

## Research decision

No EXP-0045C market finding is accepted from artifact 17147180049. The earlier EXP-0045A/B reports retain their original 18/24 cohort counts; this invalid pilot does not contradict or validate their group-level calculations. The corrected pilot must complete and be reconciled against the source-day L2 ledger before any new order-book interpretation.

No cancellation rate, replenishment, participant identity, institutional intent, matched-control effect or strategy edge is established. November remains frozen.
