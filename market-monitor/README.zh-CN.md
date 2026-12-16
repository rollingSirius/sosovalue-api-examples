# 搭建 BTC 和 ETH 市场监控面板

[全部示例](../README.zh-CN.md) · [English](README.md) · **简体中文** · [MCP 日报教程](MCP-REPORT.zh-CN.md)

用一个本机网页同时查看 BTC 和 ETH 行情、美国现货 ETF 资金流和相关新闻。面板、JSON 和 Markdown 简报共用一份数据快照。

[app.py](app.py) 负责采集、缓存和渲染，[index.html](index.html) 提供页面布局。只需 **Python 3.11 及以上版本**和标准库。

## 运行离线演示

在仓库根目录执行以下命令。

```bash
cd market-monitor
python3 app.py --demo
```

打开 <http://127.0.0.1:8080/>。页面顶部应显示「离线演示」。所有数值和新闻均为虚构样例，程序不会读取 API Key。

| 区域 | 预期结果 |
| --- | --- |
| 价格与 24 小时涨跌幅 | BTC 为 100,000 美元，ETH 为 3,000 美元，涨幅均为 1.23% |
| 美国现货 ETF 资金流 | 每个资产显示 3 个交易日，最后一天缺少净流入值 |
| 最近 24 小时相关新闻 | 每个资产有一条带演示 ID 的虚构新闻 |

如果端口被占用，执行 `python3 app.py --demo --port 8081`。Windows 可用 `py -3` 替换 `python3`。按 **Ctrl+C** 停止服务。后续命令都在 `market-monitor/` 目录执行。

## 接入开放平台

在 [API Keys 页面](https://sosovalue.com/zh/developer/console/keys)获取个人 Key。停止演示服务，根据终端类型选择一组命令，在隐藏输入提示下粘贴 Key。

**Bash 或 Zsh**

```bash
{
  printf 'SoSoValue API key (hidden) '
  IFS= read -rs SOSOVALUE_API_KEY
  printf '\n'
  export SOSOVALUE_API_KEY
  python3 app.py
}
```

**PowerShell 7.1 及以上**

```powershell
$env:SOSOVALUE_API_KEY = Read-Host "SoSoValue API key" -MaskInput
py -3 app.py
```

刷新面板，确认顶部显示「实时 API」。Python 从环境变量 `SOSOVALUE_API_KEY` 读取密钥，通过请求头 `x-soso-api-key` 发往生产地址 `https://openapi.sosovalue.com/openapi`。程序不会自动加载 `.env` 文件。

服务只监听 `127.0.0.1`。请保持本机访问，避免他人占用你的 API 额度。停止服务后，在 Bash 或 Zsh 中运行 `unset SOSOVALUE_API_KEY` 清除变量。PowerShell 使用 `Remove-Item Env:SOSOVALUE_API_KEY`。

## 一次采集会请求哪些接口

程序先查币种字典，然后并行获取每个资产的行情、ETF 历史和新闻。

| 接口 | 参数 | 用途 |
| --- | --- | --- |
| `GET /v1/currencies` | 无 | 查出 BTC 和 ETH 唯一对应的 `currency_id` |
| `GET /v1/currencies/{currency_id}/market-snapshot` | 每次传一个币种 ID | 获取价格、24 小时涨跌幅、市值和成交额 |
| `GET /v1/etfs/summary-history` | 分别传 `symbol=BTC` 和 `symbol=ETH`，另传 `country_code=US`、`limit=7` | 获取最近最多 7 个交易日的美元净流入 |
| `GET /v1/news` | `currency_id`、`category=1`、`language=zh`、`page=1`、`page_size=5`、`start_time`、`end_time` | 每个资产获取最近 24 小时内最多 5 条中文新闻 |

每次采集最多发起 **7 次 HTTP 请求**。服务会缓存快照 60 秒，期间刷新页面、下载简报或查看 JSON 都会复用它。缓存到期后，下一次访问触发重新采集。页面不会自动轮询。

## 读懂返回数据

**币种 ID**。匹配 `symbol` 时忽略大小写，且只接受唯一的精确匹配。建议全程使用字符串保存 ID，避免 JavaScript 数值精度损失。

**价格与百分比**。以这条虚构的行情为例。

```json
{"price":"100000","change_pct_24h":"0.0123","marketcap":null}
```

页面显示价格 **$100,000.00**、涨幅 **+1.23%**、市值 **—**。只有小数比例需要乘以 100。金额计算和展示使用 Python 的 `Decimal`。

**ETF 资金流**。演示中 1 月 2 日净流入 1,200 万美元，1 月 5 日净流出 300 万美元，1 月 6 日缺失。相加得到的 900 万美元仅覆盖前两天。为了避免误读，三天合计显示为 `—`。如果第三天实际披露为零，则正常计入合计。最新交易日取自接口的 `date`，与数据采集时间分开显示。

**新闻**。起止时间使用 UTC 毫秒时间戳，页面将 `release_time` 转成 UTC 时间，并在有来源时提供原文链接。需要英文新闻时，可将 `Monitor.collect()` 中的 `"language": "zh"` 改为 `"language": "en"`。面板和简报的界面文字仍为中文。

## 导出简报

服务使用默认端口时，可以直接打开以下地址。

| 本机入口 | 内容 |
| --- | --- |
| [监控面板](http://127.0.0.1:8080/) | 两个资产的行情、ETF 和新闻 |
| [JSON 快照](http://127.0.0.1:8080/snapshot.json) | 结构化数据、采集时间和各模块的错误信息 |
| [Markdown 简报](http://127.0.0.1:8080/report.md) | 从当前快照生成的可下载报告 |

也可以在 `market-monitor/` 目录中选择一条命令生成简报。每次命令都会启动独立进程，使用自己的快照。

```bash
# 离线演示
python3 app.py --demo --report demo.md

# 实时采集，需提前设置 SOSOVALUE_API_KEY
python3 app.py --report live.md
```

如果接口请求失败，程序会把错误写入报告并返回非零退出码。定时执行时，请先检查退出码再分发简报。需要 AI 解读数据时，参见 [MCP 日报教程](MCP-REPORT.zh-CN.md)。

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 启动时提示缺少 Key | 在同一个终端设置环境变量，或使用 `--demo` |
| HTTP 401 或 403 | 检查个人 Key 状态和账号权限 |
| HTTP 429 | 检查可用额度、请求频率，稍后再试 |
| HTTP 503 或超时 | 等待缓存过期后刷新，其他成功模块仍可查看 |
| HTTP 200，但 `code` 非零 | 根据[接口文档](https://sosovalue.com/zh/developer/docs)核对业务错误 |
| 没有记录 | 查看 JSON 中对应模块的 `error` 字段。成功返回空列表时，该字段为 `null` |

## 测试与扩展

在 `market-monitor/` 下运行[离线测试](test_app.py)。

```bash
python3 -m unittest discover -s . -p 'test_app.py' -v
```

要增加币种，可修改 [app.py](app.py) 的 `SYMBOLS`，并确认对应的美国现货 ETF 是否有历史数据。长期保存快照时，可用 `(symbol, country_code, date)` 去重 ETF 记录、用 `id` 去重新闻。如果还需要统计新闻返回总条次，请额外保存每次请求返回的 ID 列表。
