"""Compute the answer to an impact market that needs no conditional market, only an event's odds and an asset's price.

    python3 event_beta_answer.py huang-leaves-nvda.json

The market's rule page states the rule. In short: the answer is how much the asset moved per movement of the odds. Each
move of the odds is compared with the asset's move over a window that starts a few hours earlier and ends a few hours
later, because the two don't react at the same time. If the odds moved less than fair odds do on average, there is
little to measure, and the answer is a weighted average of that and a guess that was fixed before the reading started.

Polymarket and Hyperliquid forget their prices after about 60 and 52 days. Every run therefore adds the hours since the
last one to huang-leaves-nvda.csv, so run it at least once a month until the event is decided. It prints the answer so
far and whether that is final.
"""

import csv
import json
import sys
import time
from datetime import datetime
from itertools import accumulate, pairwise
from pathlib import Path
from statistics import median

from prices import HOUR, hyperliquid_hours, parse_time, polymarket_hours, polymarket_market
from reality import for_reality

HOURS_BEFORE = 48  # recorded before the reading starts
ODDS, PRICE = 0, 1  # columns of the record

Record = dict[int, list[float | None]]  # hour -> [odds, price], None where the source has no price


# ---- the rule ----


def filled(prices: list[float | None]) -> list[float]:
    """An hour without a price has the last one before it. Hours before the first price have that one."""
    first = next(price for price in prices if price is not None)
    return list(accumulate(prices, lambda last, now: last if now is None else now, initial=first))[1:]


def compared_moves(
    odds: list[float | None], asset: list[float | None], start: int, window: tuple[int, int]
) -> list[tuple[int, float, float]]:
    """For every hour after `start`: the hour, the odds' move times the asset's, and the odds' move times their own.

    `window` is how many hours before the odds' move the second factor starts, and how many after it that ends. The
    asset's move is a share of its price at the start of that window. If the hours before have no odds, the move runs
    from the last hour that has some. Both lists are hourly, and `asset` runs `window[1]` hours longer than `odds`.
    """
    hours_before, hours_after = window
    latest, asset = filled(odds + [None] * hours_after), filled(asset)
    known = [hour for hour, price in enumerate(odds) if price is not None]
    moves = []
    for previous, hour in pairwise(known):
        if hour > start:
            before, after = previous - hours_before, hour + hours_after
            change = odds[hour] - odds[previous]
            moves.append((hour, change * (asset[after] / asset[before] - 1), change * (latest[after] - latest[before])))
    return moves


def measured_answer(
    odds: list[float | None], asset: list[float | None], start: int, window: tuple[int, int], guess: float
) -> float:
    """The asset's price if the event happens, in percent of its price if it doesn't.

    On their way to 0 or 1, fair odds make p (1 - p) of squared movement on average. If these made that much, as real ones
    mostly do, the answer is what was measured. If they made 40% of it, it is 40% what was measured and 60% the guess.
    """
    odds_before = median(price for price in odds[:start] if price is not None)
    moves = compared_moves(odds, asset, start, window)
    movement = sum(with_odds for _, _, with_odds in moves)
    asset_movement = sum(with_asset for _, with_asset, _ in moves)
    missing = max(0.0, odds_before * (1 - odds_before) - movement)
    return 100 + 100 * (asset_movement + missing * (guess / 100 - 1)) / (movement + missing)


def answer_so_far(record: Record, closed: int | None, market: dict) -> tuple[float, bool]:
    """The answer from every hour whose window has ended, and whether that is final. `closed` is the hour in which
    Polymarket closed the event's market, if it has."""
    window, guess = market["window_hours"], market["guess"]
    _, hours_after = window
    if closed is not None and closed < parse_time(market["reading_starts"]):
        return guess, True
    hours = sorted(record)
    counted = len(hours) - hours_after
    if counted <= HOURS_BEFORE:
        return guess, False
    odds, asset = ([record[hour][column] for hour in hours] for column in (ODDS, PRICE))
    answer = measured_answer(odds[:counted], asset, HOURS_BEFORE, window, guess)
    return max(0.0, answer), closed is not None and hours[-1] == closed + hours_after * HOUR


# ---- the record ----


def read_record(path: Path) -> Record:
    if not path.exists():
        return {}
    with path.open(newline="") as file:
        rows = list(csv.reader(file))[1:]
    return {parse_time(hour): [float(value) if value else None for value in values] for hour, *values in rows}


def write_record(path: Path, record: Record) -> None:
    with path.open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("hour", "odds", "price"))
        for hour, prices in sorted(record.items()):
            writer.writerow((time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(hour)), *prices))


def bring_up_to_date(record: Record, market: dict) -> int | None:
    """Fill in every whole hour from `HOURS_BEFORE` the reading until now, or until the last window ends. Hours a source
    had no price for are asked for again. The odds in the hour in which Polymarket closed the market are the result.
    Returns that hour, or None if the market is open."""
    event = polymarket_market(market["yes_probability"]["polymarket"])
    closed = int(datetime.fromisoformat(event["closedTime"]).timestamp()) // HOUR * HOUR if event["closed"] else None
    end = int(time.time()) // HOUR * HOUR
    if closed is not None:
        _, hours_after = market["window_hours"]
        end = min(end, closed + (1 + hours_after) * HOUR)
    hours = range(parse_time(market["reading_starts"]) - HOURS_BEFORE * HOUR, end, HOUR)
    for hour in hours:
        record.setdefault(hour, [None, None])
    if closed in record:
        record[closed][ODDS] = float(json.loads(event["outcomePrices"])[0])
    open_hours = [hour for hour in hours if closed is None or hour < closed]
    for column, read, source, wanted in (
        (ODDS, polymarket_hours, market["yes_probability"]["polymarket"], open_hours),
        (PRICE, hyperliquid_hours, market["asset"]["hyperliquid"], hours),
    ):
        missing = [hour for hour in wanted if record[hour][column] is None]
        for hour, price in zip(missing, read(source, missing) if missing else ()):
            record[hour][column] = price
    return closed


if __name__ == "__main__":
    market_path = Path(sys.argv[1])
    market, record_path = json.loads(market_path.read_text()), market_path.with_suffix(".csv")
    record = read_record(record_path)
    closed = bring_up_to_date(record, market)
    write_record(record_path, record)
    answer, final = answer_so_far(record, closed, market)
    print(json.dumps({"final": final} | for_reality(answer), indent=1))
