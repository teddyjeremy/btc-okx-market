# Findings — Question 1.1: What drives BTC perpetual price movements?

**Status:** Descriptive October 2026 analysis completed; findings are associations, not causal identification or a validated trading signal.  
**Instrument:** OKX BTC-USDT-SWAP  
**Research window:** 2026-10-01 00:00:00 UTC to 2026-11-01 00:00:00 UTC (end-exclusive)

**Detailed report:** [Question 1.1 deep dive](question-1.1-deep-dive.md) — ten-section analysis with coverage, full flow-decile results, depth-conditioned movement, interpretation, limitations and follow-up tests.

## Executive answer

The October evidence points to **aggressive taker flow as the clearest measured short-horizon directional correlate**, while **available opposing-side liquidity conditions how strongly the market moves**. Buy-heavy trade seconds tend to be followed by small positive mid-price changes; sell-heavy seconds tend to be followed by small negative changes. The relationship is modest and fades as the horizon lengthens. Larger absolute five-second moves occur when opposing displayed depth is thinner, but trade size is also larger in those observations, so the independent contribution of depth has not yet been isolated.

This is an empirical description of one instrument over one month. It does not prove that order flow causes the subsequent move, identify the participants behind the flow, or establish a profitable strategy after execution costs.

## Data coverage and integrity

### Trades

The full monthly ZIP was streamed and filtered by created_time to the exact UTC window. Coverage audit: [run 49079723807](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49079723807).

- 72,065,031 total CSV rows scanned.
- 71,415,306 rows inside the October UTC window; 649,725 rows precede it; none fall at or after the end boundary.
- Zero malformed rows and zero out-of-order timestamp transitions.
- First in-window trade: 2026-10-01 00:00:00.165 UTC.
- Last in-window trade: 2026-10-31 15:59:59.878 UTC.
- 44,160 of 44,640 UTC minute bins contain trades; the final 480 minutes (eight hours) have no trade records because the monthly archive ends at the Asia/Shanghai month boundary.

**Coverage restriction:** trade-flow conclusions cover October 1 through October 31 15:59:59.878 UTC only. The final eight hours of October are excluded; they are not treated as zero trading activity.

Archived trade side is OKX taker side (buy/sell). In the UTC window, archived size totals were 104,700,346.34 buy contracts and 107,622,033.42 sell contracts, a net sell imbalance of about 1.38% of gross contracts. SWAP size is in contracts; no conversion to BTC has been applied.

### 50-level order book

The full audit streamed all 31 daily files: 218,720,933 rows, zero malformed timestamp rows, and no audit errors.

- 30 out-of-order transitions in exchTimeMs; zero equal-adjacent exchange timestamps.
- 12 positive exchange-time gaps above one second, three above five seconds, none above 60 seconds.
- Maximum positive exchange-time gap: 8.3 seconds.
- Sampled timeMs - exchTimeMs median offsets were approximately 23–28 ms across daily files.

The daily audit's minute-bin counter includes boundary timestamps that can fall just outside a UTC day; its raw 1440 - bin_count field can therefore be negative and must not be interpreted as missing-minute coverage. The event-gap statistics above are the relevant continuity diagnostics.

### Other collected data

The dataset also contains 400- and 5000-level snapshot-plus-update archives, and REST mark/index reference series. Those deeper books were not reconstructed for this first pass. The measured analysis uses the 50-level full-row feed.

## Q1.1 analysis method

Analysis workflow: [run 49088880190](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49088880190).

- Trade events were aggregated into one-second bins by taker side.
- Book rows were reduced to the latest full 50-level row per second using exchTimeMs.
- Features include midpoint, quoted spread, bid/ask quantity depth at levels 1/5/10/20/50, and depth imbalance.
- Trade seconds were joined to the per-second book series.
- The joined sample contains 2,258,401 trade-active seconds and 71,371,878 trades.
- Exact elapsed-second checks yielded 2,258,401 valid one-second forward observations and 2,257,946 valid 60-second observations.

