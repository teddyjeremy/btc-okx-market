# EXP-0049 — October joined transition study: first-pass results

**Run:** [GitHub Actions 50501939918](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50501939918)  
**Commit:** `c161ff192c5fc867a10112f0b64edbdb7679005b`  
**Artifact:** [EXP-0049 outputs](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50501939918/artifacts/17315068920)  
**Status:** Completed diagnostic; **no strategy promotion**.

## Research question

Do four observable event families—range breakout, range breakdown, high rejection and low rejection—show a repeatable transition in aggressive trade flow, opposing displayed depth and subsequent price path that could support a 5-minute decision?

This is a first joined pass, not a complete participant-identification study. The book is aggregate depth; public data cannot identify institutions, market makers, individual traders, actual stops, cancellations or intent.

## Inputs and coverage

- Existing Q3 one-second book panel: 2,649,552 joined seconds.
- October source-0 trade archive independently rebuilt into 2,257,743 seconds with at least one source-0 trade.
- Source-1/RPI trades were excluded.
- Frozen EXP-0043 catalogue was filtered to four families.
- Event ledger: 2,011 observations (538 high rejections, 567 low rejections, 458 breakdowns, 448 breakouts).
- Matched-control file: 282 control observations attached to only 172 unique event observations (8.55% of the event ledger). The remaining events have no matched control in this run.

No hourly OI or positioning series was joined in this first pass. Those inputs must be handled only from their actual October 13 coverage start and with a conservative lag in a later derivatives-context study.

## Main event outcomes

The 1R first-passage columns below are midpoint barrier observations over 60 minutes, not executable fills or win rates.

| Family | n | Target first | Stop first | Neither | Median net terminal 60m* |
|---|---:|---:|---:|---:|---:|
| High rejection → short | 538 | 49.1% | 50.0% | 0.9% | -3.30 bps |
| Low rejection → long | 567 | 48.5% | 51.1% | 0.4% | -4.04 bps |
| Range breakdown → short | 458 | 18.3% | 18.8% | 62.9% | -6.28 bps |
| Range breakout → long | 448 | 15.8% | 18.5% | 65.6% | -6.69 bps |

*The terminal estimate subtracts half-spread at entry and exit plus an assumed 1 bp/side fee and 1 bp/side slippage. It is not a next-bid/ask fill replay and does not model queue, latency, partial fills or market impact.*

### Flow and depth observations

- Directional source-0 flow flipped sign in roughly 43–44% of all four families during the 30-second post-event window. This is not a strong enough separation to call a reliable reversal signature.
- Median directional post-event flow was lower than pre-event flow for all families, but the reduction alone does not establish absorption, trapped traders or a causal reversal.
- Median opposing 10-level depth change was close to zero in all families. Aggregate depth changes cannot distinguish executions, cancellations, amendments or replenishment.
- Breakout/breakdown families had low 1R target and stop first-passage rates; most observations reached neither barrier within 60 minutes.

## Matched-control audit

The matching attempt selected controls on same UTC date and direction, within two hours, outside 30-minute event exclusion windows, with distance based on pre-event flow, pre-event return and spread. Selected control timestamps were kept at least 60 minutes apart.

The design did **not** actually match a volatility quintile, despite an outdated code comment saying it did. Volatility matching was absent. Only 172/2,011 events received one or two controls. Therefore the matched subset is not representative of the full event catalogue, and control differences must not be generalized to all events.

For the 172 matched events, descriptive paired mean differences in approximate terminal net return (event minus its attached control mean) were:
- High rejection shorts: +5.01 bps (45 matched events).
- Low rejection longs: -10.53 bps (49 matched events).
- Range breakdown shorts: +6.59 bps (41 matched events).
- Range breakout longs: -3.76 bps (37 matched events).

These are **exploratory only**. No day-cluster confidence intervals or multiplicity correction were produced; selection is sparse; controls are not causal counterfactuals; the paired results vary sharply by family. They do not establish an edge.

## Measurement issues found during audit

1. The event ledger has very wide initial-risk dispersion. Median risk is about 4 bps for rejection families, versus about 37–38 bps for breakout/breakdown families. The 1st percentile across all events is about 0.18 bps and the minimum is about 0.012 bps. Normalized MFE/MAE in R can therefore become enormous for very small-risk events. R-multiples need a predeclared minimum-risk / tick-size floor and sensitivity analysis before interpretation.
2. Some rejection-event MFE/MAE distributions are extremely heavy-tailed in R. A high MFE is a path statistic, not evidence that a stop-safe strategy could capture it. First-passage ordering is the more relevant initial diagnostic, and it is approximately balanced for both rejection groups.
3. The control candidate code contains a stale “same vol quintile” comment; no volatility quintile constraint is implemented.
4. Event windows can overlap one another. This first pass does not yet resolve overlap dependence or cluster uncertainty by UTC date.
5. The reported terminal result is an approximate midpoint-based cost stress, not executable next-bid/ask trade replay.

## Decision

**No candidate is promoted.** The four broad event families do not yet demonstrate a robust, cost-surviving opportunity. Rejection patterns are near balanced on 1R first passage; breakout and breakdown events mostly reach neither 1R barrier; median terminal estimates are negative after the approximate cost stress.

This does not prove that all rejection or breakout transitions are useless. It says these broad labels, as currently measured, are insufficient. The matched-control sample is too sparse and lacks volatility matching, and the R normalization has a small-risk problem.

## Next research step — EXP-0050 (not another broad screen)

Refine the same four mechanisms rather than expanding the indicator catalogue:
1. Audit the frozen EXP-0043 signal definitions and risk calculation; impose a tick-aware minimum risk floor and report raw bps alongside R.
2. Construct control candidates with actual same-day volatility-regime matching, and report match coverage before any outcome comparisons. Expand the eligible time window only under a preregistered rule; preserve event-free and disjoint forward windows.
3. Use a one-event-per-overlapping-window rule or explicitly cluster overlapping events; compute UTC-day block bootstrap intervals and adjust the small set of predeclared family comparisons.
4. Separate the sequence into pre-event initiative, post-event flow persistence/flip, reference acceptance/rejection and depth response. Test whether the *sequence* adds information beyond the initial event label.
5. Add OI/account/top-trader positioning only for the covered period from October 13 onward, with the documented lag and explicit missingness flags.
6. Only if a family survives these checks, run a non-overlapping executable bid/ask replay with structural invalidation and dynamic exits.

October remains discovery data only. Do not tune or validate on November in this stage.
