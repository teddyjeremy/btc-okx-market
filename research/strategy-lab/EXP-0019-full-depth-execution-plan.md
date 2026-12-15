# EXP-0019 — Full 5,000-level depth-walk execution replay

**Status:** Running in [workflow 49527958792](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49527958792).  
**Purpose:** Replace the EXP-0018 top-of-book-only execution estimate with a static full-book sweep estimate at the exact replay entry and exit timestamps. This is an execution-cost audit, not a new signal search.

## Frozen comparison

Use the corrected EXP-0018 replay ledger (run 49526478989), selecting only the 60-minute time-exit rows for:
- `candidate_mid_vol_4h_up`
- `four_hour_up_only`

Keep the original October 1–20 development and October 21–31 previously inspected split. Do not retune signal thresholds or choose events based on outcome.

For every selected trade, reconstruct the 5,000-level book at:
1. The replay's exact entry second (short sale into bids).
2. The replay's exact exit second (buy-to-cover into asks).

Each event is joined back to its original trade using a stable trade key and event ID.

## Depth-walk calculation

For each reconstructed book, compute sweep VWAP and price impact for order sizes of 1, 5, 10, 25, 50, 100, 250, 500 and 1,000 native exchange quantity units, separately for:
- Selling into bids at entry.
- Buying into asks at exit.

For a short trade, the depth-aware estimated return at size (q) is:

[
R_q = 10{,}000left(rac{M_{entry}}{M_{exit}}-1ight)
      - I^{bid}_{entry,q}
      - I^{ask}_{exit,q}
]

where (M) is the reconstructed midpoint and (I) is the full-book sweep cost from midpoint to the side-specific VWAP. This includes the spread and depth impact in the static snapshot. Do not subtract the old half-spread estimate a second time.

Then show sensitivities after the same additional 2 bps round-trip stress and 0/1/2 bps per-side fee assumptions used in EXP-0018. Funding remains excluded until its cashflow semantics are independently validated.

## What the report must show

- Number of selected trades and number of entry/exit books successfully reconstructed.
- Missing event books, book age at target time, available bid/ask levels, and cases where requested size cannot be fully filled from the recorded 5,000 levels.
- Entry and exit VWAP, impact and total round-trip execution cost at every size.
- Net return by order size, rule, development/later split, and fee scenario.
- Whether the middle-volatility filter adds value over four-hour-up-only after depth costs.
- Tail costs and concentration: median, p90, p95, p99, worst costs, and the trade/date responsible.
- Comparison against EXP-0018 top-of-book execution estimates.

## Interpretation limits

- Book snapshots are static at the sampled timestamp. They do not model orders arriving after the snapshot, cancellations during the sweep, queue priority, hidden liquidity, latency beyond the replay timestamp, or partial fills that evolve through time.
- A full displayed book sweep is a more informative cost estimate than top-of-book crossing, but it is still not an actual fill simulation.
- Native quantity units must remain labelled as native exchange units until OKX contract-size conversion is validated. Do not call them BTC or USD.
- The two October segments are not a pristine out-of-sample test. October 21–31 was already inspected.
- This experiment does not establish a live position size or strategy profitability. It measures how execution costs change with hypothetical order size.

## Decision rule

Do not promote a signal from this experiment. Use it to determine whether the apparent EXP-0018 results survive plausible displayed-book execution costs and which order sizes are materially affected by depth. A rule that only looks attractive at the midpoint or best bid/ask but fails after book-walk costs must be rejected or redesigned.
