# API 实战：市场监控与日报系统

目标：用 SoSoValue Open API 做一个本机可运行的网页，查看 BTC / ETH 行情、美国现货 ETF 资金流、相关新闻，并导出 Markdown 简报。

这个案例不用数据库、第三方 Python 包、前端构建工具或 LLM。核心文件只有 [app.py](app.py) 和 [index.html](index.html)。如果想让 AI 自己查询、整理数据，再看 [MCP 日报教程](MCP-REPORT.md)。

## 1. 先看运行效果

需要 Python 3.11+。在仓库根目录执行：

```bash
cd market-monitor
python3 app.py --demo
```

Windows 可将 `python3` 换成 `py -3`。打开 <http://127.0.0.1:8080>：

- BTC / ETH 各一张卡片：价格、24h 涨跌幅、市值、成交额。
- ETF 区域：每天一根资金流条，正值表示净流入、负值表示净流出；显示返回交易日数和合计。
- 新闻区域：关联资产、最近 24 小时、最多 5 条；显示发布时间和新闻 ID，有来源地址时提供原文入口。
- 顶部可刷新、下载 Markdown 简报、查看本次采集 JSON。

**`--demo` 是完全离线、虚构的数据**，不会调用接口，也不会读取 API Key。样例特意保留了一天 ETF 空值，用于观察 `—` 和“有缺失时不计算合计”的展示。它不是当前行情，也不是接口真实返回。

按 Ctrl+C 停止。端口占用时用 `python3 app.py --demo --port 8081`。

## 2. 接入自己的 API Key

