# EXP-0029A — Quiet high-effort / low-impact episodes with matched controls

## Question
When aggressive participants trade unusually large quantities but price makes unusually little progress, does the market subsequently behave differently from comparable non-event conditions? Test aggressive selling (possible bid-side absorption; candidate long response) and aggressive buying (possible offer-side absorption; candidate short response) separately.

This is a market-footprint study, not an indicator-based strategy. These observable patterns may be consistent with large passive interest, inventory transfer, hedging or liquidity provision; they cannot identify institutions or prove accumulation/distribution.

## Predeclared event definitions
Use completed one-minute observations aggregated from one-second book data and exact source-separated minute trade aggregates:
- Candidate long: trailing-six-hour q90 normal-source aggressive sell effort over five completed minutes; trailing-six-hour q25 downside price progress per 1,000 native units; average bid depth does not decline over the same five-minute window.
- Candidate short: mirrored aggressive buy effort, low upside progress and non-decreasing average ask depth.
- Thresholds use prior observations only, require at least 180 prior minutes, and the five-minute window must be contiguous and valid.
- Merge same-direction events within five minutes, retaining the first.

## Matched controls
For each event, select up to three non-event minutes from the same UTC date and 30-minute time-of-day bucket. Match on realised volatility, spread, average top-10 depth, previous five-minute return and previous five-minute range. Exclude controls within four minutes of any event. Report match distances and unmatched events.

Matching cannot establish causality or remove unobserved confounding. Do not match on event-defining flow or impact variables.

## Outcomes
From the next completed minute, measure directional midpoint outcomes at 5, 15, 30, 60 and 180 minutes. Show event and matched-control outcomes separately, then paired event-minus-control differences. Spread crossing plus 2bps is a stress diagnostic, not a complete execution model. These are overlapping horizon diagnostics, not a non-overlapping trade replay.

## Limits
- Normal public flow defines events; RPI remains separate. Quantities remain native OKX units.
- OI and positioning are hourly/daily in the October archive; they cannot establish minute-level position building and are not used for that claim.
- Displayed depth cannot reveal hidden orders, identity or private intent.
- October 21–31 has already been inspected and is not a pristine holdout. New dates are required.
- No exact historical liquidation or participant identity feed is available.

## Decision
No strategy promotion from this study. If event-minus-control results are weak, unstable or erased by costs, record a negative result and stop tuning this October definition. If promising, freeze it and validate on genuinely new dates before full one-second execution replay and dynamic exits.
