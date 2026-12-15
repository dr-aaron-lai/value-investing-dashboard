# 数据来源

何时读：工作流第 2 步取数时。

原则：财报只用一手来源；股价、一致预期、目标价由使用者从**自己有权使用**的来源提供（券商终端、已订阅的数据服务、公司 IR、交易所等）。本技能默认不抓取任何网站，也不随仓库分发第三方数据；唯一例外是下文可选的雅虎日线模式，仅限个人非商业研究。

## 美股（SEC 申报人，自动）

| 数据 | 来源 | 做法 |
|---|---|---|
| 5 年财报科目 + TTM | SEC XBRL companyfacts | `python -B scripts/sec_facts.py <TICKER> fin.csv` |
| 调整后净利润 | 业绩公告（8-K / 6-K Exhibit 99.1） | 手动填 `adj_net_income`；无此口径就留空 |
| 最新重大事件 | EDGAR 申报列表 | `https://data.sec.gov/submissions/CIK<10位>.json`，看近 3 个月 8-K/6-K 标题，再读正文 |
| 新上市公司 | F-1 / S-1 招股书 | 只披露 2–3 年；从「Summary consolidated financial data」与报表附注取数 |

- SEC 要求每个请求带能联系到你的 User-Agent（名字 + 邮箱），且每秒不超过 10 次请求（[SEC 说明](https://www.sec.gov/os/accessing-edgar-data)）。`sec_facts.py` 读环境变量 `SEC_USER_AGENT`，没设或格式不对会直接退出：

  ```bash
  export SEC_USER_AGENT="你的名字 you@yourdomain.com"
  # PowerShell: $env:SEC_USER_AGENT="你的名字 you@yourdomain.com"
  ```

## 港股 / A 股（手动）

| 市场 | 一手来源 | 备注 |
|---|---|---|
| 港股 | 港交所披露易 hkexnews.hk 年报 PDF | 从年报财务报表摘录；扫描版 PDF 先做 OCR |
| A 股 | 巨潮资讯 cninfo.com.cn 年报 | 金额单位多为人民币元，换算成百万并在页面写明币种 |

手动填 `fin.csv` 时每个数字记下页码，写进 `SOURCES_HTML`。

## 股价、财年末市值、一致预期、目标价（所有市场）

| 数据 | 做法 |
|---|---|
| 周收盘价走势（`prices.csv`） | 推荐：从你有权使用的来源导出日线 CSV（两列：日期、收盘价），运行 `python -B scripts/price_history.py --from-csv <日线.csv> fin.csv prices.csv`。脚本按周取末个交易日。 |
| 现价、股数（`market.csv`） | 现价取自同一日线来源的最新收盘；股数取自最新 10-Q / 10-K / 年报封面。 |
| 逐年财年末市值（`fin.csv` 的 `mcap`，5 年 PE 用） | 财年末收盘价（日线 CSV）× 当期稀释股数（财报）；上市前年份留空。 |
| 一致预期 EPS（远期 PE 用） | 手动填入，写明来源与日期；拿不到就留空，远期 PE 显示【当前资料不足】。 |
| 各机构评级与目标价（`analysts.csv`） | 手动填入，每家机构只取最新一次动作，写明日期；来源不得禁止再使用。 |

- 日线 CSV 的列名可用 `date`/`Date`/`日期`/`交易日期` 与 `close`/`Close`/`收盘`/`收盘价`；日期写 `YYYY-MM-DD` 或 `YYYY/MM/DD`。收盘价用**已按拆股调整、未按分红复权**的口径，与 market.csv 的 `price` 一致。
- 股价写明日期与是否盘中。

### 可选：雅虎财经日线（仅限个人研究）

```bash
python -B scripts/price_history.py --yahoo <雅虎代码> fin.csv prices.csv
```

- 雅虎的[服务条款](https://legal.yahoo.com/xw/en/yahoo/terms/otos/index.html)限制自动化抓取与商业再使用。仅在你个人的非商业研究里使用，不要把取得的数据提交进公开仓库或再分发。
- 雅虎代码：美股直接用代码，类股用连字符（`BRK-B`）；港股 4 位数字加 `.HK`（`0700.HK`）；沪市加 `.SS`；深市加 `.SZ`。用 `close`（已按拆股调整、未按分红复权），不用 `adjclose`。

## 降级规则

- 某项拿不到：告诉使用者缺哪项，请其提供或留【当前资料不足】，不要从记忆里补数字。
- 二手来源与 SEC 冲突时以 SEC 为准。
