# EXP-0030A — Reference-level reaction × participant-footprint test

**Status:** pre-registration only; no market run has been started.  
**Parent:** [EXP-0030 integrated plan](EXP-0030-indicator-reference-and-large-participant-footprints-plan.md).  
**Predecessor:** EXP-0029A completed with no promoted directional setup.

## Objective

Test whether public trading behaviour changes when price reaches or crosses chart references that some market participants may monitor. The objective is to understand other participants' possible decision points—not to add indicators to our own trading rules.

This is an event-footprint study, not a strategy test. No claim will be made that every trader or institution watches a given reference.

## Reuse completed work; do not repeat generic screens

EXP-0014 already built the full-market multi-timeframe feature panel. EXP-0015 screened market-wide indicators, EXP-0020 calculated and tested broad technical-indicator families, and EXP-0021/0022 tested selected filters with execution sensitivities. EXP-0030A must reuse and audit those definitions where possible. It must not rerun another unstructured indicator correlation/quantile sweep or promote a high-correlation feature.

The question now is conditional behaviour around reference events: what happens to source-separated aggressive effort, price progress, spread, depth and replenishment before and after a reference is approached, crossed, rejected or reclaimed?

## Frozen reference families

### A. Price-level references

Calculate from completed bars only, then use the last completed value as the reference for the next bar:

- EMA 20, EMA 50, EMA 200 on 5m bars.
- Session VWAP, with UTC session boundary fixed at 00:00 UTC.
- Causal 1h, 4h and 24h volume-profile POC, VAH and VAL, using only trades strictly before the event bar.
- Previous completed UTC-day high and low.
- Previous completed 1h and 4h swing high/low using a fixed 3-left / 3-right pivot confirmation; a pivot becomes usable only after all three right-side bars close.

### B. Indicator-state references

Use fixed, conventional definitions only:

- RSI(14): 30, 50 and 70 thresholds.
- Stochastic (14,3,3): 20, 50 and 80 thresholds.
- MACD (12,26,9): MACD/signal cross and histogram zero cross.
- Bollinger Bands (20,2): upper/lower band touch, close outside and close back inside.

These are state/threshold references, not price levels. They will be analysed separately from price-level touches.

## Event rules

All event timestamps are the close time of the 5m bar that confirms the event. The reference level used for a price-level event must have been available before that bar began.

For each price-level family, label separately:
1. **Approach/touch:** the bar's high-low range intersects the reference or comes within the larger of 2 times the prior bar's full spread and 0.10 times the prior completed 5m ATR(14).
2. **Close-through:** the prior close is on one side and the current completed close is beyond the reference by at least the same distance threshold.
3. **Failed break/re-entry:** the bar trades beyond the reference by that threshold but closes back on the original side.
4. **Sweep/reclaim:** the bar exceeds a previously confirmed swing/day/session extreme and closes back across it.
5. **Repeated test:** a second or later approach/touch of the same reference within 60 minutes, with the number of previous tests retained as a feature.

For RSI/Stochastic, label entry into and exit from the fixed zones and crossings of 50. For MACD, label the fixed cross/zero-cross events. For Bollinger, label touch, close outside and close back inside. Do not create extra parameter variations.

Deduplicate same-family/same-reference events within 15 minutes. Preserve cross-family overlaps as explicit overlap flags; do not count them as independent episodes without reporting the overlap.

## Footprint windows and outcomes

For each confirmed 5m event, use:
- **Pre-event:** -5 to 0 minutes.
- **Immediate response:** 0 to +1 minute.
- **Post-event:** +1 to +5 and +5 to +15 minutes.
- **Forward diagnostic horizons:** 5, 15, 30, 60 and 180 minutes.

Measure normal-source and RPI separately:
- aggressive buy/sell native quantity, signed imbalance and CVD;
- price progress and impact per 1,000 native units;
- spread, top-1/5/10 depth, imbalance and microprice where the source supports them;
- replenishment/depletion and price-level migration, without calling these hidden orders or cancellations.

The 5m chart remains the decision/context timeframe. 1m adds sequence detail. One-second data is used only when actual timestamps overlap and its sampling quality passes the predeclared checks. 15m/1h/4h context uses completed bars only. OI and positioning remain contextual at actual hourly/daily sampling frequency; no intraminute claims.

## Matched controls

For each event, select up to three non-event controls:
- same UTC date and 30-minute time bucket;
- same reference family and comparable pre-event distance-to-reference band;
- matched on pre-event realised volatility, spread, top-10 depth, prior 5m return and prior 5m range;
- exclude controls within 15 minutes of any event in the same family;
- never match on event-defining flow, post-event variables or outcomes.

Report event counts, matched counts, unmatched counts, balance diagnostics and the distribution of match distances. Use paired event-minus-control comparisons and UTC-day cluster bootstrap intervals. Report the number of event families/hypotheses and do not cherry-pick one result from the screen.

## Data integrity and test gates

Before a full run:
1. Inspect the exact source schemas and source timestamp coverage.
2. Assert UTC monotonicity, duplicate handling and source overlap.
3. Unit-test indicator values and event labels on hand-built synthetic candles, including gaps and boundary touches.
4. Test causal timing: no event may use a current-bar indicator/reference that was not known before the bar.
5. Test matching on synthetic data with known nearest controls and excluded windows.
6. Run Python compilation and a small representative sample before downloading/processing the full artifact set.
7. Record source first/last timestamp, missing intervals, sampling frequency and usable intersection in the result metadata.

Never zero-fill missing market observations or interpolate missing OI/positioning. October 21–31 remains previously inspected, not pristine holdout. The final eight hours of October are missing from the collected minute/book window.

## Decision rules

- A footprint is interesting only if it differs from matched ordinary conditions, is not explained by distance/volatility/spread imbalance, and has plausible sequencing before the move rather than only after it.
- A descriptive association is not proof of causality, participant identity or intent.
- Do not promote a setup from this study. Any surviving event family must be frozen and tested on genuinely new dates, then separately replayed with next-available bid/ask, non-overlapping positions, structural invalidation, dynamic stop/trailing/target logic, fees, funding, spread and realistic execution assumptions.
- If no family survives controls or the effect reverses across periods, record the negative result and stop tuning it on October.
