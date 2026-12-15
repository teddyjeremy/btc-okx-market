# EXP-0020 — Conventional technical-indicator family screen

- **Workflow:** [49532636873](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49532636873)
- **Artifact:** `exp0020-technical-indicator-families-49532636873` (artifact ID `16876401106`)
- **Status:** Completed successfully; discovery only; no indicator promoted.
- **Source panel:** EXP-0014 October 2026 full-market 5-minute panel plus reconstructed causal bars from the validated one-second source.
- **Decision cadence:** completed 5-minute close. Outcomes: 5, 15, 30, 60 and 180 minutes.
- **Chronological split:** October 1–20 development; October 21–31 previously inspected later segment. The later segment is not a pristine holdout.

## 1. What this experiment tested

The purpose was to stop treating “technical indicators” as one vague category. We built a broad, systematic screen of conventional indicator families used by retail traders, systematic traders and institutional research teams. These indicators do not reveal what a specific institution is watching. They are public mathematical transformations of price, range and traded-volume proxies, so the experiment tests whether those transformations describe useful market states in this dataset.

The workflow constructed complete contiguous 1-minute, 5-minute, 15-minute, 1-hour and 4-hour bars. It calculated indicator states on each timeframe and joined the most recently completed higher-timeframe state backward to each 5-minute decision close. It did not use a still-forming higher-timeframe candle. Rolling calculations restarted after a missing-bar gap rather than silently bridging it.

The completed run produced:

- 8,800 rows in the base 5-minute panel.
- 395 indicator features across the available timeframes.
- 6,374 market-wide feature/horizon/side/split screen rows.
- 2,457 conditional feature-bucket rows inside the two frozen short-side research states.

The families included EMA distances; MACD; RSI; ATR; ADX and directional movement; Stochastic; CCI; Williams %R; rate of change; Bollinger Bands; Keltner Channels; Donchian channels; Supertrend; Parabolic SAR; Ichimoku; OBV; MFI; Chaikin Money Flow; rolling and UTC-day VWAP; prior-day and prior-week levels and pivots; round-number distances; and volume-proxy z-scores.

The 4-hour bar history is short (153 complete bars), so not every long-lookback feature is available on that timeframe. Feature counts differ by timeframe and should not be mistaken for identical coverage.

## 2. Data and calculation rules

### 2.1 Causality and timeframe alignment

The 1m, 15m, 1h and 4h indicator states were backward-as-of joined from the latest fully closed bar at or before each 5m decision close. The source-bar age was retained. No future bar was intentionally used. Only complete contiguous bars entered rolling calculations; a gap reset the rolling state.

The feature panel covers the October research window. The validated trade stream ends at 2026-10-31 15:59:59.878 UTC, so the last eight hours of October do not have trade-derived bars. The panel's 8,800 five-minute rows and indicator coverage should be interpreted in light of that incomplete final day.

### 2.2 Volume-derived indicators are proxies

OBV, MFI, Chaikin Money Flow and volume-proxy features use reconstructed aggregate trade-flow quantity. This is not an independently sourced native candle-volume series. It is also not signed aggressor flow unless the feature definition explicitly uses aggressor-side information. Therefore, OBV/MFI/CMF results should be described as price-and-aggregate-quantity features, not proof of institutional accumulation or buying intent.

### 2.3 Outcome cost model

Market-wide outcomes inherit the EXP-0014 fixed-horizon outcome convention: approximate spread crossing plus an additional 2 bps stress. They exclude full fee schedules, funding cashflows and depth-aware execution costs. They are not the same as the EXP-0018 non-overlapping complete-trade replay or the EXP-0019 full-depth book-walk.

The conditional candidate screen uses overlapping 5-minute decision rows. Multiple signals can refer to overlapping future price paths. These observations are not independent trades, and the conditional means must not be read as executable portfolio returns.

## 3. The central result: indicator information is weak at short horizons and more visible over longer horizons

Across the market-wide screen, median absolute Spearman correlations generally grew with the forward horizon. For example, in the development segment the median absolute correlation across eligible features was approximately 0.023 at 5 minutes, 0.029 at 15 minutes, 0.040 at 30 minutes, 0.044 at 60 minutes and 0.079 at 180 minutes. In the later inspected segment, the corresponding medians were approximately 0.028, 0.036, 0.035, 0.031 and 0.038.

This does **not** mean the indicators predict the future strongly. The larger 180-minute development association was not reproduced at the same scale in the later segment. Longer horizons also allow a trend or regime feature to correlate with a larger accumulated move, and overlapping returns increase dependence between observations.

