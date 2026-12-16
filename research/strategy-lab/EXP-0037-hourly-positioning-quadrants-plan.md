# EXP-0037 — Hourly positioning and price/OI quadrant behaviour map

## Research question
What observable market behaviour follows when BTC's prior-hour price direction, hourly open-interest change, all-account long/short ratio, top-trader account ratio and top-trader position ratio agree or diverge?

## Purpose
Build a descriptive map of aggregate positioning states and their subsequent 5m-market response. This is a participant-behaviour investigation, not an entry rule, causal claim or strategy promotion.

## Frozen sample design
- Input: EXP-0014 full 5m market-time panel artifact `exp0014-full-market-time-panel-49522104151`.
- Instrument: OKX BTC-USDT-SWAP; October 2026; UTC.
- One observation per UTC hour: first completed 5m panel row in each hour. This prevents repeating a single hourly OI/ratio observation six or twelve times in the same hour.
- Prior-hour price context: `5m_ret_12_bars_bps` at the sampled bar.
- OI context: `oi_1h_oi_contracts_pct_change_1`; missing observations remain missing.
- Positioning: all-account long/short account ratio, top-trader account ratio and top-trader position ratio. Keep all three distinct; do not interpret any as net exposure or direct retail/institution identity.
- Quadrants: price up/down/flat × OI up/down/flat.
- Divergence: log(top-account ratio) minus log(all-account ratio); log(top-position ratio) minus log(top-account ratio). These are relative long-tilt comparisons, not absolute positions.
- Outcomes: panel's long/short executable-side forward outcomes with +2bps stress at 15/30/60/180m.
- Split: Oct1–20 development; Oct21–31 previously inspected diagnostic segment.

## Statistical reporting
- Report sample counts, active UTC dates, mean, median, win rate, p10 and daily-cluster bootstrap interval.
- No significance claims where fewer than eight active dates.
- Do not treat adjacent hourly forward outcomes as independent trades; label as overlapping horizon observations.
- No parameter optimization, subgroup cherry-picking or promotion.

## Required audits
- Exactly one row per UTC hour.
- Show first/last valid timestamp and missingness for each positioning series.
- Confirm OI and positioning coverage start from observed panel values; do not backfill or zero-fill.
- Fail if required source/outcome columns are missing.

## Interpretation
Price up + OI up is consistent with net new exposure, but does not reveal whether longs or shorts initiated it. Price down + OI down is consistent with position closures, but does not prove liquidations. Divergence between account and top-trader ratios can reflect cohort differences, but not institutional identity. Consider hedging, arbitrage and offsetting positions as alternative explanations.

## Next step
Use robust descriptive patterns only to design a separately preregistered matched event study. Require fresh unseen data and exact quote replay before considering any strategy.


Implementation note: workflow is triggered by changes to this preregistered plan or its analysis script; no thresholds are tuned from results.
