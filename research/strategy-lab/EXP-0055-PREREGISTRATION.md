# EXP-0055 — UTC-hour liquidity supply and aggressive-flow impact

**Status:** feasibility audit only; no outcome analysis authorised yet.  
**Instrument:** OKX BTC-USDT-SWAP perpetual.  
**Discovery:** October 2026 only. Oct 21–31 is previously inspected diagnostic data, not pristine OOS. November remains sealed.  
**Input:** existing EXP-0020 artifact 16876401106; no raw archive rebuild.

## Research question

Does the UTC hour materially change the relationship between aggressive trade flow and the liquidity available to absorb it? In particular, do spread and displayed top-10 depth vary by hour, and does comparable aggressive flow have different subsequent price impact under different liquidity conditions?

This is a market-structure/session study, not an institution-identification study. UTC-hour buckets are not asserted to represent a specific exchange session or participant group.

## Feasibility gate (current pass)

The first pass is restricted to timestamps, repeated-day support, gaps and non-null coverage for signed flow, total flow, spread, bid/ask top-10 depth, realised volatility, prior return and ATR. It must not inspect forward returns, rank hours by profitability, or choose hour buckets from outcomes.

Only if all 24 UTC hours have repeated-day support and core flow/book fields are sufficiently complete may a separate outcome study be preregistered. That later study must freeze its estimands, lag structure, cost proxy, day-cluster uncertainty and multiplicity family before forward outcomes are inspected.

## Interpretation limits

- Top-10 displayed depth is not total liquidity, hidden liquidity or order ownership.
- Signed flow is an aggregate aggressor proxy, not participant identity or intent.
- A lower spread or higher depth does not by itself prove better executable fills.
- Hourly patterns may reflect volatility, trend, calendar effects or changing activity; they do not identify institutions.
- Missing intervals remain missing; the final eight hours of Oct 31 lack trade coverage.
- October 21–31 was previously inspected and is not independent validation.
