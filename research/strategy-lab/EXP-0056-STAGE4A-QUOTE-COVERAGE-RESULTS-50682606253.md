# EXP-0056 Stage 4A — quote-window coverage audit

**Status:** passed source-coverage gate; no forward outcome labels or event/control comparisons were calculated.
**Instrument:** OKX BTC-USDT-SWAP perpetual.
**Period:** October 1–31, 2026 UTC.
**Workflow:** [50682606253](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50682606253)
**Artifact:** [17393206021](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50682606253/artifacts/17393206021)
**Code commit:** `99e0151f49a880b9b3fab2ab0918953ce2b17760`

## Frozen sample and coverage result

The corrected Stage 4A audit re-built the canonical Stage 3 episode catalogue and selected non-overlapping primary-band episode starts chronologically. It retained **689 episodes across all 31 dates**. Each candidate's one-hour quote path was evaluated from the event start through event start + 3,600 seconds inclusive.

- **684 / 689 complete windows (99.274%)**.
- **5 / 689 incomplete windows (0.726%)**, excluded from any outcome analysis.
- Valid quotes require bid1 > 0 and ask1 > bid1; latest exchange-time row per UTC second is retained.
- A window is complete only when both endpoints are observed and no gap exceeds two seconds. No interpolation is used.
- 683 complete windows had a maximum observed gap of one second; one had a two-second gap.
- All 31 dates remain represented after coverage filtering.

### Side-band coverage

| Side-band | Selected | Complete |
|---|---:|---:|
| Bid 0–1 bp | 275 | 272 |
| Ask 0–1 bp | 245 | 244 |
| Bid 1–2 bp | 70 | 70 |
| Ask 1–2 bp | 99 | 98 |
| **Total** | **689** | **684** |

The five incomplete events had maximum gaps of 6, 8, 3, 21 and 8 seconds respectively. They are retained in the audit CSV but must not enter outcome paths or matched samples.

## Gate decision

**Source coverage passes.** The 684 eligible event windows are sufficient to proceed to the frozen touch/lifecycle and strict matched-control implementation. This count is still an upper bound: invalid initial-side geometry, no touch, not-visible-before-touch states, missing causal covariates, control caliper failure and global event/control non-overlap may reduce the inferential sample.

This report does **not** contain rejection, traversal, neither, MFE/MAE, or matched-control results. No forward price outcomes were inspected in Stage 4A. The final eight hours of October have known incomplete source coverage and remain excluded where the strict full-window rule fails.

## Reproducibility outputs

Artifact contents:
- `exp0056-stage4-coverage/selected_nonoverlap_events.csv`
- `exp0056-stage4-coverage/event_window_coverage.csv`
- `exp0056-stage4-coverage/metadata.json`
- canonical Stage 3 event catalogue and episode outputs.

## Interpretation limits

A valid midpoint path does not establish that the displayed level remained executable or that a trader could fill there. A level disappearing from the visible 50-level book is labelled not visible, not cancelled or executed. Quantity changes cannot identify owners, executions, cancellations, replenishment or intent. All price-path outcomes remain midpoint descriptions until a separate quote-side execution study.
