# EXP-0030A — Causal reference-event catalogue and footprint research

## Purpose
Test whether observable participant behaviour changes around widely watched technical reference levels. Indicators are research landmarks used to infer what other traders may be watching, not proposed as the user's own entry indicators.

## Frozen references
EMA20/50/200; MACD(12,26,9) zero and signal/histogram crosses; RSI14 30/50/70; Stochastic(14,3,3) 20/50/80; Bollinger(20,2); ATR14; UTC-session VWAP where valid; causal 1h/4h/24h POC/VAH/VAL; previous completed UTC-day high/low; confirmed 3-left/3-right swing pivots.

## Event families
Price-level touch, close-through, failed break/re-entry, repeat test (prior 12 contiguous completed 5m bars), indicator threshold/line cross. 5m is primary; 1m and 1s can refine sequencing only where timestamps overlap.

## Footprint analysis required next
At each event, compare source-0 normal trades and source-1 RPI separately: aggressive signed flow/CVD, effort versus price progress, spread, top-1/5/10 depth, imbalance, microprice, depletion/replenishment and price-level migration. Match controls on UTC date/time bucket, pre-event volatility, spread, depth, prior return/range and distance; do not match on event-defining flow. Use daily-block bootstrap and separate long/short. No claims of participant identity or intent.

## Causal rules
Completed bars only. Pivot becomes available after all three right-side bars close. Previous-day levels only when the prior UTC day has 288 completed 5m bars. Profiles use EXP-0023B [t-W,t) completed trades. Rolling features restart across gaps. Forward outcomes cannot construct events or controls. Normal and RPI remain separate.

## Decision gate
Synthetic tests, schema checks, small sample, then full catalogue. No promotion without matched controls, realistic costs, daily-block uncertainty and independent future-date validation. October 21–31 is previously inspected, not pristine holdout.
