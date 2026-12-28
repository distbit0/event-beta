# Nvidia's share price if Jensen Huang leaves

This is the rule behind [a market on Seer](https://app.seer.pm/markets/100/0x1606c2050fd7171ca8cd6aeaa11397bb415e6128), whose question links to [the version of 26 December 2026](https://github.com/distbit0/event-beta/tree/69014c654542851a571ec8bf000c0be5bf8efab2). The market forecasts how much Nvidia's share price changes if Jensen Huang leaves again by 31 December 2027: 100 means no change, and 85 means 15% lower than if he stays.

The answer is how strongly Nvidia's price moves with Polymarket's odds that he leaves. If it falls by 1.5% when the odds rise by 10 points, a full move of 100 points would take 15% off, so the answer is 85. Every move of the odds counts until Polymarket decides the event. If they have moved too little by then to measure much, the answer is a weighted average of what was measured and a guess of 85.

## Prices

Both are averages over whole hours, in UTC.

- **Odds:** Yes in [Polymarket's market on his leaving by 31 December 2027](https://polymarket.com/event/jensen-huang-out-as-nvidia-ceo-again-byptptpt) (market 7287079), averaged over the five-minute prices in its history (`data-api.polymarket.com/v2/prices-history`, `bucketSeconds=300`). An hour that the history misses gets the average price of its trades, weighted by size (`data-api.polymarket.com/v2/trades`), where No at 64 cents counts as Yes at 36. From the hour in which Polymarket closes the market (`closedTime` in its API), the odds are what a Yes share pays, 1 or 0. So Polymarket's rules decide what counts as leaving.
- **Price:** the NVDA perpetual on Hyperliquid (`xyz:NVDA`), averaged over the opens of the four quarter-hour candles that start in the hour. It trades around the clock.

[huang-leaves-nvda.csv](https://github.com/distbit0/event-beta/blob/main/huang-leaves-nvda.csv) keeps both from 30 December 2026, two days before the reading starts, and gets the new hours every day. Polymarket deletes its five-minute prices after about 60 days and Hyperliquid its quarter-hour candles after 52. Until then anyone can check the file, and where it differs from the sources, the sources count. Only an hour filled in from trades stays as it is, even if the history gets it later.

## Answer

1. The reading starts with the hour of 1 January 2027, 00:00 UTC, and ends with the hour in which Polymarket closes its market.
2. For every hour after the first, take the change in the odds from the hour before. Then take two changes over a wider window, from five hours before to two hours after: the change in the price, as a share of the price five hours before, and the change in the odds.
3. Over all hours, add up the hour's change in the odds times the wider change in the price. Separately, add up the hour's change in the odds times the wider change in the odds. The second sum is how much the odds moved.
4. Compare the second sum with p × (1 − p), where p is the median of the odds over the two days before the reading. That is what fair odds add up to on average, measured like this, until he leaves or the date passes. If the second sum is smaller, add what is missing to it, and add -0.15 times what is missing to the first. The answer then is an average of what was measured and the guess of 85, weighted by the share of p × (1 − p) that the odds made and the share that is missing.
5. The answer is 100 plus 100 times the first sum divided by the second, to two decimals, or 0 if that is negative.

`python3 event_beta_answer.py huang-leaves-nvda.json` does all of this. [huang-leaves-nvda.answer.json](https://github.com/distbit0/event-beta/blob/main/huang-leaves-nvda.answer.json) has the answer so far, updated every day.

The window starts early because the odds are slow: part of the price's reaction comes three or four hours before they move.

## Special cases

- **Some hours have no odds.** The change runs from the last hour that has odds, and the wider window starts four hours before that hour. Where a window begins or ends in an hour without odds or a price, the last one before it counts.
- **The event is decided too early.** If Polymarket closes its market before 1 January 2027, the answer is 85.
- **The history ends with a 1 or a 0.** Polymarket adds the result to the history of a decided market. Nobody can trade at exactly 1 or 0, so such prices are left out.
- **Nvidia splits its shares.** Prices from before the split are divided by its ratio.
- **Polymarket stops publishing prices and trades, or never closes its market.** The odds keep their last price until his departure is announced or, if it isn't, until the end of 2027 in New York. In that hour they become 1 or 0, by the rules on Polymarket's page.
- **Hyperliquid stops trading it.** From then on the price is the last sale on Nasdaq by the end of each hour.
- **Someone answers too early.** Until Polymarket closes its market, the right answer on Seer is "answered too soon".

## The guess

If the odds hardly move, there is almost nothing to divide by, and Nvidia's ordinary ups and downs could give any answer. That happens if he stays and the odds slowly fade to 0, or if the news breaks just before the reading starts. So the less the odds move, the more the guess counts. It is an average and not a cutoff because someone could push the odds across a cutoff and flip the payout.

Suppose the odds start at 35% and the price falls by 0.25% for every point they rise, so that 75 is measured:

- **He leaves, and the odds jump to 100%.** That is more than p × (1 − p). The guess doesn't count, and the answer is 75.
- **He stays, and the odds drop to 0 at once.** That is 54% of p × (1 − p), so the answer is 54% of 75 plus 46% of 85, about 80.
- **He stays, and the odds fade to 0 evenly over the year.** That adds up to almost nothing, and the answer is 85.

85 is the average of the two times his position changed, each scaled to a full move in the odds. His exit in November 2026 lowered the price by 11%. His return raised it by 24%, which in reverse is a fall of 19%.

## How exact it is

Nvidia also moves for other reasons. Simulated on the odds of 231 similar markets and Nvidia's real moves, the answer lands about 3 points from the true effect on average, and within 7 nine times out of ten.

The method is the event beta from [Actually Impact Futures](https://distbit.xyz/actually-impact-futures/).
