# EXP-0023 — Trade-print volume profile and market acceptance study

**Status:** Archive schema verified. The original monolithic profile build [49542599678](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49542599678) hit the 240-minute job timeout before producing an artifact. The pipeline is being split into a reusable parallel raw-trade aggregation stage and a separate profile/event-analysis stage. The first aggregation implementation is running in [49593893269](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49593893269).

## Research question

Do actual trade-print volume distributions around the point of control (POC), value-area high/low (VAH/VAL), high-volume nodes (HVNs) and low-volume nodes (LVNs) describe BTC perpetual market states that add information beyond ordinary candle indicators, order-book depth and aggressive-flow measures?

This is not a generic "volume profile works" assumption. The research must test whether price acceptance, rejection, breakout, failed breakout and retest around observed traded-volume levels predict subsequent movement after costs.

## Source and validation

Use the original OKX BTC-USDT-SWAP individual trade prints from the October 2026 archive in `ndeda/btc-okx-market-data`, not candle volume or one-second aggregates.

Before profile construction:
- Inspect ZIP members, compression and first records.
- Verify timestamp, price, quantity, aggressor side, trade ID and source fields from the actual archive schema.
- Check ordering, duplicate trade IDs, missing fields, invalid prices/quantities and source categories.
- Reconcile the in-window trade count against the established coverage audit: 71,415,306 trades in October's available window, with the final eight UTC hours of October absent.
- Keep normal public trade source 0 as the primary displayed-market profile. Retain source 1 RPI separately and also calculate an all-source sensitivity; do not merge away this distinction.
- Keep size in native exchange quantity units until historical contract conversion is verified.

## Profile windows and timing

At every completed 5-minute decision close, calculate profiles using only prints with exchange timestamp strictly before the close. A window is left-closed/right-open:

[
[,t-W, t,)
]

Predeclared profile windows:
- Rolling 1 hour.
- Rolling 4 hours.
- Rolling 24 hours.
- Current UTC-day session-to-date.
- Previous completed UTC day, joined only after that day closes.

If the source permits sufficient coverage and memory, add a rolling 7-day profile as a lower-priority context feature. Do not silently fill missing intervals. The October 31 16:00–24:00 UTC gap remains missing data, not zero volume.

## Price bins and value area

Use the exchange's verified historical tick size if it can be established for the instrument and period. If it cannot, preserve exact observed trade-price levels for the primary calculation and run fixed-width price-bin sensitivity (for example, $1 and $5 bins) as separate explicitly labelled variants. Do not claim an unverified bin width is the exchange tick.

For each profile:
- POC = price bin with maximum traded quantity.
- 70% value area = contiguous range grown outward from POC, each step adding the adjacent side with greater volume until at least 70% of profile quantity is included.
- Record VAH, VAL, actual included value-area percentage and ties/edge cases.
- Define local HVNs/LVNs from a documented smoothed profile and predeclared peak/trough prominence rule; keep node detection separate from POC/VA calculations.
- Record total quantity, buy/sell aggressor quantity, delta and delta ratio, number of active price levels, POC share, profile concentration, value-area width and profile skew.

## Causal features at the 5m decision close

For each rolling/session profile, retain:
- Close-to-POC, close-to-VAH and close-to-VAL distances in bps.
- Whether close is below value, inside value or above value.
- Normalized close location inside the value area.
- POC migration since the prior completed 5m decision.
- Distance to nearest predeclared HVN and LVN.
- Volume share at/near the current price.
- Profile width and concentration.
- Buy/sell volume delta and delta ratio.
- Profile-source coverage and data age.

Do not label high-volume nodes as institutional support/resistance or infer stop/liquidation orders from them. They are observed traded-volume concentrations.

## Event studies and outcomes

Test event types separately:
1. Price approaches VAH/VAL/POC.
2. Price crosses and closes outside value.
3. Price trades outside value then closes back inside (failed breakout/reclaim).
4. Price returns to POC after moving away.
5. Price retests VAH/VAL from the opposite side.
6. Price accepts above/below a level for multiple completed 5m bars.
7. A low-volume node is crossed rapidly versus rejected.

For every event, record the direction, distance travelled to the level, approach speed, volume delta, 1m/5m volatility, spread, opposing book depth and event frequency. Outcomes are measured at 5/15/30/60/180 minutes, long and short separately, using the established cost conventions and then a non-overlapping replay for any surviving rule.

## Validation design

- Preserve the October 1–20 development and October 21–31 previously inspected split, but explicitly label the latter as non-pristine.
- Do not optimize level widths, value-area percentage, event thresholds or holding horizons on the later segment.
- Use day-block uncertainty and minimum active-date requirements.
- Compare incremental information against the frozen EXP-0017/18 short candidates and 4h-up-only comparator.
- Control for related features: trend, ATR/volatility, OBV/flow, OI, funding, spread and book depth.
- Report sample sizes, missing coverage, tails, fees, funding exclusions and execution assumptions.

## Decision rule

Volume-profile features remain descriptive until they show stable incremental information and survive non-overlapping execution. A good-looking POC/VAH/VAL chart is not an edge. Do not promote a live rule from this study.

## Implementation sequence

