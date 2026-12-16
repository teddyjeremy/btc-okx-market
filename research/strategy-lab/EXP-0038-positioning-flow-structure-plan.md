# EXP-0038 — Lagged positioning × 5m flow, opposing depth and structural acceptance

## Question
When hourly public positioning changes are known with a conservative one-hour publication lag, do they alter the interpretation of 5-minute aggressive buyer/seller flow, price progress, visible opposing-depth response and bar-close acceptance?

## Predeclared method
- Reuse the EXP-0014 full-market panel. No new data source and no invented intrahour OI.
- Keep the 5m bar as the decision unit. Use past-only 24h rolling flow/progress quantiles within contiguous data segments.
- Treat hourly OI and all-account/top-account/top-position ratios as context only, already joined by EXP-0014 with a one-hour lag.
- Event classes combine aggressor direction, high/extreme absolute flow, weak/opposed versus strong aligned price progress, opposing 10-level depth replenishment proxy, and close location.
- Close location is a coarse structural-acceptance proxy, not a specific profile-level test.
- Match up to three non-event controls on the same UTC date and half-hour, at least 10 minutes away, using only prior-bar volatility, spread, returns, ATR, depth and EMA distance.
- Report 15/30/60/180m spread-crossed +2bps stress outcomes; daily UTC cluster bootstrap and BH correction; separate development and previously inspected later period.
- Export every matched event/control row, summary, non-overlap sample and coverage metadata.

## Coverage and caveats
Hourly OI and positioning feeds begin partway through October. Missing values stay missing. October 21–31 was already inspected and is not a pristine holdout. Aggregate ratios cannot identify specific traders or net exposure. Visible depth changes cannot distinguish cancellations from executions. Outcomes are forward panel estimates, not queue-aware fills; no exact funding cashflows, account fee tier, latency, market impact or partial-fill model.

## Decision rule
Descriptive interaction only. No strategy promotion from a subgroup or p-value. A candidate must show directionally consistent development and later-period evidence, adequate independent dates/events, corrected inference, and then survive exact quote-side dynamic-stop/target replay and a genuinely unseen period.
