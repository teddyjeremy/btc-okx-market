# EXP-0017 — Corrected conditional volatility/trend tests

- Workflow: [49523831718](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49523831718)
- Frozen input: EXP-0014 panel from run 49522104151
- Artifact ID: 16871135774
- Status: completed successfully; one conditional short-side research lead; no strategy promoted.

## 1. Why this was rerun

EXP-0016 showed that the native hourly feature `1h_1h_realized_vol_24_bars_bps` is a 24-hour rolling measure built from hourly returns, not a one-hour measure. Since the bar builder requires every second in an hourly bucket and resets rolling calculations after gaps, the 24-hour feature was available on very few dates. Some conditional cells were concentrated in one or two dates, so their bootstrap intervals could not support a market-wide conclusion.

EXP-0017 uses completed 5-minute bars to construct the primary context:
- `5m_realized_vol_12_bars_bps`: approximately one hour of realised volatility (12 completed 5m returns).
- `5m_ret_12_bars_bps`: approximately one-hour return.
- `5m_ret_48_bars_bps`: approximately four-hour return.

Native 1h/4h features remain secondary comparisons. All thresholds are learned on Oct1–20 and frozen when applied to Oct21–31.

## 2. Frozen thresholds

| Feature | Development Q25 | Development Q75 | Meaning |
|---|---:|---:|---|
| 5m 12-bar realised volatility | 16.27 bps | 36.96 bps | Approx. 1h volatility |
| 5m 12-bar return | -13.70 bps | +14.80 bps | Approx. 1h direction |
| 5m 48-bar return | -26.64 bps | +32.09 bps | Approx. 4h direction |

Low/middle/high volatility and down/neutral/up trend bins use these development-only cut points. Later-period values are not re-quantiled.

## 3. Main result: one conditional 60-minute short lead

The strongest reasonably supported cell was:

- 1h volatility in the **middle band**: 16.27–36.96 bps;
- completed 4h return in the **upper quartile**: above +32.09 bps;
- short outcome measured 60 minutes after the completed 5m decision.

| Metric | Development Oct1–20 | Later Oct21–31 (already inspected) |
|---|---:|---:|
| Observations | 631 | 353 |
| Active UTC dates | 18 | 11 |
| Mean net outcome | +1.60 bps | +6.10 bps |
| Median net outcome | +1.79 bps | +5.66 bps |
| Win rate | 52.3% | 57.5% |
| 10th percentile | -29.66 bps | -19.75 bps |
| 90th percentile | +35.64 bps | +34.51 bps |
| Daily-block bootstrap 95% interval for mean | [-4.74, +8.20] | [+1.84, +11.08] |

These outcomes already include the EXP-0014 spread-crossing estimate and additional 2bps stress. They still exclude exchange fees, funding cashflows, depth-aware slippage, queue position, partial fills and latency.

The candidate cell's development mean is positive but its uncertainty interval includes zero. The later interval is positive, but that period has already been inspected and cannot be called an untouched holdout. The 10th-percentile outcomes also show meaningful downside. This is a **research lead**, not a proven edge.

At 30 minutes, the same cell was much weaker:
- Development n=648, mean +0.22 bps, median +0.65 bps, win rate 51.5%, 95% interval [-3.58, +4.10].
- Later n=360, mean +2.19 bps, median +0.81 bps, win rate 52.5%, 95% interval [-0.15, +5.04].

This suggests that if the relationship survives a complete replay, its useful holding horizon may be closer to 60 minutes than 30 minutes. That must be tested rather than assumed.

## 4. Why this is not yet a trading rule

### The 1h trend definition did not replicate the same way

When the trend axis used the approximately one-hour return instead of the four-hour return, the middle-volatility/up-trend 60m short cell was -2.62 bps in development and +4.90 bps later. The sign changed. The four-hour context produced the more consistent result in this sample, but its threshold must be treated as frozen and tested on unseen data.

### Other volatility/trend cells were unstable

Several cells were profitable in one segment and negative in the other. The high-volatility short cells did not consistently outperform across trend directions. No long-side cell met the same basic standard of positive mean and median in both segments with adequate samples.

### Extra positioning and flow features did not provide stable confirmation

Inside the candidate middle-volatility/four-hour-up cell:
- top-trader account and position-size ratio quartiles were often thin or supported by very few shared dates; some gradients changed direction;
- OI change gradients did not repeat consistently;
- 5m flow-imbalance and near-touch book-imbalance quartile differences were small or inconsistent;
- spread is retained as an execution/risk variable, not a positive signal.

Therefore EXP-0017 does **not** support adding wallet-like or institutional-positioning proxies, OI, flow or static book imbalance as mandatory confirmation filters for this candidate. They remain useful context to investigate, but the tested evidence did not show stable incremental value.

## 5. Statistical and data limits

1. The 5m-derived one-hour features have substantially better coverage, and the candidate cell spans 18 development dates and 11 later dates. This is a major improvement over EXP-0016's sparse native 24-hour hourly feature.
2. The daily block bootstrap resamples UTC dates (500 resamples, fixed seed). It preserves day clustering better than treating every 5m row as independent. It does not remove overlap between forward outcomes.
3. The screen still tests multiple predeclared features, horizons, directions and cells. No broad multiple-testing correction has been applied.
4. Oct21–31 was already inspected in earlier work; it is replication only.
5. This is one venue and one month. It cannot reveal named institutions, their private indicators, exact stop orders or precise liquidation prices.

## 6. EXP-0018 — complete replay of the one surviving lead

Carry only this exact research condition into the next replay; do not optimise its thresholds on the same sample:

- Signal after a completed 5m close.
- 5m-derived 1h realised volatility between 16.27 and 36.96 bps.
- 5m-derived 4h return above +32.09 bps.
- Short direction.
- Compare 30m and 60m time exits first; then test a small predeclared set of stop/target and flow-reversal exits.
- Enforce one position at a time and a 60-minute cooldown for the 60m version so the same market move is not counted repeatedly.
- Enter only after the signal timestamp, with delayed executable bid/ask pricing and explicit fees, depth-aware slippage and funding where applicable.
- Report trade count, daily concentration, net expectancy, win rate, average win/loss, profit factor, drawdown, MFE/MAE and tail losses.
- Compare against an unconditional short baseline and a simpler four-hour-trend-only baseline.

October is now a discovery/replay dataset, not a validation set. Even if the replay looks attractive, collect a later unseen period before promoting the rule.

**Decision:** one 60-minute short condition advances to complete-trade replay as a research candidate only. No live strategy is authorised.
