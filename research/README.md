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

Question 1.1 is complete. Its corrected descriptive evidence report is [Question 1.1 deep dive](01-price-formation/question-1.1-deep-dive.md).

Question 1.2 — **How does price respond to aggressive buying and selling?** — is now documented in [Question 1.2 deep dive](01-price-formation/question-1.2-aggressive-buying-selling.md). It uses the existing October trade and 50-level book archive and corrected analysis run [49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610). The measured association between taker-flow imbalance and forward midpoint return is positive but modest, weakening from +0.05710 at one second to +0.02070 at sixty seconds. Thinner opposing displayed depth is associated with larger five-second moves, including within broad flow-size buckets. These are descriptive associations, not causal identification or a validated trading edge.

The October trade archive lacks the final eight UTC hours of the month. Event-time sequencing, quote/trade decomposition, full multivariable controls, block-bootstrap uncertainty for the event-level estimates, chronological out-of-sample validation, and realistic execution testing remain limitations.

## 5-minute strategy research status

The parallel strategy track is maintained in [strategy-lab/README.md](strategy-lab/README.md), with its chronological evidence inventory in [strategy-lab/MASTER-RESEARCH-ROADMAP.md](strategy-lab/MASTER-RESEARCH-ROADMAP.md) and experiment audit trail in [strategy-lab/experiment-register.md](strategy-lab/experiment-register.md).

Current status: **V0.0 — no validated long or short strategy**. Indicators are studied as observable reference points that may help explain other participants' behaviour, not as an automatic indicator stack. Public aggregate data cannot identify institutions, market makers or individual traders. October is discovery only; November remains sealed. EXP-0047 is now complete as a diagnostic with no strategy promotion; see [its final report](strategy-lab/EXP-0047-FINAL-DIAGNOSTIC-50467778257.md). The three-date EXP-0041C source-0 trade / L2 temporal-order pilot (October 7, 15 and 27) completed successfully; strict trade-before-book allocations were only 0.0010–0.0021% of gross displayed reductions and about 99.94% remained unmatched under the strict FIFO convention. The unmatched residual is not a cancellation estimate. See [the pilot report](strategy-lab/EXP-0041C-THREE-DATE-FIFO-PILOT-RESULTS-50468286456.md). The next measurement step is bounded expansion to the remaining October dates.
