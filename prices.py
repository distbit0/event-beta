"""Hourly average prices from Polymarket and Hyperliquid.

Both publish prices at fixed instants. Polymarket keeps its five-minute prices for about 60 days and Hyperliquid its
quarter-hour candles for 52, so a longer reading has to be saved as it goes. Polymarket also lists every trade of the
last three years.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from statistics import fmean as mean

HOUR = 3600
DAY = 24 * HOUR
POLYMARKET_HISTORY = "https://data-api.polymarket.com/v2/prices-history"
POLYMARKET_TRADES = "https://data-api.polymarket.com/v2/trades"
POLYMARKET_MARKETS = "https://gamma-api.polymarket.com/markets"
HYPERLIQUID = "https://api.hyperliquid.xyz/info"


def parse_time(text: str) -> int:
    moment = int(datetime.fromisoformat(text).timestamp())
    assert moment % HOUR == 0, f"{text} is not a whole hour"
    return moment


def request_json(url: str, body: dict | None = None):
    """GET, or POST if there is a body, retrying while the server is busy."""
    data = json.dumps(body).encode() if body else None
    headers = {"content-type": "application/json", "user-agent": "impact-answer"}
    for attempt in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=40) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as exception:
            if exception.code != 429 and exception.code < 500:
                raise
            error = exception
        except OSError as exception:
            error = exception
        time.sleep(1 + attempt)
    raise RuntimeError(f"{url} failed: {error}")


def polymarket_market(market_id: int) -> dict:
    return request_json(f"{POLYMARKET_MARKETS}/{market_id}")


def traded_hours(condition: str, yes_token: str, since: int) -> dict[int, float]:
    """The average price of Yes, weighted by size, in every hour since `since` in which the market traded."""
    paid, shares, cursor, oldest = defaultdict(float), defaultdict(float), None, since
    while oldest >= since:  # newest first
        query = {"condition": condition, "limit": 500} | ({"cursor": cursor} if cursor else {})
        reply = request_json(f"{POLYMARKET_TRADES}?{urllib.parse.urlencode(query)}")
        for trade in reply["data"]:
            oldest = trade["timestamp"]
            hour = oldest // HOUR * HOUR
            paid[hour] += trade["size"] * (trade["price"] if trade["token_id"] == yes_token else 1 - trade["price"])
            shares[hour] += trade["size"]
        cursor = reply["pagination"]["next_cursor"]
        if cursor is None:
            break
    return {hour: paid[hour] / shares[hour] for hour in shares if hour >= since}


def polymarket_hours(market_id: int, hours: Sequence[int]) -> list[float | None]:
    """The odds in each hour: the average of the five-minute prices of the market's Yes. An hour that this history
    misses gets the average price of its trades, or None if there were none.

    The history often misses hours: 105 of the 780 up to 26 December 2026 for the market on Huang leaving by the end of
    2027, the last 76 of them in a row. Once a market is decided, the last point of every reply is its final 1 or 0,
    whatever period was asked for. No trade can happen at those prices, so they don't count.
    """
    market = polymarket_market(market_id)
    yes_token = json.loads(market["clobTokenIds"])[0]
    prices = {}
    for start in range(min(hours), max(hours) + HOUR, 14 * DAY):  # one request covers at most 15 days
        end = min(start + 14 * DAY, max(hours) + HOUR)
        query = {"token_id": yes_token, "start": start, "end": end, "bucketSeconds": 300}
        for row in request_json(f"{POLYMARKET_HISTORY}?{urllib.parse.urlencode(query)}")["data"]:
            if 0 < float(row["price"]) < 1:
                prices[row["timestamp"]] = float(row["price"])
    in_each_hour = {hour: [prices[t] for t in range(hour, hour + HOUR, 300) if t in prices] for hour in hours}
    missed = [hour for hour in hours if not in_each_hour[hour]]
    traded = traded_hours(market["conditionId"], yes_token, min(missed)) if missed else {}
    return [mean(found) if found else traded.get(hour) for hour, found in in_each_hour.items()]


def hyperliquid_hours(coin: str, hours: Sequence[int]) -> list[float | None]:
    """Average of a perpetual's price at the four quarters of each hour, the opens of its quarter-hour candles, or None
    if the hour has none."""
    window = {"coin": coin, "interval": "15m", "startTime": min(hours) * 1000, "endTime": (max(hours) + HOUR) * 1000}
    candles = request_json(HYPERLIQUID, {"type": "candleSnapshot", "req": window})
    opens = {candle["t"] // 1000: float(candle["o"]) for candle in candles}
    in_each_hour = [[opens[quarter] for quarter in range(hour, hour + HOUR, 900) if quarter in opens] for hour in hours]
    return [mean(found) if found else None for found in in_each_hour]