1. [Schema probe workflow](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49537826862).
2. Implement a streaming, memory-bounded profile builder over the raw trade archive.
3. Validate trade count, source split, timestamp range and price/quantity totals.
4. Join profile features causally to the completed 5m panel.
5. Produce descriptive profile distributions and predeclared level-event studies.
6. If a small number of effects survive, run frozen non-overlapping replay and full-depth execution audit.


## Schema probe result (run 49537998264)

The archive schema is now verified. The ZIP contains one plain CSV member, `BTC-USDT-SWAP-trades-2026-10.csv`, with 4,286,002,135 uncompressed bytes (about 4.29 GB). Its exact columns are:

- `instrument_name`
- `trade_id`
- `side`
- `price`
- `size`
- `created_time`
- `source`

The first sampled row is a BTC-USDT-SWAP sell at price 84,097.0, size 2.0 native units, timestamp 1790784000099 and source 0. The timestamp is Unix milliseconds. The first record is 2026-09-30 16:00:00.099 UTC, eight hours before the October in-window start; this is consistent with the previously identified pre-window records used for context. The second row is 140 ms later. The source values are strings in CSV and must be parsed explicitly.

The profile builder must use CSV streaming from the ZIP member; it is not a JSONL or gzip member. Preserve `trade_id` for duplicate diagnostics, preserve `side` as aggressor side, and keep `source` separate. `size` remains native exchange quantity units.


## Causal event-level correction before accepting the profile screen

A code review found that the first event-study implementation compared the current close with the current rolling VAH/VAL. Because those profile levels can move from one 5m decision to the next, that comparison can create a crossing/reclaim even when price did not cross a fixed reference level.

The builder has been corrected in commit `34b6ccb261ce2d2d5bf2f8b07fa8750b8bbee843`: each crossing/reclaim event now freezes the VAH/VAL from the prior completed 5m decision row and compares both the previous and current closes against that same level. The corrected event labels are `cross_above_prior_vah`, `cross_below_prior_val`, `reclaim_below_prior_vah` and `reclaim_above_prior_val`.

The earlier running job, if it completes, is a profile-feature build but its level-cross event study must be treated as superseded. The corrected run is [49542599678](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49542599678). Only the corrected run may support conclusions about profile level-cross/reclaim events.


## Timeout diagnosis and pipeline redesign (15 December 2026)

The monolithic Python implementation did not complete within GitHub Actions' four-hour job limit. Its expensive stages were: parsing 71.4 million in-window CSV records in a Python row loop; updating Python dictionaries for every trade; and repeatedly deriving sorted exact-price profiles at each 5-minute decision close. The workflow had no durable intermediate between raw parsing and profile/event analysis, so the expensive raw scan had to be repeated after any correction.

A new first stage has been added:
- Script: `scripts/aggregate_exp0023_trade_prints.py`
- Workflow: [EXP-0023A raw trade aggregation](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49593893269)
- Engine: DuckDB parallel CSV scan and grouped aggregation.
- Output key: minute, exact observed trade price, source (0 normal / 1 RPI).
- Measures retained: trade count, native quantity, buy quantity and sell quantity.
- Pre-window trades are retained for rolling-profile warm-up; records at/after November 1 UTC are excluded.
- Normal and RPI sources remain separate. No unverified contract-unit conversion is applied.

The stage emits a reusable Parquet aggregate and a metadata audit with archive row counts, in-window/pre-window counts, timestamp bounds, and represented trade count. It uses two DuckDB threads and a 6GB memory limit to keep memory bounded. The next stage must consume this Parquet file and must not reread the raw CSV. Profile construction and event analysis are to remain separate so the intermediate can be reused.

The first aggregation run is not yet considered validated until its artifact confirms the expected source counts, time coverage, and represented trade totals. No profile conclusions are accepted from the timed-out monolithic run.


## EXP-0023A completed: raw archive aggregation validated

Run [49593893269](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49593893269) completed successfully. The raw scan took approximately 33 seconds in the aggregation step and uploaded artifact `exp0023a-trade-aggregates-49593893269` (artifact ID `16905403423`, about 82 MB).

The audit reported:
- 72,065,031 archive rows.
- 649,725 pre-window rows and 71,415,306 October rows; zero post-window rows.
- First timestamp 2026-09-30 16:00:00.099 UTC; last timestamp 2026-10-31 15:59:59.878 UTC.
- Zero other-instrument rows and zero invalid price/size rows.
- 12,250,798 minute/exact-price/source aggregate rows representing exactly 72,065,031 trades.

This validates that the compact aggregate preserves the entire archive row count, including pre-window context, while keeping source 0 and source 1 separate. The artifact is now the reusable input for profile work; the raw archive should not be reparsed for subsequent EXP-0023 analysis.

## EXP-0023B: causal profiles from compact aggregates

The profile stage is implemented in `scripts/build_exp0023_profiles_from_aggregates.py` and workflow [49595331571](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49595331571). It consumes the EXP-0023A artifact plus the EXP-0014 five-minute panel. It builds rolling 1h/4h/24h and UTC session/previous-day profiles, retaining normal source 0, RPI source 1 and combined sensitivity separately.

The builder uses exact observed trade-price levels, a contiguous 70% value-area expansion from POC, and only completed minute aggregates strictly before each five-minute close. It emits a reusable causal profile panel and coverage metadata. It must be considered provisional until the workflow completes and row counts, represented trade totals, panel close coverage, and boundary timing are checked.
