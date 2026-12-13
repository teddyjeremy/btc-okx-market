# BTC Futures Market Research

## Project definition

- Venue: OKX
- Instrument: `BTC-USDT-SWAP`
- Fixed observation month: **2026-10-01 00:00:00 UTC through 2026-10-31 23:59:59.999 UTC**
- Raw data repository: [ndeda/btc-okx-market-data](https://huggingface.co/datasets/ndeda/btc-okx-market-data)
- Collection repository: [teddyjeremy/btc-okx-market](https://github.com/teddyjeremy/btc-okx-market)

The project investigates how the BTC perpetual-futures market works, how price and liquidity interact, and whether repeatable behaviours can be measured from the historical data. It is research, not a claim that anonymous orders belong to identifiable institutions.

## Research sequence

Investigations are performed one at a time. Each question must be completed before moving to the next. Do not combine the entire roadmap into one superficial report.

1. **How is BTC price formed in the futures market?**
   1. What drives BTC perpetual price movements?
   2. How does price respond to aggressive buying and selling?
   3. When does buying or selling pressure accelerate price?
   4. When does movement slow down, and what conditions precede reversals?
   5. How does available liquidity influence price movement?
   6. How can genuine breakouts be distinguished from failed breakouts?
2. **Institutional and market-maker behaviour proxies**
   - Liquidity accumulation/withdrawal, replenishment, absorption, large participant proxies and limits on attribution.
3. **Self-fulfilling price levels**
   - Round numbers, prior highs/lows, shared reference levels, liquidity concentration and whether predictable reactions reinforce themselves.
4. **Open interest, positioning and leverage**
   - OI changes, long/short ratios, top-trader positioning and crowded positioning.
5. **Order flow and directional pressure**
   - Aggressor-side flow, imbalance, absorption, exhaustion and confirmation/divergence.
6. **Funding and borrowing costs**
   - Funding, borrowing rates, leverage demand and subsequent market behaviour.
7. **Liquidity, volatility and execution**
   - Depth, spread, replenishment, volatility, market impact, slippage and delay.
8. **Time-based behaviour**
   - UTC time-of-day/session patterns in liquidity, volatility and directional pressure.

## Evidence rules

- Use only observations actually present in the uploaded files. Never synthesize missing records or silently interpolate.
- Convert all timestamps to UTC before joining data.
- Keep archive calendar boundaries distinct from the project's UTC research window. In particular, trade archives use an Asia/Shanghai calendar in the collector, while order-book archives are requested on UTC days; filter each row by its actual timestamp.
- Verify timestamp continuity, duplicate records, schema, row counts, archive integrity and coverage before calculating results.
- Label every result as full-month, partial-window, daily-only or unavailable.
- Distinguish descriptive association, predictive evidence and causal claims.
- Avoid look-ahead bias: predictors at time t may only use information available by t; outcomes begin after t.
- Report effect size, sample count, uncertainty, robustness checks and counterexamples, not just correlations or selected screenshots.
- Use chronological train/validation/test splits for any predictive claim. Do not randomly shuffle time-series observations.
- An observed order-book pattern cannot identify the participant or prove intent.

## Required deliverables for each investigation

1. Research question and falsifiable hypotheses.
2. Data inventory, coverage and known limitations.
3. Reproducible analysis code and configuration.
4. Machine-readable outputs (CSV/Parquet/JSON) and charts where useful.
5. Findings report with measured results, uncertainty and counterexamples.
6. Interpretation, limitations and explicit conclusion.
7. Whether the result is suitable for further strategy testing.

## Current status

Question 1.1 has a corrected descriptive evidence report based on the October archive. Read the [deep-dive report](01-price-formation/question-1.1-deep-dive.md), [analysis plan](01-price-formation/analysis-plan.md), and [findings summary](01-price-formation/findings.md). Corrected run [49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610) applies exact-horizon validity, compares depth within flow-size buckets, and checks daily stability. The result is a weak positive association between taker-flow imbalance and forward midpoint returns that attenuates over 60 seconds; thinner opposing depth is associated with larger moves within each coarse flow-size bucket. These are descriptive associations, not causal or execution-ready evidence. Event-time sequencing, quote/trade decomposition, multivariate controls and out-of-sample validation remain outside this first answer.
