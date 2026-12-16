# EXP-0041B — disjoint aggregate liquidity-state results

**Status: completed and audited; no trading edge or participant mechanism promoted.**  
**Workflow:** [49905433959](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49905433959)  
**Artifact:** 17048337881  
**Code:** `scripts/analyze_exp0041b_disjoint_states.py`  
**Data:** October 2026 only. November was not accessed.

## 1. Coverage and run integrity

The workflow completed successfully, including both artifact downloads, Python validation, analysis and result upload.

- Full reconstructed book seconds: 2,678,400.
- Joined flow/book seconds: 2,649,552 (98.9229%).
- First joined timestamp: 2026-10-01 00:00:00 UTC.
- Last joined timestamp: 2026-10-31 15:59:59 UTC.
- Active dates: 31.
- Event rows: 72,052.
- Unique event seconds: 71,298.
- Matched outcome rows: 627,048.
- Split: Oct1–20 development; Oct21–31 previously inspected, not pristine holdout.

The earlier EXP-0041A split-label bug is fixed. The event state sets in this run are mutually exclusive by side and second: no timestamp appears in more than one of add-only, reduce-only or mixed for the same side/pressure family.

## 2. The central result: almost all selected events are mixed

| High-pressure family | State | Events | Active dates |
|---|---|---:|---:|
| Buyer pressure / ask band | Mixed additions and reductions | 35,942 | 31 |
| Buyer pressure / ask band | Reduce-only | 39 | 19 |
| Buyer pressure / ask band | Add-only | 0 | 0 |
| Seller pressure / bid band | Mixed additions and reductions | 36,018 | 31 |
| Seller pressure / bid band | Reduce-only | 50 | 17 |
| Seller pressure / bid band | Add-only | 3 | 2 |

Mixed states are 71,960 / 72,052 event rows (99.8723%). Thus the cumulative 10bps band almost never gives a clean add-only or reduce-only event under high aggressive pressure. It cannot support a meaningful replenishment-versus-consumption comparison. Tiny add-only/reduce-only groups are far too small and sparse for reliable inference.

The mutually-exclusive classification fixed the prior timestamp-overlap defect, but the empirical state distribution reveals that the available aggregate band resolution is not discriminating enough.

## 3. Descriptive mixed-state association

Both signed-return and absolute-return matching sensitivities give similar signs. For the dominant mixed groups, directional event-minus-control midpoint differences are generally around +0.3 to +0.47bps at 5–60 seconds, then smaller at 300 seconds.

Representative signed-return matched results:

| Family | Segment | Horizon | Mean event return | Mean control return | Difference |
|---|---|---:|---:|---:|---:|
| Buyer pressure + mixed ask changes (long direction) | Oct1–20 | 5s | +0.504bps | +0.135bps | +0.369bps |
| Buyer pressure + mixed ask changes (long direction) | Oct21–31* | 5s | +0.521bps | +0.111bps | +0.411bps |
| Seller pressure + mixed bid changes (short direction) | Oct1–20 | 5s | +0.483bps | +0.123bps | +0.361bps |
| Seller pressure + mixed bid changes (short direction) | Oct21–31* | 5s | +0.555bps | +0.155bps | +0.400bps |
| Buyer pressure + mixed ask changes (long direction) | Oct1–20 | 60s | +0.508bps | +0.209bps | +0.298bps |
| Seller pressure + mixed bid changes (short direction) | Oct1–20 | 60s | +0.527bps | +0.149bps | +0.377bps |

*Oct21–31 was previously inspected and is not an independent validation set.*

The event-minus-control difference is directionally positive on most dates for the mixed groups. This is a descriptive association between high aggressive flow plus mixed cumulative-band changes and subsequent midpoint movement. It is not proof that liquidity additions caused continuation, nor that the reductions were executions or cancellations. The observed event midpoint returns are only about half a basis point at 5 seconds, before execution costs. These are not executable trade returns.

The rare reduce-only groups show inconsistent direction and very wide uncertainty. The 3 seller-pressure/bid add-only events are unusable.

## 4. Important dependence and control-contamination audit

The analysis's event separation was 60 seconds **within each event family**, not across all event families or across the full outcome horizon. The dominant mixed-event timestamps have a median gap of only 67 seconds; more than 99.99% of adjacent gaps are 300 seconds or less. Consequently, 300-second event outcome windows overlap almost completely within each family. Date-cluster bootstrap does not remove this within-day overlapping-window dependence.

Controls were excluded if they were an event timestamp, but not if their forward outcome window contained another event. Across unique control timestamps, the share with at least one selected event timestamp in the forward window was:

| Outcome horizon | Controls with a future event within the horizon |
|---:|---:|
| 5s | 18.67% |
| 15s | 41.09% |
| 30s | 66.54% |
| 60s | 96.04% |
| 300s | 100.00% |

For event/control pairs, 73.21% of the 300-second control timestamps were within 300 seconds of their paired event timestamp, so their five-minute forward paths overlap. At 60 seconds, 4.59% of paired timestamps were within the 60-second outcome horizon. This is another reason not to interpret the longer-horizon estimates as independent event responses.

The script corrected the earlier uncentred bootstrap calculation and correctly reports event win rate, control win rate and percentage-point difference separately. However, the reported p/q values remain exploratory because repeated overlapping event windows and contaminated control windows violate the clean independent-cluster interpretation. Do not use them as proof of statistical significance.

## 5. What can be said about participants

At most, this study says that unusually high aggressive flow frequently coincides with both additions and reductions in the opposing side's cumulative 10bps displayed liquidity band, and that these seconds are associated with small subsequent directional midpoint movement relative to selected controls.

It cannot distinguish:
- execution-driven depletion from cancellation or repricing;
- replenishment at the same price from additions at other prices within the band;
- one participant's orders from another participant's orders;
- market makers, institutions, retail traders or any individual identity;
- deliberate liquidity traps, spoofing or stop-hunting intent.

The data is aggregated price-level liquidity, not order-owner or order-ID data.

## 6. Decision

- **No trading strategy or entry rule promoted.**
- **No evidence that pure replenishment or pure consumption has been isolated.**
- **No market-maker/institution identity or intent claim promoted.**
- Do not use the 300-second event/control estimates as reliable inference.
- The 5–60 second mixed-state association is a small gross midpoint effect, not an executable edge; it is too frequent and control-contaminated for direct strategy use.
- No November data used. Oct21–31 is previously inspected, not pristine holdout.

## 7. Next experiment

Do not tune the same cumulative 10bps band further. Move to price-level changes from the archived 50/400/5000-level book reconstruction, matching individual price-level additions/reductions to aggressive trade prints at the same price and second where timestamps permit. For each price level, classify matched reductions as execution-associated only up to matched aggressive volume; leave unmatched residual reductions ambiguous. Identify additions at the same price after depletion as replenishment-consistent, not proof of the same participant or iceberg.

The next event study must also:
1. Define event episodes across both directions, not separately per family, and enforce non-overlapping outcome windows for the horizon being tested.
2. Require control forward windows to be event-free for the entire outcome horizon, and report how many controls survive.
3. Keep the 5m decision timeframe central; short-horizon microstructure findings are context, not automatically entries.
4. Use quote-side replay, spread, depth walk, latency, partial-fill and fee assumptions before considering a candidate strategy.
5. Report unique episodes, active dates, event/control window overlap, event-free control availability, daily sign consistency and multiplicity corrections.

This is a resolution and design upgrade, not a search for a favourable threshold. October remains the discovery dataset; November stays reserved for frozen-rule validation.