在 [开放平台 API Keys](https://sosovalue.com/developer/console/keys) 获取个人 Key。停止演示进程，在**同一个终端**设置环境变量并启动：

```bash
export SOSOVALUE_API_KEY="替换为自己的APIKey"
python3 app.py
```

PowerShell：

```powershell
$env:SOSOVALUE_API_KEY="替换为自己的APIKey"
py -3 app.py
```

页面会标注“实时 API”。Key 只由 Python 进程读取，不写到网页、JSON、Markdown、日志或仓库。示例不自动加载 `.env`；不要把真实 Key 填进 `index.html` 或提交到 GitHub。

默认地址：`https://openapi.sosovalue.com/openapi`。如需联调，可设置：

```bash
export SOSOVALUE_BASE_URL="https://preview-openapi.sosovalue.com/openapi"
```

使用对应环境有效的个人 Key。恢复正式地址时，执行 `unset SOSOVALUE_BASE_URL` 后重启进程。

## 3. 数据怎么流进系统

```text
浏览器 → 本机 Python 服务 → SoSoValue Open API
                  ↓
       规范化采集结果（60 秒内复用）
             ↙           ↘
        监控网页       Markdown 简报
```

所有上游请求使用 `x-soso-api-key` 请求头。先判断 HTTP 状态，再判断响应里的 `code` 是否为 `0`，最后读取 `data`；HTTP 200 不一定表示业务成功。

| 顺序 | 接口 | 参数与作用 |
| --- | --- | --- |
| 1 | `GET /v1/currencies` | 从字典查 BTC / ETH 的 `currency_id` |
| 2 | `GET /v1/currencies/{currency_id}/market-snapshot` | 价格、24h 涨跌幅、市值和成交额 |
| 3 | `GET /v1/etfs/summary-history` | `symbol=BTC/ETH`、`country_code=US`、`limit=7` |
| 4 | `GET /v1/news` | `currency_id`、`category=1`、`language=zh`、最近 24h 的毫秒时间戳、`page_size=5` |

示例每次采集最多 7 次上游 HTTP 请求：一次字典查询，加上两个资产各三个数据查询。页面不自动轮询；刷新页面、下载报告和查看 JSON 共享 60 秒进程缓存。实际额度扣减和 RPM 以平台规则为准。

### 先查字典，不硬编码 ID

字典里的 `symbol` 可能是小写，使用大小写无关的精确匹配：

```python
matches = [row for row in currencies if str(row.get("symbol", "")).upper() == "BTC"]
```

必须只匹配到一个条目，再读取 `currency_id`。匹配不到或有重名时，显示错误，不随便取第一个。ID 按字符串传递，尤其不要在 JavaScript 中转成 `Number`。

### 涨跌幅要乘 100，金额不乘

行情 `change_pct_24h` 是小数比例。例如下面是**虚构的格式示例**：

```json
{"price":"100000","change_pct_24h":"0.0123","marketcap":null}
```

页面应显示价格 `$100,000.00`、涨跌幅 `+1.23%`、市值 `—`。缺失不是零。示例使用 `Decimal` 做金额合计和展示，保留上游可返回的 number/string 两种形式。

### ETF 用交易日，不补周末

`limit=7` 表示最多取最近 7 条交易日记录，不代表最近 7 个自然日。接口按日期倒序返回，图中按日期升序展示。

- `total_net_inflow` 为 USD：正值净流入，负值净流出。
- 总净流入合计只累加本次返回记录，不冒充全历史累计值。
- 如果任何一天净流入为 `null`，该日显示 `—`，合计也显示 `—`。
- 最新交易日期沿用接口 `date`，不要用采集当天替代，尤其注意周末和休市日。

### 新闻按资产与时间筛选

示例调用的是一般新闻接口，使用 `currency_id`，不依赖 `ticker` 参数。`category=1` 为新闻，`language=zh` 为简体中文。

`start_time/end_time` 是 UTC epoch **毫秒**；示例从当前时刻向前取 24 小时。`release_time` 也按毫秒解析，页面明确显示 UTC。

只保留展示所需的标题、ID、发布时间和来源链接，不把新闻全文复制到仓库。最多 5 条是一个样本列表，不代表这一天全部新闻；标题不等于已经完成 AI 主题分类。

## 4. 三个可以直接用的入口

| 地址 | 用途 |
| --- | --- |
| <http://127.0.0.1:8080/> | 人工查看监控面板 |
| <http://127.0.0.1:8080/report.md> | 下载同一批数据的 Markdown 简报 |
| <http://127.0.0.1:8080/snapshot.json> | 核对实际采集结果、模块错误及来源路径 |

也可以直接从命令行生成报告，不启动网页：

```bash
python3 app.py --demo --report /tmp/sosovalue-market-demo.md
python3 app.py --report /tmp/sosovalue-market-live.md
```

Windows 把输出路径换为 `$env:TEMP` 下的可写路径。实时报告采集失败或部分失败时，仍保留错误说明，并以非零退出码结束，便于定时任务识别异常。

简报是按字段和规则生成的，**没有调用 AI 模型**。AI 版使用同样的原始数据，但需要 MCP 客户端中的模型执行查询和归纳，见下一篇教程。

## 5. 出错时系统如何表现

| 情况 | 示例的行为 |
| --- | --- |
| Key 缺失 | 启动失败，提示设置环境变量或使用显式演示模式 |
| HTTP 401 / 403 | 对应模块显示鉴权或权限提示 |
| HTTP 429 | 显示检查额度、限流并稍后刷新，不进入无限重试 |
| HTTP 503 / 超时 | 保留模块错误；下次缓存到期后的刷新重新查询 |
| HTTP 200、非零 `code` | 按业务失败处理，不显示为空列表或成功 |
| 某个模块失败 | 其他模块继续展示，简报也标记缺失 |
| ETF / 新闻成功返回空列表 | 显示没有记录，与查询失败区分 |

本机服务只监听 `127.0.0.1`。浏览器不直接请求开放平台，所以不需要为了这个示例调整网关 CORS，也不用给前端暴露 Key。对外部署时需要自行增加访问控制，避免公开站点无限使用你的个人额度。

## 6. 验证与改造

运行不联网的示例测试：

```bash
python3 -m unittest discover -s . -p 'test_app.py' -v
```

手动验收：

1. `--demo` 可以离线打开，演示标识清楚，ETF 缺失值未被补零。
2. 换成个人 Key 后，网页、JSON 和 Markdown 使用同一批数据。
3. 涨跌幅、交易日期、新闻时间和来源可与原接口核对。
4. 失败时能看到错误，没有悄悄混入演示数据。
5. 浏览器查看页面源代码或下载 JSON 时，没有真实 Key。

扩展自选币种时，修改 `SYMBOLS`，先通过字典解析 ID，再确认它是否支持所选市场的现货 ETF；不要假设所有币种都有 ETF 数据。若要保存历史记录，建议用 `(symbol, country_code, date)` 去重 ETF 日记录，用新闻 `id` 去重文章；另外保存请求和返回的 ID 列表，才能统计自己系统的历史返回条次。

下一步：[用 MCP 让 AI 生成带来源的市场日报](MCP-REPORT.md)。
