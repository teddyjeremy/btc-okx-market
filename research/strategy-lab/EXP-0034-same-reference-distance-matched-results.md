# EXP-0034 — same-reference pre-distance matched results

**Final optimized run:** [49832283626](https://github.com/teddyjeremy/btc-okx-market/actions/runs/49832283626), successful.  
**Artifact:** 17016382488.

## Design correction

Controls now match the exact same reference as the event, the same UTC date and 30-minute bucket, and are at least 10 minutes away. Their distance to that frozen reference must be within max(10bps, 0.25 × pre-event ATR) of the event's pre-event distance. Up to three nearest controls are then selected using only prior-bar volatility, spread, depth, returns, range, trend and reference distance. All event timestamps are excluded from the control pool.

UTC date and half-hour buckets are assigned from the 5m bar start (close time minus five minutes), avoiding boundary misclassification. The optimized run and the first successful run produced nearly identical results; the optimized run is the canonical output.

## Coverage

- 8,800 five-minute panel rows.
- 7,281 unique frozen-reference event timestamps.
- 1,387 events matched to at least one control and valid forward outcome (5,326 event/horizon rows), about 19.1% of event timestamps.
- 5,879 events skipped because no same-reference, same-time-bucket, distance-caliper control or complete pre-event feature support was available; 15 had no valid forward outcome.
- Across matched rows, the average absolute gap between event and control mean pre-event distance to the same reference was 4.54bps; the 95th percentile was 9.28bps, within the 10bps minimum caliper.

## Main result

Only **one of 162** matched event-group × horizon × split comparisons survived BH correction at 5%:

| Event | Direction assigned by event | Split | Horizon | Events | Event return | Control return | Difference | Win rate | BH q |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Failed downside sweep/reclaim at 1h VAH | Long | Oct1–20 development | 30m | 124 | -1.79bps | +3.69bps | -5.48bps | 37.9% | 0.0198 |

This is a warning against automatically buying this failed-down/reclaim pattern at the 1h value-area high. It is not evidence that the opposite short direction is profitable; that must be tested separately. At 15m, 60m and 180m, the development differences were negative but did not survive FDR. In Oct21–31, the same event's 30m comparison was only -0.68bps versus controls (q=.951); the 15m result was negative but did not survive FDR (q=.176). The 30m result therefore did not replicate in the later diagnostic segment.

The earlier, less strictly matched EXP-0034 run showed more significant horizons. After exact-reference and pre-distance matching plus bar-start alignment, those results largely disappeared. This is precisely why the stricter control design matters.

## Participant-footprint reading

For the failed-down event at 1h VAH, the event candle's long label is often accompanied by buyer aggression and positive aggressor-aligned price progress. In the development subset at 15m, the largest descriptive role-context groups included 23 events with buyer aggression, price progress aligned with buyers and no positive ask-depth change (mean long return -1.60bps; 39.1% wins), and 16 events with buyer aggression, aligned progress and ask-depth replenishment (mean -6.29bps; 18.8% wins).

These role-context samples are small, overlapping hypotheses and are not multiplicity-corrected. They do not prove that retail traders or institutions were buying, or that replenishment was a market maker. But they motivate a specific question: can an apparently successful buyer-led reclaim at the upper value edge fail after the bar closes, trapping late buyers?

## Combined interpretation with earlier experiments

- Q3 showed persistent escalating flow can create an initial impulse but lose acceleration afterward; late aggression is not automatically a reason to chase.
- EXP-0027 found depth contraction/recovery alone cannot establish liquidity-provider intent or stop hunting.
- EXP-0032B found no standalone mutually exclusive aggressor-effort/progress/depth combination survived FDR.
- EXP-0030C showed broad profile-touch target/trail replay was not profitable after modest cost stress.
- EXP-0033B's broad frozen-reference study found only two isolated negative-direction comparisons; neither replicated across split and horizon.
- EXP-0034's stricter distance-matched study leaves one development-only negative long comparison, not a promoted trade.

The combined lesson is that an event label and an aggressive candle are not enough. We need to know whether the reclaim is accepted after the close, whether the next retest holds, whether buyers keep making progress, and whether the exact executable path offers enough room after costs.

## Next step — EXP-0035

Run a predeclared, explicitly exploratory counter-side and sequence test for failed-down at 1h VAH and failed-up at 1h VAL, plus the mirrored 4h profile references. Compare the event's labelled direction with the opposite direction; distinguish immediate entry from entry only after the next completed 5m bar confirms acceptance/rejection. Use exact top-of-book bid/ask quotes, structural invalidation beyond the sweep extreme, causal opposing profile targets and a +1R structural trail alternative. Apply full-family FDR and do not promote from October. The next untouched data window remains mandatory.
