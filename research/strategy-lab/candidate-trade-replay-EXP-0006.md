# EXP-0006 — Full trade replay of regime-conditioned 5-minute candidates

## Purpose

EXP-0005 found that 5-minute momentum behaved differently across 1-hour trend and volatility environments. EXP-0006 asks a stricter question:

**If we actually entered a position after the completed 5-minute signal, crossed the observed spread, and managed the position with a defined exit, did the apparent signal survive?**

This is a replay of four candidates selected from EXP-0005. It is a candidate-screening experiment, not a validated strategy.

## Data, timing and execution model

- Instrument: OKX BTC-USDT-SWAP.
- Source: Q3 second-level archive, run [49125652559](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49125652559).
- 2,649,577 one-second observations were available.
- Four candidates generated 1,272 signal events after excluding observations without a completed 1-hour regime.
- The 5-minute setup is evaluated only after the 5-minute candle is complete.
- Entry is at the next exact observed second. Long entries cross from midpoint to ask; short entries cross from midpoint to bid.
- Exits cross the observed spread in the opposite direction.
- Each candidate/filter/exit configuration is replayed as one position at a time. A new signal is ignored while that configuration is already in a trade.
- Time exits: 1, 5, 15, 30, 60 and 180 minutes.
- Stop distances: 0.75, 1.0 and 1.5 times the average range of the previous six completed 5-minute candles.
- Targets: 1.0, 1.5 and 2.0 times the initial stop distance. Stop/target maximum holding times: 15, 60 and 180 minutes.
- 1-minute filter variants: none, completed 1-minute price path agrees with the trade, and completed 1-minute aggregate flow agrees with the trade.
- Additional round-trip cost sensitivities: 0, 0.5, 1 and 2 bps. The observed spread is already crossed; these extra amounts are stress scenarios, not claims about the user's OKX fee tier.

The replay uses one-second midpoint observations to detect stop/target triggers. If a level is crossed, the exit is priced at the next observed quote after crossing the spread. A stop is not artificially filled at its exact stop price if price gaps through it.

## The four candidates

| Candidate | Exact rule | Direction |
|---|---|---|
| A | Completed 1h downtrend + middle 1h volatility + 5m six-bar momentum in the lowest development quintile (Q1) | Long |
| B | Completed 1h range/weak trend + middle volatility + 5m three-bar momentum in Q4 | Short |
| C | Completed 1h downtrend + middle volatility + 5m three-bar momentum in Q5 | Short |
| D | Completed 1h range/weak trend + middle volatility + 5m six-bar momentum in Q4 | Short |

All thresholds were estimated on October 1–20 and frozen. The later October segment was previously inspected and is not a pristine holdout.

## Main result: candidate A deserves more research

Candidate A is the only one of the four that produced a relatively consistent result under a simple 30- or 60-minute time exit after adding the 1-minute price-path confirmation.

### Candidate A — 30-minute time exit with 1-minute path agreement

The following figures include the observed spread and an additional 2 bps round-trip cost.

| Measure | Development, Oct 1–20 | Later Oct 21–31 |
|---|---:|---:|
| Trades | 24 | 25 |
| Win rate | 66.7% | 64.0% |
| Mean net return per trade | +13.13 bps | +6.42 bps |
| Median net return | +11.39 bps | +7.49 bps |
| Net profit factor | 5.05 | 1.91 |
| Maximum drawdown, cumulative trade returns | 27.63 bps | 73.80 bps |
| Worst trade | -27.63 bps | -39.18 bps |
| Maximum consecutive losses | 2 | 4 |
| Positive trading days | 81.8% | 63.6% |
| Day-cluster bootstrap 95% interval for mean trade return | +4.77 to +21.91 bps | +0.04 to +14.64 bps |

The positive lower interval in the later segment is encouraging, but it is only just above zero. There were 25 trades and 11 trading days in that segment. This is not enough to establish a durable edge.

### Candidate A — 60-minute time exit with 1-minute path agreement

Again, these results include the observed spread and an additional 2 bps round-trip cost.

| Measure | Development, Oct 1–20 | Later Oct 21–31 |
|---|---:|---:|
| Trades | 20 | 20 |
| Win rate | 65.0% | 65.0% |
| Mean net return per trade | +14.07 bps | +18.43 bps |
| Median net return | +10.28 bps | +12.91 bps |
| Net profit factor | 3.43 | 3.17 |
| Maximum drawdown, cumulative trade returns | 51.13 bps | 76.60 bps |
| Worst trade | -51.13 bps | -56.57 bps |
| Maximum consecutive losses | 1 | 2 |
| Positive trading days | 72.7% | 70.0% |
| Day-cluster bootstrap 95% interval for mean trade return | +4.43 to +26.44 bps | +1.05 to +43.79 bps |

This is the strongest replay result so far. The same exact rule and 60-minute exit remained positive in both segments under the 2 bps extra-cost stress. The sample is still small, and the later segment is not untouched. It is a research candidate, not a validated trading instruction.

### Why the 1-minute confirmation matters

For candidate A, a 60-minute time exit without the 1-minute filter was positive at the 2 bps extra-cost level in development (+9.91 bps per trade) and later (+9.96 bps). However, the later win rate was only 46.2%, and the day-cluster confidence interval crossed zero.

