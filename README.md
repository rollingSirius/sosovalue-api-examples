# SoSoValue API & MCP Examples

**English** · [简体中文](README.zh-CN.md) · [API reference](https://sosovalue.com/en/developer/docs) · [Get an API key](https://sosovalue.com/en/developer/console/keys)

Track BTC and ETH prices, compare US spot ETF flows, and read recent headlines for each asset. Run a local dashboard with Python or ask an AI client to build a market brief using the Model Context Protocol (MCP).

## Choose a tutorial

| What you want to do | Start here | What you need |
| --- | --- | --- |
| Check US stock quotes, adjusted daily closes, quarterly disclosures, SPY holdings and Bitcoin ETF flows | [Six Python and Postman examples](stocks-and-etfs/README.md) | Python 3.11+ offline, or a personal API key for live requests |
| Explore prices, ETF flows, and news in a browser | [Build a market monitor](market-monitor/README.md) | Python 3.11+ |
| Inspect a JSON snapshot or export a Markdown brief | [Export a report](market-monitor/README.md#export-a-report) | Python 3.11+ |
| Ask an AI client for a brief with dates and source links | [Create a market brief with MCP](market-monitor/MCP-REPORT.md) | An MCP client with OAuth and a SoSoValue API key |

## Run the offline demo

Run the monitor with fictional data using only the Python standard library. You can try it without an API key.

```bash
git clone https://github.com/sosovalue-open/sosovalue-api-examples.git
cd sosovalue-api-examples/market-monitor
python3 app.py --demo
```

Open [the dashboard](http://127.0.0.1:8080/) and compare the two asset cards. The dashboard and exported brief use Simplified Chinese. Open [the JSON snapshot](http://127.0.0.1:8080/snapshot.json) to inspect the underlying fields.

Look at the final row of the ETF chart. Its flow is missing, so the dashboard shows `—` for both that day and the period total. The [API walkthrough](market-monitor/README.md#read-the-results) explains how to handle missing values.

On Windows, use `py -3` in place of `python3`. Press **Ctrl+C** to stop the server.

## Use live data

- **Open API** · [Set your API key locally](market-monitor/README.md#connect-to-the-open-api) and run the monitor without `--demo`. A fresh BTC and ETH snapshot makes up to seven API requests.
- **MCP** · Connect your client to `https://mcp.sosovalue.com/mcp` and follow the [authorization steps and sample prompt](market-monitor/MCP-REPORT.md). You can skip the Python setup.

Keep your API key out of source files, screenshots, issues, and AI prompts.

## In progress

- **News bot** — Follow news for a watchlist of assets.
- **ETF flow alerts** — Get notified when ETF net flows cross a threshold.

## Add an example

Give each example its own directory. Include an English `README.md` with the use case, setup commands, expected output, and a way to test it. Use fictional data for demos and placeholders for credentials. Link the working example in the table above.
