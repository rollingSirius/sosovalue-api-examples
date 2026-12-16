# Build a BTC and ETH market monitor

[All examples](../README.md) · **English** · [简体中文](README.zh-CN.md) · [MCP tutorial](MCP-REPORT.md)

Build a local dashboard that combines price snapshots, US spot ETF flows, and asset-specific news. The dashboard, JSON view, and Markdown brief all read from the same snapshot.

[app.py](app.py) handles data collection, caching, and rendering. [index.html](index.html) provides the layout. You only need **Python 3.11+** and its standard library.

## Start offline

Run these commands from the repository root.

```bash
cd market-monitor
python3 app.py --demo
```

Open <http://127.0.0.1:8080/>. The banner **离线演示** identifies the offline demo. All values and headlines are fictional. The demo never reads an API key.

| Dashboard label | What to look for |
| --- | --- |
| 24h | BTC at USD 100,000.00 and ETH at USD 3,000.00, both up 1.23% |
| 美国现货 ETF 资金流 | Three trading dates per asset, with the final flow missing |
| 最近 24 小时相关新闻 | One fictional headline per asset with a demo ID |

Use `python3 app.py --demo --port 8081` if port 8080 is busy. Replace `python3` with `py -3` on Windows. Press **Ctrl+C** to stop the server. Run the remaining commands from `market-monitor/`.

## Connect to the Open API

Get a personal key from the [API Keys page](https://sosovalue.com/en/developer/console/keys). Stop the demo, then run the commands for your shell. Enter your key at the hidden prompt.

**Bash or Zsh**

```bash
{
  printf 'SoSoValue API key (hidden) '
  IFS= read -rs SOSOVALUE_API_KEY
  printf '\n'
  export SOSOVALUE_API_KEY
  python3 app.py
}
```

**PowerShell 7.1+**

```powershell
$env:SOSOVALUE_API_KEY = Read-Host "SoSoValue API key" -MaskInput
py -3 app.py
```

Refresh the dashboard and look for **实时 API**. The Python process reads `SOSOVALUE_API_KEY` from the environment and sends it in the `x-soso-api-key` header to `https://openapi.sosovalue.com/openapi`. The app does not load `.env` files.

The server listens on `127.0.0.1`. Keep it local so other people cannot use your API quota. When you finish, stop the server and clear the variable with `unset SOSOVALUE_API_KEY` in Bash or Zsh, or `Remove-Item Env:SOSOVALUE_API_KEY` in PowerShell.

## Follow a snapshot through the API

The first request resolves the asset IDs. For each matched asset, the monitor then fetches a quote, ETF history, and news in parallel.

| Request | Parameters | Result |
| --- | --- | --- |
| `GET /v1/currencies` | None | Resolve BTC and ETH to unique `currency_id` values |
| `GET /v1/currencies/{currency_id}/market-snapshot` | One ID per request | Price, 24-hour change, market cap, and turnover |
| `GET /v1/etfs/summary-history` | `symbol=BTC` or `symbol=ETH`, `country_code=US`, `limit=7` | Up to seven trading days of net flows in USD |
| `GET /v1/news` | `currency_id`, `category=1`, `language=zh`, `page=1`, `page_size=5`, `start_time`, `end_time` | Up to five Chinese headlines per asset from the last 24 hours |

A fresh snapshot makes up to **seven HTTP requests**. The server reuses it for 60 seconds. Reloading the page within that window returns the cached result. After it expires, the next visit triggers a new collection. The page never polls in the background.

## Read the results

**Asset IDs.** The monitor matches symbols case-insensitively and requires exactly one match. Keep IDs as strings so JavaScript can represent them exactly.

**Prices and percentages.** This fictional quote illustrates the units.

```json
{"price":"100000","change_pct_24h":"0.0123","marketcap":null}
```

It renders as **$100,000.00**, **+1.23%**, and **—**. Multiply only the fractional change by 100. The monitor uses Python’s `Decimal` for amounts and totals.

**ETF flows.** In the demo, January 2 has a USD 12 million inflow, January 5 has a USD 3 million outflow, and January 6 has no value. A sum of USD 9 million would cover only two dates. The monitor leaves the three-day total blank (`—`) until every returned row has a value. A real zero counts toward the total. The latest trading day comes from `date`, independently of when you collect the data.

**News.** The request uses UTC epoch milliseconds for the start and end of the 24-hour window. The dashboard displays `release_time` in UTC and links to the source when available. To request English headlines, change `"language": "zh"` to `"language": "en"` in `Monitor.collect()`. The interface and report labels remain in Chinese.

## Export a report

While the server is running, use these links at the default port.

| Local route | What you get |
| --- | --- |
| [Dashboard](http://127.0.0.1:8080/) | Two asset cards with price, ETF flows, and headlines |
| [JSON snapshot](http://127.0.0.1:8080/snapshot.json) | Structured results, collection time, and per-section errors |
| [Markdown brief](http://127.0.0.1:8080/report.md) | A downloadable report from the current snapshot |

For a one-time export, run either command in `market-monitor/`. Each starts a separate process with its own snapshot.

```bash
# Offline sample
python3 app.py --demo --report demo.md

# Live data, with SOSOVALUE_API_KEY set
python3 app.py --report live.md
```

The script writes a report even when a data request fails. Check the exit code before distributing it. A nonzero code indicates an error. To have an AI client interpret the data, follow the [MCP tutorial](MCP-REPORT.md).

## Troubleshoot

| Symptom | What to check |
| --- | --- |
| Missing key on startup | Set the variable in the same shell or use `--demo`. |
| HTTP 401 or 403 | Check your key and account access in the developer console. |
| HTTP 429 | Check usage and rate limits before retrying. |
| HTTP 503 or timeout | Wait for the cache to expire and refresh. Other successful sections remain visible. |
| HTTP 200 with a nonzero `code` | Look up the application error in the [API reference](https://sosovalue.com/en/developer/docs). |
| No results | Inspect the section’s `error` field in the JSON snapshot. A successful empty list has a null error. |

## Test and extend

Run the [offline tests](test_app.py) from `market-monitor/`.

```bash
python3 -m unittest discover -s . -p 'test_app.py' -v
```

To track another asset, edit `SYMBOLS` in [app.py](app.py) and check whether US spot ETF history exists for it. If you store snapshots over time, deduplicate ETF records by `(symbol, country_code, date)` and news articles by `id`. Record each returned ID separately if you also need to count repeated appearances.