**Important interpretation limits:**
1. Trade flow is aggregated across a second while the selected book state is the latest book row in that same second. The code does not enforce exact event ordering between the last trade and selected book update inside that second. Treat the results as second-level associations, not strict causal prediction.
2. Trade-active seconds only are included; quiet seconds are not zero-filled.
3. The decile query filters on valid one-second outcomes. Longer-horizon decile averages are not separately filtered for each horizon and should not be used as precise horizon estimates.
4. The overall correlation summary filters on valid one-second observations, not each individual longer horizon. The one-second result is the cleanest reported directional statistic; longer-horizon correlations are indicative only.
5. No block bootstrap, confidence intervals, multivariable controls, chronological out-of-sample test, or fee/slippage profitability test was run in this pass.
6. Contract quantities are not converted to BTC, and price-times-contracts is not USD notional.
7. Associations between trades, quotes, and returns do not establish causation.

## Measured results

### 1. Aggressive flow and immediate direction

Across 2,258,408 joined trade-active seconds:

- Correlation between one-second taker-flow imbalance and the next one-second mid-price return: **+0.05710**.
- Mean forward one-second return in the most sell-heavy flow decile: **−0.02896 bps**.
- Mean forward one-second return in the most buy-heavy flow decile: **+0.02264 bps**.
- Difference between those extreme decile means: approximately **0.05160 bps**.

The decile pattern broadly changes from negative returns in sell-heavy seconds to positive returns in buy-heavy seconds. However, the most extreme deciles have mean flow imbalance exactly −1 or +1, indicating many one-sided trade seconds; the deciles are not evenly spaced in flow intensity.

**Finding:** H1 is directionally supported at the one-second descriptive level, but the correlation is small. Flow imbalance alone is not a strong signal and should not be treated as a sufficient entry rule.

### 2. Flow association across longer horizons

The logged correlations between flow imbalance and forward mid returns were:

| Horizon | Corrected correlation |
|---|---:|
| 1 second | +0.05710 |
| 5 seconds | +0.05205 |
| 10 seconds | +0.04298 |
| 30 seconds | +0.02828 |
| 60 seconds | +0.02070 |

The reported longer-horizon figures have the per-horizon validity caveat described above. Their direction and decay are suggestive, but they need a corrected per-horizon calculation before being treated as confirmed estimates.

**Finding:** The initial evidence suggests the flow/return relationship is strongest immediately and fades with time. It does not establish durable continuation over a minute.

### 3. Opposing depth and move size

The 5-second liquidity table uses rows with an exact five-second future book observation and sorts them into quintiles by displayed depth on the side opposing the signed trade flow.

| Opposing-depth quintile | Mean opposing depth (contracts) | Mean absolute signed flow (contracts) | Mean absolute 5s move (bps) |
|---|---:|---:|---:|
| 1 — thinnest | 90.5 | 96.5 | 0.914 |
| 2 | 375.5 | 86.3 | 0.709 |
| 3 | 661.9 | 72.3 | 0.619 |
| 4 | 1,013.7 | 65.3 | 0.599 |
| 5 — deepest | 1,996.0 | 53.5 | 0.593 |

The thinnest-depth group had about 54% larger average absolute five-second moves than the deepest group. But it also had about 80% larger average absolute signed contract flow. This comparison therefore does **not** isolate a depth effect at equal flow size.

**Finding:** H2 is suggestive: thin opposing depth coincides with larger short-horizon movement. A size-normalized or regression-based test is required before concluding that depth independently amplifies impact.

### 4. Best quotes, spread, and persistence

The analysis measured an average quoted spread of about 0.0122 bps and average top-five depth imbalance of about +0.0026 in the joined sample. These are descriptive averages only. The current pipeline did not decompose price changes into quote revisions versus executions, nor did it test replenishment/absorption or reversal events with event-level book reconstruction.

**Finding:** H4 (independent best-quote contribution) and a complete H5 persistence/mean-reversion test remain unanswered by this run.

