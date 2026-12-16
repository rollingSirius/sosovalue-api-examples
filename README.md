# 用 SoSoValue API / MCP 做一个实际系统

从一个可运行的“市场监控与日报系统”开始。它覆盖三个常见需求：

| 场景 | 做出来是什么 | 使用的数据 |
| --- | --- | --- |
| ETF 资金流监控 | BTC / ETH 价格卡片、美国现货 ETF 最近交易日资金流、区间合计 | 币种字典、行情快照、ETF 汇总历史 |
| 自选资产新闻追踪 | BTC / ETH 最近 24 小时的相关新闻，保留新闻 ID、发布时间和原文入口 | 新闻的 `currency_id`、分类、语言和时间范围筛选 |
| 市场日报助手 | 同一批数据导出 Markdown 简报，或交给 MCP 客户端里的 AI 生成带来源的日报 | 上面三类数据及对应 MCP 工具 |

## 先把系统跑起来

进入 [market-monitor](market-monitor/README.md)，只需 Python 3.11+，不用安装前端依赖、配置数据库或启动 MCP 服务。

```bash
git clone https://github.com/sosovalue-open/sosovalue-api-examples.git
cd sosovalue-api-examples/market-monitor
python3 app.py --demo
```

打开 <http://127.0.0.1:8080>。演示模式会明确标注“全部数据为虚构样例”；接入个人 API Key 后，才会请求真实数据。

- [API 教程：从接口到监控页面与 Markdown 简报](market-monitor/README.md)
- [MCP 教程：让 AI 查询数据并生成带来源的市场日报](market-monitor/MCP-REPORT.md)

示例是独立的本机应用，不修改 MCP 服务或开放平台后端。它没有交易、真实邮件发送、后台推送或自动扣款逻辑。

## 读完后可以扩展什么

下面是基于这个案例继续开发的方向，**尚未在示例中实现**：

- 把 ETF 每个交易日的结果存入自己的数据库，做多日资金流对比。
- 在保存的新闻标题和正文上做关键词分类，并明确区分关键词命中与 AI 语义分类。
- 给已确认的用户配置价格或资金流阈值，再接自己的通知渠道。

历史返回总条次、新闻去重数、通知送达率都需要应用自己保存记录，不能从当前页数据倒推出过去的实际调用历史。
