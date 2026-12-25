# US stock data, ETF holdings and Bitcoin ETF flows in Python

[All examples](../README.md) · [简体中文](README.zh-CN.md) · [Postman collection](SoSoValue.postman_collection.json)

How do you keep a missing symbol in a stock watchlist, check when a quarterly report became available, or tell the difference between a fund holding and a cash flow? Try one request at a time in [market.py](market.py). Each example works offline with fictional inputs. Live mode requires a personal key.

## Try the six examples

Run these commands from the repository root with Python 3.11 or newer. No packages or network access are needed. On Windows use `py -3` instead of `python3`.

```sh
cd stocks-and-etfs
python3 market.py quotes
python3 market.py candles
python3 market.py financials --as-of 2025-04-30
python3 market.py holdings
python3 market.py flows
python3 market.py ibit
python3 -m unittest -v
```

### How do I match batch stock quotes to AAPL and NVDA?

[Batch quotes](https://sosovalue.com/developer/docs/reference/v3-batch-quotes) return a map keyed by the exact input references. Request `refs=AAPL.US,NVDA.US`. Iterate over your input list and look up each key in `data.quotes`. An HTTP 200 can include warnings and only part of the watchlist. The demo intentionally omits NVDA.

```text
AAPL.US USD last=100.00 overnight=101.00 at=2025-05-07T00:05:00Z overnight_trade_date=2025-05-07
NVDA.US unavailable
```

Preserve `last` separately from `overnight_price`. The API may retain an earlier overnight quote. Show its `overnight_price_at` and `overnight_trade_date` together so a reader can see which session it belongs to. A missing overnight price stays unavailable even during an overnight session. Check `warnings` before retrying individual unresolved symbols.

### How can I get split-adjusted daily closes?

The [AAPL candle request](https://sosovalue.com/developer/docs/reference/v3-candles) asks for up to five daily bars. With `adjust=back&adjust_scope=split`, cash dividend gaps remain. Sort by `trade_date` before comparing consecutive observations. The demo prints May 5 before May 6 even though the array arrived newest first.

### How can I load the same daily prices into Backtesting.py and Backtrader?

[backtest_data.py](backtest_data.py) runs an optional import check with fictional US equity bars. From `stocks-and-etfs/`, use a separate Python 3.12 virtual environment and run the following commands.

```sh
python -m pip install pandas==2.2.3 backtesting==0.6.6 backtrader==1.9.78.123
python backtest_data.py
```

The script drops the provisional May 9 bar. Both engines should report matching dates and OHLCV values for the four sessions from May 5 to May 8, 2025. No API key or brokerage account is involved. This checks data import only.

For your own single-instrument daily response, pass the decoded `data` object to `daily_frame(data)`. It indexes rows by the exchange's `trade_date`, sorts them and preserves fractional volume. The timestamp is a session label. Daily bars cannot reproduce the opening time, individual trades or order book. Re-fetch provisional bars after finalization. Confirm the adjustment settings before comparing different feeds.

### Which quarterly statements were available on a research date?

The [income statement request](https://sosovalue.com/developer/docs/reference/v3-financials) uses `statement=income`, `period=quarterly` and `known_as_of`. In the demo, a quarter ending March 31 becomes available on May 1. Run again with `--as-of 2025-05-01` to see both quarters. The output shows the period end, report date, date first known and number of available line items.

This filter addresses first disclosure only. Later restatements may appear under the original disclosure date. It cannot reconstruct an exact historical filing vintage. In live mode, omitting the cutoff uses your machine's current date. Use a date within your plan's coverage.

**At the market open**, a disclosure with only a date may still be hours away. The [four-date Python notebook](us-stock-financials-lookahead.ipynb) uses the previous calendar day as an inclusive cutoff. [Open in Colab](https://colab.research.google.com/github/sosovalue-open/sosovalue-api-examples/blob/main/stocks-and-etfs/us-stock-financials-lookahead.ipynb) or run all cells offline in a Python 3 kernel. The same fictional screen matches 4 times using the period end, once using the original disclosure and zero times after a later revision overwrites the original amount.

### What does SPY hold and when was the snapshot taken?

The [SPY holdings request](https://sosovalue.com/developer/docs/reference/v3-holdings) prints up to five records with `held_symbol`, raw `weight` and `as_of`. An unknown weight stays unavailable. The holding date belongs to the observation. This sample cannot establish the full portfolio or historical S&P 500 membership.

### How do US spot Bitcoin ETF flows differ from IBIT flows?

| Request | Field | Interpretation |
| --- | --- | --- |
| [US BTC market](https://sosovalue.com/developer/docs/reference/etf-summary-history) | `total_net_inflow` | Net USD flow across the selected market on each trading date. Negative means net outflow. |
| [IBIT history](https://sosovalue.com/developer/docs/reference/etf-history) | `net_inflow` | One fund. The latest observation can be null pending T+1 settlement. |

The fictional IBIT example keeps the newest null pending and preserves the previous day's reported zero. Older missing amounts are marked unavailable. For a [settled snapshot](https://sosovalue.com/developer/docs/reference/etf-market-snapshot), compare the observation date before combining results.

## Try one live request

Open [API Keys](https://sosovalue.com/developer/console/keys?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=setup_en) and create a personal key. From `stocks-and-etfs/`, run the command below.

```sh
python3 market.py quotes --live
```

If neither `SOSO_API_KEY` nor `SOSOVALUE_API_KEY` is set, enter the key at the hidden terminal prompt. The script checks those local variables in that order. The second one also works with the market monitor. When running without a terminal, set one in a private environment.

Expect a source credit, the request URL and one line per symbol. Each live command sends one GET with the key in the `x-soso-api-key` header. If the API reports an error, the script stops. For HTTP 401 check the key, for 403 check access and for 429 check the request rate and remaining quota. Keep credentials out of code, issues, screenshots and shared workspaces.

### Try the same request in Postman

1. Import [the collection](SoSoValue.postman_collection.json) into a private workspace and define a local `SOSO_API_KEY` value.
2. Send **US stock quotes and overnight prices**. Check the response tests and look for warnings about missing symbols.
3. For financials, the first request has no date filter. To test first disclosure, enter a covered date (`YYYY-MM-DD`) in **Params → known_as_of** and enable it. Inspect the response warnings before using the results in a backtest.

Check [plan limits](https://sosovalue.com/developer/pricing), [source credit](https://sosovalue.com/developer/legal/attribution) and [API terms](https://sosovalue.com/developer/legal/terms) before using live data. Keep results private unless your usage rights permit sharing.
