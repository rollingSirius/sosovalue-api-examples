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

### Which quarterly statements were available on a research date?

The [income statement request](https://sosovalue.com/developer/docs/reference/v3-financials) uses `statement=income`, `period=quarterly` and `known_as_of`. In the demo, a quarter ending March 31 becomes available on May 1. Run again with `--as-of 2025-05-01` to see both quarters. The output shows the period end, report date, date first known and number of available line items.

This filter addresses first disclosure only. Later restatements may appear under the original disclosure date. It cannot reconstruct an exact historical filing vintage. In live mode, omitting the cutoff uses your machine's current date. Use a date within your plan's coverage.

**At the market open**, a disclosure with only a date may still be hours away. The [four-date Python notebook](us-stock-financials-lookahead.ipynb) uses the previous calendar day as an inclusive cutoff. Run all cells offline in a Python 3 kernel. The same fictional screen matches 4 times using the period end, once using the original disclosure and zero times after a later revision overwrites the original amount.

### What does SPY hold and when was the snapshot taken?

The [SPY holdings request](https://sosovalue.com/developer/docs/reference/v3-holdings) prints up to five records with `held_symbol`, raw `weight` and `as_of`. An unknown weight stays unavailable. The holding date belongs to the observation. This sample cannot establish the full portfolio or historical S&P 500 membership.

### How do US spot Bitcoin ETF flows differ from IBIT flows?

| Request | Field | Interpretation |
| --- | --- | --- |
| [US BTC market](https://sosovalue.com/developer/docs/reference/etf-summary-history) | `total_net_inflow` | Net USD flow across the selected market on each trading date. Negative means net outflow. |
| [IBIT history](https://sosovalue.com/developer/docs/reference/etf-history) | `net_inflow` | One fund. The latest observation can be null pending T+1 settlement. |

The fictional IBIT example keeps the newest null pending and preserves the previous day's reported zero. Older missing amounts are marked unavailable. For a [settled snapshot](https://sosovalue.com/developer/docs/reference/etf-market-snapshot), compare the observation date before combining results.

## Try one live request

Get a key from the [developer platform](https://sosovalue.com/developer/docs?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=setup_en). Set `SOSO_API_KEY` in a private local environment. The script also accepts the market monitor's `SOSOVALUE_API_KEY` as a fallback. It sends the key only in the `x-soso-api-key` header. Never share the key or paste it into a URL, prompt, screenshot or issue.

```sh
python3 market.py quotes --live
```

Each live invocation makes one GET and uses your account quota. A failure stops the script. It never substitutes demo observations. For Postman, import the [collection](SoSoValue.postman_collection.json) into a private workspace. Set a local environment variable named `SOSO_API_KEY` and send one request at a time. Adjust the financials cutoff before sending. The collection includes response checks and no saved responses.

Check [plan limits](https://sosovalue.com/developer/pricing), [source credit](https://sosovalue.com/developer/legal/attribution) and [API terms](https://sosovalue.com/developer/legal/terms) before using live data. Keep results private unless your usage rights permit sharing.
