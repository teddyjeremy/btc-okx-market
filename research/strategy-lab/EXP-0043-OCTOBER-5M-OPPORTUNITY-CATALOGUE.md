# EXP-0043 — October 5-minute opportunity catalogue

**Status:** implementation committed; empirical run pending.  
**Discovery window:** October 1–31, 2026 UTC.  
**Source:** Q3 validated one-second `q3_joined.parquet` artifact.  
**Decision frame:** completed 5-minute bars.

## Purpose

Create a broad, chronological candidate-event universe from price action before ranking indicators or constructing the composite score. The catalogue deliberately includes failures and ordinary market moves rather than selecting only visually impressive winners.

## Event families in this first pass

1. **12-bar range breakout / breakdown:** a completed 5m close crosses a high/low calculated from the preceding 12 completed bars only.
2. **12-bar range-edge rejection:** the current bar trades beyond a prior range boundary but closes back inside.
3. **Range-expansion context:** the completed 5m range exceeds 1.8 times the mean range of the preceding six completed bars; candle direction labels context only.

Each row records the signal close, prior range, reference level, next-observed-second midpoint entry, entry delay and structural stop at the opposite edge of the prior 12-bar range. Forward midpoint paths are measured for 1m, 3m, 5m, 15m, 30m, 60m, 120m and 180m. MFE/MAE are expressed in bps and initial-risk R; 1R/2R/3R reachability is summarized.

## Causal and quality controls

- Rolling reference levels are shifted; current/future bars cannot define their own prior range.
- Rolling calculations reset at missing 5m intervals.
- A candidate is entered only at the first observed second at/after the completed 5m close, with at most 2 seconds delay.
- Incomplete forward windows are marked rather than filled.
- Both long and short directions are included.
- Overlapping events are retained in the raw catalogue; inference must cluster by UTC date and purge overlapping forward windows.
- No claim of actual fills: midpoint paths omit queue priority, fees, funding, market impact and evolving execution.
- The opposite edge of the previous 12-bar range is a transparent initial structural-risk proxy, not a promoted stop rule.
- October 21–31 is previously inspected, not a pristine holdout. November remains reserved for frozen-rule validation.

## Outputs

- `opportunity_catalogue.parquet` and `.csv`: event-level rows.
- `family_summary.csv`: event counts, date coverage, median initial risk, MFE/MAE and R-multiple reachability.
- `coverage_and_method.json`: source coverage and method metadata.

## Known limitations / next iteration

This is a deliberately narrow first catalogue, not the final opportunity universe. It does not yet include causal volume-profile interactions, previous-day/session levels, swing pivots, pullback/continuation episodes, or order-book replenishment. It does not calculate a composite score or rank a profitable setup. After the first run, inspect event counts, missing paths, overlapping episodes and date concentration; then add the next event families under a new version rather than changing definitions silently.
