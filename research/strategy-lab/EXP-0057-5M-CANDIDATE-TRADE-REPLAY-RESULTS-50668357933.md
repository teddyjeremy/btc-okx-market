# EXP-0057 — 5m candidate trade replay results

**Date:** 2026-12-20 UTC  
**Workflow:** [50668357933](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50668357933) — completed successfully  
**Artifact:** [btc-5m-candidate-replay-50668357933](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50668357933#artifacts)  
**Source:** validated Q3 second-level archive, original `book_seconds` parquet files  
**Instrument:** OKX BTC-USDT-SWAP

## Decision in one paragraph

The first complete 5m candidate replay produces one *promising but unvalidated long candidate*: buy a deep 5m pullback when the completed 1h context is downtrend / middle volatility and the completed 5m six-bar momentum is in the development-period bottom quintile. With a 1.5× six-bar mean-range stop, 2R target and 60m maximum hold, it returned +3.84bps/trade on 33 development trades and +5.90bps/trade on 39 Oct21–31 diagnostic trades after the observed spread crossing and an additional 1bp round-trip cost. Profit factors were 1.30 and 1.52. However, the later segment was already inspected in earlier research, the sample is small, actual OKX fees and funding are omitted, and parameters were explored across many configurations. **This is a candidate to test next, not a live-ready or validated strategy.** No short candidate survived the diagnostic split with a meaningful net edge.

## What was replayed

Four rules inherited from the earlier 1h-regime × 5m-momentum discovery were replayed as complete non-overlapping trades:

1. **A — long pullback:** completed 1h downtrend, middle 1h volatility, completed 5m six-bar momentum at/below the development 20th percentile.
2. **B — short in weak/range trend:** completed 1h range/weak trend, middle volatility, 5m three-bar momentum between development 60th and 80th percentiles.
3. **C — short strength in downtrend:** completed 1h downtrend, middle volatility, 5m three-bar momentum above development 80th percentile.
4. **D — short in weak/range trend:** completed 1h range/weak trend, middle volatility, 5m six-bar momentum between development 60th and 80th percentiles.

Quantile thresholds were estimated only on Oct1–20 and frozen. Entry occurs at the next exact observed second after the completed 5m bar. The corrected execution path rebuilds one quote per UTC second from the original `book_seconds` archives, retaining the latest exchange timestamp within each second; it does not use the joined panel's duplicate seconds.

Stop distances tested: 0.75×, 1.0× and 1.5× the six-bar mean 5m range. Targets: 1R, 1.5R and 2R. Maximum holds: 15, 60 and 180 minutes. Entry-filter ablations included completed-bar direction/flow and final-minute direction/flow/path consistency. Round-trip cost sensitivities add 0, 0.5, 1 and 2bps beyond the observed spread-crossing approximation.

## Best simple candidate: A long pullback

Exact rule:
- Completed 1h trend context is downtrend: 3-period 1h trend is below the frozen development 60th-percentile absolute-trend threshold in the negative direction.
- Completed 1h volatility is between its frozen 30th and 70th percentiles.
- Completed 5m six-bar momentum is at/below the frozen development 20th percentile: **−13.5765bps**.
- Enter long at the next exact observed second after the 5m close.
- Initial stop distance = **1.5 × mean range of the previous six completed 5m bars**.
- Profit target = **2R**.
- Maximum hold = **60 minutes**; earlier stop/target exits are triggered on observed 1-second midpoint and filled at the next observed quote.

Thresholds from development: absolute 1h trend q60 = 27.8877bps; 1h volatility q30/q70 = 18.3847/35.7217 (native feature units). No extra 1m confirmation filter is used in this simple candidate.

| Metric | Oct1–20 development | Oct21–31 diagnostic |
|---|---:|---:|
| Trades | 33 | 39 |
| Net win rate | 54.55% | 51.28% |
| Mean net result / trade | +3.84bps | +5.90bps |
| Median net result / trade | +7.08bps | +1.31bps |
| Profit factor | 1.30 | 1.52 |
| Average win | +30.49bps | +33.56bps |
| Average loss | −28.13bps | −23.22bps |
| Win/loss size ratio | 1.08 | 1.45 |
| Positive trading days | 66.7% (12 days) | 63.6% (11 days) |
| Max trade-sequence drawdown | 111.26bps | 166.50bps |
| Mean holding time | 38.4m | 33.3m |
| Worst / best trade | −57.11 / +77.88bps | −41.76 / +89.09bps |

Cost stress for this exact configuration:
- At +0bps extra round-trip cost: +4.84bps/trade development; +6.90bps diagnostic.
- At +0.5bps: +4.34 / +6.40bps.
- At +1bps: +3.84 / +5.90bps.
- At +2bps: +2.84 / +4.90bps.

These are *not* true exchange-net returns. The replay includes observed spread crossing and the stated extra-cost stress, but does not include the user's actual OKX fee tier, funding payments, queue position, partial fills, market impact or a variable-latency model. The extra 1–2bps is a sensitivity, not a substitute for actual fees.

## Other candidates and the short side

- **B** produced positive development results in several settings, but its best simple no-filter 60m/1.5× stop/1R target configuration fell to approximately breakeven/negative in the Oct21–31 diagnostic slice; the better looking filtered configurations also did not hold consistently.
- **C** showed a development short signal in selected stop/target settings, but the corresponding diagnostic results were near zero or negative.
- **D** was weak in the diagnostic segment, with most tested configurations negative.
- The short-side candidates therefore do not currently provide a robust counterpart to Candidate A.
- Some filtered A/C cells display very high returns but contain only 4–8 trades; they are not meaningful evidence and are excluded from promotion.

The result does **not** validate the earlier proposed trapped-side / failed-market-impact setup. This replay tests regime + momentum candidates; it does not yet establish that stop clusters, forced exits or positioning explain the observed long outcome.

## Data and execution QA

- Corrected workflow [50668357933](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50668357933) completed all steps successfully, including source download, dependency install, replay and artifact upload.
- The first run [50668240203](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50668240203) failed because the joined execution path contained duplicate seconds. It was not used for conclusions.
- Corrected replay uses the latest original book quote by exchange timestamp per UTC second.
- 2,678,352 unique per-second observations were loaded; the script fails closed if seconds are duplicated/out of order or midpoint is invalid.
- 1,272 candidate signal events were generated across the four rules.
- Development: Oct1–20. Oct21–31 is explicitly **previously inspected diagnostic data, not a pristine holdout**. Oct31 data ends at 15:59:59.878 UTC.
- One instrument and one month only. Candidate rules were selected after earlier October discovery work; multiple configurations were evaluated, so the best cells are selection-biased.
- No dedicated historical liquidation feed; this replay does not infer actual trader identities or actual stop orders.

## Research conclusion and next test

1. Keep Candidate A as the sole **candidate-only** rule; do not deploy it.
2. Do not promote any short rule from this replay.
3. Next, freeze Candidate A's exact signal and exit parameters, then test sensitivity to actual OKX maker/taker fee assumptions, funding, quote gaps, one-second trigger ambiguity and additional adverse execution costs. Report per-trade and per-day ledgers.
4. Only after that, use a truly untouched later dataset (November, after full payload/schema/coverage QA) for frozen-rule validation. Do not retune on it.
5. In parallel, the user's original participant-behaviour questions remain open: whether the pullback is associated with trapped shorts/forced exits or simply a short-term mean-reversion effect. Treat OI/positioning as partial and aggregate proxies; no identity/intent inference.

**Status: COMPLETE — one long candidate only; not validated; no live strategy authorised.**
