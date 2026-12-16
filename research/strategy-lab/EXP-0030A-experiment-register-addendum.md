# EXP-0030A experiment-register addendum

This addendum supplements the main experiment register; it does not overwrite or alter prior experiment entries.

| Run | Stage | Outcome | Decision |
|---|---|---|---|
| 49767043286 | First full reference-event catalogue | Superseded due to confirmed-pivot persistence defect; retain as an audit trail only | Do not use its pivot counts |
| 49767730234 | Corrected full October reference-event catalogue | Success; 8,800 bars, 63,456 event rows, 2,455 pivot-low labels, 2,432 pivot-high labels; 5/5 synthetic tests passed | Descriptive catalogue accepted; no strategy promotion |
| 49772454904 | EXP-0030B first matching attempt | Inputs and schemas downloaded successfully; no controls remained because the initial global event-exclusion rule removed nearly every 5m bar. This was a control-definition/support failure, not a market finding. | Superseded; do not loosen globally after seeing outcomes |\n| 49772863129 | EXP-0030B corrected matching attempt | In progress. Controls now exclude nearby events of the same exact reference only, while preserving same-date/30m-bucket and pre-event feature matching. | Await output; no result claim yet |
| Pending | EXP-0030C source-separated normal/RPI footprints | Aggregate artifact located; analysis not yet run | Keep source 0 and source 1 separate |

See [corrected EXP-0030A results](EXP-0030A-corrected-reference-event-catalogue-results-49767730234.md). October 21–31 is not an untouched holdout. The full October dataset ends at 2026-10-31 16:00 UTC; the final eight hours are absent.
