# EXP-0047 — final incremental-restoration diagnostic

**Status:** COMPLETE — diagnostic / no strategy promotion  
**Discovery:** October 2026 only  
**Workflow:** [50467778257](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50467778257)  
**Artifact:** [17301103678](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50467778257/artifacts/17301103678)  
**Code revision:** `7dcec265ab1960e75614b5e8665a540b4bc4f077`

## 1. Question and final design

Does five-second displayed-book restoration add out-of-date information about subsequent price-path outcomes after controlling for volatility, range, flow/CVD, spread, depth and pre-signal event geometry?

The final model uses the last completed 5m panel row strictly before the signal bar begins. Event geometry includes:
- exact basis-point distance from the prior close to the prior 12-bar range high and low, derived from rolling range width and range position;
- the distance to the event-side prior range edge;
- prior 1-, 6- and 12-bar returns aligned to the event side.

The signal bar's high, low, close, return, volume, flow, and rejection magnitude are not used as predictors. The model therefore controls for prior market geometry, not the post-close rejection size. OI and positioning remain excluded from the primary model because their hourly coverage is partial.

The workflow includes full-catalogue and frozen matched-event analyses, context-block ablations, feature × date × family missingness, and deterministic reruns.

## 2. Full-catalogue sample and validation

- Causal 5m panel: 8,800 rows.
- Frozen rejection catalogue: 1,111 unique events (539 high-rejection shorts; 572 low-rejection longs).
- All 1,111 events joined.
- Complete pre-signal context coverage: 88.74%.
- Five contiguous date blocks; forward-only training and a one-day purge before each test block.
- 24 contributing UTC date clusters for the primary OOF comparisons.
- All 32 preregistered primary comparisons emitted.
- Context-block ablations: 64 comparisons.
- Missingness matrix: 1,550 feature/date/family rows, 25 features, 31 dates.
- Python compilation and regression tests passed.

## 3. Full-catalogue primary results

Three of 32 primary comparisons survive Benjamini–Hochberg correction at q<0.05. All three are high-rejection-short **barrier-resolution** results:

| Restoration feature | Horizon | OOF n | Brier loss reduction | 95% date-cluster CI | BH q |
|---|---:|---:|---:|---:|---:|
| Same-price restoration | 30m | 393 | +0.003966 | [+0.000809, +0.007812] | 0.045862 |
| Same-price restoration | 60m | 393 | +0.002837 | [+0.000446, +0.006792] | 0.043196 |
| Near-touch restoration | 60m | 393 | +0.001510 | [+0.000251, +0.003507] | 0.043196 |

Near-touch restoration at 30m is positive but does not survive correction (Brier improvement +0.002726; q=0.056794).

No target-first-conditional comparison survives BH. No MFE/MAE predictive-error comparison shows improved out-of-date prediction. No low-rejection-long primary result survives BH.

**Interpretation:** restoration adds a small amount of information about whether a high-rejection-short path reaches either 2R barrier within 30–60 minutes. It does not identify whether the target or stop is reached first. It is not a directional edge.

## 4. Context-block ablations

There are 18 nominal one-sided p<0.05 results among 64 secondary ablations: 16 high-rejection-short barrier-resolution comparisons and two low-rejection-long barrier-resolution comparisons. These ablations are not a separately multiplicity-adjusted confirmatory family. They are robustness diagnostics, not evidence of a strategy.

## 5. Frozen 97-pair matched-event sensitivity

The workflow reused the existing pre-outcome matched manifest from workflow50124370194 / artifact17148796742. It did not rebuild or reselect controls.

- 97 matched event rows: 55 high-rejection shorts and 42 low-rejection longs.
- The 97 controls were used only to define the event subset; control outcomes were not included as extra model observations.
- Complete pre-signal context coverage: 94.85%.
- 24 comparisons emitted under the explicitly lowered small-sample thresholds (25 regression rows, 20 classification rows, 10 training rows and 15 OOF rows).
- Zero of the 24 comparisons survive BH correction.
- No matched-subset context-block ablation has nominal p<0.05.
- High-rejection-short resolution samples have OOF n=43 across 21 dates; low-rejection-long resolution samples have OOF n=24 across 15 dates.

The matched subset is small and selected (only 97 of 1,111 catalogue events). Its null result does not prove the full-catalogue association is zero, but it does **not** provide the preregistered matched-subset support needed to treat restoration as an incremental candidate.

## 6. Determinism

The workflow repeated both the full-catalogue and matched-subset analysis. All six output files in each analysis were byte-identical on rerun:

- context-block ablations;
- feature/date/family missingness;
- frozen joined sample;
- primary incremental-value tests;
- OOF predictions;
- summary JSON.

The workflow log confirms:
- `PASS: 6 primary output files are byte-identical`
- `PASS: 6 matched-subset output files are byte-identical`

This establishes computational reproducibility for the frozen code and input artifacts, not independent replication on new dates.

## 7. Final decision

**Close EXP-0047 as COMPLETE — diagnostic / no promotion.**

- Do not promote restoration as an entry filter, target selector, stop rule or dynamic exit.
- Do not call barrier resolution a win rate.
- Do not interpret aggregate L2 restoration as same-participant replenishment, cancellation, market-maker intent or institutional activity.
- The full-catalogue result is limited to a small high-rejection-short barrier-resolution association; the frozen matched subset does not reproduce a significant incremental result.
- No executable replay is justified by this evidence alone.

The next research batch returns to the earliest unfinished measurement workstream: multi-date, source-0 trade / L2 reduction timing. It will use strict earlier / same-millisecond-ambiguous / later classifications under an explicit no-reuse FIFO quantity-allocation proxy, preserving unmatched quantities as ambiguous. This is a measurement study, not a strategy test.

October remains discovery only. November remains sealed. Strategy status remains V0.0: no validated long or short rule.
