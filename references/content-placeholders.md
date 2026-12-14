# content.json 占位符

何时读：工作流第 3 步写页面文字时。范例：`assets/example/content.json`。`build_page.py` 会拒绝缺键、多键、`<script>`、`on…=` 属性。

## 写作规则

- 所有值是 HTML 片段字符串。**片段里出现的每个数字都必须是数据标记**，不能手写：
  `<span data-draw="val" data-source="fin" data-field="income_tax" data-where="period=FY2023" data-fmt="mn">—</span>`
  `data-fmt`：`mn`（千分位 1 位小数）、`p1`（1 位小数）、`x2`、`usd`、`int`、`sp1`（带正号）。计算结果用 `data-source="ratios|valuation|dcf|implied|analyst_summary"`。
- 年份、日期、公司事实可直接写；文字用简体中文全角标点，数字与汉字间加半角空格。
- 不点名推销具体产品，不承诺收益。

## 键表

| 键 | 内容 | 例 |
|---|---|---|
| `BRAND` | 页眉小字（品牌或看板名） | `价值投资研究看板` |
| `BYLINE` | 免责声明末尾的署名，可为空串；非空时以「 · 」开头 | ` · 张三 CFA` |
| `TITLE` | 公司名（交易所: 代码） | `Apple（Nasdaq: AAPL）` |
| `META` | 数据截至日、下次财报日、价格日期、单位 | |
| `LP` | fin.csv 最新一期的 `period` 值 | `TTM` 或 `FY2026` |
| `LP_LABEL` | 导语里对最新期的称呼 | `过去 12 个月（TTM）` |
| `LP_SHORT` | 卡片短称 | `TTM` / `FY2026` |
| `PREV_FY` / `PREV_FY_LABEL` | 上一个年度的 `period` 值 / 显示文字 | `FY2025` |
| `FWD_LABEL` | 一致预期 EPS 对应年份 | `2027E` |
| `PRICE_DATE` | 股价日期 | `2026-11-16` |
| `DE_CAVEAT` | 负债权益比后的括注，可为空串 | `（截至 6 月末）` |
| `LEDE_CONCLUSION` | 导语最后一句结论（加粗显示） | |
| `PROFILE_HTML` | 两张 `<div class="bs-card">`：「公司是谁」「怎么赚钱」，可含 `💡 费曼式理解` 注 | |
| `DATA_GAP_HTML` | 数据缺口提示 `<div class="bs-gap">⚠️ …</div>`；无缺口可为空串 | |
| `NOTE_REVENUE` `NOTE_NI` `NOTE_CF` `NOTE_GM` `NOTE_ROE` `NOTE_DE` `NOTE_CR` `NOTE_IC` | 各图下方的公司特定解读，可为空串 | |
| `NOTE_PRICE` | 股价图下方补充说明，可为空串；上市晚于财报窗口起点、币种非美元、停牌或拆并股时必须写明 | `2026 年 7 月上市，股价序列从上市首周开始。` |
| `PE_GAP_HTML` | PE 口径说明 `<div class="bs-gap">…</div>`；上市不满 5 年必须写明 | |
| `NOTE_ANALYSTS` | 目标价来源与冲突说明 | |
| `DCF_BASE_NOTE` | 起点营收怎么来 | `TTM 营收；只估值现有业务` |
| `DCF_YEARS` | 预测期 | `2027–2031` |
| `DCF_DEBT_NOTE` | 净债务口径一句话 | |
| `BUFFETT_PROS` / `BUFFETT_CONS` | 若干 `<li>`：护城河、管理层与资本配置、财务稳健、安全边际 | |
| `SOURCES_HTML` | 若干 `<li>`，含一手来源 `<a href>` | |