At 5 minutes, the strongest absolute market-wide correlations were still small: about 0.06 in development and 0.087 in the later segment. At 60 minutes, selected indicators reached around 0.14 in development and 0.23 in the later segment, but the leaders changed. At 180 minutes, development's strongest leads included 5m EMA-200 distance (short-side rho +0.280), 15m Donchian-55 lower-channel distance (+0.255), and 1h ATR-21 (+0.224). In the later segment, leaders shifted to 1h Stochastic D (+0.341), 1h DI spread (+0.277), 1h Supertrend direction (+0.260), and 15m Donchian-55 lower-channel distance (+0.249).

The changing leaders are important. A feature that looks strongest in one period is not automatically a stable market law. Many related indicators are also transformations of the same underlying price path, so a long list of top-ranked features does not represent a long list of independent discoveries.

## 4. Long and short screen results are not independent confirmations

The long and short outcome columns are nearly exact sign mirrors for a given feature, timeframe, horizon and sample. This is expected when the same forward price move is converted into opposite directional returns. A feature that ranks observations toward positive future price movement will naturally help the long-side correlation and reverse the sign for shorts.

Therefore, seeing the same absolute correlation on both sides is not two independent pieces of evidence. Direction-specific strategy testing still matters because entry rules, stops, costs, funding and trade availability can differ, but the raw screen itself does not establish two separate edges.

## 5. What the market-wide leaders appear to be measuring

### 5.1 Trend and moving-average location

EMA distance and MACD summarize where price sits relative to smoothed recent price and whether shorter smoothing is above or below longer smoothing. They are different ways of describing trend and momentum, not independent order-flow measurements.

The 5m EMA-200 distance was a strong 180-minute development discriminator. For short outcomes, the mean moved from about -19.49 bps in the lowest feature quartile to +11.76 bps in the highest quartile, a 31.25 bps Q4-minus-Q1 gradient. That is a substantial descriptive gradient, but it did not establish a stable standalone rule: the feature was selected from hundreds of comparisons, its later-period ranking was not similarly dominant, and the result is based on overlapping fixed-horizon observations.

### 5.2 Channel and breakout position

Donchian channels describe where price sits relative to a recent high/low range. Keltner channels use a moving average and ATR-based envelope. Bollinger Bands use a moving average and standard-deviation envelope. These tools can describe extension, compression, breakout and range position.

The 15m Donchian-55 lower-channel distance was among the strongest 180-minute features in both segments, with short-side rho +0.255 in development and +0.249 in the later segment. That is one of the more directionally consistent market-wide observations. However, the quartile gradient, overlapping samples and dependence on a single month still require a non-overlapping replay and a new time period before treating it as useful.

### 5.3 Volatility and range

ATR measures recent true range; Bollinger width and Keltner width describe different forms of range expansion or contraction. ADX measures trend strength rather than trend direction. The 1h ATR-21 feature was a meaningful 180-minute development discriminator but was not a similarly dominant later leader. At 60 minutes, the strongest volatility-related relationships shifted materially between segments.

This supports a key distinction: volatility can determine how far a move travels and how risky an entry is without reliably telling us which direction to trade. A volatility filter should be tested inside a directional state, not used as a directional signal by itself.

### 5.4 Oscillators

RSI, Stochastic, CCI and Williams %R measure recent momentum or the position of the close within recent price ranges. They often appear to signal “overbought” or “oversold,” but those labels do not guarantee reversal. In a strong trend, an oscillator can remain elevated or depressed while price continues.

The later-period 180-minute leaders included 1h Stochastic D and 1h Williams %R. The strongest development-period leads were different. That is not sufficient evidence for a generic overbought/oversold reversal rule.

### 5.5 Volume-derived indicators

OBV accumulates volume-proxy quantity with the direction of the bar; MFI combines price location and quantity; Chaikin Money Flow weights quantity by close location within the bar. These features may help describe whether activity accompanies price progress, but the underlying quantity series here is a reconstructed proxy and does not identify the participant.

OBV is notable in the conditional test of the frozen short candidate, discussed below. That is a research lead, not a claim that institutions are accumulating or distributing.

### 5.6 Reference levels and round numbers

Prior-day/week highs, lows, closes, pivots, and round-number distances represent widely visible reference prices. They may matter because traders can cluster entries, stops and profit-taking around shared levels. This dataset's screen did not prove that stops or liquidation orders sit at those prices. The features only measure distance from the reference levels.

