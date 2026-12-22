# EXP-0056 Stage 4E — corrected paired inference results

**Run:** [50900801501](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50900801501)  
**Commit:** `dd0dc44a4ffa0c7ac118fed6089ee644cb452fda`  
**Artifact:** [17481516023](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50900801501/artifacts/17481516023)  
**Frozen source:** Stage 4D artifact from run [50853157193](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50853157193)

## Result in brief

The corrected inference completed successfully: 250 matched pairs / 500 event-control windows, 20,000 date-cluster bootstrap replicates, seed 5604. Benjamini–Hochberg correction was applied across all 56 declared tests separately for development (October 1–20), diagnostic (October 21–31), and all October.

| Period | BH q < 0.05 | Interpretation |
|---|---:|---|
| Development | 7 / 56 | Ask-side discovery pattern; not validated |
| Diagnostic | 0 / 56 | No multiplicity-adjusted replication |
| All October | 10 / 56 | Combined descriptive result; not independent validation |

## Main findings

Development discoveries are confined to ask-side bands. In ask 1–2bp, event windows had greater paired midpoint start return at 5m (+8.09bp, q=.0126) and 30m (+19.73bp, q=.0126), greater touch return at 5m (+6.78bp, q=.0196), and greater post-touch MFE (+21.83bp, q=.0196) than matched controls. In ask 0–1bp, first-passage traversal was +19.64 percentage points (87.50% vs 67.86%; 56 pairs across 19 dates; 95% interval +7.84 to +32.08pp; q=.0208), and 15m start return was +5.75bp (q=.0208). These tests reuse the same event paths and are correlated.

Diagnostic ask 0–1bp traversal remained directionally positive (+18.18pp; 33 pairs across 11 dates; 93.94% vs 75.76%), but q=.2406. Conditional traversal when both paths resolved was +16.67pp (30 pairs, 11 dates; q=.1267). No diagnostic test survived BH. The development result therefore does not meet a replication gate.

All October ask 0–1bp traversal was +19.10pp (89 pairs, 30 dates; 89.89% vs 70.79%; 95% interval +9.57 to +28.41pp; q=.0056), with rejection -12.36pp (q=.0456). Ask 1–2bp had positive paired midpoint path differences: 30m start return +16.06bp (33 pairs, 18 dates; q=.0252), post-touch MFE +21.27bp (q=.0056), and other short-horizon path outcomes. Ask 1–2bp support is sparse, especially in diagnostic (8 pairs / 6 dates). All-October pools discovery and diagnostic dates and is descriptive, not independent validation.

## Statistical correction and run QA

The earlier p-value implementation incorrectly tested the sign of null-centred bootstrap deviations. Commit `dd0dc44` corrected the two-sided tail test to compare the absolute null-centred bootstrap deviation with the absolute observed effect, with the plus-one correction. This run checked out that exact commit, downloaded the frozen Stage 4D archive, verified the archive SHA-256, compiled the script, completed inference and uploaded its output. Earlier Stage 4E inference runs are superseded.

## Decision

**No strategy or trading edge is promoted.** The evidence suggests a possible ask-side displayed-liquidity traversal/continuation association in the discovery dates, but no diagnostic metric survives BH. Midpoint paths are not fills or net P&L. The study does not model queue position, fill probability, latency, partial fills or full transaction costs. A level becoming absent from the 50-level snapshot is not proof of cancellation or execution. Public aggregated L2 does not identify the owner, institution, intent, spoofing, stop orders or liquidation triggers.

Do not retune this event family on October 21–31. A next test requires a genuinely untouched period and a frozen quote-side execution replay; otherwise close this as a non-promoted discovery. November remains sealed for the current October research programme.
