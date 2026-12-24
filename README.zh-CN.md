# SoSoValue API 与 MCP 示例

[English](README.md) · **简体中文** · [接口文档](https://sosovalue.com/zh/developer/docs) · [获取 API Key](https://sosovalue.com/zh/developer/console/keys)

用 Python 在本机查看 BTC 和 ETH 行情、美国现货 ETF 资金流和相关新闻，或通过 MCP 让 AI 客户端生成附带来源的市场日报。

## 选择教程

| 想做什么 | 教程 | 运行条件 |
| --- | --- | --- |
| 查询美股批量行情、复权日线、季报、SPY 持仓和比特币 ETF 资金流 | [六个 Python 和 Postman 示例](stocks-and-etfs/README.zh-CN.md) | 离线用 Python 3.11 及以上，实时请求需个人 API Key |
| 在浏览器中查看行情、ETF 资金流和新闻 | [搭建市场监控面板](market-monitor/README.zh-CN.md) | Python 3.11 及以上 |
| 查看 JSON 快照或导出 Markdown 简报 | [导出简报](market-monitor/README.zh-CN.md#导出简报) | Python 3.11 及以上 |
| 让 AI 生成附带日期和来源链接的日报 | [用 MCP 生成市场日报](market-monitor/MCP-REPORT.zh-CN.md) | 支持 OAuth 的 MCP 客户端和个人 API Key |

## 运行离线演示

示例只用 Python 标准库。离线模式使用虚构数据，无需 API Key，也无需安装第三方依赖。

```bash
git clone https://github.com/sosovalue-open/sosovalue-api-examples.git
cd sosovalue-api-examples/market-monitor
python3 app.py --demo
```

打开[监控面板](http://127.0.0.1:8080/)对比两个资产，也可以在 [JSON 快照](http://127.0.0.1:8080/snapshot.json)中查看对应字段。

留意 ETF 资金流的最后一行。演示数据特意留空一天，因此该日数值和区间合计都显示为 `—`。[API 教程](market-monitor/README.zh-CN.md#读懂返回数据)解释了如何区分缺失值与零值。

Windows 下可以用 `py -3` 替换 `python3`。按 **Ctrl+C** 停止服务。

## 接入实时数据

- **Open API** · [在本机设置 API Key](market-monitor/README.zh-CN.md#接入开放平台)，去掉 `--demo` 后启动。每次重新采集 BTC 和 ETH 数据最多发起 7 次 API 请求。
- **MCP** · 在客户端连接 `https://mcp.sosovalue.com/mcp`，按[授权步骤和示例提示词](market-monitor/MCP-REPORT.zh-CN.md)生成日报。无需运行 Python 示例。

请勿将真实 API Key 放进源文件、截图、Issue 或 AI 对话。

## 开发中

- **新闻 Bot** · 跟踪自选资产的相关新闻。
- **ETF 资金流提醒** · 在 ETF 净流入或净流出达到设定阈值时通知用户。

## 添加示例

每个示例放在独立目录中，提供英文 `README.md`，写明用途、启动命令、预期结果和验证方法。演示数据使用虚构样例，密钥使用占位符。示例可以运行后，将链接加到首页教程列表。