Requiring the completed 1-minute path to agree with the long trade raised the 60-minute win rate to 65% in both segments and kept the day-cluster confidence interval above zero in both. It also reduced the trade count from 26 to 20 in each segment.

This suggests that the 1-minute path may be useful as an entry-timing confirmation for this particular 5-minute setup. It does not mean that all 1-minute filters are useful. The flow-agreement filter and other candidates behaved differently.

## Why longer holding did not automatically help

Candidate A's 180-minute time exit was much weaker than its 30- and 60-minute exits. With the 1-minute path filter, its 180-minute result was negative in development and positive later, with very wide confidence intervals and large drawdowns.

The MFE/MAE measurements help explain this:

| Candidate A path measure | Development | Later October |
|---|---:|---:|
| 60m mean maximum favourable excursion | +36.45 bps | +34.03 bps |
| 60m mean maximum adverse excursion | -23.17 bps | -27.18 bps |
| 60m mean directional return at the horizon | +12.73 bps | +7.87 bps |
| Median time to maximum favourable excursion | 31.5 min | 31.1 min |
| Median time to maximum adverse excursion | 12.0 min | 12.7 min |
| 180m mean directional return at the horizon | -5.66 bps | +14.76 bps |

The price often moved against the long trade earlier than it reached its best favourable excursion. It also sometimes gave back gains by the 180-minute mark. This is why stop placement, early exit logic and time-based management need to be tested separately rather than assuming that a longer hold is better.

## The other candidates did not survive unchanged exit selection

For each candidate, the best stop/target configuration was selected using development results only, then applied unchanged to the later segment. The table below uses an additional 1 bps round-trip cost on top of the observed spread.

| Candidate | Development-selected exit | Development mean net / PF | Later mean net / PF | Later win rate |
|---|---|---:|---:|---:|
| A | 180m max hold; stop 1.5 × six-bar range; target 2R | +7.47 bps / 1.53 | +3.22 bps / 1.19 | 44.1% |
| B | 180m max hold; stop 1.5 × six-bar range; target 1R | +3.43 bps / 1.50 | -1.58 bps / 0.83 | 50.0% |
| C | 60m max hold; stop 1.5 × six-bar range; target 2R | +5.64 bps / 1.55 | -1.90 bps / 0.87 | 40.0% |
| D | 60m max hold; stop 1.0 × six-bar range; target 2R | +2.84 bps / 1.46 | -2.20 bps / 0.75 | 35.9% |

The later results reject B, C and D under those selected stop/target configurations. Candidate A also weakened under its selected stop/target configuration. The better candidate A result came from a 30- or 60-minute time exit, not from the stop/target combination that looked best in development.

This is an important distinction: the exit method is part of the strategy. A good entry signal can be damaged by poor trade management.

## Full metric suite now recorded

For each candidate, entry filter, split, exit model, holding limit, stop/target combination and cost scenario, the replay summary records:

- Trade count, win rate, loss rate and breakeven rate.
- Mean, median, 1st/5th/95th/99th percentile net trade returns.
- Average winner, average loser, payoff ratio and breakeven win rate.
- Net profit factor, total net bps and gross positive/negative trade sums.
- Maximum drawdown, drawdown duration, recovery factor, worst/best trade.
- Maximum consecutive wins and losses.
- Mean/median holding time, trades per day and time in market.
- Positive trading days, daily mean/median/std, unannualised daily Sharpe and Sortino.
- Maximum daily drawdown and best/worst day.
- Day-cluster bootstrap 95% confidence interval for mean trade return.
- For stop/target trades, mean and median R-multiple and R-based profit factor.

Sharpe and Sortino are intentionally reported without annualisation because there are only a small number of trading days. Drawdown is measured on a sequence of equal-notional trade returns in basis points; it is not account-level drawdown and does not model compounding or leverage. R-multiples are available for stop/target configurations, not pure time exits.

## Decision

- **Candidate A, 1-hour downtrend / middle volatility / 5-minute six-bar momentum Q1 / 1-minute path agrees / 30–60 minute time exit:** retain as the leading research candidate.
- **Candidates B, C and D:** do not promote. Their development-selected stop/target configurations weakened or turned negative later.
- **No candidate is validated. No live bot is authorised.**

The leading candidate is still vulnerable to selection bias: it was chosen after inspecting this same month of data, and the later October segment was also previously inspected. The confidence intervals are day-clustered but still based on few days. The next requirement is a genuinely new chronological data period.

## Next experiment

EXP-0007 should focus on the candidate A family only, rather than continuing to expand the candidate list:

1. Test 30-minute versus 60-minute time exits with the exact same entry rule.
2. Investigate early adverse excursion and whether entry confirmation, a volatility-aware protective stop, or an early invalidation rule reduces drawdown without cutting the favourable move.
3. Compare 1-minute path agreement with 1-minute flow agreement and no filter using the same candidate, same dates and same costs.
4. Add completed 15-minute and 4-hour context as regime filters, with no lookahead.
5. Freeze every rule on development data and evaluate it on new, untouched dates.
6. Add verified OKX fee tier, funding, realistic latency and slippage/market-impact assumptions when the required data is available.

The objective is not to keep adding filters until the October results look perfect. It is to find out whether this one candidate survives new data and tougher execution assumptions.
