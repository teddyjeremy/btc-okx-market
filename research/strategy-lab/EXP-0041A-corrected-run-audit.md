# EXP-0041A — corrected-run audit and interpretation

**Status: completed mechanically; not accepted as evidence of a trading edge.**  
**Workflow:** [run 49902195327](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49902195327)  
**Artifact:** 17046509824  
**Code:** `scripts/analyze_exp0041a_pressure_liquidity.py`  
**Data scope:** October 2026 only. No November data was read.

## 1. Coverage and run integrity

The corrected workflow completed all steps successfully: both October input artifacts downloaded, validation passed, the study ran, and the output artifact uploaded.

- Reconstructed book states: 2,678,400 seconds.
- Joined flow/book seconds: 2,649,552 (98.9229%).
- Joined coverage: 2026-10-01 00:00:00 UTC through 2026-10-31 15:59:59 UTC.
- Active dates: 31.
- Event rows: 143,920.
- Matched event/control/horizon outcome rows: 617,368.
- Split labels now correctly distinguish October 1–20 development from October 21–31 previously inspected. The latter is not a pristine holdout.

The earlier run 49898588614 had a seconds-versus-milliseconds split-label defect and is invalid for split comparisons. The corrected run fixes that particular defect.

## 2. What the first-stage test attempted

It selected high buyer or seller aggressive flow using a past-only rolling one-hour 90th percentile, requiring a contiguous preceding second and at least 60 seconds between events within each event family. It then paired buyer pressure with ask-side gross additions or reductions, and seller pressure with bid-side gross additions or reductions. Controls were lower-pressure seconds from the same UTC date and 30-minute bucket, selected using pre-event spread, trailing five-minute return/volatility and bid/ask depth. All event seconds were excluded from the control pool, and a control second was used once.

Forward outcomes were directional midpoint changes at 5, 15, 30, 60 and 300 seconds. These are midpoint diagnostics, not executable fills.

## 3. Critical finding: add/reduce families are not distinct

The event timestamp sets almost completely overlap:

| Pair of event families | Family A timestamps | Family B timestamps | Shared timestamps | Overlap |
|---|---:|---:|---:|---:|
| Buyer pressure + ask addition vs ask reduction | 35,942 | 35,942 | 35,941 | 99.9972% |
| Seller pressure + bid addition vs bid reduction | 36,018 | 36,018 | 36,011 | 99.9806% |

The 10-bps cumulative band can register gross additions and gross reductions in the same second. Consequently, nearly every event is simultaneously labelled as both a replenishment proxy and a consumption proxy. The current study does **not** separate replenishment from consumption and cannot tell us which one dominates.

This is the central interpretation failure. The four family labels must not be treated as four independent mechanisms, and their similar results are not independent corroboration.

## 4. Descriptive outcome values — not promoted

The 40 summary rows show positive directional event-minus-control mean midpoint differences in most combinations. In the development segment, family/horizon means range roughly from +0.15 to +0.38 bps; in the previously inspected October 21–31 segment they range roughly from +0.09 to +0.47 bps, with one 300-second row's confidence interval crossing zero.

These values are only exploratory descriptions. They are not a strategy edge because:

1. The supposed addition and reduction families are almost identical timestamp sets.
2. The event groups overlap heavily, so the event-family rows are dependent.
3. The output column `win_rate_difference_pct` is misnamed: the code calculates the percentage of matched event-minus-control differences above zero, not a difference between event and control win rates.
4. The reported bootstrap p-value is not a valid null test: the code resamples the raw observed differences and measures how often the resampled mean crosses zero, without centering the bootstrap distribution under the null. The resulting p-values and BH q-values must be disregarded.
5. The script comment describes matching on absolute trailing five-minute return, but the implemented feature is signed return. This must be made explicit and tested as a sensitivity.
6. Midpoint outcomes omit spread crossing, fees, slippage, queue position, latency, partial fills and funding.

The date-cluster confidence intervals are retained as descriptive uncertainty intervals for the current matched samples, but they do not cure the event-family overlap or the other design issues.

## 5. What we can and cannot say about participants

The data supports only this narrow statement: seconds with unusually high aggressive flow and simultaneous gross changes on the opposing cumulative 10-bps book band had different subsequent midpoint paths from selected lower-pressure seconds in the same date/time bucket.

It does **not** identify market makers, institutions, retail traders or individual order owners. It does not prove that reductions were cancellations, that additions were replenishment at the same price, that a hidden iceberg existed, or that any participant intended to trap or liquidate another participant.

## 6. Decision

- **No trading edge promoted.**
- **No participant-behaviour claim promoted.**
- Do not use the current p-values/q-values or the misnamed win-rate column.
- Do not use the addition/reduction split as evidence of distinct mechanisms.
- No November data used.
- October 21–31 remains previously inspected and cannot be called a pristine validation period.

## 7. Required next experiment

Run a disjoint classification before doing further interpretation:

- For each side and second, classify gross changes as **add-only**, **reduce-only**, **mixed add-and-reduce**, or **no material change**. These states must be mutually exclusive.
- Keep buyer pressure/ask state and seller pressure/bid state separate.
- Compare the disjoint states against matched low-pressure controls; also compare add-only, reduce-only and mixed states directly within the same pressure regime.
- Correct the matched-control feature description and add explicit signed-return versus absolute-return sensitivity.
- Replace the invalid p-value calculation with a null-centred date-cluster test (or a date-level sign-flip test), retain date-cluster confidence intervals, and correct the win-rate reporting to show event win rate, control win rate, and their percentage-point difference separately.
- Report timestamp overlap, unique event seconds, active dates, and event-family dependence before interpreting any significance.
- Only if a disjoint aggregate result survives should the research proceed to raw price-level replay, exact normal-source trade matching, and ambiguous residual accounting. Do not infer cancellation or same-order migration from cumulative bands.

This is an audit-driven correction, not another parameter search. October remains the only discovery dataset; November stays reserved for a later frozen-rule validation.
