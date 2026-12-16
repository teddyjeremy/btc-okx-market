# EXP-0033 — integrated market-state → liquidity event → participant response → executable trade path

## Objective

Combine the discoveries from price formation, flow acceleration, order-book depth, volume profiles, public technical reference levels, OI/positioning and matched event studies into a small set of coherent market narratives. The goal is to understand the other participants' likely constraints and mistakes, then test whether a trader can enter after evidence appears and exit before the thesis fails. This is not an indicator-stacking exercise.

## Evidence carried forward

- Q1 price formation: price changes when aggressive flow interacts with available liquidity; the book is dynamic and visible depth is not the full market.
- Q3 one-second flow: persistent escalating signed flow had stronger immediate movement but more negative subsequent acceleration than isolated flow. Late acceleration can be a poor chase point.
- EXP-0010/0022: full depth matters; static imbalance and fixed-depth comparisons were unstable. Sampled quote replay cannot model queue priority or market impact.
- EXP-0011/0027: absorption and depth contraction/recovery proxies did not prove market-maker intent, hidden liquidity or stop hunting.
- EXP-0023B: causal 1h/4h/24h normal-source volume profiles and value-area levels are available, with missing coverage preserved.
- EXP-0030B: broad profile touches were weak; some exact 1h/4h VAH/VAL directional subgroups were interesting but were exploratory and multiplicity-unadjusted.
- EXP-0030C: exact 1s best bid/ask data exists for 2,678,378 seconds, but replayed profile-touch target/trail rules were near flat gross and materially negative under modest fee/slippage stress.
- EXP-0031A/B: price-down/OI-up alone had no stable matched advantage; the forced-flow proxy reduced to five events after hourly de-duplication; failed-upside-breakout short was interesting but small; aggressor-flow/low-progress effects were regime-dependent and did not consistently reproduce.
- EXP-0032: the first interaction grid used nested q75/q90 and q25/q50 thresholds, so groups overlapped. It is explicitly exploratory and must not be treated as confirmation. EXP-0032B corrects the group overlap and control contamination.

## Primary timeframe and data discipline

- Decision timeframe: completed 5m bars.
- 1m/1s: sequence and execution only; they do not replace 5m context.
- 15m/1h/4h: completed higher-timeframe context.
- All times UTC.
- Hourly OI and positioning are lagged context only; OI hourly coverage begins 13 October and account/top-trader hourly series begin 13 October. Do not repeat values as independent 5m events.
- Funding has 93 observations; use exact event timestamps and never forward-fill into invented funding events.
- Normal trade source and RPI source remain separated.
- No dedicated historical liquidation feed. Any forced-flow classification remains a proxy.
- No identity-level institutional data. Label participant roles as hypotheses, never fact.
- October 21–31 is previously inspected diagnostic, not pristine holdout. No October result is a final validation.

## Four predeclared composite event families

1. **Liquidity sweep → reclaim at a meaningful reference**
   - Reference: confirmed prior-day/session high/low, 1h/4h VAH/VAL/POC, or confirmed swing.
   - Event: price trades through the level and closes back across it; require a subsequent 5m confirmation or retest.
   - Opponent read: trapped breakout traders/stops may have supplied aggressive flow; test whether the aggressor's price progress deteriorates and opposing depth response changes.
   - Long and short mirrors are separate.

2. **Failed breakout → rejection / acceptance decision**
   - Reference: prior 24h high/low, session boundary, 1h/4h value edge.
   - Event: close beyond level followed by close back inside. Measure whether aggressive flow continues in breakout direction but price stops progressing, and whether the book refills or thins.
   - Enter only after the failure/reclaim confirmation; invalidate beyond the failed extreme. Do not assume every failed breakout reverses.

3. **Breakout acceptance → continuation**
   - Event: close beyond a causal reference and a retest that holds outside; signed flow and price progress must remain aligned, not merely spike once.
   - Separate early persistent flow from late escalating flow, because prior one-second results warn that acceleration can fade.
   - Invalidate on acceptance back inside the reference; target next causal opposing profile/swing liquidity.

4. **Trend exhaustion → reversal**
   - Context: 5m trend and 15m/1h structure extended; price approaches a higher-timeframe reference.
   - Event: aggressive effort increases while aggressor-aligned price progress falls, followed by a structural reclaim/break in the opposite direction.
   - Require independent corroboration from price structure; OI/positioning only if available at its actual hourly cadence.

## Participant-role hypotheses to test

- Breakout/momentum traders: enter beyond prior highs/lows and profile edges; vulnerable to failed acceptance.
- Stop/forced-flow participants: aggressive bursts around breached swing/reference levels; no direct stop or liquidation identity is observable.
- Liquidity providers/inventory managers: visible depth replenishment/withdrawal and quote changes; do not label as a specific market maker.
- Large directional traders: possible sustained signed flow with price progress, but aggregate flow cannot identify size of beneficial ownership.
- Mean-reversion traders: fade extensions toward VWAP/value; test acceptance/rejection rather than assume.
- Basis arbitrageurs/hedgers: possible flow with muted price progress alongside basis/funding changes; alternative explanation for apparent absorption.
- Retail/crowd proxies: all-account ratios versus top-trader account and position ratios; interpret as aggregate positioning differences, not literal retail identities.

## Matching and inference

- Match event episodes to up to three non-event controls from same UTC date/30m bucket, minimum 10m apart.
- Match only on features available before the event: volatility, spread, depth, prior returns/range, ATR, trend state and reference distance. Never match on event-defining flow, OI, future outcomes or exit data.
- Exclude every event timestamp from all control pools.
- One event per instrument at a time for replay; globally enforce non-overlap at 30m and 180m.
- Daily UTC cluster bootstrap. Require at least eight active dates for inferential intervals; otherwise report descriptive case studies only.
- Apply BH FDR across the full predeclared composite family and horizons.
- Report sample size, dates, coverage, event/control difference, actual event return, median, win rate, avg win/loss, PF, expectancy, p10, MFE/MAE, +1R/+2R/+3R before -1R, hold and exit reason.

## Executable replay

- First exact top-of-book snapshot after the 5m confirmation close, within 5s; long enters ask, short enters bid. Exits cross bid/ask.
- Structural stop beyond the sweep/failed extreme or accepted reference, with a predeclared buffer from completed 5m range/ATR.
- Dynamic target: next causal opposing profile/swing reference; no target invented from future bars.
- Trailing alternative activates only after +1R and follows a structural swing/volatility rule; compare with target-only and target-plus-trail.
- Time is a maximum safety cap (180m), not the thesis-based exit.
- Cost matrix: observed spread, 1/2bps per-side fee sensitivities, 1/2bps extra round-trip slippage, and funding only when exact funding timestamp/cashflow can be reconstructed.
- Replay is a sampled quote test, not a guaranteed fill simulation. Explicitly state no queue priority, partial fills, latency or market impact.

## Promotion gate

No setup is promoted on October. A candidate must:
1. have enough independent events/dates and non-overlap;
2. outperform matched controls in both development and diagnostic segments;
3. survive full-family FDR and alternative thresholds;
4. show positive expectancy after conservative costs, acceptable adverse tail and a credible average win/loss ratio;
5. demonstrate dynamic exit behaviour rather than fixed-time exit;
6. be re-tested on later untouched data before any live decision.

The goal is a few robust situations, not ten forced setups or a guaranteed win rate.
