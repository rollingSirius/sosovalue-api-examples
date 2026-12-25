"""Feed one AAPL daily sample into two Python engines without placing orders."""

import math
from datetime import date

# Fictional, newest first, with one unfinalized session.
DEMO = {"candles": [
    {"trade_date": "2025-05-09", "open": "105", "high": "107", "low": "104", "close": "106", "volume": "820", "provisional": True},
    {"trade_date": "2025-05-08", "open": "104", "high": "106", "low": "102", "close": "105", "volume": "980"},
    {"trade_date": "2025-05-07", "open": "102", "high": "105", "low": "101", "close": "104", "volume": "1050"},
    {"trade_date": "2025-05-06", "open": "100", "high": "103", "low": "99", "close": "102", "volume": "1270"},
    {"trade_date": "2025-05-05", "open": "99", "high": "101", "low": "98", "close": "100", "volume": "960"},
]}


def daily_rows(data):
    """Accept the data object from one daily candles response for one instrument."""
    seen = set()
    rows = []
    for bar in data["candles"]:
        if bar.get("provisional", False) is True:
            continue
        session = date.fromisoformat(bar["trade_date"])
        if session in seen:
            raise ValueError("Duplicate session. Check the interval and instrument.")
        seen.add(session)
        numbers = [float(bar[key]) for key in ("open", "high", "low", "close", "volume")]
        opening, high, low, closing, volume = numbers
        if not all(map(math.isfinite, numbers)) or volume < 0:
            raise ValueError("Invalid price or volume.")
        if not (0 < low <= min(opening, closing) <= max(opening, closing) <= high):
            raise ValueError("Invalid US equity price range.")
        rows.append((session, *numbers))
    if not rows:
        raise ValueError("No finalized daily bars.")
    return sorted(rows)


def daily_frame(data):
    import pandas as pd

    columns = ["Date", "Open", "High", "Low", "Close", "Volume"]
    frame = pd.DataFrame(daily_rows(data), columns=columns).set_index("Date")
    frame.index = pd.DatetimeIndex(frame.index)
    return frame


def check_engines():
    import backtrader as bt
    from backtesting import Backtest, Strategy

    # Compare each engine's session labels and OHLCV values with the original
    # normalized rows. The engines run on the fictional fixture only.
    frame = daily_frame(DEMO)
    expected = daily_rows(DEMO)
    via_backtesting = []
    via_backtrader = []

    class Observe(Strategy):
        def init(self):
            via_backtesting.extend((t.date(), *values) for t, *values in self.data.df.itertuples())

        def next(self):
            pass

    class Replay(bt.Strategy):
        def next(self):
            bar = self.data
            via_backtrader.append((bar.datetime.date(0), bar.open[0], bar.high[0],
                                    bar.low[0], bar.close[0], bar.volume[0]))

    Backtest(frame, Observe).run()
    engine = bt.Cerebro(stdstats=False)
    engine.adddata(bt.feeds.PandasData(dataname=frame))
    engine.addstrategy(Replay)
    engine.run()
    if via_backtesting != expected or via_backtrader != expected:
        raise RuntimeError("Session dates or OHLCV changed during import.")
    print(f"Verified {len(expected)} sessions from {expected[0][0]} to {expected[-1][0]}")
    print("Backtesting.py and Backtrader agree on all OHLCV fields. No orders submitted.")


if __name__ == "__main__":
    check_engines()
