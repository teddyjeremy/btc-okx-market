# EXP-0030C — Profile-reference decomposition and path-aware replay plan

**Parent result:** EXP-0030B v2, run 49775480668  
**Purpose:** determine whether the pooled volume-profile-touch difference is concentrated in particular completed profile references and whether it survives event-level, path-aware execution tests.  
**Status:** preregistered next experiment; no result claimed yet.

## 1. Why this experiment is next

EXP-0030B v2 found a small pooled relative advantage for volume-profile touches, especially short-labelled events. But pooling 1h, 4h and 24h POC/VAH/VAL references can hide opposite behaviours. Exact-reference post-run decomposition also showed strong directional asymmetry: for example, a touch around 1h VAL labelled long had positive event-minus-control outcomes, while a touch around the same reference labelled short had negative relative outcomes. Similar patterns appeared around 1h VAH and 4h VAH/VAL.

This is an exploratory clue, not a validated edge. The decomposition was performed after examining the pooled results, has many comparisons, and remains October-only. The next test must freeze the reference families and execution definitions before replay.

## 2. Frozen reference set

Test only causal, normal-source completed volume-profile references already present in EXP-0023B:
- 1h normal POC, VAH, VAL;
- 4h normal POC, VAH, VAL;
- 24h normal POC, VAH, VAL.

Keep normal-source profile levels distinct from RPI profile levels. Do not pool them. Do not add thresholds or references because a result looks attractive.

## 3. Event definitions

Use the existing corrected causal event labels, with no future data:
- touch;
- cross up / cross down;
- failed up / failed down.

For touches, retain direction exactly as encoded by the frozen catalogue. Report the number of unique event episodes after deduplicating same reference + event type + direction within the same five-minute close. Also report simultaneous multi-reference events separately; do not count them as independent trades.

Add pre-event descriptors, without changing the event definition:
- signed distance from prior completed 5m close to reference, in bps;
- distance in ATR units;
- approach velocity over prior 1, 3 and 6 completed 5m bars;
- 1m path into the event;
- prior trend state on completed 15m/1h/4h bars;
- normal-source buy/sell delta and RPI separately;
- effort versus price progress;
- spread, top-10 depth and imbalance before event;
- price acceptance/rejection and level migration after event.

## 4. Matched controls

Reuse the v2 matching design as a fixed comparator:
- same UTC date and 30-minute bucket;
- same exact reference;
- controls not event bars for that reference and excluded within ±1 five-minute bar;
- strictly pre-event market state only;
- up to three nearest controls;
- do not match on event-bar flow, event outcome, or forward price movement.

Report support separately for each exact reference and direction. If there is inadequate support, mark that cell insufficient; do not relax the rule after seeing returns.

## 5. Path-aware trade replay

The parent fixed-horizon returns are not a strategy. Replay candidate entries using one-second book/trade data only where valid coverage exists.

Primary entry variants:
1. event-close entry after the event is fully observable;
2. first subsequent one-second executable quote;
3. wait for a defined acceptance/retest, with the acceptance rule frozen before replay.

For every entry, use ask-side entry for longs and bid-side entry for shorts; exit on the opposite executable side. Include fees, funding where applicable, observed spread, a slippage stress, and explicit stale-book/latency assumptions. Exclude events whose required one-second path is incomplete; report coverage.

Structural invalidation:
- initial stop beyond the event's local swing / failed-reclaim extreme, with buffer based on contemporaneous spread and volatility;
- no fixed-time exit as the strategy;
- a time cap is permitted only as a safety stop and must be reported separately.

Dynamic management:
- compare no-trail structural stop with a volatility/structure-aware trail;
- move stop only after a predeclared structural confirmation or favourable excursion threshold;
- partial take profit only at a predeclared opposing liquidity/profile reference;
- final exit when structural premise fails, opposing liquidity is reached and rejected, or trailing stop is hit.

Do not optimize stop/target values on October. Use a small, predeclared parameter grid and report all combinations, including losers.

## 6. Required outputs

For each exact reference and long/short direction:
- event count, unique timestamps, overlap and control match rate;
- entry fill assumptions, book-age and path coverage;
- average/median net R, win rate, payoff ratio, profit factor, expectancy;
- MAE/MFE, stop-first/target-first proportions, hold duration;
- adverse excursion and gap/slippage tail;
- dynamic stop/target exit reason;
- daily-block uncertainty;
- sensitivity to fee and slippage assumptions;
- comparison against matched controls and a simple event-close baseline.

No single average-return statistic is sufficient. A strategy candidate must demonstrate a robust payoff distribution and realistic execution, not merely a statistically different fixed-horizon return.

