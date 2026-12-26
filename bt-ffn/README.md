# Backtest US stocks and ETFs with bt and ffn

Use [SoSoValue Develop](https://sosovalue.com/developer) as a daily price source for
[`ffn.get`](https://github.com/pmorissette/ffn/blob/master/docs/source/provider-contract.md)
and [`bt.get`](https://github.com/pmorissette/bt). The example registers a local
`sosovalue` provider through the `ffn.providers` entry point. Both libraries keep
their existing defaults.

## Run the backtest offline

Use a fresh Python 3.12 virtual environment. From the repository root, install
the example and run the tests. Installation downloads dependencies. The tests
use fictional prices and mock the HTTPS connection, so they need no API key.

```sh
python -m pip install "./bt-ffn[backtest]"
python -m unittest discover -s bt-ffn/tests -v
```

Expect five passing tests. One test runs a buy-and-hold backtest with equal
starting weights and no costs. On May 8, the fictional AAPL close is still
provisional. The test checks that IBIT's close remains visible on that date,
then stops at the last shared session, May 7.

| Symbol | May 4 close | Units | May 7 close | May 7 value |
| --- | ---: | ---: | ---: | ---: |
| AAPL.US | 100 | 5 | 106 | 530 |
| IBIT.US | 50 | 10 | 48 | 480 |

The final portfolio value is 1,010 on initial capital of 1,000. The test
checks that bt's index goes from 100 to 101.

## Request live daily closes

Configure `SOSO_API_KEY` privately in the process environment. See
[authentication](https://sosovalue.com/developer/docs/guide) and
[plan coverage](https://sosovalue.com/developer/pricing). Replace the dates with
a covered window. Each instrument uses at least one request. Each additional
page consumes another request.

```python
import bt

prices = bt.get(
    "AAPL.US,IBIT.US",
    provider="sosovalue",
    start="2026-05-04",
    end="2026-05-09",
    clean_tickers=False,
    common_dates=False,
)
print("Data provided by SoSoValue (https://sosovalue.com/developer)")
print(prices.tail())
```

For analysis without the backtest engine, install `./bt-ffn` and use
`ffn.get` with the same arguments. Keep `common_dates=False` while checking
missing values. Compare each index with the expected trading calendar, since
a session missing from both feeds will not appear in the combined prices.

## Interpret the data

- The provider accepts full US symbols and the default price or `:Close`.
  The [daily candles endpoint](https://sosovalue.com/developer/docs/reference/v3-candles)
  includes both dates. The provider subtracts one calendar day from ffn's
  exclusive `end` and uses the exchange-local `trade_date` as a timezone-free label.
- Official closes are back-adjusted for share changes and cash dividends.
  Treat them as a total-return series. Adding dividend payments again would
  double count them. Historical adjusted values can change after corporate actions.
- The provider skips provisional candles. It stops on coverage warnings,
  duplicate session dates, invalid closes and cursors that fail to advance.
  An empty series can mean no finalized observations in the requested range.
- Follow the [attribution guidelines](https://sosovalue.com/developer/legal/attribution)
  when displaying live data. Keep credentials out of notebooks and logs.
