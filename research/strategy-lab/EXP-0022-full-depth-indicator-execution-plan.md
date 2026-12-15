# EXP-0022 — Full 5,000-level execution audit of indicator-filter replay

**Status:** Implemented; workflow trigger pending confirmation.  
**Source replay:** EXP-0021 run [49536334613](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49536334613).  
**Purpose:** Determine whether the combined OBV-high + ATR-low filter's 60/120-minute replay results survive static 5,000-level order-book sweep costs, compared with the simpler 4h-up-only comparator.

## Frozen trade populations

Use the EXP-0021 non-overlapping trade ledger, selecting only:
- `candidate_obv_high_and_atr_low`
- `four_hour_up_only_comparator`

Test 60-minute and 120-minute exits. Keep development October 1–20 and later October 21–31 separate. Do not change any indicator threshold or select trades based on their outcomes.

For every selected trade, reconstruct the 5,000-level order book at its exact entry second and exit second. Each event has a unique ID and stable trade key. Entry sells into bids; exit buys into asks.

## Sweep sizes and return calculation

Calculate displayed-book VWAP impacts for 1, 5, 10, 25, 50, 100, 250, 500 and 1,000 native exchange quantity units.

For a short trade at size q:

[
R_q = 10{,}000left(rac{M_{entry}}{M_{exit}}-1ight)
      - I^{bid}_{entry,q} - I^{ask}_{exit,q}
]

The two impact terms are the midpoint-to-sweep-VWAP costs. This calculation includes spread and depth costs once; do not subtract the prior top-of-book spread a second time.

Then subtract the same 2 bps extra round-trip stress and show 0/1/2 bps per-side fee sensitivities. Funding remains excluded.

## Required outputs

- Exact number of source trades, requested event books, reconstructed books and complete paired trade-book events.
- Book age at each target, available levels, and unfillable order sizes.
- Entry bid-sweep and exit ask-sweep costs by size.
- Net results by configuration, horizon, split and fee scenario.
- Median, p90 and p99 execution cost; worst cost and associated event/trade.
- Trade counts, mean, median, win rate, profit factor, p10/p90/p99 and active dates.
- Compare the combined indicator rule with 4h-up-only after depth costs, not just against its own top-of-book result.

## Interpretation and restrictions

This is a static displayed-book sweep, not an actual fill simulation. It does not model queue priority, latency beyond the sampled state, cancellations during the sweep, hidden liquidity, partial fills, replenishment or order-induced market impact. It does not include funding. Quantity sizes remain labelled **native exchange units** until OKX contract-size conversion is verified.

October 21–31 was previously inspected and is not a pristine holdout. This experiment cannot promote a live strategy. It measures whether the indicator-filter replay's apparent edge survives a more realistic displayed-liquidity cost estimate.

## Implementation

- Existing parser: `scripts/analyze_exp0019_depth_walk_execution.py`
- New aggregator: `scripts/summarize_exp0022_full_depth_execution.py`
- Workflow: `.github/workflows/exp0022-full-depth-indicator-audit.yml`
- Frozen input artifact: `exp0021-indicator-filter-replay-49536334613`
