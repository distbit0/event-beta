# Nvidia's share price if Jensen Huang leaves

This is the rule behind a market on [Seer](https://app.seer.pm). The market forecasts how much Nvidia's share price changes if Jensen Huang leaves again by 31 December 2027: 100 means no change, and 85 means 15% lower than if he stays.

The answer starts from a guess, 85. Each move in Polymarket's odds that he leaves then corrects it, by how much more or less Nvidia's price moved with the odds than the guess predicts. If the odds are fair, the answer is right on average whatever the guess. A single answer can miss: if he leaves and the price falls by less than the guess predicts, it can end above 100.

## Prices

Both are averages over whole hours, in UTC.

- **Odds:** Yes in [Polymarket's market on his leaving by 31 December 2027](https://polymarket.com/event/jensen-huang-out-as-nvidia-ceo-again-byptptpt) (market 7287079), averaged over the five-minute prices in its history (`data-api.polymarket.com/v2/prices-history`, `bucketSeconds=300`). From the hour in which Polymarket closes the market (`closedTime` in its API), the odds are what a Yes share pays, 1 or 0. So Polymarket's rules decide what counts as leaving.
- **Price:** the NVDA perpetual on Hyperliquid (`xyz:NVDA`), averaged over the opens of the four quarter-hour candles that start in the hour. It trades around the clock.

[huang-leaves-nvda.csv](https://github.com/distbit0/event-beta/blob/main/huang-leaves-nvda.csv) keeps both from 30 December 2026, two days before the reading starts, and gets the new hours every day. Polymarket deletes its five-minute prices after about 60 days and Hyperliquid its quarter-hour candles after 52. Until then anyone can check the file, and where it differs from the sources, the sources count.

## Answer

1. The reading starts with the hour of 1 January 2027, 00:00 UTC, and ends with the hour in which Polymarket closes its market.
2. For every hour after the first, take the change in the odds from the hour before. Then take two changes over a wider window, from three hours before to two hours after: the change in the price, as a share of the price in the first hour of the reading, and the change in the odds.
3. The guess predicts that the price changes by -0.15 times the wider change in the odds. The miss is how much the price changed minus that.
4. Over all hours, add up the hour's change in the odds times the miss.
5. Divide by p × (1 − p), where p is the median of the odds over the two days before the reading. That is how much the odds are expected to move until he leaves or the date passes, in squared changes.
6. The answer is 85 plus 100 times the result, to two decimals, or 0 if that is negative.

`python3 event_beta_answer.py huang-leaves-nvda.json` does all of this. [huang-leaves-nvda.answer.json](https://github.com/distbit0/event-beta/blob/main/huang-leaves-nvda.answer.json) has the answer so far, updated every day.

## Special cases

- **Some hours have no odds.** The change runs from the last hour that has odds, and the wider window starts two hours before that hour. Where a window begins or ends in an hour without odds or a price, the last one before it counts.
- **The event is decided too early.** If Polymarket closes its market before 1 January 2027, the answer is 85.
- **Nvidia splits its shares.** Prices from before the split are divided by its ratio.
- **Polymarket stops publishing prices, or never closes its market.** The odds keep their last price until his departure is announced or, if it isn't, until the end of 2027 in New York. In that hour they become 1 or 0, by the rules on Polymarket's page.
- **Hyperliquid stops trading it.** From then on the price is the last sale on Nasdaq by the end of each hour.
- **Someone answers too early.** Until Polymarket closes its market, the right answer on Seer is "answered too soon".

## The guess

It only steadies the answer. Suppose the result comes all at once, from odds of 35%, and the true fall is 15%. With a guess of 100 the answer would be 72 if he leaves and 92 if he doesn't. With 85 it is 85 both times. If the guess is 5 points off, the answer ends about 9 points away from it if he leaves and 3 if he doesn't, and is still right on average.

85 is about the average of three estimates. His exit in November 2026 lowered the price by 10%, scaled to a full move in the odds. His return raised it by 20%, which in reverse is a fall of 17%. From then until 22 December the price fell by 16% per full move in the odds, with a 90% range from 3 to 28%.

The method is the event beta from [Actually Impact Futures](https://distbit.xyz/actually-impact-futures/).
