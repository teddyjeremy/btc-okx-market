# EXP-0019 — Full-depth execution-cost audit of the frozen short candidates

**Workflow:** [49527958792](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49527958792)  
**Artifact:** `exp0019-depth-walk-execution-49527958792` (artifact ID 16871909621)  
**Status:** Completed successfully  
**Instrument:** OKX `BTC-USDT-SWAP`  
**Source replay:** EXP-0018 corrected ledger, run [49526478989](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49526478989)

## 1. Question and purpose

Does the frozen EXP-0018 60-minute short candidate retain its measured performance when entry and exit costs are estimated by walking the reconstructed 5,000-level order book, rather than using only the best bid and ask?

Two rules were carried forward without changing their thresholds:

- **Candidate:** short when completed-5m-derived 1h realised volatility is between 16.26924 and 36.96484 bps and completed-5m-derived 4h return is above +32.08946 bps.
- **Simpler comparator:** short whenever the completed-5m-derived 4h return is above +32.08946 bps, without the middle-volatility restriction.

Both use the frozen EXP-0018 60-minute, one-position-at-a-time replay. This is an execution audit, not a new signal search.

## 2. Data and reconstruction coverage

The workflow completed all stages, including replay-ledger download, event preparation, 5,000-level book reconstruction and artifact upload.

| Audit item | Result |
|---|---:|
| Frozen 60m trades | 368 |
| Entry and exit events requested | 736 |
| Event rows reconstructed | 736 |
| Unique event timestamps | 560 |
| Daily book archives processed | 31 |
| Available levels per side at every event | 5,000 |
| Entry books matched to trades | 368 / 368 |
| Exit books matched to trades | 368 / 368 |
| Maximum state age | 0.999 seconds |
| Median state age | 0.994 seconds |

There are 736 event-map rows but only 560 unique timestamps because the two strategies sometimes enter or exit at the same second. At a shared timestamp, both strategies face the same reconstructed public book state. The audit therefore deduplicates the identical book state by timestamp and attaches it to each relevant strategy trade. The parser's event IDs restart within each daily file, so a global join on event ID would be wrong; the final matching uses the exact UTC event second and trade identity. All 736 event rows were matched.

The reconstructed state is the latest book state at or before the target second. The median state age is just under one second, and no matched event is older than one second. Every matched event had all 5,000 bid and ask levels available.

## 3. How execution cost is calculated

For a short position, the entry sells into bids and the exit buys back from asks. For each tested order quantity (q):

[
R_q = 10{,}000left(rac{M_{entry}}{M_{exit}}-1ight)
-I^{bid}_{entry,q}
-I^{ask}_{exit,q}
-2
-2f
]

Where:

- (M_{entry}) and (M_{exit}) are the replay's entry and exit midpoint references.
- (I^{bid}_{entry,q}) is the reconstructed bid-side sweep VWAP cost at entry.
- (I^{ask}_{exit,q}) is the reconstructed ask-side sweep VWAP cost at exit.
- The additional 2 bps is the EXP-0018 round-trip stress.
- (f) is the assumed fee in bps per side; the tested values are 0, 1 and 2 bps per side.

The book-walk impact already includes the spread and depth cost from midpoint to the sweep VWAP. The old spread is therefore **not subtracted a second time**. The one-unit result closely reproduces the EXP-0018 spread-crossing result after the same 2 bps stress, which is an important accounting cross-check.

Tested sizes were 1, 5, 10, 25, 50, 100, 250, 500 and 1,000 native exchange quantity units. These are kept in native units in this report. OKX's API documentation says swap order size is expressed in contracts and gives 0.01 BTC as the BTC-USDT-SWAP linear contract-value example; the actual historical instrument response and contract multiplier for the October archive were not independently captured in this audit. Do not treat these size scenarios as verified BTC quantities until that instrument metadata is recorded. See the [OKX API instrument specification](https://www.okx.com/docs-v5/en/).

## 4. Main results

The key question is not whether the 5,000-level book can be reconstructed—it can—but whether the additional depth walk materially changes the economics.

### 4.1 Combined entry and exit book-walk costs

| Size (native units) | Mean round-trip book cost | Median | 90th percentile | Maximum |
|---:|---:|---:|---:|---:|
| 1 | 0.0128 bps | 0.0121 | 0.0125 | 0.1824 |
| 10 | 0.0145 bps | 0.0121 | 0.0125 | 0.2756 |
| 100 | 0.0520 bps | 0.0122 | 0.1035 | 1.3853 |
| 1,000 | 0.4872 bps | 0.3587 | 1.1969 | 3.3687 |

At small sizes, the sweep usually remains close to the best available price, so the calculated impact is close to the spread-crossing baseline. Costs rise as size increases. At 1,000 native units the average combined entry-and-exit impact is about 0.49 bps, with a 90th percentile of about 1.20 bps and a maximum of 3.37 bps.

This is a static snapshot sweep. It is not a promise that an order of that size would actually fill at those prices in live trading.

### 4.2 Candidate versus simpler 4-hour-up comparator

The table below shows the 1,000-unit scenario, which is the most demanding size tested, with the additional 2 bps round-trip stress and no extra fee assumption.

