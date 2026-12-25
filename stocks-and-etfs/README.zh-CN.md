# 用 Python 查询美股行情、财报、ETF 持仓和比特币 ETF 资金流

[全部示例](../README.zh-CN.md) · [English](README.md) · [Postman 请求集合](SoSoValue.postman_collection.json)

用 [market.py](market.py) 检查交易日、财报可用日、持仓日期和资金流结算状态。默认使用虚构数据，不需要密钥，也不会联网。打开实时模式后，每条命令只发送一次 GET 请求。

## 离线运行

在仓库根目录执行下列命令。需要 Python 3.11 或更新版本，无第三方依赖。Windows 可以用 `py -3` 替代 `python3`。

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

### 怎样一次查 AAPL 和 NVDA，并保留报价缺失的股票？

[批量报价](https://sosovalue.com/zh/developer/docs/reference/v3-batch-quotes)传入 `refs=AAPL.US,NVDA.US`。按输入代码逐个读取 `data.quotes[ref]`。即使 HTTP 200，也可能仅返回部分标的。示例刻意让英伟达没有报价，便于检查程序会不会把苹果的价格填错位置。

```text
AAPL.US USD last=100.00 overnight=101.00 at=2025-05-07T00:05:00Z overnight_trade_date=2025-05-07
NVDA.US unavailable
```

主报价 `last` 和隔夜价格 `overnight_price` 分开展示。接口可能保留上一次隔夜报价，展示时同时标出时间 `overnight_price_at` 和交易日期 `overnight_trade_date`。即使当前处于隔夜时段，个股也可能没有隔夜报价，此时保留缺失状态。缺少报价时先查 `warnings`，只对需要重试的标的单独处理。

### 怎样取得仅按拆股等股数变动调整的日线？

[AAPL 日线](https://sosovalue.com/zh/developer/docs/reference/v3-candles)示例传 `interval=1d`、`adjust=back` 和 `adjust_scope=split`，最多取 5 根日线，保留现金分红造成的缺口。按 `trade_date` 升序排列后再计算变化。离线演示会先显示 5 月 5 日，再显示 5 月 6 日。

### 如何把同一组美股日线导入 Backtesting.py 与 Backtrader？

[backtest_data.py](backtest_data.py) 使用虚构行情核对两套回测引擎的输入。这个示例需要额外依赖。进入 `stocks-and-etfs/`，在独立的 Python 3.12 虚拟环境中执行以下命令。

```sh
python -m pip install pandas==2.2.3 backtesting==0.6.6 backtrader==1.9.78.123
python backtest_data.py
```

脚本排除 5 月 9 日未定稿的日线。两套引擎读到的 2025 年 5 月 5 日至 8 日共四个交易日，以及每一天的开、高、低、收、成交量应完全一致。这里只校验数据导入，无需密钥或券商账户。

处理自己单一标的的日线响应时，将解码后的 `data` 对象传给 `daily_frame(data)`。函数按交易所的 `trade_date` 排序，保留复权后的非整数成交量。索引只表示交易日期，不能据此还原实际开盘时间、逐笔成交或订单簿。未定稿的日线待确认后重新获取。比较不同来源前先核对复权方式。

### 怎样判断研究日当天能看到哪份美股季报？

[财务报表](https://sosovalue.com/zh/developer/docs/reference/v3-financials)通过 `statement=income`、`period=quarterly` 和 `known_as_of` 筛选季度利润表。虚构示例中，3 月 31 日结束的季度在 5 月 1 日才能看到。把命令改为 `--as-of 2025-05-01`，会比前一天多一份财报。

输出分别展示财务期末、报告日、首次可见日和科目数量。此过滤器只能排除尚未首次披露的期间，后续重述值仍可能出现在原披露日期下，无法还原当时每个版本。实时模式未指定日期时使用本机当天，请选择套餐覆盖的日期。

**如果在开盘时筛选股票**，只有披露日期时无法确定财报是否已在开盘前发布。[四个观察日的英文 Python 实验](us-stock-financials-lookahead.ipynb)采用保守规则，取前一个自然日作为包含在内的截止日。在 Python 3 内核中离线运行全部单元格，按季度末计算会命中 4 次，按首次披露并保留原值会命中 1 次，原值被后续修订覆盖后会变成 0 次。

例如，虚构公司的季度营收最初为 120，后来更正为 108。以 110 为门槛，5 月 2 日开盘时能看到的原值达标，后来修订的数值却不达标。为了复现当时的判断，需同时保留披露时间和各个版本的数值。

### 怎样查 SPY 成分股、权重和持仓日期？

[SPY 持仓](https://sosovalue.com/zh/developer/docs/reference/v3-holdings)示例最多展示 5 条记录，读取 `held_symbol`、原始权重 `weight` 和持仓日期 `as_of`。权重缺失时显示不可用。这几条样本不能代表整个组合，也不能用于还原历史标普 500 指数成分。

### 美国现货比特币 ETF 市场净流入和 IBIT 单只基金有何区别？

| 数据 | 字段 | 处理方式 |
| --- | --- | --- |
| [美国 BTC ETF 市场合计](https://sosovalue.com/zh/developer/docs/reference/etf-summary-history) | `total_net_inflow` | 按交易日查看美元净流入，负值为净流出 |
| [IBIT 单基金历史](https://sosovalue.com/zh/developer/docs/reference/etf-history) | `net_inflow` | 最新一行可能因 T+1 尚未结算而为空 |

离线例子保留最新行的待结算状态和上一个交易日的零值，较早日期缺失时显示不可用。如需[已结算快照](https://sosovalue.com/zh/developer/docs/reference/etf-market-snapshot)，先核对快照日期。

## 使用个人密钥

在[密钥管理页](https://sosovalue.com/zh/developer/console/keys?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=setup_zh)创建个人密钥。进入 `stocks-and-etfs/` 目录后运行以下命令。

```sh
python3 market.py quotes --live
```

程序依次读取本地环境变量 `SOSO_API_KEY` 和 `SOSOVALUE_API_KEY`。后者也能用于市场监控面板。两者均未配置时，在终端按提示输入密钥，输入不会回显。非交互环境请预先设置私有环境变量。

成功后会看到数据来源、请求网址和每只股票的结果。每次实时运行发送一次 GET，密钥仅通过 `x-soso-api-key` 请求头提交。调用失败时程序停止。遇到 HTTP 401 请检查密钥，403 请检查访问权限，429 请检查请求频率和剩余额度。不要把密钥放进代码、公开讨论、截图或共享工作区。

### 用 Postman 发送同一条请求

1. 将[集合](SoSoValue.postman_collection.json)导入私有工作区，在本地设置 `SOSO_API_KEY`。
2. 发送 **US stock quotes and overnight prices**，检查响应测试结果，以及是否有个别股票缺失的警告。
3. 财报请求默认不限定披露日期。需要验证首次披露日时，在 **Params → known_as_of** 填入套餐覆盖的日期（`YYYY-MM-DD`）并勾选该参数。用于回测前请检查响应中的警告。

使用真实数据前请核对[套餐权限](https://sosovalue.com/zh/developer/pricing)、[署名指南](https://sosovalue.com/zh/developer/legal/attribution)和[使用条款](https://sosovalue.com/zh/developer/legal/terms)。仅在取得相应权限后对外分享数据。
