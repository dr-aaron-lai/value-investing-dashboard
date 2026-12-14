---
name: buffett-stock-dashboard
description: 按巴菲特式价值投资框架为一只股票生成估值看板：商业模式、股价走势、5 年财务指标、分析师目标价、DCF 三情景与反向 DCF；美股财报从 SEC 自动取，港股与 A 股手动填。产出可离线打开的独立 HTML，也可在 Claude 里发布为 Data Artifact。触发：给 XXX 做价值投资看板、巴菲特看板、估值看板。不用于纯文字研报、技术面分析或单问一个财务数字。
---

# Buffett Stock Dashboard

产出：一个估值看板，结构与 `assets/example/` 示例（虚构公司 Example Corp）一致。页面模板固定，**每只股票只换 5 个 CSV 和一份 content.json**。

「巴菲特式」只指分析框架：本技能是独立开源项目，与沃伦·巴菲特 (Warren Buffett) 及伯克希尔·哈撒韦 (Berkshire Hathaway) 无任何关联，亦未获其认可或背书。看板仅供研究与教育，不构成投资建议。

路径约定：`SK` 为本技能目录（含 `SKILL.md` 的文件夹）；`W` 为每只股票单独新建的工作目录（如 `work/aapl`），中间文件只写在这里。

## 红线（每步都适用）

- 不编造数据：拿不到的标【当前资料不足】并在页面写明缺什么；上市不满 5 年就如实显示更少年份。
- 财报数字只用一手来源（SEC、港交所、巨潮、公司 IR）。股价、一致预期、目标价只用使用者**有权使用**的来源，由使用者自行提供，并注明来源与日期；不批量抓取任何网站。
- PE 只用上市后的真实股价；DCF 假设标明是作者估计。
- CSV 任何字段**不得含半角逗号**（看板按逗号切列，会静默错位；数字写 `346498470` 不写 `346,498,470`）。
- 不把第三方原始数据提交进公开仓库；发布、分享等外部动作先征得使用者确认。

## 工作流

### 1. 确认标的（约 2 分钟）
确定代码、交易所、财年末、上市日期、报告币种。存在歧义（同名公司、多地上市、多类股）时先问使用者一次。

### 2. 取数（美股约 10 分钟，港股/A 股约 30 分钟）
按 `references/data-sources.md` 执行。美股先设置 SEC 要求的联系信息，再跑：

```bash
export SEC_USER_AGENT="你的名字 you@yourdomain.com"   # PowerShell: $env:SEC_USER_AGENT="..."
python -B $SK/scripts/sec_facts.py <TICKER> $W/fin.csv
```

脚本只接受美元报表（非 USD 会退出，改走手动并在页面写明币种）。`mcap` 列按 `references/data-sources.md` 用「财年末收盘价 × 股数」补，页面才有 5 年 PE。读脚本输出的「缺」列：逐项判断是公司确实未披露还是标签没覆盖，后者去 10-K 原文补。公司有调整后口径就从业绩公告补 `adj_net_income`。

股价走势（所有市场，fin.csv 定稿后跑）。推荐用使用者自己导出的日线 CSV：

```bash
python -B $SK/scripts/price_history.py --from-csv <日线.csv> $W/fin.csv $W/prices.csv
```

可选 `--yahoo <代码>` 直接取雅虎财经日线，仅限个人非商业研究，且须遵守雅虎条款、不得再分发（详见 `references/data-sources.md`）。脚本提示「上市较晚」或非美元币种时，在 `NOTE_PRICE` 写明。

### 3. 组装 5 个 CSV + content.json
字段与单位见 `references/csv-schema.md`，DCF 参数取法见 `references/dcf-method.md`，页面文字占位符见 `references/content-placeholders.md`。照着 `assets/example/` 写最快。

### 4. 生成与核对（必做，约 3 分钟）

```bash
python -B $SK/scripts/build_page.py $W/content.json $W/out --standalone $W
node $SK/scripts/test_calcs.js $W/out/index.html $W
```

- `out/standalone.html`：独立网页，双击即可在浏览器打开，不依赖 Claude。默认从 jsDelivr 加载 d3；要完全离线，加 `--d3 <本地 d3.min.js>` 把它内嵌进去。
- `out/index.html` 与 `out/page.json`：给第 5 步 Claude 模式用。

`test_calcs.js` 退出码非 0 时：列错位、计算抛错、NaN 必须修；「prices.csv 末行…相差／偏差」说明股价序列与 market.csv 现价对不上（代码填错、币种或 ADR 比例不一致、序列过期），须查明重做；「标记取到空值」逐条确认属实（例：公司无调整后口径 → `pe_adj` 空；不单列利息 → `interest_cov` 空，都属正常），属实则在对应 NOTE 里说明原因，否则补数据。再用独立方法（手算一个 DCF 情景）抽查一次，不只信页面自己的公式。

### 5. 可选：在 Claude 里发布为 Data Artifact（Claude 模式）
只在 Claude 环境、且使用者要在线看板时做。
1. 用 Data 类型新建 Artifact，只带 `title`。读返回的类型说明（以它为准）。
2. 5 个 CSV 各自单独上传为 asset，记下 `/_blob/<id>`。
3. 一次 batch 写入：`dash/meta`（`lang: "zh-CN"`）、`datasets/fin|market|analysts|dcf_inputs|prices`（`source.kind: "file"`，带 `updated: {at, by}`；`fin` 与 `dcf_inputs` 加 `fixed: true`）、`files/index.html`（`file_path` 指向 page.json）。
4. 读回 `data/users/me` 下的 `check` 与 `runs`；`failed` 就按 `where` 修页面后重写。文档不存在说明还没人打开页面，如实说「渲染未确认」。改动已发布页面前先读一次 `files/index.html`，防止覆盖手改。

### 6. 交付
先给 2–3 句结论，再列关键数字、数据缺口、主要风险和一手来源链接。说明看板仅供研究参考，不构成投资建议。

## 已知坑

- XBRL 标签会跨年变化（如营收换标签）——`sec_facts.py` 已按优先级逐期合并，但新公司仍可能用冷门标签，看「缺」列。
- 20-F 申报人可能用 IFRS 或非美元币种：脚本会打印币种，页面单位文字要跟着改。
- 多类股公司：股数要把各类股加总，以最新 10-Q / 6-K 封面为准。
- 上市后的重大融资、收购、增发会让最新资产负债表过时：在 `DE_CAVEAT` / `NOTE_DE` 写明，DCF 的净债务与股数口径要和起点营收一致。
- 看板报 `labels_overlap` 时，多半是新增文字太长；缩短 NOTE 或标签。
