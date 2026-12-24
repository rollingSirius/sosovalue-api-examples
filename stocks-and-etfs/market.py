"""One read-only request per example. Run without --live to use fictional inputs."""

import argparse
import getpass
import json
import os
import sys
import warnings
from datetime import date
from decimal import Decimal
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "https://openapi.sosovalue.com/openapi"
REFS = ("AAPL.US", "NVDA.US")
TASKS = {
    "quotes": ("/v3/quotes", {"refs": ",".join(REFS)}),
    "candles": ("/v3/instruments/AAPL.US/candles",
                {"interval": "1d", "adjust": "back", "adjust_scope": "split", "limit": 5}),
    "financials": ("/v3/parties/AAPL.US/financials",
                   {"statement": "income", "period": "quarterly"}),
    "holdings": ("/v3/instruments/SPY.US/holdings", {"limit": 5}),
    "flows": ("/v1/etfs/summary-history", {"symbol": "BTC", "country_code": "US", "limit": 5}),
    "ibit": ("/v1/etfs/IBIT/history", {}),
}

# Synthetic edge cases. Only the fields used below are shown.
DEMO = {
    "quotes": {"quotes": {"AAPL.US": {"last": "100.00", "currency": "USD",
                                    "overnight_price": "101.00", "overnight_trade_date": "2025-05-07",
                                    "overnight_price_at": "2025-05-07T00:05:00Z"}}},
    "candles": {"candles": [{"trade_date": "2025-05-06", "close": "100.00"},
                            {"trade_date": "2025-05-05", "close": "98.50"}]},
    "financials": {"statements": [
        {"fiscal_date": "2025-03-31", "known_at": "2025-05-01", "reported_at": "2025-05-01",
         "currency": "USD", "line_items": {"revenue": 1200}},
        {"fiscal_date": "2024-12-31", "known_at": "2025-02-03", "reported_at": "2025-02-03",
         "currency": "USD", "line_items": {"revenue": 1000}},
    ]},
    "holdings": {"holdings": [{"held_symbol": "AAA", "weight": "0.04", "as_of": "2025-05-05"},
                              {"held_symbol": "BBB", "weight": None, "as_of": "2025-05-05"}]},
    "flows": [{"date": "2025-05-06", "total_net_inflow": -250},
              {"date": "2025-05-05", "total_net_inflow": 0}],
    "ibit": [{"date": "2025-05-06", "net_inflow": None},
             {"date": "2025-05-05", "net_inflow": 0}],
}


def endpoint(task, cutoff):
    path, params = TASKS[task]
    if task == "financials":
        params = {**params, "known_as_of": cutoff.isoformat()}
    return BASE + path + ("?" + urlencode(params, safe=",") if params else "")


class NoRedirect(HTTPRedirectHandler):
    """Never forward our key to a redirect target."""

    def redirect_request(self, *args, **kwargs):
        return None


class RequestError(Exception):
    """A safe diagnostic without credentials or a response body."""


def live_key():
    key = (os.getenv("SOSO_API_KEY") or os.getenv("SOSOVALUE_API_KEY") or "").strip()
    if not key and sys.stdin.isatty():
        # Fail closed if the terminal cannot hide the input.
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                key = getpass.getpass("SoSoValue API key (hidden) ").strip()
            except (getpass.GetPassWarning, EOFError, OSError, KeyboardInterrupt):
                raise RequestError("Secure input unavailable or cancelled. No request sent.") from None
    if not key or not key.isascii() or not key.isprintable():
        raise RequestError("Set SOSO_API_KEY locally or run --live in a terminal. No request sent.")
    return key


def fetch(url):
    key = live_key()
    request = Request(url, headers={"x-soso-api-key": key, "Accept": "application/json"})
    with build_opener(NoRedirect()).open(request, timeout=15) as response:
        body = json.load(response, parse_float=Decimal)
    if not isinstance(body, dict) or str(body.get("code")) != "0" or "data" not in body:
        raise RequestError("Unexpected API response. Check plan, parameters and quota.")
    if body.get("warnings"):
        print("API warnings present. Inspect coverage and date limitations.", file=sys.stderr)
    return body["data"]


def show(value):
    return "unavailable" if value is None else str(value)


def rows(task, data, cutoff):
    if task == "quotes":
        quotes = data["quotes"]
        for ref in REFS:
            quote = quotes.get(ref)
            if not quote:
                yield f"{ref} unavailable"
                continue
            yield (f"{ref} {show(quote.get('currency'))} last={show(quote.get('last'))} "
                   f"overnight={show(quote.get('overnight_price'))} "
                   f"at={show(quote.get('overnight_price_at'))} "
                   f"overnight_trade_date={show(quote.get('overnight_trade_date'))}")
    elif task == "candles":
        for bar in sorted(data["candles"], key=lambda row: row["trade_date"]):
            yield f"AAPL.US {bar['trade_date']} split-adjusted close={show(bar.get('close'))}"
    elif task == "financials":
        for report in data["statements"]:
            known = report.get("known_at")
            if not known or date.fromisoformat(known[:10]) > cutoff:
                continue
            items = report.get("line_items") or {}
            yield (f"AAPL.US period={report['fiscal_date']} reported={show(report.get('reported_at'))} "
                   f"known={known} fields={len(items)}")
    elif task == "holdings":
        for item in data["holdings"]:
            yield (f"SPY.US {show(item.get('held_symbol'))} weight={show(item.get('weight'))} "
                   f"as_of={show(item.get('as_of'))}")
    else:
        field, name = ("net_inflow", "IBIT") if task == "ibit" else ("total_net_inflow", "US BTC ETFs")
        ordered = sorted(data, key=lambda row: row["date"], reverse=True)
        for index, item in enumerate(ordered):
            amount = item[field]
            if amount is None:
                value = "pending" if task == "ibit" and index == 0 else "unavailable"
            else:
                value = f"{amount} USD"
            yield f"{name} {item['date']} {field}={value}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("--live", action="store_true", help="Send one GET. Prompt privately if no key is set in a terminal.")
    parser.add_argument("--as-of", type=date.fromisoformat, help="Financials cutoff (YYYY-MM-DD)")
    args = parser.parse_args()
    if args.as_of and args.task != "financials":
        parser.error("--as-of applies only to financials")
    cutoff = args.as_of or (date.today() if args.live else date(2025, 4, 30))
    url = endpoint(args.task, cutoff)
    try:
        data = fetch(url) if args.live else DEMO[args.task]
        result = list(rows(args.task, data, cutoff))
    except HTTPError as error:
        sys.exit(f"HTTP {error.code}. Check credentials, access and request limits.")
    except (URLError, OSError):
        sys.exit("Network request failed. Check connectivity.")
    except RequestError as error:
        sys.exit(str(error))
    except (KeyError, TypeError, AttributeError, ValueError):
        sys.exit("Unexpected input format. Check the endpoint documentation.")

    print("Data provided by SoSoValue | https://sosovalue.com/developer" if args.live
          else "DEMO | Fictional data, no network request")
    print(url)
    if args.task == "financials":
        print("First disclosure filter only. Later restatements can be present.")
    print("\n".join(result) if result else "No matching observations.")


if __name__ == "__main__":
    main()