| Rule | Period | Trades | Mean net | Median | Win rate | Profit factor | 95% day-block bootstrap CI for mean |
|---|---|---:|---:|---:|---:|---:|---:|
| Middle-vol + 4h-up candidate | Development | 93 | +0.72 bps | -0.48 | 49.5% | 1.07 | [-5.38, +6.73] |
| Middle-vol + 4h-up candidate | Later, previously inspected | 58 | +4.67 bps | +6.21 | 60.3% | 1.58 | [-0.71, +10.63] |
| 4h-up-only comparator | Development | 141 | +4.28 bps | +1.61 | 51.8% | 1.39 | [-0.85, +10.28] |
| 4h-up-only comparator | Later, previously inspected | 76 | +2.97 bps | +5.74 | 56.6% | 1.26 | [-2.54, +8.87] |

The day-block confidence intervals all include zero. The later October segment was already inspected in earlier research and is not an untouched out-of-sample test.

At the 1,000-unit size, the middle-volatility filter still does not beat the simpler 4-hour-up-only comparator in development: its mean is lower, its median is negative, and its sample is smaller. The middle-volatility filter has the higher later-period mean, but that segment cannot be treated as pristine validation.

### 4.3 Fee sensitivity

The 1,000-unit case illustrates how quickly a modest assumed fee changes the result:

| Rule | Period | 0 bps/side fee | 1 bp/side fee | 2 bps/side fee |
|---|---|---:|---:|---:|
| Middle-vol + 4h-up candidate | Development | +0.72 | -1.28 | -3.28 |
| Middle-vol + 4h-up candidate | Later, previously inspected | +4.67 | +2.67 | +0.67 |
| 4h-up-only comparator | Development | +4.28 | +2.28 | +0.28 |
| 4h-up-only comparator | Later, previously inspected | +2.97 | +0.97 | -1.03 |

Values are mean net bps per trade after the static depth walk, the additional 2 bps round-trip stress and the indicated fee on each side. They are sensitivity assumptions, not a statement of the user's actual OKX fee tier.

At 1 native unit, the mean results reproduce the EXP-0018 benchmark almost exactly: candidate +1.23 bps development and +5.03 later; 4h-up-only +4.80 and +3.40. At 1,000 units, the average depth walk reduces those means by roughly 0.5 bps. The candidate's development result is already fragile at the smaller size and becomes negative with 1 bp per side of fee sensitivity.

## 5. Data-quality and calculation checks

1. **All events matched:** 368 trades each have a reconstructed entry and exit book.
2. **No shallow-book truncation:** every matched entry and exit had 5,000 bid levels and 5,000 ask levels available.
3. **State freshness:** all reconstructed states were no more than 0.999 seconds old at the target time.
4. **Correct shared-timestamp handling:** duplicate timestamps across the two strategy configurations share the same book state; they are not separate market events.
5. **Return reconciliation:** midpoint gross return and the EXP-0018 ledger's spread-crossed return have a correlation of approximately 1.000. Their average difference is approximately 0.0125 bps, consistent with the entry-bid and exit-ask spread crossing.
6. **No double-counted spread:** sweep VWAP impacts are deducted once. The 2 bps stress and fee sensitivity are then applied separately.

## 6. What this experiment does and does not establish

It establishes that the targeted 5,000-level book archive can be replayed at every frozen entry and exit timestamp, and that static sweep costs for the tested native sizes are generally modest relative to the multi-bps trade outcome dispersion. It also confirms that the EXP-0018 result is not being materially distorted by a missing or shallow book snapshot in these 368 selected trades.

It does **not** establish live execution quality. The calculation cannot reproduce queue priority, order submission latency, cancellations during the sweep, hidden liquidity, replenishment, partial fills, market impact caused by the simulated order, or the sequence of events within a second. Funding remains excluded. Actual account fees remain unknown. Contract-size metadata still needs to be recorded against the historical instrument.

The 1,000-unit sweep is also not a full market-impact simulation: it assumes the displayed static book is available to the simulated order and does not remove liquidity as the order interacts with it.

## 7. Decision

**No strategy promotion. Keep the 4-hour-up-only rule as a research comparator, not a validated strategy. Do not promote the middle-volatility filter.**

The middle-volatility filter failed to beat the simpler comparator in development, all day-block confidence intervals include zero, fee sensitivity can erase the small development expectancy, and October 21–31 is not an untouched holdout. The depth audit narrows one execution uncertainty, but it does not solve funding, account-specific fees, live order interaction or out-of-sample validation.

The next research work should preserve this frozen result as a benchmark. Before further strategy tuning, record and verify the historical instrument contract metadata and funding cashflow semantics. Then continue the remaining technical-indicator families on the full-market panel, testing whether each adds incremental information beyond the existing 5m-derived volatility and 4h trend context. The remaining indicator work must be a controlled screen and conditional ablation—not a search for the best-looking single indicator.

## 8. Reproducibility

- Workflow: [run 49527958792](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49527958792)
- Artifact ID: `16871909621`
- Artifact: `exp0019-depth-walk-execution-49527958792`
- Source replay: [run 49526478989](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49526478989)
- Plan: [EXP-0019 full-depth execution plan](EXP-0019-full-depth-execution-plan.md)
- Reconstructed event files: `depth5000_reconstructed_events_2026-10-*.csv`
- Event map: `event_map.csv`
- Summary calculation: static bid-entry / ask-exit sweep VWAP costs, paired by exact event second and frozen trade identity.
