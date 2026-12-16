"""A local market monitor and Markdown briefing, using Python's standard library."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
SYMBOLS = ("BTC", "ETH")
BASE_URL = "https://openapi.sosovalue.com/openapi"
CACHE_SECONDS = 60


class ApiError(Exception):
    """A safe error message, without credentials or raw upstream responses."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Do not forward the API Key to a redirect destination.


class Api:
    def __init__(self, key, base_url=BASE_URL):
        if not key:
            raise ApiError("请设置 SOSOVALUE_API_KEY，或使用 --demo 查看离线演示。")
        if base_url.rstrip("/") not in (
            BASE_URL, "https://preview-openapi.sosovalue.com/openapi"
        ):
            raise ApiError("SOSOVALUE_BASE_URL 仅支持正式或 preview 开放平台地址。")
        self.key = key
        self.base_url = base_url.rstrip("/")
        self.opener = build_opener(NoRedirect())

    def get(self, path, params=None):
        url = self.base_url + path
        if params:
            url += "?" + urlencode(params)
        request = Request(url, headers={
            "x-soso-api-key": self.key,
            "Accept": "application/json",
            "User-Agent": "SoSoValue-Market-Monitor-Tutorial/1.0",
        })
        try:
            with self.opener.open(request, timeout=15) as response:
                payload = json.load(response, parse_float=str)
        except HTTPError as error:
            hints = {
                401: "请检查 Key 是否有效", 403: "请检查 Key 权限和套餐范围",
                429: "请求限流或额度不足，请检查用量并稍后刷新",
                503: "服务暂时不可用，请稍后刷新",
            }
            raise ApiError(f"HTTP {error.code}：{hints.get(error.code, '接口请求未成功')}") from None
        except (URLError, TimeoutError, OSError):
            raise ApiError("连接失败或请求超时，请稍后刷新。") from None
        except (ValueError, UnicodeError):
            raise ApiError("接口没有返回有效 JSON。") from None
        if not isinstance(payload, dict) or payload.get("code") != 0:
            code = payload.get("code") if isinstance(payload, dict) else "unknown"
            raise ApiError(f"接口业务错误，code={code}；请核对平台用量和接口文档。")
        return payload.get("data")


def decimal(value):
    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None
    except InvalidOperation:
        return None


def money(value):
    number = decimal(value)
    return "—" if number is None else f"{'-' if number < 0 else ''}${abs(number):,.2f}"


def percent(value):
    number = decimal(value)
    return "—" if number is None else f"{number * 100:+.2f}%"


def safe_url(value):
    if not isinstance(value, str) or any(ord(c) < 32 for c in value):
        return ""
    try:
        parts = urlsplit(value)
        return value if parts.scheme in ("https", "http") and parts.hostname and not parts.username else ""
    except ValueError:
        return ""


def etf_summary(rows):
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ApiError("ETF 接口数据格式不符合预期。")
    # Trading days can be fewer than seven; do not fill weekends or nulls with zero.
    rows = sorted(rows, key=lambda row: str(row.get("date") or ""))
    values = [decimal(row.get("total_net_inflow")) for row in rows]
    total = sum(values, Decimal(0)) if values and all(v is not None for v in values) else None
    return {
        "rows": rows, "trading_days": len(rows),
        "net_inflow_sum": str(total) if total is not None else None,
        "latest_date": rows[-1].get("date") if rows else None,
    }


class Monitor:
    def __init__(self, api=None, demo=False):
        self.api, self.demo = api, demo
        self.cached = None
        self.cached_at = 0
        self.lock = threading.Lock()

    def snapshot(self):
        with self.lock:
            if self.cached is not None and time.monotonic() - self.cached_at < CACHE_SECONDS:
                return self.cached
            self.cached = demo_snapshot() if self.demo else self.collect()
            self.cached_at = time.monotonic()
            return self.cached

    def collect(self):
        now = datetime.now(timezone.utc)
        snapshot = {"mode": "live", "collected_at": now.isoformat(), "assets": [], "error": None}
        try:
            currencies = self.api.get("/v1/currencies")
            if not isinstance(currencies, list) or any(not isinstance(row, dict) for row in currencies):
                raise ApiError("币种字典格式不符合预期。")
        except ApiError as error:
            snapshot["error"] = str(error)
            return snapshot
        with ThreadPoolExecutor(max_workers=6) as pool:
            jobs = []
            for symbol in SYMBOLS:
                matches = [row for row in currencies if str(row.get("symbol", "")).upper() == symbol]
                if len(matches) != 1:
                    snapshot["assets"].append({"symbol": symbol, "error": "币种未找到或存在同名条目，请先核对字典。"})
                    continue
                currency = matches[0]
                cid = str(currency["currency_id"])
                if not cid.isdigit():
                    snapshot["assets"].append({"symbol": symbol, "error": "币种 ID 格式无效。"})
                    continue
                asset = {"symbol": symbol, "name": currency.get("name"), "currency_id": cid}
                snapshot["assets"].append(asset)
                requests = {
                    "quote": (f"/v1/currencies/{cid}/market-snapshot", {}),
                    "etf": ("/v1/etfs/summary-history", {"symbol": symbol, "country_code": "US", "limit": 7}),
                    "news": ("/v1/news", {"currency_id": cid, "category": "1", "language": "zh", "page": 1,
                        "page_size": 5, "start_time": int((now - timedelta(hours=24)).timestamp() * 1000),
                        "end_time": int(now.timestamp() * 1000)}),
                }
                for module, (path, params) in requests.items():
                    jobs.append((asset, module, pool.submit(self.fetch, module, path, params)))
            for asset, module, job in jobs:
                asset[module] = job.result()
        return snapshot

    def fetch(self, module, path, params):
        try:
            data = self.api.get(path, params)
            if module == "etf":
                data = etf_summary(data)
            elif module == "quote":
                if not isinstance(data, dict):
                    raise ApiError("行情接口数据格式不符合预期。")
                data = {key: data.get(key) for key in ("price", "change_pct_24h", "marketcap", "turnover_24h")}
            else:
                if (not isinstance(data, dict) or not isinstance(data.get("list"), list)
                        or any(not isinstance(row, dict) for row in data["list"])):
                    raise ApiError("新闻接口数据格式不符合预期。")
                data = [{key: row.get(key) for key in ("id", "title", "release_time", "original_link", "source_link")}
                        for row in data["list"]]
                for row in data:
                    row["id"] = str(row["id"]) if row["id"] is not None else None
            return {"data": data, "error": None, "source": path}
        except ApiError as error:
            return {"data": None, "error": str(error), "source": path}


