# SoSoValue 美股、ETF 与加密市场 API 示例

[English](README.md) · **简体中文** · [接口文档](https://sosovalue.com/zh/developer/docs) · [字段速查](https://github.com/sosovalue-open/.github/blob/main/README.md#简体中文速查) · [获取 API Key](https://sosovalue.com/zh/developer/console/keys?utm_source=github&utm_medium=referral&utm_campaign=developer_github&utm_content=examples_keys_zh)

一次查询 AAPL 和 NVDA，查看 SPY 持仓，或比较美国现货比特币 ETF 市场净流入与 IBIT 单基金流量。可以使用 Python 和 Postman 查看数据，也可以通过 MCP 接入 AI 客户端。

## 先跑两个离线示例

从当前分支的 **Code → Download ZIP** 下载并解压，在仓库根目录打开终端。使用 Python 3.11 或更高版本，无需安装第三方依赖。Windows 下可将 `python3` 换为 `py -3`。

```sh
python3 stocks-and-etfs/market.py quotes
python3 stocks-and-etfs/market.py ibit
```

两个命令都使用虚构数据。可以从输出中找到以下几行。

```text
NVDA.US unavailable
IBIT 2025-05-06 net_inflow=pending
IBIT 2025-05-05 net_inflow=0 USD
```

第一条命令在自选列表里保留了缺失报价的股票。第二条命令区分了尚未结算的资金流和已经公布的零值。

**发起一次实时请求。** 运行 `python3 stocks-and-etfs/market.py quotes --live`。若未配置本地密钥，按终端提示输入 API Key，输入时不会回显。这次请求消耗一次额度。详见[个人密钥与 Postman 配置](stocks-and-etfs/README.zh-CN.md#使用个人密钥)。

## 按任务选择示例

| 任务 | 入口 | 核对重点 |
| --- | --- | --- |
| 查询美股报价和日线 | [Python](stocks-and-etfs/README.zh-CN.md) · [Postman 集合](stocks-and-etfs/SoSoValue.postman_collection.json) | 缺失报价、隔夜交易日、拆股复权 |
| 核对 Backtesting.py 与 Backtrader 的输入 | [比较日线](stocks-and-etfs/README.zh-CN.md#如何把同一组美股日线导入-backtestingpy-与-backtrader) | 交易日期、非整数成交量和未定稿日线 |
| 用 bt 和 ffn 回测美股和 ETF | [安装日收盘价数据源（英文）](bt-ffn/README.md) | 不含结束日的日期区间、共同交易日和未定稿收盘价 |
| 在回测中使用季报 | [财报披露实验](stocks-and-etfs/us-stock-financials-lookahead.ipynb) | 期末日期、首次披露和后续修订 |
| 查询 SPY 持仓或比特币 ETF 资金流 | [六条请求](stocks-and-etfs/README.zh-CN.md) | 持仓日期、市场合计、单只基金流量 |
| 跟踪 BTC、ETH 行情和新闻 | [本地监控面板](market-monitor/README.zh-CN.md) · [导出简报](market-monitor/README.zh-CN.md#导出简报) | 覆盖范围、缺失值和缓存 |
| 让 AI 客户端通过 MCP 生成市场简报 | [连接客户端](market-monitor/MCP-REPORT.zh-CN.md) | OAuth 授权、来源链接和统计日期 |
| 离线检查接入代码 | [SoSoValue API 技能](https://github.com/sosovalue-open/sosovalue-developer-skills/blob/main/skills/sosovalue-api/SKILL.md) | 用脱敏样例检查鉴权、字段类型和错误处理 |

## 启动市场监控面板

仍在仓库根目录执行以下命令，然后打开[本地面板](http://127.0.0.1:8080/)。

```sh
python3 market-monitor/app.py --demo
```

可以在 [JSON 快照](http://127.0.0.1:8080/snapshot.json)里核对原始字段。按 **Ctrl+C** 停止服务。[切换到实时模式](market-monitor/README.zh-CN.md#接入开放平台)后，每次重新采集最多消耗 7 次请求。请勿把密钥放进代码、提示词或公开讨论。

## 运行测试

```sh
python3 -m unittest discover -s stocks-and-etfs
python3 -m unittest discover -s market-monitor
```

测试使用虚构数据。监控面板测试会在本机回环地址上启动服务。

## 开发中

- **新闻 Bot** · 跟踪自选资产的相关新闻。
- **ETF 资金流提醒** · 在 ETF 净流入或净流出达到设定阈值时通知用户。

## 添加示例

每个示例放在独立目录中，提供英文 `README.md`，写明用途、启动命令、预期结果和验证方法。演示数据使用虚构样例，密钥使用占位符。示例可以运行后，将链接加到首页教程列表。
