# SoSoValue API examples for US stocks, ETFs and crypto

**English** · [简体中文](README.zh-CN.md) · [API reference](https://sosovalue.com/developer/docs) · [Field guide](https://github.com/sosovalue-open/.github) · [Get an API key](https://sosovalue.com/developer/console/keys?utm_source=github&utm_medium=referral&utm_campaign=developer_github&utm_content=examples_keys_en)

Fetch AAPL and NVDA in one request, check SPY holdings or compare US spot Bitcoin ETF flows with IBIT. Use Python or Postman to inspect the data, or connect an AI client through the Model Context Protocol (MCP).

## Start with two offline examples

Download this branch from **Code → Download ZIP**, extract it and open the repository folder in a terminal. Use Python 3.11+ with no extra packages. On Windows, replace `python3` with `py -3`.

```sh
python3 stocks-and-etfs/market.py quotes
python3 stocks-and-etfs/market.py ibit
```

Both commands use fictional data. Look for these lines in the output.

```text
NVDA.US unavailable
IBIT 2025-05-06 net_inflow=pending
IBIT 2025-05-05 net_inflow=0 USD
```

The watchlist keeps a missing symbol. The flow example preserves a reported zero while the latest amount is pending.

**Try one live request.** Run `python3 stocks-and-etfs/market.py quotes --live` and enter your key at the hidden prompt if no local key is configured. This uses one request from your quota. See [key handling and Postman setup](stocks-and-etfs/README.md#try-one-live-request).

## Choose a task

| Task | Example | What to check |
| --- | --- | --- |
| Fetch US stock quotes and daily closes | [Python](stocks-and-etfs/README.md) · [Postman collection](stocks-and-etfs/SoSoValue.postman_collection.json) | Missing symbols, overnight trading dates and split adjustments |
| Check Backtesting.py and Backtrader inputs | [Compare daily bars](stocks-and-etfs/README.md#how-can-i-load-the-same-daily-prices-into-backtestingpy-and-backtrader) | Session dates, fractional volume and preliminary bars |
| Run a stock and ETF backtest with bt and ffn | [Install the daily close provider](bt-ffn/README.md) | Exclusive end dates, common trading sessions and provisional closes |
| Align financials to a backtest date | [Run the disclosure notebook](stocks-and-etfs/us-stock-financials-lookahead.ipynb) | Quarter end, first disclosure and subsequent restatements |
| Check SPY holdings or Bitcoin ETF flows | [Six requests](stocks-and-etfs/README.md) | Holding dates, market totals and single-fund flows |
| Track BTC, ETH and news | [Build a dashboard](market-monitor/README.md) · [Export a report](market-monitor/README.md#export-a-report) | Coverage, missing observations and caching |
| Generate a market brief through MCP | [Connect an AI client](market-monitor/MCP-REPORT.md) | OAuth, source links and reporting dates |
| Review integration code offline | [SoSoValue API skill](https://github.com/sosovalue-open/sosovalue-developer-skills/blob/main/skills/sosovalue-api/SKILL.md) | Authentication, field types and error handling using redacted samples |

## Run the market monitor

From the same repository folder, start the demo and open [the dashboard](http://127.0.0.1:8080/). The dashboard and exported brief use Simplified Chinese.

```sh
python3 market-monitor/app.py --demo
```

The [JSON snapshot](http://127.0.0.1:8080/snapshot.json) contains the underlying fields. Press **Ctrl+C** to stop. A [live dashboard refresh](market-monitor/README.md#connect-to-the-open-api) can use up to seven requests. Keep API keys out of source files, prompts and issues.

## Run the tests

```sh
python3 -m unittest discover -s stocks-and-etfs
python3 -m unittest discover -s market-monitor
```

The tests use fictional responses. The monitor suite starts a local server on the loopback interface.

## In progress

- **News bot** — Follow news for a watchlist of assets.
- **ETF flow alerts** — Get notified when ETF net flows cross a threshold.

## Add an example

Give each example its own directory. Include an English `README.md` with the use case, setup commands, expected output, and a way to test it. Use fictional data for demos and placeholders for credentials. Link the working example in the table above.
