# Provisional Rule Formulation — EXP-0008

**Status:** exploratory rule candidate; not approved for live trading  
**Instrument:** OKX BTC-USDT-SWAP  
**Source:** candidate replay artifact from Q3 run 49125652559 and 5-minute multi-timeframe EXP-0003/0004 outputs  
**Data window:** October 2026 UTC. Development: Oct 1–20. Later inspected segment: Oct 21–31, with source coverage on Oct 31 ending at 15:59:59.878 UTC. The later segment is not a pristine holdout.

## 1. Decision from the evidence so far

Use partial data now. Do not wait for complete OI, positioning, or funding history. Keep each metric's available start/end time and only evaluate rules on timestamps where all required inputs are genuinely available.

The strongest current candidate in the trade-level replay is **CAND_A: a selective long reversal after an unusually weak 5-minute move inside a completed 1-hour downtrend and middle-volatility regime, but only when the completed 1-minute path agrees with the long direction**. This is a research candidate, not a proven edge. Its sample is small (20–25 trades in the filtered 30–60 minute variants), and the later segment has already been inspected.

## 2. Rule candidate A — selective countertrend long

### Regime and setup

1. Use only completed candles and completed higher-timeframe state.
2. The completed 1-hour regime must be classified as a downtrend.
3. The completed 1-hour volatility state must be in the middle range, using thresholds estimated on Oct 1–20 only.
4. The completed 5-minute six-bar momentum must be at or below the development-period 20th percentile. The recorded threshold is approximately **−13.58 bps**.
5. The direction is long: this is a countertrend/reversal attempt, not a trend-following long.

### Entry confirmation

6. Require the completed 1-minute path over the completed 5-minute candle to agree with the long direction.
7. If the 1-minute path does not agree, skip the trade. Do not substitute a same-direction flow-only condition; it was not as consistently strong for this candidate.
8. Enter only after the 5-minute candle has completed, at the next available quote. The original replay approximates a marketable fill by crossing half the observed spread.

### Initial exit candidates

Test a hard maximum holding period of **30 minutes** and **60 minutes**. Do not allow the trade to drift automatically to 180 minutes: the 180-minute time-exit result was unstable (−4.58 bps in development versus +12.55 bps in the later inspected segment).

At an additional 2 bps round-trip cost stress, on top of the replay's spread crossing:

| Exit | Development (Oct 1–20) | Later inspected (Oct 21–31) |
|---|---:|---:|
| 30-minute time exit | 24 trades; 66.7% wins; +13.13 bps mean; PF 5.05 | 25 trades; 64.0% wins; +6.42 bps mean; PF 1.91 |
| 60-minute time exit | 20 trades; 65.0% wins; +14.07 bps mean; PF 3.43 | 20 trades; 65.0% wins; +18.43 bps mean; PF 3.17 |

The 60-minute path-confirmed variant's reported trade-mean bootstrap intervals were +4.43 to +26.44 bps in development and +1.05 to +43.79 bps in the later inspected segment. These intervals do not remove the small-sample, selection, or regime risks.

### Stop/target alternative

A 60-minute maximum hold, stop at 1.5 times the six-bar mean 5-minute range, and target at 2 times the stop distance produced:

- Development: 23 trades, 65.2% wins, +10.75 bps mean, profit factor 2.06.
- Later inspected segment: 23 trades, 56.5% wins, +9.96 bps mean, profit factor 2.03.

This is a secondary exit variant, not yet selected. Its development bootstrap interval crossed zero (−0.75 to +27.67 bps), so it is less convincing than the time-exit variant on this sample.

## 3. Why the other candidate families are not promoted

- **CAND_B (range, middle volatility, short after 3-bar momentum in Q4):** negative later-period 30- and 60-minute outcomes, including after 1-minute confirmation. Reject this version for now.
- **CAND_C (downtrend, middle volatility, short after very strong 3-bar momentum):** attractive development results in some variants, but weak or negative later results. Too unstable.
- **CAND_D (range, middle volatility, short after 6-bar momentum in Q4):** 60-minute 1-minute path-confirmed outcomes were mildly positive in both segments (+2.07 and +2.97 bps at the 2 bps extra-cost stress), but both bootstrap intervals crossed zero. Keep as a secondary comparison, not the lead rule.
- Broad short signals with 15-minute trend alignment looked materially better in the later inspected segment (for example, +4.75 bps at 60 minutes and +10.04 bps at 180 minutes) but were negative in development. This is evidence of regime dependence, not a stable short edge.

## 4. Current rule status

**Provisional lead for the next replay:** CAND_A long reversal, with 1-minute path confirmation, 30- or 60-minute time exit.

Do not deploy it. The next replay must challenge it rather than simply optimize it:
- Compare 30-minute versus 60-minute exits on identical entries.
- Test early failure exits and trailing exits without changing the entry rules.
- Reconstruct stop/target sequencing conservatively, including gaps and quote availability.
- Report trade count, net expectancy, win rate, average win/loss, profit factor, drawdown, consecutive losses, holding time, MFE/MAE, and daily concentration.
- Stress additional round-trip costs above 2 bps and include actual account fee tier and funding when validated.
- Test liquidity, OI, positioning, funding and mark/index premium only on their true available timestamps. Hourly OI/positioning currently begin around Oct 13; do not pretend they cover Oct 1–12.
- Preserve the exact time coverage of each endpoint and report how many candidate trades are lost when a metric is required.

## 5. Evidence boundaries

The candidate replay used 2,649,577 one-second book observations and 1,272 candidate signal events across four candidate families. It uses completed 1-hour and 5-minute information, then the next observed second for entry. Time exits and stop/target exits use observed quote/spread approximations.

The October 21–31 segment has already been inspected during earlier research and is not an untouched holdout. The rule families were selected after inspecting this same month. The replay does not yet model the user's actual fee tier, funding cashflows, queue position, partial fills, full market impact, variable latency, or all intra-second stop/target touches. A positive replay result is therefore a candidate for further testing, not proof of a tradable edge.

## 6. Next experiment

Run a focused exit-management ablation on the fixed CAND_A entry events. Freeze the entry rules. Compare:
1. 30-minute time exit;
2. 60-minute time exit;
3. 1.5-range stop / 2R target with 60-minute cap;
4. break-even stop only after a measured favourable excursion;
5. volatility-adjusted trailing exit;
6. early exit when the 1-minute reversal confirmation fails or price re-enters the adverse impulse zone.

Only after this should the partially covered liquidity/OI/positioning/funding features be added as entry filters or risk modifiers. Their incremental value must be measured against the same frozen baseline, using timestamp-matched samples so coverage changes do not masquerade as an edge.
