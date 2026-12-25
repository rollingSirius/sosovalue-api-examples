import getpass
import io
import json
import os
import sys
import unittest
import warnings
from contextlib import redirect_stdout
from datetime import date
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import market

CUTOFF = date(2025, 4, 30)


def render(task, data=None, cutoff=CUTOFF):
    return list(market.rows(task, market.DEMO[task] if data is None else data, cutoff))


class MarketTests(unittest.TestCase):
    def test_all_demos_are_offline(self):
        with patch("market.fetch", side_effect=AssertionError("unexpected request")):
            for task in market.TASKS:
                with self.subTest(task=task), patch.object(sys, "argv", ["market.py", task]):
                    with redirect_stdout(io.StringIO()) as output:
                        market.main()
                    self.assertIn("Fictional", output.getvalue())
                    self.assertIn(market.endpoint(task, CUTOFF), output.getvalue())

    def test_batch_preserves_missing_symbols_and_overnight_quote(self):
        aapl, nvda = render("quotes")
        self.assertIn("last=100.00 overnight=101.00", aapl)
        self.assertIn("at=2025-05-07T00:05:00Z", aapl)
        self.assertIn("overnight_trade_date=2025-05-07", aapl)
        self.assertEqual(nvda, "NVDA.US unavailable")

    def test_overnight_date_is_not_inferred_from_current_session(self):
        quotes = {"AAPL.US": {"overnight_price": "101", "as_of": "2025-05-08T14:00:00Z",
                              "overnight_price_at": "2025-05-07T00:05:00Z",
                              "overnight_trade_date": "2025-05-07"},
                  "NVDA.US": {"last": "99", "market_status": "OVERNIGHT"}}
        aapl, nvda = render("quotes", {"quotes": quotes})
        self.assertIn("overnight_trade_date=2025-05-07", aapl)
        self.assertNotIn("2025-05-08", aapl)
        self.assertIn("overnight=unavailable", nvda)
        self.assertIn("overnight_trade_date=unavailable", nvda)

    def test_reversed_quote_map(self):
        a, b = render("quotes", {"quotes": {"NVDA.US": {"last": "2"}, "AAPL.US": {"last": "1"}}})
        self.assertIn("last=1 ", a)
        self.assertIn("last=2 ", b)
        self.assertIn("overnight=unavailable", a)

    def test_split_adjustment_and_order(self):
        query = parse_qs(urlsplit(market.endpoint("candles", CUTOFF)).query)
        self.assertEqual(query["adjust_scope"], ["split"])
        self.assertIn("2025-05-05", render("candles")[0])

    def test_disclosure_date_inclusive(self):
        self.assertEqual(len(render("financials")), 1)
        self.assertEqual(len(render("financials", cutoff=date(2025, 5, 1))), 2)
        self.assertIn("known_as_of=2025-04-30", market.endpoint("financials", CUTOFF))
        self.assertEqual(render("financials", {"statements": [{"known_at": None}]}), [])

    def test_weight_date_and_missing_weight(self):
        a, b = render("holdings")
        self.assertIn("weight=0.04 as_of=2025-05-05", a)
        self.assertIn("weight=unavailable", b)

    def test_market_and_fund_flows(self):
        self.assertIn("total_net_inflow=-250 USD", render("flows")[0])
        self.assertIn("net_inflow=pending", render("ibit")[0])
        self.assertIn("net_inflow=0 USD", render("ibit")[1])
        self.assertIn("unavailable", render("flows", [{"date": "2025-05-05", "total_net_inflow": None}])[0])
        self.assertEqual(render("flows", []), [])

    def test_missing_flow_field_is_a_schema_error(self):
        with self.assertRaises(KeyError):
            render("ibit", [{"date": "2025-05-01"}])

    @patch.dict(os.environ, {}, clear=True)
    @patch("market.sys.stdin.isatty", return_value=False)
    @patch("market.getpass.getpass", side_effect=AssertionError("non-interactive prompt"))
    def test_no_key_no_request(self, prompt, isatty):
        with self.assertRaises(market.RequestError):
            market.fetch(market.endpoint("quotes", CUTOFF))

    @patch.dict(os.environ, {}, clear=True)
    @patch("market.sys.stdin.isatty", return_value=True)
    @patch("market.getpass.getpass", return_value="test-placeholder")
    @patch("market.build_opener")
    def test_first_live_request_uses_hidden_input(self, builder, prompt, isatty):
        response = {"code": 0, "data": market.DEMO["quotes"]}
        builder.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
        with patch.object(sys, "argv", ["market.py", "quotes", "--live"]), redirect_stdout(io.StringIO()) as captured:
            market.main()
        prompt.assert_called_once()
        builder.return_value.open.assert_called_once()
        req = builder.return_value.open.call_args.args[0]
        self.assertEqual(req.get_header("X-soso-api-key"), "test-placeholder")
        self.assertNotIn("test-placeholder", captured.getvalue() + req.full_url)
        self.assertNotIn("SOSO_API_KEY", os.environ)

    @patch.dict(os.environ, {}, clear=True)
    @patch("market.sys.stdin.isatty", return_value=True)
    @patch("market.build_opener")
    def test_no_request_if_prompt_would_echo_or_was_cancelled(self, builder, isatty):
        def cannot_hide(_):
            warnings.warn("terminal would echo", getpass.GetPassWarning)
            self.fail("unsafe fallback")

        for error in (cannot_hide, EOFError, KeyboardInterrupt):
            with patch("market.getpass.getpass", side_effect=error), self.assertRaises(market.RequestError):
                market.fetch(market.endpoint("quotes", CUTOFF))
        builder.assert_not_called()

    @patch.dict(os.environ, {"SOSOVALUE_API_KEY": "monitor-placeholder"}, clear=True)
    @patch("market.getpass.getpass", side_effect=AssertionError("unexpected prompt"))
    def test_existing_local_keys_take_precedence(self, prompt):
        self.assertEqual(market.live_key(), "monitor-placeholder")
        os.environ["SOSO_API_KEY"] = "stock-placeholder"
        self.assertEqual(market.live_key(), "stock-placeholder")

    @patch.dict(os.environ, {"SOSO_API_KEY": "test-placeholder"}, clear=True)
    @patch("market.build_opener")
    def test_one_get_and_no_key_in_url(self, builder):
        opener = builder.return_value
        for task in market.TASKS:
            with self.subTest(task=task):
                response = {"code": 0, "data": market.DEMO[task]}
                opener.open.return_value = io.BytesIO(json.dumps(response).encode())
                data = market.fetch(market.endpoint(task, CUTOFF))
                self.assertEqual(render(task, data), render(task))
                request = opener.open.call_args.args[0]
                self.assertEqual(request.get_method(), "GET")
                self.assertNotIn("test-placeholder", request.full_url)
                self.assertEqual(request.get_header("X-soso-api-key"), "test-placeholder")
                self.assertEqual(urlsplit(request.full_url).hostname, "openapi.sosovalue.com")
        self.assertEqual(opener.open.call_count, len(market.TASKS))

    @patch.dict(os.environ, {"SOSO_API_KEY": "test-placeholder"}, clear=True)
    @patch("market.build_opener")
    def test_business_failure(self, builder):
        builder.return_value.open.return_value = io.BytesIO(b'{"code":400003,"data":{}}')
        with self.assertRaises(market.RequestError):
            market.fetch(market.endpoint("quotes", CUTOFF))

    def test_no_redirect(self):
        self.assertIsNone(market.NoRedirect().redirect_request(None, None, 302, "", {}, ""))


if __name__ == "__main__":
    unittest.main()
