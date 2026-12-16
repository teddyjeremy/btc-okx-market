# EXP-0035 — Failed profile reclaim: labelled-side vs counter-side exact quote replay

## Decision

**No candidate promoted.** The corrected, overlap-guarded replay does not show a robust failed-reclaim direction that survives execution costs and the two October segments. The one apparent later-period positive configuration is small, has a very wide daily confidence interval, and does not reproduce in development.

This experiment is exploratory and post-hoc after EXP-0034. October 21–31 was previously inspected and is not a pristine holdout.

## Frozen design

- Events: failed-down/reclaim at frozen prior-bar 1h/4h VAH and failed-up/rejection at frozen prior-bar 1h/4h VAL.
- Both the event-labelled direction and the counter-direction were replayed.
- Entry: first exact one-second top-of-book quote after the event close, or after the next completed 5m bar confirms the trade side relative to the frozen reference; quote must arrive within 5 seconds.
- Execution: long enters ask/exits bid; short enters bid/exits ask.
- Risk: stop beyond the event candle sweep extreme by 0.5 × event range.
- Exit: nearest causal opposing normal-source 1h/4h/24h POC/VAH/VAL target, target-only or trailing after +1R with a 0.5R trail; 180-minute safety cap.
- Costs: observed spread crossing plus fee sensitivity of 0/1/2 bps per side and extra round-trip slippage of 0/1/2 bps.
- Full 180-minute quote path required; maximum allowed quote gap 2 seconds.

## Implementation audit

The first successful workflow, run [49833482762](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49833482762), contained a unit mismatch in the overlap guard (milliseconds compared with seconds). It is **superseded and must not be used**.

The corrected implementation was run in [49833610447](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49833610447), artifact 17017895157. The corrected audit records 6,921 executed trades across configurations and 7,759 skipped configuration/event attempts:
- 3,199 overlap skips, confirming the corrected one-position-at-a-time guard is active;
- 3,656 cases where the next 5m bar did not confirm;
- 647 without a causal opposing profile target;
- 227 with an unacceptable quote-path gap;
- 28 missing next 5m bars;
- 2 invalid stop-risk cases.

There are 1,653 unique event timestamps represented in the trade ledger. Counts across configurations are not independent observations because the same event can be replayed under multiple sides, entry timings and exit styles.

## Corrected results

At the central cost stress of **1 bp fee per side + 1 bp extra round-trip slippage**, all 32 development configurations were negative. Only 6 of 32 later-October configurations were positive, and all were small and based on the previously inspected segment. At the heavier stress of 2 bps fee per side + 2 bps extra round-trip slippage, every configuration was negative in both segments.

Examples:

| Frozen reference/event and side | Development | Later October |
|---|---:|---:|
| 1h VAH failed-down, labelled long, immediate, target/trail | n=205, -2.21 bps, PF 0.67 | n=110, -4.53 bps, PF 0.55 |
| 1h VAH failed-down, counter short, immediate, target/trail | n=291, -3.62 bps, PF 0.41 | n=146, -2.97 bps, PF 0.49 |
| 1h VAL failed-up, labelled short, immediate, target/trail | n=240, -3.24 bps, PF 0.56 | n=129, -3.20 bps, PF 0.60 |
| 1h VAL failed-up, counter long, immediate, target/trail | n=302, -1.95 bps, PF 0.63 | n=165, -4.20 bps, PF 0.41 |
| 4h VAL failed-up, labelled short, next-5m confirmation, target/trail | n=73, -0.43 bps, PF 0.93 | n=36, +0.42 bps, PF 1.06 |

The last row is not evidence of an edge: its later-segment daily 95% interval is approximately [-16.74, +6.29] bps, its sample is only 36 trades, and development is negative. The other rows show that simply reversing the direction does not rescue the failed-reclaim idea.

For the 1h VAH failed-down labelled-long immediate target/trail case, development win rate is 51.7% but PF is only 0.67; later win rate is 42.7% and PF 0.55. This is a useful reminder that win rate alone does not establish positive expectancy.

## What this says about participant behaviour

- A candle that sweeps/reclaims a profile boundary does not establish that breakout/reclaim buyers have durable control.
- The same event's opposite-side trade is not automatically profitable. A failed reclaim is not a universal fade signal.
- A positive same-candle delta or apparent reclaim can coexist with poor subsequent executable returns. The event may reflect temporary aggression, two-sided trade, hedging or liquidity transfer; public aggregates cannot tell which participant acted.
- The replay cannot identify institutions, market makers, retail traders, stop orders or intent. It measures observable price/quote outcomes only.

## Limitations

No queue priority, latency, partial fills, depth-walk impact, account-specific fee tier or funding cashflows. The 1-second book is a sampled top-of-book replay, not a guaranteed fill simulation. The 180-minute cap is a safety boundary, not a time-based strategy thesis. Repeated configuration rows and event overlap mean results must not be treated as independent tests.

## Next research step

Do not further optimize these same failed-reclaim thresholds. Move to a pre-registered participant-sequence study that separates:
1. aggressive initiation and price progress;
2. opposing-side passive depth replenishment / absorption proxy;
3. OI and top-trader positioning change, with hourly coverage applied only from its actual start;
4. acceptance or rejection at a frozen prior-bar structural reference;
5. post-event continuation, reversal and executable quote outcomes.

Use matched controls and a new unseen data period before any promotion. Treat each participant label as a behavioural hypothesis, not a known identity.
