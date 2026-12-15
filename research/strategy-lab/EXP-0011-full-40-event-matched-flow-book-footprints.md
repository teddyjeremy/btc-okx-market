# EXP-0011 Full 40-event matched-flow / 5,000-level book-footprint findings

- Workflow: [EXP-0011 full 40-event extraction](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49505748226)
- Artifact: `exp0011-absorption-footprints-49505748226` (489,289,194 bytes; artifact ID `16863477567`)
- Extraction commit: `f7a0eb6416de7817b299cba47e6acf847f59f293`
- Instrument: OKX BTC-USDT-SWAP; October 2026 archive.
- Frozen event set: 40 Candidate A entries, 20 development events (Oct 1–20) and 20 later events (Oct 21–31). The later group was already inspected in prior experiments; it is not an untouched out-of-sample test.

## 1. Coverage and data integrity

The run selected all 40 frozen events on 21 dates. It scanned 72,065,031 public trade rows and extracted 1,165,454 rows inside the event windows, aggregating them to 386,682 event/second/price/side/source keys. There were no out-of-order trade timestamps.

Each selected date's 5,000-level book reconstruction contained 86,400 one-second records: 96 full snapshots and 86,304 incremental updates. All 21 dates reported zero out-of-order book timestamps.

Within the event windows, the flow table contains 3,275,544.06 contracts of normal-source taker volume and 70,338.90 contracts of RPI-source volume. The matched book-change table contains 2,247,691.88 contracts of normal taker volume associated with a same-event, same-second, same-price, same-side book update: 68.62% of normal taker volume by this matching definition.

**Interpretation of 68.62%:** this is not proof that 68.62% of individual executions were fully reconciled to their exact queue events. It means that this fraction of normal-source taker quantity had a corresponding visible-book price/side update in the same one-second bucket. The remaining quantity may have traded without a net displayed-level change, been obscured by multiple same-second events, or otherwise failed this coarse key match. RPI source trades are kept separate because they are not assumed to consume the standard visible L2 book.

The matching is necessarily coarse: public trades and book updates are aligned to one-second buckets. Sub-second ordering, queue priority, individual order IDs, exact cancellations, and exact replenishment sequences cannot be recovered.

## 2. What the 40 Candidate A outcomes looked like

The frozen Candidate A ledger is long-only and uses the 60-minute exit. The same net outcome is attached to each event's pre/post footprint windows; it is not a return earned by trading each footprint window.

| Split | Events | Positive net outcomes | Win rate | Mean net outcome | Median |
|---|---:|---:|---:|---:|---:|
| Development Oct 1–20 | 20 | 13 | 65% | +13.99 bps | +10.28 bps |
| Later, previously inspected Oct 21–31 | 20 | 13 | 65% | +18.26 bps | +12.67 bps |

These are the frozen candidate's recorded net outcomes after the experiment's spread-cost and funding estimate. They do not validate the footprint features as entry filters. The samples are small, the later period has already been examined, and this candidate is long-only.

## 3. Pre-entry flow does not give a stable directional trigger

Normal taker-flow imbalance was tested at 10-second, 60-second, and 300-second pre-entry windows against the frozen 60-minute net outcome.

| Pre-entry window | Development correlation | Later inspected correlation |
|---|---:|---:|
| 10 seconds | -0.071 | -0.079 |
| 60 seconds | -0.187 | +0.051 |
| 300 seconds | +0.043 | +0.290 |

At 10 seconds, the relationship is weakly negative in both groups. At 60 seconds, the sign changes. At five minutes, the later group has a positive association that is not present in development. This is not a stable monotonic signal and should not be promoted as a buy trigger.

A winner/loser median comparison makes the instability concrete. In the development group, median 10-second normal-flow imbalance was +0.469 for winners versus +0.011 for losers. In the later group it was +0.381 for winners versus +0.646 for losers: the apparent winner/loser ordering reverses. This is precisely why a pattern found in one subset cannot be called an edge.

## 4. Book additions and withdrawals are not yet reliable absorption measures

