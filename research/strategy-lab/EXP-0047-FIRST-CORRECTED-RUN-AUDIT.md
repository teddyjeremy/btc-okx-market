# EXP-0047 — first corrected run audit (2026-12-19)

**Run:** [50464485830](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50464485830)  
**Status:** corrected implementation run succeeded; provisional result only; preregistered study is not yet complete.  
**Discovery:** October 2026 only. November remains sealed.

## 1. Execution and artifact

The corrected run completed every workflow step: dependency installation, Python compilation, tests, source artifact download, causal 5m panel rebuild, EXP-0045C feature download, EXP-0044 first-passage download, analysis and artifact upload.

- Artifact: [17300511774](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50464485830/artifacts/17300511774)
- Rebuilt 5m panel: 8,800 rows.
- Frozen rejection catalogue: 1,111 events; all 1,111 joined to the event-feature table.
- Complete pre-signal context coverage across the selected panel fields: 88.74%.
- Forward-only date folds: five contiguous blocks, training only on earlier dates and excluding the calendar day immediately before each test block.
- 32 comparisons emitted: 2 event families × 2 restoration definitions × 2 horizons (30m/60m) × 4 outcomes.
- Primary model samples after OOF scoring: high-rejection short n=393; low-rejection long n=452. Contributing date clusters: 24.
- Partial hourly OI and positioning were excluded from the primary model, as preregistered.

## 2. Provisional results

Four of 32 comparisons have positive Brier-loss improvement and pass BH q<0.05. All four are **barrier-resolution predictions for high-rejection shorts**:

| Restoration feature | Horizon | Brier-loss improvement | 95% date-bootstrap CI | BH q |
|---|---:|---:|---:|---:|
| Same-price | 30m | +0.004032 | [+0.000910, +0.007774] | 0.027731 |
| Same-price | 60m | +0.002619 | [+0.000465, +0.006102] | 0.027731 |
| Near-touch | 30m | +0.002832 | [+0.000559, +0.005437] | 0.046395 |
| Near-touch | 60m | +0.001383 | [+0.000221, +0.003234] | 0.027731 |

No low-rejection-long barrier-resolution comparison passes BH. No target-first-conditional-on-resolution comparison passes BH in either family. Restoration did not improve the MFE/MAE regression predictions: most nested-model mean absolute error changes were adverse, with no positive result surviving BH.

**Interpretation:** in the high-rejection-short event family, restoration may add a small amount of information about whether price reaches either 2R barrier within 30–60 minutes. It does not show which barrier wins. This is a movement/realisation or path-activity descriptor, not a directional edge, and it is not a trading return.

## 3. Important preregistration gaps — study remains incomplete

The run is a useful corrected implementation result, but it did not satisfy every frozen requirement in the preregistration:

1. **Event geometry was omitted from the model.** The implementation's baseline uses 16 prior-panel fields (volatility, returns, range position, ATR, flow/CVD, spread, depth and book imbalance), but does not include the frozen event-geometry fields specified in the preregistration, such as distance to the prior range reference and event-specific rejection geometry. The results therefore do not yet answer whether restoration adds value beyond the full preregistered baseline.
2. **The 97-pair matched-subset sensitivity was not run.**
3. **Context-block ablations were not run.** The preregistration asks whether restoration is proxying volatility, spread, depth or flow; this run only compares the full context baseline with the nested restoration model.
4. **Missingness reporting is incomplete.** The summary reports overall complete-context coverage (88.74%), but not the full feature × date × family missingness matrix required by the plan.
5. **Deterministic output-hash rerun has not been performed** for this corrected implementation.

The resolution sample now correctly includes target_first, stop_first and neither; target-first conditional includes only target_first and stop_first. The regression test for these populations passed.

## 4. Decision

- Do not promote restoration as an entry direction, target selector or stop/TP rule.
- Do not call the four resolution results an edge or a win-rate improvement.
- Keep restoration as a candidate movement/resolution descriptor for high-rejection shorts only.
- Complete the missing preregistered model terms and robustness checks before closing EXP-0047.
- If the effect survives the complete design, the next gate is a frozen executable bid/ask replay with depth, partial fills, latency, fees/slippage, funding and dynamic structural invalidation/trailing exits.
- October remains discovery only; November remains untouched for later frozen validation.

## 5. Reproducibility and code

- Analysis: `scripts/analyze_exp0047_restoration_incremental_context.py`
- Tests: `tests/test_exp0047_restoration_incremental_context.py`
- Workflow: `.github/workflows/exp0047-restoration-incremental-context.yml`
- Run artifact: `exp0047-restoration-incremental-context-50464485830`

This report records the first corrected implementation run and explicitly preserves the remaining preregistered gates.