## Answer to Question 1.1

For the October 2026 OKX BTC-USDT-SWAP sample, the best-supported description is:

1. **Aggressive taker buying/selling is associated with immediate directional pressure.** Buy-heavy seconds are followed by positive short-horizon mid-price changes on average; sell-heavy seconds by negative changes.
2. **Displayed opposing liquidity is an important conditioning variable.** Larger moves cluster in thinner opposing-depth conditions, although larger trade flow in those same conditions is a confounder not yet controlled for.
3. **The measured flow relationship is modest and short-lived.** Its one-second correlation is only +0.057 and appears to weaken at longer horizons.
4. **The data do not support a single-variable explanation.** Flow, available depth, spread, quote updates, volatility, and participant behaviour interact. This analysis has not yet quantified all of those components independently.

Therefore, the first question has a useful descriptive answer, but not a causal or execution-ready answer. Do not infer institutional identity from these public order-book/trade proxies.

## What remains outside this first answer

- Correct event-time ordering of trades and book updates within each second.
- Recalculate each forward horizon using its own exact-validity filter.
- Control for signed-flow magnitude when estimating depth-conditioned impact.
- Add block-bootstrap confidence intervals and chronological out-of-sample validation.
- Reconstruct the 400-level snapshot/update book if deeper-liquidity or replenishment claims are needed.

These are targeted validation improvements, not reasons to recollect October data. The existing archive is sufficient to proceed with the next targeted analysis pass.

## Reproducibility

- [Schema audit](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49088880193)
- [Detailed coverage audit](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49079723807)
- [Price-formation analysis](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49088880190)
- [Hugging Face October archive](https://huggingface.co/datasets/ndeda/btc-okx-market-data)
- [OKX API documentation](https://www.okx.com/docs-v5/en/)


## Corrected Q1.1 pass — run 49111270610

The earlier 5–60 second figures were provisional because they reused the one-second validity filter. Run [49111270610](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49111270610) corrected this. Exact-horizon flow/forward-midpoint correlations are 1s **+0.05710**, 5s **+0.05205**, 10s **+0.04298**, 30s **+0.02828**, and 60s **+0.02070**. Valid sample counts are 2,258,401; 2,258,370; 2,258,332; 2,258,181; and 2,257,946 respectively. The association weakens with horizon but remains positive through 60 seconds.

The corrected flow-decile results preserve the broad directional pattern, but they are not monotonic: decile 3 has the most negative mean returns and decile 8 the most positive. The extreme deciles contain many one-sided seconds, so imbalance must be read together with absolute flow and trade intensity.

A flow-size-stratified depth comparison was added. Within every absolute-flow quintile, the thinnest opposing-depth quintile has a larger average absolute 5-second move than the deepest: Q1 0.494 vs 0.350 bps; Q2 0.655 vs 0.479; Q3 0.807 vs 0.583; Q4 0.978 vs 0.732; Q5 1.287 vs 1.037. This supports a persistent conditional association between thin displayed depth and larger short-horizon moves, but it is not causal identification or a fully controlled regression.

Across 31 UTC days, all daily 1-second flow/return correlations are positive. The mean daily correlation is 0.06000; a bootstrap resampling the 31 daily estimates gives a 95% percentile interval [0.05645, 0.06342]. This is a day-level stability interval, not an event-level IID confidence interval.

**Updated conclusion:** Q1.1 now has a corrected and substantially stronger descriptive answer. Aggressive taker flow is weakly associated with immediate midpoint direction; the relationship attenuates over 60 seconds. Lower opposing displayed depth is associated with larger moves even within coarse flow-size buckets. It remains unproven that flow or depth independently causes the movement, that quote revisions are secondary, or that the effect is tradable after costs. No new collection is required for this conclusion.


October 31 is a partial UTC date in the trade archive because the final eight UTC hours are missing. Its daily correlation is included in the 31-day stability summary but is based on fewer observations than the other dates.