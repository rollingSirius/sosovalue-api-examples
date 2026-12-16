"""Offline checks for data correctness, partial failures and credential handling."""

from io import BytesIO
import json
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

import app


class FakeApi:
    def __init__(self):
        self.calls = []
        self.fail_news = False
        self.currencies = [
            {"symbol": "btc", "currency_id": "90071992547409931", "name": "Bitcoin"},
            {"symbol": "ETH", "currency_id": "90071992547409932", "name": "Ethereum"},
        ]

    def get(self, path, params=None):
        self.calls.append((path, params))
        if path == "/v1/currencies":
            return self.currencies
        if path.endswith("/market-snapshot"):
            return {"price": "100000", "change_pct_24h": "0.0123", "marketcap": None}
        if path == "/v1/etfs/summary-history":
            return [{"date": "2026-01-06", "total_net_inflow": "-0.10"},
                    {"date": "2026-01-05", "total_net_inflow": "0.30"}]
        if self.fail_news:
            raise app.ApiError("HTTP 503：服务暂时不可用，请稍后刷新")
        return {"list": [{"id": 90071992547409933, "title": "Demo news", "release_time": 0}]}


class TutorialTests(unittest.TestCase):
    def test_case_insensitive_ids_exact_amounts_and_cache(self):
        api = FakeApi()
        monitor = app.Monitor(api)
        snapshot = monitor.snapshot()
        self.assertEqual(snapshot["assets"][0]["currency_id"], "90071992547409931")
        self.assertEqual(snapshot["assets"][1]["news"]["data"][0]["id"], "90071992547409933")
        self.assertEqual(snapshot["assets"][0]["etf"]["data"]["net_inflow_sum"], "0.20")
        self.assertEqual(app.percent("0.0123"), "+1.23%")
        self.assertEqual(len(api.calls), 7)
        self.assertIs(monitor.snapshot(), snapshot)
        self.assertEqual(len(api.calls), 7)
        with patch.object(app.time, "monotonic", return_value=monitor.cached_at + 61):
            monitor.snapshot()
        self.assertEqual(len(api.calls), 14)
        news_params = [params for path, params in api.calls if path == "/v1/news"][0]
        self.assertEqual(news_params["end_time"] - news_params["start_time"], 86400000)
        self.assertEqual(news_params["category"], "1")

    def test_partial_failure_remains_visible_without_demo_substitution(self):
        api = FakeApi()
        api.fail_news = True
        snapshot = app.Monitor(api).snapshot()
        asset = snapshot["assets"][0]
        self.assertIsNotNone(asset["quote"]["data"])
        self.assertIsNone(asset["news"]["data"])
        self.assertIn("503", asset["news"]["error"])
        for output in (app.render(snapshot), app.briefing(snapshot)):
            self.assertIn("503", output)
            self.assertIn("100,000.00", output)
            self.assertNotIn("虚构样例", output)

    def test_null_is_not_zero_and_empty_history_has_no_total(self):
        summary = app.etf_summary([
            {"date": "2026-01-06", "total_net_inflow": None},
            {"date": "2026-01-05", "total_net_inflow": "20"},
        ])
        self.assertIsNone(summary["net_inflow_sum"])
        self.assertEqual(summary["rows"][0]["date"], "2026-01-05")
        self.assertEqual(summary["latest_date"], "2026-01-06")
        self.assertIsNone(app.etf_summary([])["net_inflow_sum"])
        self.assertEqual(app.money(None), "—")
        self.assertEqual(app.money(0), "$0.00")
        self.assertEqual(app.money("-1234.50"), "-$1,234.50")
        self.assertEqual(app.percent(None), "—")

    def test_ambiguous_currency_is_not_silently_selected(self):
        api = FakeApi()
        api.currencies.append({"symbol": "BTC", "currency_id": "90071992547409934"})
        snapshot = app.Monitor(api).snapshot()
        self.assertIn("同名", snapshot["assets"][0]["error"])
        self.assertIsNotNone(snapshot["assets"][1]["quote"]["data"])
        self.assertEqual(len(api.calls), 4)

    def test_http_200_business_error_and_http_429_are_failures(self):
        api = app.Api("test-only-not-a-real-key")
        with patch.object(api.opener, "open", return_value=BytesIO(b'{"code":500001,"data":null}')):
            with self.assertRaisesRegex(app.ApiError, "500001"):
                api.get("/v1/currencies")
        with patch.object(api.opener, "open", side_effect=HTTPError("https://example.com", 429, "Too Many Requests", {}, None)):
            with self.assertRaisesRegex(app.ApiError, "429"):
                api.get("/v1/currencies")

    def test_key_is_sent_in_header_only(self):
        api = app.Api("test-only-not-a-real-key")
        with patch.object(api.opener, "open", return_value=BytesIO(b'{"code":0,"data":[]}')) as request:
            self.assertEqual(api.get("/v1/currencies"), [])
        req = request.call_args.args[0]
        self.assertEqual(req.get_header("X-soso-api-key"), "test-only-not-a-real-key")
        self.assertNotIn("test-only", req.full_url)
        with self.assertRaises(app.ApiError):
            app.Api("test-only-not-a-real-key", "https://example.com/openapi")
        self.assertIsNone(app.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.com"))

    def test_wire_decimal_keeps_its_original_digits(self):
        api = app.Api("test-only-not-a-real-key")
        wire = b'{"code":0,"data":{"price":1234567890.123456789}}'
        with patch.object(api.opener, "open", return_value=BytesIO(wire)):
            self.assertEqual(api.get("/v1/currencies/1/market-snapshot")["price"], "1234567890.123456789")

    def test_untrusted_news_cannot_inject_html_or_javascript_links(self):
        snapshot = app.demo_snapshot()
        snapshot["assets"][0]["news"]["data"][0].update(
            title='<script>alert("x")</script>', original_link="javascript:alert(1)", source_link="http://["
        )
        html = app.render(snapshot)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("javascript:", html)
        self.assertEqual(app.news_time(0), "1970-01-01 00:00 UTC")

    def test_local_http_page_json_and_report_share_one_snapshot(self):
        api = FakeApi()
        server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.handler(app.Monitor(api)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f"http://127.0.0.1:{server.server_port}"
            with urlopen(origin) as page:
                self.assertIn("市场监控与日报", page.read().decode())
                self.assertEqual(page.headers["Cache-Control"], "no-store")
            with urlopen(origin + "/snapshot.json") as response:
                snapshot = json.load(response)
            with urlopen(origin + "/report.md") as response:
                report = response.read().decode()
            self.assertIn(snapshot["collected_at"], report)
            self.assertEqual(len(api.calls), 7)
            self.assertNotIn("test-only-not-a-real-key", report)
            with self.assertRaises(HTTPError) as error:
                urlopen(origin + "/.env")
            self.assertEqual(error.exception.code, 404)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
