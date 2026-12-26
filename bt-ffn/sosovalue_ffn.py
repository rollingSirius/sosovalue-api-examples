"""A daily US equity provider for ffn.get and bt.get."""

import json
import math
import os
import re
from datetime import date, timedelta
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode

import pandas as pd


def _day(value):
    day = date.fromisoformat(value)
    if day.isoformat() != value:
        raise ValueError("Use YYYY-MM-DD dates")
    return day


def _fetch(ticker, first, last, key):
    query = urlencode({
        "interval": "1d", "from": first, "to": last, "order": "asc", "limit": 2000,
        "price_type": "official_close", "adjust": "back", "adjust_scope": "split_dividend",
    })
    # A fixed HTTPS host and no automatic redirects keep the key on the API origin.
    conn = HTTPSConnection("openapi.sosovalue.com", timeout=15)
    try:
        conn.request("GET", f"/openapi/v3/instruments/{ticker}/candles?{query}",
                     headers={"x-soso-api-key": key})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"SoSoValue HTTP {response.status} for {ticker}")
        page = json.load(response)
    except (HTTPException, OSError, ValueError):
        raise RuntimeError(f"Unable to read SoSoValue candles for {ticker}") from None
    finally:
        conn.close()

    if not isinstance(page, dict) or str(page.get("code")) != "0":
        raise RuntimeError(f"SoSoValue rejected {ticker}. Check access, quota and dates.")
    if page.get("warnings"):
        raise RuntimeError(f"SoSoValue reported warnings for {ticker}. Check data coverage.")
    return page


def download(*, ticker, field=None, start, end):
    """Return finalized adjusted closes for YYYY-MM-DD session dates in [start, end)."""
    if field not in (None, "Close"):
        raise ValueError("Only Close is supported")
    if not re.fullmatch(r"[A-Z][A-Z0-9]*(?:[.-][A-Z])?\.US", ticker):
        raise ValueError("Use a full US stock or ETF symbol such as AAPL.US")
    first, stop = _day(start), _day(end)
    if first >= stop:
        raise ValueError("start must precede end")
    # ffn excludes end. The API includes both bounds for daily bars.
    last = stop - timedelta(days=1)
    key = os.environ.get("SOSO_API_KEY", "").strip()
    if not key or not key.isascii() or not key.isprintable():
        raise ValueError("Set SOSO_API_KEY before requesting daily prices")

    prices = {}
    while first <= last:
        page = _fetch(ticker, first, last, key)
        try:
            bars = page["data"]["candles"]
            if not isinstance(bars, list):
                raise ValueError
            for bar in bars:
                if bar.get("provisional") is True:
                    continue
                if bar.get("provisional", False) is not False:
                    raise ValueError
                day = _day(bar["trade_date"])
                if not first <= day <= last or day in prices or isinstance(bar["close"], bool):
                    raise ValueError
                close = float(bar["close"])
                if not math.isfinite(close) or close <= 0:
                    raise ValueError
                prices[day] = close
            pagination = page.get("pagination") or {}
            cursor = pagination.get("next_cursor")
            if not cursor:
                if pagination.get("has_more"):
                    raise ValueError
                break
            # The ascending cursor already identifies the next inclusive start.
            next_day = _day(cursor)
            if next_day <= first:
                raise ValueError
            first = next_day
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            raise RuntimeError(f"Invalid candles or date cursor for {ticker}") from None

    return pd.Series(list(prices.values()), index=pd.DatetimeIndex(list(prices)),
                     name=ticker, dtype="float64").sort_index()
