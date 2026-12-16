# EXP-0037 — Hourly positioning and price/OI quadrant behaviour map

## Decision

**Descriptive research only; no strategy candidate promoted.** The one-observation-per-hour map shows potentially useful differences between price/OI states, but behaviour changes across the October splits and the cohort sizes are not sufficient to attribute actions to institutions, retail traders, or other specific participants.

## Run and coverage

- Workflow run: [49851462875](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49851462875), succeeded.
- Artifact: 17026380053.
- Input: EXP-0014 full 5m market-time panel, 8,800 rows.
- Sample: 737 UTC-hour observations, exactly one per hour; no duplicate hours.
- Development: 480 hourly samples; previously inspected later October: 257.
- OI and all three hourly positioning ratios were available on 432 hourly samples (58.62%); first available sampled hour was Oct13 17:00 UTC, last Oct31 16:00 UTC. Missing observations before that remain missing.
- Forward outcomes: 15/30/60/180m, both directions, using panel executable-side +2bps stress columns. These are overlapping forward outcomes, not independent trades.

## How to read the quadrants

- Price up + OI up: price advanced while aggregate open interest increased. Consistent with new exposure entering, but cannot reveal which side initiated or whether the exposure was directional, hedged or arbitrage-related.
- Price down + OI up: price fell while OI increased. Consistent with new exposure during the decline; not proof of new shorts.
- Price up + OI down: price rose while OI decreased. Consistent with position closure/short covering, but not proof of short liquidations.
- Price down + OI down: price fell while OI decreased. Consistent with position closure/deleveraging, but not proof of long liquidations.

All-account account ratio, top-trader account ratio and top-trader position ratio remain distinct. A ratio is not a net-position count. Relative log-ratio differences are only cohort tilt comparisons.

## Descriptive 30-minute results

At the panel's +2bps stress, simple price/OI quadrants showed:

| Split / state | Direction | n hourly observations | Mean | Median | Win rate |
|---|---|---:|---:|---:|---:|
| Oct1–20, price up + OI up | Long | 41 | -5.62 bps | -6.85 bps | 39.0% |
| Oct1–20, price up + OI up | Short | 41 | +1.68 bps | +2.83 bps | 58.5% |
| Oct21–31, price up + OI up | Long | 59 | -4.70 bps | -5.86 bps | 37.3% |
| Oct21–31, price up + OI up | Short | 59 | +0.73 bps | +1.83 bps | 59.3% |
| Oct1–20, price down + OI down | Long | 32 | +3.84 bps | +1.88 bps | 53.1% |
| Oct21–31, price down + OI down | Long | 51 | -6.64 bps | -6.06 bps | 39.2% |

These are not matched-control effects or executable complete-trade results. The price-up/OI-up short-side response is directionally similar in both splits, but mean outcomes are small relative to lower-tail losses (p10 approximately -24.6 bps development and -29.7 bps later). The price-down/OI-down long response reverses between splits. This is not a stable fade/mean-reversion rule.

## Positioning divergence

The relative top-account vs all-account ratio comparison was dominated by the category where the top-account ratio was less long-tilted than the all-account ratio. For 30m outcomes, the development sample had 172 hourly observations per direction (long mean -2.34 bps, short -1.62 bps); later October had 255 per direction (long -4.38 bps, short +0.41 bps). This broad descriptive split does not isolate a reliable directional advantage.

Further interaction with top-position vs top-account ratios fragmented the sample into many small groups. Numerous groups had fewer than eight active dates, so their bootstrap intervals were suppressed. Those small groups must not be used as evidence of participant behaviour.

## What we learned about the players — and what we did not

1. OI rising while price rises is not automatically bullish continuation. In this sample, forward long outcomes were negative on average at 30m in both splits. This may reflect a short-term reversal, inventory transfer, hedging, or simply the distribution of the selected October sample.
2. The same price/OI quadrant can have different outcomes in different periods. Price down + OI down had a positive development-period long mean but negative later-period mean.
3. Aggregate ratios provide context about relative cohort tilts, not the identities, motives or exact positions of market participants.
4. OI decrease is not a liquidation record. It can reflect voluntary closing, risk reduction, hedge adjustments or other position changes.
5. The data does not show which cohort supplied liquidity, who initiated trades, or who was forced to close. Those require corroboration from trade flow, book response and event sequencing.

## Limitations and next step

- Only one hourly sample per UTC hour; no intrahour OI/positioning inference.
- 432 valid hourly observations, with missing OI/positioning before Oct13 17:00 UTC at this sampling cadence.
- Adjacent hourly forward outcomes overlap; do not count them as independent trades.
- Multiple quadrant and divergence combinations create small groups; this was descriptive, not a pre-registered significance test.
- October21–31 is previously inspected, not a pristine holdout.
- +2bps panel stress does not include a complete structural stop/target replay, account-specific fees or funding cashflows.

Next, do not further slice these same hourly quadrants. Use the descriptive result to define a separate event-sequence study: detect the first hourly OI/ratio update, then measure subsequent 5m aggressive flow, price progress, opposing depth response and acceptance/rejection at frozen structural levels. Keep one event per episode, use matched controls, correct for multiple comparisons, and require exact quote replay before considering any trade hypothesis.
