# EXP-0046 — Restoration incremental-value study (scope correction)

**Status:** superseded before execution; no workflow was launched under the original duplicate design.  
**Discovery window:** October 2026 only.

## Why this correction was necessary

The original EXP-0046 draft proposed building a 97-pair matched event/control sample and extracting L2 windows. That work had already been completed before EXP-0046 was drafted:

- Pre-signal matching feasibility and frozen 97-pair sample: workflow 50124370194, artifact 17148796742.
- Matched event/control L2 extraction: workflow 50125009312, artifacts 17156696596, 17157259324, 17153438347.
- Matched source-0 trade/book pass: workflow 50229381180, artifact 17195739638.
- Matched pre-signal restoration analysis: `scripts/analyze_exp0045c_presignal_replenishment.py`, results in `EXP-0045C-PRESIGNAL-DEPTH-RESTORATION-PILOT.md`.
- Exploratory first-passage median split: `scripts/analyze_exp0045c_restoration_outcomes.py`; small-sample and post-hoc, not a promotion test.
- Full 1,111-event restoration catalogue and 64 outcome associations: EXP-0045C full-catalogue report and analysis workflow 50254185496, with byte-identical reruns 50259479720 and 50262024115.

Therefore the original proposed work would duplicate existing measurements. It must not be launched or counted as a new experiment.

## Existing matched-control evidence

The 97 pairs comprise 55 high-rejection shorts and 42 low-rejection longs across 30 October dates. The pre-signal restoration pilot found:
- High-rejection short bid-side same-price restoration: 11.83% vs 14.03% at 1s and 29.61% vs 33.53% at 5s (event vs matched control); the paired differences survived the declared 16-test correction.
- Low-rejection long ask-side near-touch restoration at 5s: 21.69% vs 27.85%; this result survived the same correction.
- Only 5 of 80,275 depletion episodes had an exact same-millisecond, same-price, same-side source-0 trade coincidence.

The 97-event outcome median split was exploratory and post hoc. It did not establish a robust rule. The full-catalogue 64-test study found 15 corrected associations with excursion size / barrier resolution, but none for target-first conditional on resolution.

## Correct next step

Do not rebuild controls or re-extract the same 97 windows. The next distinct study must test whether the already-measured restoration features add out-of-date explanatory/predictive information beyond pre-signal context and event geometry, with the complete 1,111-event catalogue as the discovery cohort. It must use:
- only strictly pre-signal context covariates;
- date-clustered inference and purged date-based robustness;
- a frozen model family and complete multiple-testing correction;
- MFE/MAE and barrier resolution alongside conditional target-first;
- explicit missingness and partial OI/positioning coverage;
- no November data until the October specification is frozen.

This corrected next-step design is tracked as EXP-0047. No strategy is promoted by EXP-0046.
