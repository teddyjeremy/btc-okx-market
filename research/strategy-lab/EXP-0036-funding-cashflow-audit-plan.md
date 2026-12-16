# EXP-0036 — Exact funding cashflow audit for EXP-0035 trades

## Research question
How much do actual OKX funding settlements change the net outcomes of the corrected EXP-0035 exact-quote trades, and do any apparent candidate configurations depend on funding receipts rather than price execution?

## Frozen input and scope
- Use only corrected EXP-0035 run 49833610447 artifact 17017895157; do not use superseded run 49833482762.
- Use the October 2026 OKX BTC-USDT-SWAP raw funding archive from the user's Hugging Face dataset, not forward-filled panel funding values.
- Keep the exact entry and exit timestamps, trade direction, and bid/ask fill prices from the corrected ledger.
- Preserve the existing development (Oct1–20) and previously inspected later diagnostic (Oct21–31) split. The latter is not a pristine holdout.

## Funding cashflow convention
For each settlement timestamp strictly after entry and at or before exit:
- Long cashflow in bps of constant notional = -funding_rate × 10,000.
- Short cashflow in bps of constant notional = +funding_rate × 10,000.
- Positive funding therefore charges longs and credits shorts; negative funding reverses the sign.
- Rates are treated as decimal fractions and validated to remain within ±1%.
- Net trade result = observed bid/ask gross return - 2 × fee per side - extra round-trip slippage + funding cashflow.
- A settlement at the exact entry second is excluded; a settlement at the exit second is included. This boundary is explicit and auditable.

## Outputs
- Trade ledger augmented with settlement count, settlement timestamps, rates and cashflow bps.
- Configuration summaries across fee/slippage sensitivity, including mean/median, win rate, PF, lower decile, and daily UTC cluster bootstrap interval.
- Funding archive schema/coverage audit and payment-sign checks.

## Interpretation rules
- This is a cost audit, not a new signal search. Do not optimize parameters from it.
- A funding receipt cannot rescue a configuration unless the price-only execution result is independently viable and robust.
- A negative funding-adjusted result does not identify who paid or received funding beyond the long/short side of the simulated position.
- No candidate promotion based on October alone.

## Limitations
- Constant-notional approximation; no scaling or partial closes.
- Existing replay does not model queue priority, latency, market impact, or partial fills.
- No account-specific actual fee tier; fees and extra slippage remain sensitivities.
- October 21–31 was previously inspected.
