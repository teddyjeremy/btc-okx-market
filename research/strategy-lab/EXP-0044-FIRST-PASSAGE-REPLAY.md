# EXP-0044 — October candidate first-passage replay

**Status:** implementation committed; run pending.  
**Input:** same causal candidate universe as EXP-0043.  
**Purpose:** replace the misleading question “did price ever reach 2R?” with the sequential question “did the target occur before the stop?”

For each EXP-0043 event, the replay measures first passage to target thresholds 1R, 2R and 3R against stop thresholds 1R, 1.5R and 2R, over 15m, 30m, 60m, 120m and 180m horizons. It records target-first, stop-first, neither and same-second ambiguous outcomes. Same-second ties are not assigned a favourable order because one-second midpoint samples cannot resolve intrasecond sequencing.

Outputs include event-level outcomes, family-level summary and daily counts. Daily counts preserve the correct unit for later date-clustered uncertainty estimates.

**Limitations:** this is still midpoint threshold replay, not executable trading. It does not yet include bid/ask entry/exit, fees, slippage, impact, queue, partial fills or funding. The structural stop remains the EXP-0043 opposite 12-bar boundary. Tiny stop distances, especially for rejection events, must be tested against actual spread and costs before any setup can be promoted.

Next phase adds executable book-side fills and matched controls. November remains reserved for frozen validation.
