# EXP-0020 — conventional technical-indicator family research plan

## Objective

Systematically test the conventional technical indicators not yet represented in the 641-feature EXP-0014 panel. The purpose is to understand what common indicator users may be reacting to, measure how those indicators relate to BTC perpetual price behaviour, and test whether they add information beyond the already identified 5-minute volatility and 4-hour trend context.

This is a research screen, not an indicator strategy or a promotion exercise. No indicator is assumed to work and no threshold is chosen from the later October segment.

## Data and causal timing

- Instrument: OKX BTC-USDT-SWAP.
- Source period: October 1–31, 2026 UTC, with known trade coverage ending October 31 at 15:59:59.878 UTC. The final eight hours are missing trade coverage and are not zero-activity observations.
- Base panel: EXP-0014 full-market 5-minute panel, 8,800 rows.
- Raw OHLC midpoint bars are reconstructed from the same validated one-second source at 1m, 5m, 15m, 1h and 4h intervals. Only complete contiguous bars are retained.
- Indicator rolling calculations restart after a missing-bar gap. They never bridge missing intervals.
- The 5m signal is evaluated only after the 5m bar closes. The 1m, 15m, 1h and 4h indicator context is backward-as-of joined from the latest bar that had actually closed by that decision timestamp.
- Higher-timeframe indicator age is retained so a stale 4h/1h value is not mistaken for a fresh update.
- Forward outcomes are never eligible as indicator inputs.

## Indicator families and definitions

The implementation uses transparent, locally calculated definitions rather than a black-box indicator library:

1. Trend and direction: EMA distance, MACD (12/26/9 and 8/21/5), ADX/+DI/-DI, Supertrend (10, 3), Parabolic SAR, Ichimoku (9/26/52), and Donchian (20/55).
2. Momentum: RSI (7/14/21), Stochastic (14,3), CCI (20), Williams %R (14), and ROC (5/10/20).
3. Volatility: ATR (7/14/21), Bollinger Bands (20,2 and 20,2.5), Keltner Channels (20 EMA with 2 ATR), channel width, position and squeeze measures.
4. Volume and money flow: MFI (14), OBV and normalized OBV changes, Chaikin Money Flow (20), rolling VWAP distances (12/24/48 bars), and UTC-day anchored VWAP distance. The input volume is the panel's reconstructed aggregate trade-flow quantity proxy, not a separate native candle-volume feed; this distinction is preserved in names and interpretation.
5. Price structure: previous UTC day/week high, low and close; prior-day floor pivot, R1/S1; Donchian breakouts; and distance to round-number levels (100, 500 and 1,000 USDT).

Volume-profile nodes/POC/value-area and trade-level VWAP profiles are not inferred from 5m candles. They require a separate trade-level reconstruction and will be a follow-up experiment.

## Experiments

### A. Market-wide indicator screen

- Evaluate each indicator across 5m decision rows, long and short separately.
- Horizons: 5, 15, 30, 60 and 180 minutes.
- Use EXP-0014's spread-crossing plus 2 bps stress forward outcomes. Fees, funding cashflows and depth-aware execution costs are not included in this discovery screen.
- Chronological split: October 1–20 development; October 21–31 previously inspected, not pristine holdout.
- For each feature/split/horizon/side, report valid observations, unique values, active dates, Spearman association, Q1/Q4 outcome means and medians, Q4−Q1 gradient, win rate and outcome distribution.
- Minimum 250 pairwise observations for the market-wide table. Low-coverage higher-timeframe features are retained with explicit support counts rather than silently treated as equivalent to high-frequency features.

### B. Incremental indicator tests inside the existing short research states

Freeze the EXP-0017 / EXP-0018 thresholds; do not re-optimise them:

- Candidate state: 5m-derived 1h realised volatility 16.26924–36.96484 bps and 5m-derived 4h return above +32.08946 bps.
- Simpler comparator: 5m-derived 4h return above +32.08946 bps.

For each indicator, compute a development-only median and apply that unchanged threshold to the later segment. Report high/low indicator groups separately for the candidate and comparator, including sample counts, active dates, mean, median and win rate. These are descriptive ablations; no multiple-testing-adjusted inference is claimed.

## Interpretation safeguards

- An indicator is not a direct view of institutional orders, stop-losses or liquidation levels.
- Indicator signals are derived from the same OHLC/flow history and are often mathematically redundant. Correlation and incremental value must be distinguished.
- Repeated higher-timeframe values across 5m rows are context observations, not independent new 1h/4h events. Active dates and distinct values must accompany support counts.
- October 21–31 has already been examined; it is a stability comparison, not untouched out-of-sample validation.
- This is one venue and one month. Multiple comparisons, overlapping forward horizons and market-regime dependence remain substantial.
- No candidate is promoted on correlation, a single quartile gradient, or one positive split.

## Deliverables

- Causal multi-timeframe indicator feature panel.
- Full market-wide screen and candidate-conditioned ablations.
- Coverage and feature-definition metadata.
- Beginner-friendly findings document explaining what each family measures, what the data says, what fails, and which leads warrant controlled follow-up.
- Experiment register and research README update.
