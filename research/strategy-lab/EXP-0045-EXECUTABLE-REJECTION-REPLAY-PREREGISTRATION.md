# EXP-0045 — Executable rejection replay: preregistration and data-readiness audit

**Status:** BLOCKED — executable replay not yet run.  
**Discovery window:** October 1–31, 2026 UTC only.  
**Validation:** November remains frozen and must not be used for parameter selection.  
**Parent evidence:** EXP-0043 opportunity catalogue; EXP-0044 first-passage replay.  
**Candidate under test:** 12-bar high-rejection short.  
**Comparison:** 12-bar low-rejection long; retain as a comparator, not as an assumed valid strategy.

## 1. Why this experiment exists

EXP-0044 reported, at the 60-minute observation horizon with 2R target / 2R stop:
- High-rejection shorts (n=538): target-first 48.0%, stop-first 45.0%, neither 7.1%.
- Low-rejection longs (n=572): target-first 41.1%, stop-first 50.0%, neither 8.9%.

The high-rejection short's date-cluster confidence interval for target-first minus stop-first included zero. These are one-second midpoint barrier observations, not executable trade results. They do not establish positive expectancy, a reliable win rate, or a usable edge.

## 2. Frozen signal definition

Use the EXP-0043 event catalogue exactly; do not optimize the 12-bar lookback or event definition on the same October outcomes.

A high-rejection short is emitted only after a completed 5-minute bar trades above the strictly prior 12-bar high and closes back below that level. Entry decision time is the completed bar close. The original midpoint reference is the first observed second at/after the close, with at most two seconds delay. The executable replay must instead use the first valid, non-stale ask to enter a short (sell at bid) and cover at ask; exact side convention must be verified against the OKX book schema before implementation.

The low-rejection long comparator is the symmetric prior-12-bar-low sweep and close back above, entered by buying at ask and exited by selling at bid.

## 3. Required execution model

1. Use event-time ordered L2 state, not a static depth snapshot. Rebuild best bid/ask and available depth from snapshots and updates; snapshot resets are state resets, never live cancellations.
2. Require a valid uncrossed book. Record spread, quote age, event-to-decision latency and any missing/stale interval. Do not forward-fill through gaps.
3. Enter and exit on executable sides. Sweep displayed levels for fixed notional/contract-size scenarios; report partial-fill capacity and residual quantity. A top-of-book touch is not proof that the full requested size fills.
4. Stress fees parametrically because the user's account fee tier is not established. Report at least zero-extra-cost diagnostic, 0.5, 1 and 2 bps per side in addition to observed spread and book-walk impact. Label fee assumptions separately from slippage.
5. Apply funding cashflow only when a position actually crosses a funding timestamp, using the recorded funding rate and correct position sign.
6. No fixed time exit. The 180-minute maximum is only a censoring boundary. The position exits by a pre-registered structural invalidation / stop / take-profit / trailing rule; unresolved positions at the boundary are censored and reported separately.
7. Compare dynamic exits on identical candidate timestamps and sizes. Do not select an exit policy on the same events used to report its performance.

## 4. Order-book behaviour questions

For each event, inspect liquidity by distance from mid (0–1, 1–2, 2–5, 5–10 bps and deeper where available):
- Was displayed liquidity added, reduced, or unchanged near the rejection level before the signal?
- Did the opposing side replenish after trades consumed displayed quantity?
- Did aggressive flow continue while price stopped advancing (absorption-like footprint)?
- Did best quotes retreat, spread widen, or near-touch depth collapse before/after entry?
- Did the same-price book reduction occur strictly before, in the same millisecond as, or strictly after an eligible source-0 trade? Same-millisecond events remain ambiguous; residual reductions are not cancellations.
- Does the event differ from matched non-event controls with similar volatility, spread, time-of-day, depth and flow?

No public aggregate data can identify the owner of a quote or prove that a market maker/institution intended to trap traders. Do not call gross reductions cancellations or replenishment proof of iceberg orders.

## 5. Inference and anti-leakage rules

- Keep 5m as the decision timeframe; use 1s/1m only for execution and path detail, and completed higher-timeframe context only when available at the decision timestamp.
- Join OI, positioning and taker-volume data with conservative availability lags. Hourly OI/positioning begins October 13; do not backfill earlier dates or present it as full-month coverage.
- Keep source-0 normal trades separate from source-1 RPI.
- Purge overlapping event/forward windows for primary inference. Use day-cluster bootstrap and report effective independent dates, not event count alone.
- Report all event counts, dropped events, missing-book coverage, quote staleness, fills, partial fills, fees, spread, impact, funding and censoring.
- Predeclare candidate families and parameter grid; apply a multiple-testing correction across the tested family. Development selection and later-October descriptive results must not be called a pristine holdout because October 21–31 was already examined in prior research.
- No strategy promotion without positive net expectancy under realistic costs, robust uncertainty intervals, stable results across disjoint dates and later independent validation on frozen November data.

## 6. Data-readiness audit and blocker

The repository contains a validated EXP-0041C staged L2 replay and source-0 trade matching pilot for **October 7 only**. It validated 86,400 event-state rows, 86,400 valid one-second midpoints, no event-sequence gaps/duplicates or timestamp-order violations, and 30,035,438 live-update price-level rows. It did not classify cancellation rates or compute replenishment episodes / forward event outcomes.

The Q3 source artifact used by EXP-0043/0044 is a one-second joined panel and is sufficient for the prior midpoint-only catalogue. It is not, by itself, proof of executable fills. The separate L2 staged artifact is a one-day source ledger, not a full-month event-time replay. The current connector session exposes read, file-write and run-inspection actions but no workflow-dispatch action; therefore this report does not claim that the full replay has been run.

**Required next operational step:** extend the validated EXP-0041C staged pipeline across all October dates, or a predeclared contiguous date sample, and build a compact per-second executable quote/depth state plus price-level event ledger. Then run the frozen EXP-0043 events against that state. The October 7 pilot can be used as a pipeline regression fixture, not as evidence for a month-wide edge.

## 7. Decision

**No strategy promotion.** High-rejection shorts remain the leading follow-up candidate only because their midpoint first-passage result was less weak than the comparison group. Its uncertainty crosses zero and executable costs have not been measured. Low-rejection longs remain a negative/comparison group. Breakouts and breakdowns are not included in this first executable replay because EXP-0044 showed very low barrier reachability over the tested horizons.