Prior-day high/R1 distance showed large conditional bucket differences in development, but the effect weakened or changed in the later segment. These levels should be investigated with event studies that explicitly test approach, sweep, reclaim and rejection—not selected from a broad feature ranking alone.

## 6. Conditional test: do indicators add information inside our frozen short-side states?

This is the most strategy-relevant part of EXP-0020. We did not re-optimize the EXP-0017 volatility and four-hour trend thresholds. We tested each indicator against a median threshold calculated in development and applied unchanged to the later segment.

The two states were:

1. **Candidate middle-volatility + 4h-up:** 1h volatility between 16.26924 and 36.96484 bps, and 4h return above +32.08946 bps.
2. **Simpler 4h-up-only comparator:** 4h return above +32.08946 bps.

### 6.1 Frozen-state baselines in this panel

| Rule | Period | Rows | Active dates | Mean | Median | Win rate |
|---|---|---:|---:|---:|---:|---:|
| Middle-vol + 4h-up | Development | 631 | 18 | +1.60 bps | +1.79 bps | 52.30% |
| Middle-vol + 4h-up | Later inspected | 353 | 11 | +6.10 bps | +5.66 bps | 57.51% |
| 4h-up only | Development | 1,138 | 20 | +3.79 bps | +1.83 bps | 52.72% |
| 4h-up only | Later inspected | 645 | 11 | +1.52 bps | +3.00 bps | 53.95% |

These are fixed-horizon overlapping rows from the EXP-0014 outcome panel, not the non-overlapping EXP-0018/19 replay. Their values should not be substituted for the complete-trade results.

### 6.2 The strongest conditional leads: 5m OBV and short-term ATR

Two indicator families produced especially coherent median-split patterns inside the middle-volatility + 4h-up candidate.

**5m OBV z-score over 50 bars**

The development median threshold was 0.278657. Applying that same threshold to both periods:

| Period | OBV bucket | Rows | Active dates | Mean | Median | Win rate |
|---|---|---:|---:|---:|---:|---:|
| Development | Below median | 80 | 12 | -5.49 bps | -8.72 bps | 41.25% |
| Development | Above median | 548 | 18 | +2.81 bps | +3.05 bps | 53.83% |
| Later inspected | Below median | 64 | 8 | -0.30 bps | -3.19 bps | 43.75% |
| Later inspected | Above median | 287 | 11 | +7.44 bps | +7.09 bps | 60.28% |

The above-minus-below mean difference was +8.30 bps in development and +7.74 bps in the later inspected period. Median differences were also positive in both periods. The above-median group was better than the frozen candidate baseline by about +1.21 bps in development and +1.34 bps later, but this is not an executable portfolio improvement because observations overlap.

**Interpretation:** within this particular short-side market state, a higher 5m OBV z-score was associated with better subsequent short outcomes. This is counterintuitive if one assumes OBV should only be a trend-following long confirmation. It could reflect exhaustion/failed upside progress, a preceding upward move that becomes vulnerable, or a hidden regime relationship. This screen cannot distinguish those explanations. It is precisely why the next test must inspect trade paths, price progress per unit of activity, and whether the effect survives non-overlapping execution.

**5m ATR-7**

The development median threshold was 10.785648 bps:

| Period | ATR bucket | Rows | Active dates | Mean | Median | Win rate |
|---|---|---:|---:|---:|---:|---:|
| Development | Below median | 323 | 18 | +4.98 bps | +4.41 bps | 56.35% |
| Development | Above median | 308 | 17 | -1.94 bps | -1.18 bps | 48.05% |
| Later inspected | Below median | 159 | 11 | +9.49 bps | +9.04 bps | 66.67% |
| Later inspected | Above median | 194 | 8 | +3.33 bps | -0.29 bps | 50.00% |

The below-minus-above mean difference was +6.92 bps in development and +6.16 bps later. Median results pointed in the same direction.

**Interpretation:** lower very-short-term 5m ATR was associated with better short outcomes inside the already-selected middle-volatility/4h-up state. This is not contradictory to the middle-volatility 1h filter: one measures the broader 1h regime, while the other measures very recent 5m range. A possible market picture is a broader upward-trend context with moderate 1h volatility, followed by a quieter short-term pause or compression. The data do not yet prove that this is the mechanism.

The 5m ATR-21 and 15m ATR-14 also showed a similar lower-volatility bucket advantage, but these are correlated measurements of recent range, not independent confirmations.

### 6.3 Other conditional leads