## 7. Validation and decision rules

- October is discovery only. Oct21–31 is already inspected and is not a holdout.
- Do not promote a candidate from October. Freeze the complete rule and validate on genuinely untouched later data or a newly collected period.
- Require separate long and short evidence; do not mirror one side automatically.
- Require net performance after realistic fees, funding and slippage; robust daily-block uncertainty; and stability across nearby settings.
- Require reward/risk distribution, not a promised >3:1 result. No guaranteed trades.
- If exact-reference results reverse across 1h/4h/24h, treat them as separate regimes, not one blended strategy.
- If the signal disappears after event deduplication, execution costs or controls, record a negative result and stop tuning.

## 8. Hypothesis status

**Research lead only:** a profile touch may encode whether price is holding above or below a completed value-area boundary, and this state may contain directional information beyond matched pre-event volatility/spread/depth/return conditions.

**Not established:** institutional positioning, stop clusters, liquidation magnets, a causal indicator effect, or an executable trading edge.


## 9. Implementation status — 2026-12-16

- Added `scripts/preflight_exp0030c_path_coverage.py` and workflow `.github/workflows/exp0030c-path-coverage-preflight.yml`.
- The preflight uses the corrected EXP-0030A event catalogue (run 49767730234) and the original Q3 one-second joined book/trade artifact (run 49487211487).
- It audits each exact normal-source 1h/4h/24h profile event for next-quote delay, full 180-minute forward coverage, and path gaps. The initial eligibility rule is frozen at a next quote within 5 seconds, full 180-minute path, and no gap greater than 2 seconds. It is a coverage gate, not a performance filter tuned on returns.
- GitHub Actions run 49780814016 was created by the workflow push and was queued at the time of this update. No path-coverage result is claimed until the run completes.
- The recovered Q3 artifact is 2,201,987,984 bytes; the workflow downloads it directly in Actions rather than relying on a partial local copy.


## 10. Execution-price source correction and top-of-book extraction — 16 Dec 2026

- EXP-0030C preflight run [49780814016](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49780814016) completed successfully; artifact 16991176151.
- The preflight's Q3 joined file contains `sec`, `mid`, and `spread_bps` for the one-second path. It is suitable for path continuity checks but does not retain exact best bid/ask prices. Therefore midpoint ± half-spread is only an estimate and must not be described as an observed executable quote.
- Added `scripts/build_exp0030c_topbook.py` and workflow `.github/workflows/exp0030c-topbook-extraction.yml` to re-read the original OKX 50-level daily archives and preserve the last exchange-time snapshot per UTC second: best bid/ask, quantities, spread, microprice, and 5/10-level depth.
- Extraction run [49783281977](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49783281977) was queued at registration. No top-of-book output or strategy replay result is claimed until it completes and its quote coverage is audited.
- Replay will use observed ask for long entries / observed bid for short entries and the opposite side for exits. Sampled snapshots still do not guarantee queue priority, fill size, partial fills, latency or market impact.
- This correction is required before claiming executable trade results; no strategy candidate is promoted.


## 11. Matched profile-touch replay implementation

- Added `scripts/replay_exp0030c_profile_touch_dynamic_exits.py` and `.github/workflows/exp0030c-profile-touch-replay.yml`.
- The replay is restricted to the event family with the clearest EXP-0030B discovery lead: normal-source 1h/4h/24h POC/VAH/VAL touches, long and short kept separate. It pairs each event episode with its available EXP-0030B v2 same-reference matched controls.
- Frozen stop buffer grid: 0.25/0.50/1.00 times the completed event/control 5m candle range beyond its low (long) or high (short). This is a structural candle-extreme buffer, not a fitted ATR threshold.
- Frozen exit grid: (a) structural stop plus nearest causal opposing normal-source profile reference target; (b) structural stop plus trailing stop activated at +1R and kept 0.5R behind the best executable-side price; (c) target or trailing stop, whichever occurs first. The 180m endpoint is a safety cap, not the trading thesis exit.
- Entry is first observed quote strictly after the completed 5m close, maximum 5 seconds; long enters at ask/exits bid, short enters bid/exits ask. Require full 180m path and no gap >2 seconds. Fee sensitivity 0/1/2bps per side and extra round-trip slippage 0/1/2bps.
- This is still a sampled top-of-book replay: it cannot establish queue position, fill size, partial fills, latency or market impact. Funding cashflows and account-specific fee tiers are not yet included. October 21–31 remains previously inspected, not a holdout.
- Replay workflow triggers only after the exact top-of-book extraction workflow succeeds. Extraction run [49783281977](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49783281977) was still running when this section was added; no replay result is claimed.
