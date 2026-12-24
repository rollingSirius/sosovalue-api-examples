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

[批量报价](https://sosovalue.com/zh/developer/docs/reference/v3-batch-quotes?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=quotes_zh)传入 `refs=AAPL.US,NVDA.US`。按输入代码逐个读取 `data.quotes[ref]`。即使 HTTP 200，也可能仅返回部分标的。示例刻意让英伟达没有报价，便于检查程序会不会把苹果的价格填错位置。

```text
AAPL.US USD last=100.00 overnight=101.00 at=2025-05-07T00:05:00Z
NVDA.US unavailable
```

主报价 `last` 和隔夜价格 `overnight_price` 分开展示。隔夜时间看 `overnight_price_at`。缺少报价时先查 `warnings`，只对需要重试的标的单独处理。

### 怎样取得仅按拆股等股数变动调整的日线？

[AAPL 日线](https://sosovalue.com/zh/developer/docs/reference/v3-candles?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=candles_zh)示例传 `interval=1d`、`adjust=back` 和 `adjust_scope=split`，最多取 5 根日线，保留现金分红造成的缺口。按 `trade_date` 升序排列后再计算变化。离线演示会先显示 5 月 5 日，再显示 5 月 6 日。

### 怎样判断研究日当天能看到哪份美股季报？

[财务报表](https://sosovalue.com/zh/developer/docs/reference/v3-financials?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=financials_zh)通过 `statement=income`、`period=quarterly` 和 `known_as_of` 筛选季度利润表。虚构示例中，3 月 31 日结束的季度在 5 月 1 日才能看到。把命令改为 `--as-of 2025-05-01`，会比前一天多一份财报。

输出分别展示财务期末、报告日、首次可见日和科目数量。此过滤器只能排除尚未首次披露的期间，后续重述值仍可能出现在原披露日期下，无法还原当时每个版本。实时模式未指定日期时使用本机当天，请选择套餐覆盖的日期。

### 怎样查 SPY 成分股、权重和持仓日期？

[SPY 持仓](https://sosovalue.com/zh/developer/docs/reference/v3-holdings?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=holdings_zh)示例最多展示 5 条记录，读取 `held_symbol`、原始权重 `weight` 和持仓日期 `as_of`。权重缺失时显示不可用。这几条样本不能代表整个组合，也不能用于还原历史标普 500 指数成分。

### 美国现货比特币 ETF 市场净流入和 IBIT 单只基金有何区别？

| 数据 | 字段 | 处理方式 |
| --- | --- | --- |
| [美国 BTC ETF 市场合计](https://sosovalue.com/zh/developer/docs/reference/etf-summary-history?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=flows_zh) | `total_net_inflow` | 按交易日查看美元净流入，负值为净流出 |
| [IBIT 单基金历史](https://sosovalue.com/zh/developer/docs/reference/etf-history?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=ibit_zh) | `net_inflow` | 最新一行可能因 T+1 尚未结算而为空 |

离线例子保留最新行的待结算状态和上一个交易日的零值，较早日期缺失时显示不可用。如需[已结算快照](https://sosovalue.com/zh/developer/docs/reference/etf-market-snapshot)，先核对快照日期。

## 使用个人密钥

按[快速开始](https://sosovalue.com/zh/developer/docs?utm_source=github&utm_medium=referral&utm_campaign=stocks_etfs&utm_content=setup_zh)获取个人密钥，在本机私有环境设置 `SOSO_API_KEY`。脚本也兼容原市场面板的 `SOSOVALUE_API_KEY`。请求仅通过 `x-soso-api-key` 请求头携带密钥。不要将密钥写入链接、聊天、代码、截图或 Issue。

```sh
python3 market.py quotes --live
```

每次实时运行会消耗请求额度。执行失败就停止，不会用虚构数据填补。使用 Postman 时把[集合](SoSoValue.postman_collection.json)导入私有工作区，设置同名本地环境变量 `SOSO_API_KEY`，逐条发送。财报请求先修改查询截止日。集合包含响应检查，没有保存实际返回数据。

使用真实数据前请核对[套餐权限](https://sosovalue.com/zh/developer/pricing)、[署名指南](https://sosovalue.com/zh/developer/legal/attribution)和[使用条款](https://sosovalue.com/zh/developer/legal/terms)。仅在取得相应权限后对外分享数据。