Several features had same-direction mean bucket differences in both periods, but sample sizes or interpretation make them lower priority:

- 1h Ichimoku Tenkan distance: above-median group was better in both periods, but the below-median bucket was small (48 development, 31 later).
- 15m UTC-day VWAP distance: above-median group was better in both periods, but later below-median sample was only 34.
- 5m Chaikin Money Flow: above-median group was better in both periods, with more usable samples (213/418 development; 149/204 later), but it is related to OBV and uses the same aggregate quantity proxy.
- 15m Keltner upper-channel distance and 15m Parabolic SAR distance also showed positive mean gradients in both periods.
- Several prior-day level features showed large development gradients but materially smaller later gradients.

The two frozen strategy rules did not receive a consistent, independent confirmation from every indicator family. A large number of candidate features had opposite bucket effects between periods. For the simpler 4h-up-only comparator, 5m OBV z-score showed a positive above-median effect in both periods (+10.75 bps development and +8.94 bps later), and 15m Donchian position showed a stable negative gradient. But the other top features were less consistent, and the comparator itself has a different signal population.

## 7. Why no indicator is promoted yet

There are several reasons not to turn the best-looking bucket into a live rule:

1. **Multiple testing:** 395 features were screened over five horizons, timeframes and two periods. The best observed feature is likely to overstate its true predictive value unless confirmed independently.
2. **One-month dataset:** a single month can contain a narrow regime. October 21–31 has already been inspected in prior experiments and is not a pristine holdout.
3. **Overlapping observations:** conditional rows are 5-minute decision points with overlapping 5–180-minute outcomes. The apparent sample sizes are not counts of independent trades.
4. **Costs are incomplete:** the screen includes approximate spread crossing and 2 bps stress but not the full fee schedule, funding cashflows or the EXP-0019 full-depth sweep at each hypothetical entry and exit.
5. **Proxy semantics:** OBV, MFI and Chaikin features use aggregate trade quantity proxy. They do not identify institutional activity or order intent.
6. **Feature redundancy:** EMA, MACD, Supertrend, PSAR, Ichimoku, Donchian and channel features often encode overlapping trend/range information. A top-20 list can contain only a few independent concepts.
7. **Tail risk:** positive conditional means do not ensure acceptable adverse excursion, drawdown or stop placement. The candidate short state previously showed material negative tails.

The job emitted SciPy constant-input warnings for some correlation cells. Those occur when a feature is constant in a subset and Spearman correlation is undefined; they do not invalidate the artifact, but undefined cells must not be interpreted as zero correlation.

## 8. Decision and next experiment

**Decision: no promotion.** EXP-0020 does not justify adding a conventional indicator to a production bot or treating any one indicator as an institutional signal.

It does identify two priority leads for a controlled next experiment within the existing short-side candidate:

1. **5m OBV z-score 50 bars above the development median of 0.278657.**
2. **5m ATR-7 below the development median of 10.785648 bps.**

The next experiment should use the same frozen entry and non-overlapping replay discipline as EXP-0018/19. It should compare, without re-optimizing thresholds:

- the original middle-volatility + 4h-up candidate;
- OBV-above-median only as an incremental filter;
- ATR-below-median only as an incremental filter;
- both filters together as a predeclared interaction test;
- the simpler 4h-up-only comparator.

Report trade counts, active dates, mean/median, profit factor, win rate, MFE/MAE, stop/target behaviour, one-position-at-a-time portfolio results, depth-walk costs and fee sensitivity. Do not choose the best combination by repeatedly searching thresholds on October data. If the filters reduce the sample too far, that is a result, not a reason to relax the threshold after seeing outcomes.

After this replay, the research should move to trade-level volume-profile reconstruction and independent validation on genuinely new dates. Volume profile POC/value-area nodes must be calculated from actual trade prints; they must not be approximated from candle bars.

## 9. Reproducibility files

Artifact `exp0020-technical-indicator-families-49532636873` contains:

- `metadata.json` — feature inventory, causal rules, split and limitations.
- `btc_5m_panel_with_technical_indicators.parquet` — full enriched 5m decision panel.
- `technical_indicator_marketwide_screen.csv` — all market-wide feature/horizon/side/split statistics.
- `candidate_conditioned_indicator_ablation.csv` — frozen-state median bucket tests.
- `top_indicator_leads_by_split.csv` — sorted lead diagnostics.
- `frozen_short_state_baselines.csv` — baseline values for the two frozen short states.

Workflow run: [49532636873](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49532636873). No indicator or strategy is promoted by this experiment.
