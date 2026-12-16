# EXP-0031B — matched-control tests of participant-footprint events

**Status:** completed exploratory matched-control study; no strategy promotion.  
**Run:** [49820030795](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49820030795), successful.  
**Artifact:** 17011035649.

## Design

Tested five de-duplicated event families: OI contraction + large flow + high volatility; price down + OI up; failed upside breakout; aggressive flow with low aggressor-aligned price progress; and top-trader-account versus all-account positioning divergence.

Each event was matched to up to three non-event controls from the same UTC date and half-hour bucket, with at least ten minutes separation. Controls were selected only using features shifted by one completed 5m bar: realized volatility, spread, bid/ask depth, 30m and 60m prior returns, ATR, range position and EMA21 distance. Event-defining flow/OI/positioning and all forward outcomes were excluded from matching.

Outcomes are EXP-0014 spread-crossed estimates plus 2bps stress. They are not actual fills and exclude account fees and funding. Daily UTC block bootstrap was used. October 21–31 is previously inspected, not pristine holdout. A greedy one-event-per-label-per-180m sensitivity was also computed.

## Coverage and matching

- 8,800 panel rows joined one-to-one to the de-duplicated catalogue.
- 235 unique event episodes obtained matched controls.
- 1,820 paired event/control outcome rows across direction and horizon.
- 16 event episodes lacked adequate pre-state control support.
- Up to three controls were selected per event. Controls can be reused across events; uncertainty is clustered by UTC date.

## Findings

### 1. Failed upside breakout — strongest relative result, still too small

Development segment:
- 15 event episodes across only 3 dates.
- Short at 30m: event mean +2.50 bps versus controls -8.06 bps; event-minus-control +10.56 bps, daily-bootstrap 95% interval [+4.40,+29.07].
- Short at 60m: event mean -6.41 versus controls -14.00; difference +7.59 bps, interval [+5.35,+15.85].
- Short at 180m: event mean -8.12 versus controls -17.26; difference +9.14 bps, interval [+5.32,+13.99].

The relative difference is interesting, but only the 30m event mean is positive. At 60m and 180m, the event trade itself loses money even though controls lose more. The 180m non-overlap subset retains 7 events over 3 dates and shows short-side differences of +12.10 bps at 30m, +10.70 at 60m and +9.09 at 180m; intervals are positive, but this is still a very small sample.

The later diagnostic segment has only 2 events on 1 date. It cannot validate persistence. This is a candidate for manual path inspection and possibly an exact-quote replay, not a promoted setup.

### 2. Price down + OI up — no robust advantage over controls

- 120 hourly-context events were tested after de-duplication.
- Long 30m event-minus-control: +0.76 bps in development (CI [-8.75,+5.20]); -3.24 bps in the later diagnostic segment (CI [-7.38,+5.72]).
- Long 180m: +3.38 bps in development (CI [-8.94,+18.51]); -2.87 bps later (CI [-7.76,+2.08]).
- Short results were similarly inconsistent and confidence intervals crossed zero.

This rejects the simple rule “price down + OI up means buy the dip.” It may still matter when combined with the direction of aggressive flow, the aggressor-aligned price progress and liquidity response, but OI expansion alone adds no demonstrated edge.

### 3. Aggressive flow with low price progress — regime-dependent interaction

The broad event family had 76 labels. Matched-control results differ sharply between the two October segments:

- Long at 30m: development +0.13 bps versus controls (CI [-15.26,+5.40]); later diagnostic +15.91 bps (CI [+1.92,+28.69]).
- Long at 60m: development +1.64 (CI [-15.66,+9.11]); later +12.26 (CI [+2.61,+29.80]).
- Short at 30m: development -0.14 (CI [-5.31,+14.69]); later -15.97 (CI [-29.26,-1.86]).
- The 180m non-overlap sensitivity preserves the later-segment long advantage (+15.16 bps at 30m, +12.98 at 60m, +11.99 at 180m), while development does not show the same pattern.

This is not yet a stable strategy: the strongest effect appears in the already-inspected later segment, not development. It could reflect a change in market regime, a sample-specific effect or a hidden confounder.

The aggressor/depth decomposition is more revealing but small. In the later segment, seller aggression with little or opposing price progress and **no bid-depth replenishment proxy** had 7 events over 4 dates: long 30m event mean +22.43 bps versus controls -28.29, difference +50.72 bps, but the daily interval was wide [-17.64,+73.04]. When the bid-depth replenishment proxy was present, 9 events over 5 dates had long mean -9.33 versus controls -10.71, difference only +1.38 bps (CI [-3.92,+6.47]).

This could be consistent with a seller-aggression/low-progress state where the visible bid does not replenish but price nevertheless resists further decline. It does not prove hidden institutional buying or absorption. Seven observations are insufficient, and the pattern did not reproduce in development. It is a path-inspection hypothesis only.

### 4. OI contraction + large flow + high volatility — five events, no statistical conclusion

After hourly de-duplication, only five events remain (two development, three later). Matched-control differences change sign between segments and have extremely wide intervals. This label is too rare for a statistical strategy test in this month. Keep the five episodes as case studies; do not interpret the earlier repeated-5m count as evidence.

### 5. Top-trader account ratio versus all-account ratio divergence — too few dates

The corrected catalogue has 35 hourly-context events across four dates. Matched controls leave only two development dates and one later date in several subgroups. Results change sign between segments and uncertainty is not estimable with a single active date. No directional conclusion is justified.

## What we learned about other participants

The most useful distinction is not simply “large buying” or “large selling.” We need to observe the relationship among:
1. aggressor side (buyer-initiated or seller-initiated flow);
2. price progress in the aggressor's direction;
3. opposing-side depth response (replenishment or withdrawal proxy);
4. subsequent acceptance, rejection or reclaim;
5. positioning context, only at its actual hourly observation cadence.

A market with heavy seller aggression and little downside progress is not automatically bullish. If visible bids replenish, that may simply be ordinary liquidity provision; if bids do not replenish but price still resists falling, other demand or hidden liquidity may be present. Competing explanations remain possible. The sequence and subsequent executable price path must confirm it.

## Decision

No event family is promoted. The two next priorities are:

1. Inspect the 17 failed-upside-breakout episodes and their matched controls, then run a small exact-bid/ask dynamic-stop replay if the event path is coherent. This is exploratory because only 3 development dates and 1 later date are represented.
2. Expand the aggressor/price-progress/depth-response study across the full 5m panel using continuous ranks and conditional controls, rather than a single hard threshold. This is needed to determine whether the apparent later-segment effect is a real interaction or a sample-specific result.

Price-down/OI-up and the forced-flow proxy do not warrant standalone follow-up rules. Continue to treat indicators as public reference points that may shape other traders' behaviour, not as signals to add to the user's strategy. October is discovery-only; later untouched data is required before any promotion.