The reconstructed book lets us compare visible displayed-size changes at price levels that also had trades ("touched") and those without matched trades ("untouched"). However, the residual quantity is:

`net non-trade change = displayed book size change + matched normal taker quantity`

Positive values are residual additions beyond the matched trade quantity; negative values are residual withdrawals. This is a proxy, not an exact cancellation/replenishment label. One-second aggregation can combine adds, cancels, executions, and quote movement.

The pre-entry 60-second correlations with the frozen net outcome illustrate the instability:

| Feature | Development | Later inspected |
|---|---:|---:|
| Bid touched net additions (5 bps band) | +0.176 | +0.219 |
| Bid touched net withdrawals (5 bps band) | +0.060 | +0.450 |
| Ask touched net additions (5 bps band) | +0.123 | +0.232 |
| Ask touched net withdrawals (5 bps band) | +0.160 | +0.161 |
| Bid touched additions / matched trade quantity | -0.232 | -0.007 |
| Ask touched additions / matched trade quantity | +0.122 | +0.028 |

Some signs are similar, but the magnitudes are weak or vary sharply. The strongest apparent later relationship, bid-side withdrawals at +0.450, is not reproduced in development (+0.060). With only 20 events per split and many tested features, this is exploratory, not evidence of a tradable filter.

The pre-entry 10-second winner/loser comparisons are also inconsistent. Development winners had higher bid touched-add/trade ratios than losers (median 9.69 vs 4.02), while in the later group the median was 14.56 vs 62.15. Ask-side ratios also fail to preserve a stable winner/loser ordering. Very large ratios can arise when the denominator is small; they should never be interpreted as strong liquidity replenishment without minimum-volume and denominator-stability controls.

## 5. What happened after entry

Across the 20 development events, median normal-flow imbalance was +0.448 in the first 60 seconds after entry and +0.172 over the first 300 seconds. In the later inspected group, corresponding medians were +0.057 and +0.051. Median midpoint movement over the first 60 seconds was +1.50 bps in development and -0.19 bps in the later group; over 300 seconds it was +3.24 and -2.25 bps respectively.

This is a meaningful difference in the observed post-entry tape, but it is not an independent forecast: the event selection is based on the Candidate A strategy, outcomes differ across market regimes, and the two periods are not untouched train/test partitions. It warns that the same candidate setup can encounter materially different post-entry order-flow conditions.

## 6. Conclusions

1. **The extraction is now complete for all 40 events.** The earlier seven-event pilot is superseded for coverage purposes.
2. **No stable pre-entry taker-flow threshold has emerged.** The 10-second relationship is weak; longer-window associations change across the chronological groups.
3. **No book-addition/withdrawal ratio is ready to be called absorption or replenishment.** The current measures are one-second residual proxies and their outcome relationships are not stable.
4. **The later group's apparent patterns are not out-of-sample validation.** October 21–31 was already inspected in earlier experiments.
5. **Do not add these footprint metrics as mandatory Candidate A filters yet.** They may still add value conditionally, but that must be shown with a larger event sample, minimum-volume guards, regime controls, and an untouched chronological holdout.
6. **Do not claim institutional identity, exact stop placement, or liquidation activity from these data.** The book/trade feed shows public aggregate activity, not the identity or intent of individual participants.

## 7. Next research step

Keep the Candidate A definition frozen. Expand the event set beyond these 40 entries using the same causal event-generation rules, then evaluate pre-entry flow and book dynamics across all qualifying signals—not only selected winners or known trades. Add explicit measures for (a) aggressive volume per unit of midpoint progress, (b) price-level survival/replenishment after repeated hits, (c) withdrawal before a sweep, (d) post-sweep reclaim/failure, and (e) markouts at 1, 5, 15, and 60 minutes. Use minimum traded-volume denominators, day-clustered uncertainty, separate long and short tests, and a truly untouched future period. Compare each feature's incremental value against the frozen baseline after realistic execution costs.

**Current decision:** EXP-0011 improves our measurement of public trade/book interaction, but it has not discovered a validated absorption, replenishment, or institutional-footprint entry edge.
