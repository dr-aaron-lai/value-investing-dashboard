# 5 个 CSV 的字段定义

何时读：工作流第 3 步组装数据时。范例见 `assets/example/`（虚构公司）。数据集 id 与文件名一致：`fin`、`market`、`analysts`、`dcf_inputs`、`prices`。

通用规则：UTF-8；**字段内禁止半角逗号**；金额单位为百万（报告币种）保留 1 位小数；缺数留空，不填 0。

## fin.csv —— 财报科目（每期一行，按时间升序，最后一行是最新一期）

| 列 | 含义 |
|---|---|
| `period` | 行键：`FY2025`、`TTM`。年度以 `FY` 开头（同比增速只在相邻 FY 行间计算） |
| `label` | 图表横轴文字：`2025`、`TTM 至 2026Q2` |
| `period_end` | 期末日 `YYYY-MM-DD` |
| `revenue` `cost_of_revenue` `gross_profit` `operating_income` | 利润表 |
| `interest_expense` | 利息费用（正数）；未披露留空 → 利息保障倍数显示 — |
| `income_tax` | 所得税费用，收益记负数 |
| `net_income` | GAAP 净利润（含少数股东时用归母） |
| `adj_net_income` | 公司调整后净利润；无则留空 |
| `ocf` `capex` `acquisitions` `sbc` | 现金流量表；`capex`、`acquisitions` 记正数（支出额） |
| `current_assets` `current_liabilities` `deferred_revenue_current` | 资产负债表时点数 |
| `debt_current` `debt_noncurrent` | 有息债务（含商业票据与短期借款，不含经营租赁） |
| `equity` `cash` | 股东权益、现金及等价物 |
| `mcap` | 财年末市值（百万），用于逐年 PE = mcap ÷ net_income；来源见 `data-sources.md`。上市前年份留空；`TTM` 行填 现价 × 最新股数（与 market.csv 同日） |

TTM 算法：最新年度 + 本年累计 − 上年同期累计；资产负债表取最新季末。

## market.csv —— 键值表

列：`key,label,value,unit,as_of,source`。

| key | 必需 | 含义 |
|---|---|---|
| `price` | ✅ | 股价 |
| `shares` | ✅ | 流通股数（百万股，多类股加总） |
| `net_debt` | ✅ | DCF 用净债务（百万），口径见 `dcf-method.md`；净现金写负数 |
| `rev_base` | ✅ | DCF 起点年营收（百万） |
| `base_year` | ✅ | 起点年份，预测从下一年开始 |
| `eps_fwd` | 否 | 一致预期 EPS，用于远期 PE；`FWD_LABEL` 写它对应的年份 |
| `ref_*` | 否 | 任意参考价（如 `ref_ipo`、`ref_52w_low`），`label` 会显示在估值区间图上 |

## analysts.csv —— 每家机构一行

列：`firm,rating_raw,rating,target,date,source`。`rating` 只能是 `买入`、`持有`、`卖出`、`未披露`（决定颜色与计数）；`rating_raw` 写原文（Overweight 等）。没有任何机构覆盖时，页面「投行目标价」会显示加载失败，须在 `NOTE_ANALYSTS` 说明。

## dcf_inputs.csv —— 三情景假设（百分比写数字，如 `9` 表示 9%）

列：`scenario,label,growth,adj_margin,recurring_cost,tax,capex_pct,cost_of_debt,ke,exit_multiple`。`scenario` 必须恰为 `bear`、`base`、`bull` 三行。取值方法见 `dcf-method.md`。

## prices.csv —— 周收盘价（按日期升序）

列：`date,close`。由 `scripts/price_history.py --from-csv`（或可选的 `--yahoo`）生成，不手填。`date` 为每周最后一个交易日（交易所当地日期）；`close` 为已按拆股调整、未按分红复权的收盘价，保留 2 位小数，与 market.csv 的 `price` 同一口径。时间窗＝最早一个财年的期初至今（上市晚则从上市首日）。末行须与 `price` 日期相差 ≤ 10 天、偏差 ≤ 10%，否则 `test_calcs.js` 报错。
