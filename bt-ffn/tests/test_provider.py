"""Exercise the installed entry point using fictional prices and no network."""

import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import bt
import ffn
import pandas as pd

from sosovalue_ffn import download


def bar(day, close, **extra):
    return {"trade_date": f"2026-05-{day:02d}", "close": close, **extra}


def page(*bars, status=200, **extra):
    body = {"code": 0, "data": {"candles": bars}, **extra}
    response = io.BytesIO(json.dumps(body).encode())
    response.status = status
    return response


WINDOW = {"start": "2026-05-04", "end": "2026-05-09"}


class TestProvider(unittest.TestCase):
    def setUp(self):
        client = patch("sosovalue_ffn.HTTPSConnection")
        self.host = client.start()
        self.addCleanup(client.stop)
        self.conn = self.host.return_value
        key = patch.dict(os.environ, SOSO_API_KEY="fixture-key")
        key.start()
        self.addCleanup(key.stop)

    def test_installed_provider_and_backtest(self):
        self.assertIs(ffn.data.get_provider("sosovalue"), download)
        self.conn.getresponse.side_effect = [
            page(bar(4, "100"), bar(5, "102"), pagination={"next_cursor": "2026-05-06"}),
            page(bar(8, "999", provisional=True), bar(7, "106"), bar(6, "101")),
            page(bar(4, "50"), bar(5, "51"), bar(6, "50"), bar(7, "48"), bar(8, "47")),
        ]
        prices = bt.get("AAPL.US,IBIT.US", provider="sosovalue", clean_tickers=False,
                        common_dates=False, **WINDOW)
        self.assertTrue(pd.isna(prices.loc["2026-05-08", "AAPL.US"]))
        self.assertEqual(prices.loc["2026-05-08", "IBIT.US"], 47)
        shared = prices.dropna()
        self.assertEqual(list(shared.columns), ["AAPL.US", "IBIT.US"])
        self.assertEqual(shared["AAPL.US"].tolist(), [100, 102, 101, 106])
        self.assertTrue(shared.index.equals(pd.date_range("2026-05-04", periods=4)))

        strategy = bt.Strategy("fixture", [
            bt.algos.RunOnce(), bt.algos.SelectAll(), bt.algos.WeighEqually(), bt.algos.Rebalance()
        ])
        result = bt.run(bt.Backtest(strategy, shared, initial_capital=1000))
        # Five shares at 106 and ten at 48 give 1,010 on the last common day.
        self.assertAlmostEqual(result.prices["fixture"].iloc[-1], 101)

        self.host.assert_called_with("openapi.sosovalue.com", timeout=15)
        calls = self.conn.request.call_args_list
        self.assertEqual(len(calls), 3)
        for call, day in zip(calls, ["04", "06", "04"]):
            method, path = call.args
            self.assertEqual(method, "GET")
            self.assertNotIn("fixture-key", path)
            self.assertEqual(call.kwargs["headers"], {"x-soso-api-key": "fixture-key"})
            query = parse_qs(urlsplit(path).query)
            self.assertEqual(query["from"], [f"2026-05-{day}"])
            self.assertEqual(query["to"], ["2026-05-08"])
            self.assertEqual(query["adjust"], ["back"])
            self.assertEqual(query["adjust_scope"], ["split_dividend"])
        self.assertEqual(urlsplit(calls[-1].args[1]).path, "/openapi/v3/instruments/IBIT.US/candles")

    def test_empty_result_is_numeric_and_dated(self):
        self.conn.getresponse.return_value = page(bar(8, "40", provisional=True))
        frame = ffn.get("IBIT.US:Close", provider="sosovalue", **WINDOW)
        self.assertTrue(frame.empty)
        self.assertIsInstance(frame.index, pd.DatetimeIndex)
        self.assertEqual(frame.dtypes.iloc[0], "float64")

    def test_invalid_prices_dates_and_pagination(self):
        for response in (
            page(bar(5, "1"), bar(5, "2")), page(bar(9, "1")), page(bar(5, "NaN")),
            page(bar(5, "0")), page(bar(5, True)), page(bar(4, "1", provisional="false")),
            page(pagination={"has_more": True}), page(pagination={"next_cursor": "2026-05-04"}),
        ):
            self.conn.getresponse.return_value = response
            with self.assertRaises(RuntimeError):
                download(ticker="AAPL.US", **WINDOW)

    def test_failed_requests_do_not_follow_redirects_or_echo_keys(self):
        self.conn.getresponse.side_effect = [
            page(status=302), page(code=400001, message="fixture-key"),
            page(warnings=["fixture-key"]), TimeoutError("fixture-key"),
        ]
        for _ in range(4):
            with self.assertRaises(RuntimeError) as error:
                download(ticker="AAPL.US", **WINDOW)
            self.assertNotIn("fixture-key", str(error.exception))
        self.assertEqual(self.host.call_count, 4)
        self.assertEqual(self.conn.close.call_count, 4)

    def test_invalid_input_and_missing_key_make_no_request(self):
        for ticker, field in [("AAPL.US", "Volume"), ("abc/../DEF.US", None)]:
            with self.assertRaises(ValueError):
                download(ticker=ticker, field=field, **WINDOW)
        with self.assertRaises(ValueError):
            download(ticker="IBIT.US", start="2026-05-04", end="2026-05-04")
        with patch.dict(os.environ, SOSO_API_KEY=""), self.assertRaises(ValueError):
            download(ticker="IBIT.US", **WINDOW)
        self.host.assert_not_called()