def demo_snapshot():
    """Entirely fabricated data, never mixed into a live response."""
    assets = []
    for symbol, price in (("BTC", "100000"), ("ETH", "3000")):
        rows = [{"date": f"2026-01-0{day}", "total_net_inflow": flow}
                for day, flow in ((2, "12000000"), (5, "-3000000"), (6, None))]
        assets.append({"symbol": symbol, "name": "离线演示", "currency_id": f"demo-{symbol.lower()}",
            "quote": {"data": {"price": price, "change_pct_24h": "0.0123", "marketcap": None, "turnover_24h": None}, "error": None},
            "etf": {"data": etf_summary(rows), "error": None},
            "news": {"data": [{"id": f"demo-news-{symbol}", "title": f"演示新闻：{symbol} 的标题与来源会显示在这里（虚构内容）",
                "release_time": None, "original_link": None, "source_link": None}], "error": None}})
    return {"mode": "demo", "collected_at": "2026-01-06T12:00:00+00:00", "assets": assets, "error": None}


def news_time(value):
    number = decimal(value)
    if number is None:
        return "发布时间缺失"
    try:
        return datetime.fromtimestamp(float(number) / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except (ValueError, OverflowError, OSError):
        return "发布时间无效"


def news_url(row):
    return safe_url(row.get("original_link")) or safe_url(row.get("source_link"))


def render(snapshot):
    cards = []
    for asset in snapshot["assets"]:
        title = escape(asset["symbol"])
        if asset.get("error"):
            cards.append(f'<article><h2>{title}</h2><p class="error">{escape(asset["error"])}</p></article>')
            continue
        quote, etf, news = (asset[key] for key in ("quote", "etf", "news"))
        q = quote["data"] or {}
        quote_html = (f'<p class="error">{escape(quote["error"])}</p>' if quote["error"] else
            f'<div class="price">{money(q.get("price"))}<span>{percent(q.get("change_pct_24h"))} / 24h</span></div>'
            f'<p class="muted">市值 {money(q.get("marketcap"))} · 24h 成交额 {money(q.get("turnover_24h"))}</p>')
        if etf["error"]:
            flows_html = f'<p class="error">{escape(etf["error"])}</p>'
        else:
            data = etf["data"]
            rows = data["rows"]
            max_flow = max([abs(decimal(row.get("total_net_inflow")) or 0) for row in rows] + [Decimal(1)])
            bars = []
            for row in rows:
                value = decimal(row.get("total_net_inflow"))
                width = abs(value) / max_flow * 100 if value is not None else Decimal(0)
                color = "negative" if value is not None and value < 0 else "positive"
                bars.append(f'<div class="flow"><time>{escape(str(row.get("date") or "日期缺失"))}</time>'
                    f'<div class="track"><i class="{color}" style="width:{width:.2f}%"></i></div><b>{money(value)}</b></div>')
            flows_html = (f'<p>返回 {data["trading_days"]} 个交易日 · 净流入合计 {money(data["net_inflow_sum"])}</p>'
                + "".join(bars) + '<p class="muted">缺失值显示 —；有缺失时不计算合计。最多取最近 7 个交易日，非 7 个自然日。</p>')
        if news["error"]:
            news_html = f'<p class="error">{escape(news["error"])}</p>'
        else:
            headlines = []
            for row in news["data"]:
                headline, url = escape(str(row.get("title") or "标题缺失")), news_url(row)
                if url:
                    headline = f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{headline} ↗</a>'
                headlines.append(f'<li>{headline}<small>{news_time(row.get("release_time"))} · ID {escape(str(row.get("id")))}</small></li>')
            news_html = "<ul>" + "".join(headlines) + "</ul>" if headlines else "<p>最近 24 小时没有返回相关新闻。</p>"
        cards.append(f'<article><header><h2>{title}</h2><small>ID {escape(asset["currency_id"])}</small></header>'
            + quote_html + '<h3>美国现货 ETF 资金流 · USD</h3>' + flows_html
            + '<h3>最近 24 小时相关新闻 · 最多 5 条</h3>' + news_html + '</article>')
    banner = "离线演示 · 全部数据为虚构样例" if snapshot["mode"] == "demo" else "实时 API · 显示本次采集数据"
    error = f'<p class="error">{escape(snapshot["error"])}</p>' if snapshot.get("error") else ""
    return (ROOT / "index.html").read_text().replace("{{BANNER}}", banner).replace("{{TIME}}", escape(snapshot["collected_at"])) \
        .replace("{{CONTENT}}", error + "".join(cards))


def briefing(snapshot):
    def md(value):
        value = str(value).replace("\n", " ").replace("\r", " ")
        for char in ("\\", "[", "]", "<", ">", "*", "_", "`", "|", "#"):
            value = value.replace(char, "\\" + char)
        return value
    lines = ["# BTC / ETH 市场数据简报", "", f"采集时间：{snapshot['collected_at']}", "",
        "离线演示：所有数值和新闻均为虚构样例。" if snapshot["mode"] == "demo" else "来源：SoSoValue Open API。本报告按返回数据生成，没有使用 LLM。", ""]
    if snapshot.get("error"):
        lines += [f"采集失败：{snapshot['error']}", ""]
    for asset in snapshot["assets"]:
        lines += [f"## {asset['symbol']}", ""]
        if asset.get("error"):
            lines += [asset["error"], ""]
            continue
        quote, etf, news = (asset[key] for key in ("quote", "etf", "news"))
        q = quote["data"] or {}
        lines += [f"- 行情：{quote['error']}" if quote["error"] else
            f"- 价格：{money(q.get('price'))}；24h 涨跌幅：{percent(q.get('change_pct_24h'))}"]
        if etf["error"]:
            lines += [f"- ETF：{etf['error']}"]
        else:
            e = etf["data"]
            lines += [f"- 美国现货 ETF：返回 {e['trading_days']} 个交易日，最新日期 {e['latest_date'] or '—'}，净流入合计 {money(e['net_inflow_sum'])}。"]
            lines += [f"  - {row.get('date') or '—'}：{money(row.get('total_net_inflow'))}" for row in e["rows"]]
        lines += ["", "最近 24 小时相关新闻（最多 5 条，不代表全部新闻）：", ""]
        if news["error"]:
            lines += [news["error"]]
        elif not news["data"]:
            lines += ["没有返回相关新闻。"]
        else:
            for row in news["data"]:
                url = news_url(row)
                # Encode Markdown delimiters so a source URL cannot inject extra links.
                url = url.replace("(", "%28").replace(")", "%29").replace(" ", "%20")
                title = md(row.get("title") or "标题缺失")
                link = f"[{title}]({url})" if url else title
                lines += [f"- {link}（{news_time(row.get('release_time'))}，ID {md(row.get('id'))}）"]
        lines += [""]
    lines += ["ETF 统计使用接口返回的交易日；缺失值不补零，有缺失时不计算合计。行情采集时间不等于交易所源数据更新时间。", ""]
    return "\n".join(lines)


def handler(monitor):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path not in ("/", "/report.md", "/snapshot.json"):
                self.send_error(404)
                return
            snapshot = monitor.snapshot()
            if path == "/report.md":
                body, content_type = briefing(snapshot), "text/markdown; charset=utf-8"
            elif path == "/snapshot.json":
                body, content_type = json.dumps(snapshot, ensure_ascii=False), "application/json; charset=utf-8"
            else:
                body, content_type = render(snapshot), "text/html; charset=utf-8"
            encoded = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
            if path == "/report.md":
                self.send_header("Content-Disposition", 'attachment; filename="market-briefing.md"')
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format, *args):
            pass
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="使用明确标识的离线虚构数据")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--report", type=Path, help="生成 Markdown 报告后退出，不启动网页")
    args = parser.parse_args()
    try:
        api = None if args.demo else Api(os.getenv("SOSOVALUE_API_KEY"), os.getenv("SOSOVALUE_BASE_URL", BASE_URL))
        monitor = Monitor(api, demo=args.demo)
        if args.report:
            snapshot = monitor.snapshot()
            args.report.write_text(briefing(snapshot), encoding="utf-8")
            failed = snapshot.get("error") or any(asset.get("error") or any(
                asset.get(module, {}).get("error") for module in ("quote", "etf", "news")) for asset in snapshot["assets"])
            print(f"已生成 {args.report}" + ("（含采集失败，请查看报告）" if failed else ""))
            return 1 if failed else 0
        server = ThreadingHTTPServer(("127.0.0.1", args.port), handler(monitor))
        print(f"http://127.0.0.1:{server.server_port} · {'离线演示' if args.demo else '实时 API'} · Ctrl+C 停止", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
    except (ApiError, OSError) as error:
        print(str(error))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
