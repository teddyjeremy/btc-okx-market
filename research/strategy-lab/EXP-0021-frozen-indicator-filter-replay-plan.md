# EXP-0021 — Frozen indicator-filter non-overlapping replay plan

## Research question

Do the two most coherent indicator leads from EXP-0020 improve the existing frozen short-side research state when signals are converted into one-position-at-a-time trades with delayed one-second entry and observed spread crossing?

This is a follow-up test of two predeclared features. It is not another broad search across indicator thresholds.

## Evidence motivating the test

EXP-0020 tested 395 conventional indicator features and found two coherent conditional median splits inside the frozen EXP-0017 short state:

- 5m OBV z-score over 50 bars, with development median **0.278657**. Above-median versus below-median mean fixed-horizon outcomes differed by +8.30 bps in development and +7.74 bps in the later previously inspected segment.
- 5m ATR-7, with development median **10.785648 bps**. Below-median versus above-median mean fixed-horizon outcomes differed by +6.92 bps in development and +6.16 bps later.

These differences are based on overlapping 5m decision rows and incomplete execution costs. EXP-0021 asks whether they survive a proper non-overlapping replay.

## Frozen rules

All thresholds are carried unchanged from development data:

- 1h volatility proxy (12 completed 5m returns): 16.2692405216 to 36.9648359532 bps.
- 4h return proxy (48 completed 5m returns): greater than +32.0894552282 bps.
- 5m OBV z-score-50: greater than 0.278657.
- 5m ATR-7: less than 10.785648 bps.

No thresholds may be re-estimated from the later segment.

## Configurations

1. **Candidate baseline:** middle 1h volatility + 4h-up.
2. **Candidate + OBV:** baseline plus OBV z-score-50 above its frozen development median.
3. **Candidate + ATR:** baseline plus ATR-7 below its frozen development median.
4. **Candidate + both:** baseline plus both indicator conditions. This is a predeclared interaction check, not a licence to optimize more combinations.
5. **4h-up-only comparator:** simpler benchmark from EXP-0018/19.

The 4h-up-only comparator is included unchanged to ensure that any improvement is not simply a consequence of the broader four-hour trend state.

## Execution protocol

- Decision occurs only after a completed 5m bar.
- Enter short at the first observed one-second book snapshot strictly after the signal close.
- Entry reference is estimated bid; exit reference is estimated ask.
- One open position at a time per configuration. Ignore new signals until the prior position exits.
- Test 30, 60, 90, 120 and 180 minute time exits.
- Apply the EXP-0018 cost convention: observed spread crossing plus 2 bps extra round-trip stress; separately show 0, 1 and 2 bps additional fee per side.
- Exclude funding cashflows and state this prominently.
- Record MFE, MAE, path continuity, entry delay, spread, opposing top-10 depth and daily returns.
- Do not claim top-10 depth is a full depth VWAP or guaranteed fill model. The later full-depth audit can be repeated on selected configurations if an indicator survives this stage.

## Required comparisons and reporting

For each configuration, horizon, split and fee sensitivity report:

- Eligible signal count and executed trade count.
- Active UTC dates and trades per date.
- Mean, median, win rate, profit factor, total net bps, p10/p90 and maximum equal-notional cumulative trade-return drawdown.
- MFE/MAE, holding time, entry delay, path gaps and spread distribution.
- Results against the candidate baseline and 4h-up-only comparator.
- Development and previously inspected later segment separately.
- Daily block bootstrap uncertainty where sample size permits; overlapping-day dependence must be retained by resampling whole UTC dates.
- Any loss of coverage caused by missing indicator values.

## Interpretation rules

- A filter does not qualify merely because its filtered subset has a higher mean. Compare it against the baseline using the same dates, horizon, execution rules and cost model.
- A large reduction in trades is not automatically an improvement. Show how many active dates remain.
- If the effect disappears after non-overlapping replay or fees, reject it as a practical filter.
- If one filter survives in development and later, keep it as a research candidate only. October 21–31 was previously inspected and is not a pristine holdout.
- Do not promote a combination based on the same October sample used to discover it.
- No live workflow or bot rule is authorised by EXP-0021.

## Data limitations

One venue, one month, partial final UTC day, no funding cashflows, no queue position, no partial fills, no order-induced impact, and only one-second visible-book snapshots. OBV is derived from aggregate trade-quantity proxy rather than a native independent candle-volume series. Intrasecond path order is unavailable. October 21–31 is not untouched validation.

## Implementation

- Script: `scripts/replay_exp0021_indicator_filters.py`
- Workflow: `.github/workflows/exp0021-indicator-filter-replay.yml`
- Indicator source: EXP-0020 artifact from run [49532636873](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49532636873).
- One-second market/book source: EXP-0007 corrected source from run [49487211487](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49487211487).
