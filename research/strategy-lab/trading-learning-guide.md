# Learning alongside the BTC 5-minute strategy research

This guide is for understanding and making decisions from a BTC perpetual-futures chart whether or not a trading bot is ever built. The research should teach transferable judgement, not just produce code or indicator values.

## 1. Start with the market, not an entry signal

Before considering a trade, describe what the 5-minute chart is doing:
- Is price moving directionally, rotating inside a range, or transitioning between the two?
- Are swings making higher highs and higher lows, or lower highs and lower lows?
- Is the current move expanding, slowing, or repeatedly failing to make progress?
- Is price near a prior swing high/low, a range boundary, or the middle of a noisy range?
- Is the market moving smoothly or through abrupt jumps and wide spreads?

A chart label such as “uptrend” is not enough. Record the swing sequence, candle closes, range expansion, pullback depth, and whether the next push makes progress.

## 2. Read a 5-minute candle as a five-minute auction

For each candle, ask:
- Where did the period open and close?
- How large was the full high-to-low range?
- Did the close finish near the high, low, or middle?
- Was the candle body large relative to its range?
- Did the next candle continue the move or erase it?
- Did high activity produce meaningful price progress, or was activity absorbed?

A strong-looking candle is not automatically a good entry. If most of the move has already happened by the close, the remaining reward may be small compared with the stop required.

## 3. Separate activity from progress

A busy market is not necessarily a directional market. Compare traded contracts and aggressive buying/selling with midpoint movement:
- Heavy buying plus upward progress can be consistent with buyers moving the market.
- Heavy buying with little upward progress can indicate opposing liquidity absorbing that demand.
- Heavy selling plus downward progress can be consistent with sellers moving the market.
- Heavy selling with little downward progress can indicate absorption by buyers.

These are interpretations to test, not proof of who is trading or why. The same observation can lead to continuation or reversal depending on what happens next.

## 4. Treat liquidity as a changing condition

Displayed bids and asks are offers to trade, not guaranteed support or resistance. Watch whether depth is added, consumed, replenished or cancelled. A thin opposing book can allow a move to travel farther, but thin liquidity can also make entries and exits more expensive. A large displayed wall can disappear before an order reaches it.

For manual trading, never treat a single order-book snapshot as a promise that price will hold.

## 5. Separate a breakout from a successful trade

A breakout is a market event; a breakout trade is a risk decision. Study:
- Whether the 5-minute candle actually closes beyond the level.
- Whether activity and directional flow support the move.
- Whether price immediately returns inside the prior range.
- Whether a retest holds or fails.
- How far price has already travelled before entry.
- Where the trade idea is objectively invalidated.

A breakout can be real and still be a poor trade if the entry is late or the stop is too wide.

## 6. Define invalidation before entry

Before entering any discretionary trade, write down:
1. What observable condition makes the setup valid?
2. What price or market event proves the idea wrong?
3. Where would the stop go, and why does that location invalidate the setup?
4. How much account equity is at risk if the stop is reached?
5. Is the likely reward large enough after fees, spread and slippage?
6. What would make you exit early?
7. What is the maximum time you are willing to hold the position?

A stop should not be moved farther away merely to avoid accepting a loss. Position size should be calculated from stop distance and capital at risk, not chosen first and rationalised later.

## 7. Understand reward-to-risk and win rate together

A target of 3R means the planned gross reward is three times the planned loss. It does not mean the strategy wins three out of four trades. A high reward-to-risk target can have a low win rate; a high win rate can still lose money if average losses are much larger than average wins.

Evaluate actual average win, average loss, costs, expectancy, drawdown and outcome distribution. Include missed fills and slippage when judging whether a theoretical target was attainable.

## 8. Use higher timeframes as context, not authority

A 15-minute or 1-hour chart can show broader structure around a 5-minute setup. But alignment is not automatically beneficial. Research will compare a 5-minute-only approach with additional context filters. A filter stays only if it improves measured results without eliminating too many good opportunities or creating fragile rules.

## 9. Read multiple timeframes together

Use the 5-minute chart to make the actual setup decision. The other timeframes answer different questions rather than casting equal votes.

- **1-minute:** Break each completed 5-minute candle into its five completed one-minute candles. Did the move build steadily, happen in one burst, or reverse during the final minute? Did taker buying/selling agree with the minute-by-minute price path? Strong activity with little progress can be a warning that the move is being absorbed. The final minute can help refine timing, but it must not make you chase an already-extended five-minute candle.
- **15-minute:** Look at the latest 15-minute candle that has actually closed. Is the broader intraday structure rising, falling or ranging? Is the five-minute setup moving with that structure or directly into it? A 15-minute candle still forming is not confirmed context.
- **1-hour:** Use the latest completed hourly candle to understand the wider regime. A five-minute long can occur inside an hourly downtrend; that does not automatically make it invalid, but it changes the context and may reduce the space available before resistance.
- **Order flow and book:** Use aggressive buying/selling, opposing depth, spread and absorption to understand whether the move has real price progress and whether execution is likely to be costly.

A practical sequence is: describe the 1-hour environment, mark the latest completed 15-minute structure, wait for a valid 5-minute setup, then inspect the 1-minute path to judge whether the entry is timely. This is a reading sequence, not a rule that every timeframe must agree.

For each practice setup, record what each timeframe says separately. If they disagree, describe the disagreement instead of forcing a bullish or bearish label. The research will test whether each additional timeframe improves outcomes. A filter that reduces trade count but does not improve net expectancy, drawdown or stability should not be kept.

**Avoid a common mistake:** do not read the final shape of a 15-minute or hourly candle before it closes. At a five-minute decision point, use only the most recent fully completed higher-timeframe candle. Otherwise, a historical test can accidentally use information a real trader did not yet have.

## 10. Build a decision journal

For every practice or simulated trade, record:
- Screenshot or timestamp and instrument.
- Market condition and relevant swing levels.
- Setup evidence visible at the time.
- Entry, stop, target and position size.
- Expected reward-to-risk after estimated costs.
- What happened during the trade, including maximum favourable/adverse movement.
- Whether the plan was followed.
- What evidence would have changed the decision.

Review losing trades as carefully as winners. Judge the decision using information available at the time, not only by the final outcome.

## 11. What this project will teach from actual evidence

The 5-minute research outputs will show which candle and order-flow conditions were followed by stronger or weaker future movement, how often they failed, and whether patterns persisted later in the month. The research will distinguish what was measured, what interpretation is plausible, what remains unknown, whether a pattern merits candidate-rule testing, and whether it survives realistic costs and later validation.

The October sample is one month of one instrument. It can teach market behaviour and generate candidates, but cannot by itself establish that a manual or automated strategy will remain profitable.

## 12. Independent practice checklist

Before any live discretionary trade, ask:
- Can I explain the market structure without relying on an indicator label?
- Is the setup visible on the 5-minute chart and complete at decision time?
- Am I entering near the beginning of the opportunity or chasing an extended candle?
- What evidence supports the direction, and what evidence contradicts it?
- Where is the trade invalidated?
- Is position size appropriate for the stop distance?
- Have I included fees, spread, slippage and funding?
- Is there enough realistic upside relative to risk?
- What will make me exit if expected behaviour does not occur?
- Am I following a tested plan or reacting emotionally?

This is educational material, not a recommendation to place a trade. The same evidence standards apply whether decisions are made manually or by software.
