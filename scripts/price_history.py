"""生成看板用的 prices.csv（周收盘价，所有市场通用）。

用法（二选一）：
    python -B price_history.py --from-csv <日线.csv> <fin.csv> <输出 prices.csv>
    python -B price_history.py --yahoo <雅虎代码> <fin.csv> <输出 prices.csv>

数据来源：
- --from-csv（推荐）：用你有权使用的日线数据，例如券商或行情软件导出的文件。
  只需含日期列与收盘价列，列名可为 date / Date / 日期 与 close / Close / 收盘 / 收盘价；
  日期格式 YYYY-MM-DD 或 YYYY/MM/DD；收盘价不要带千分位逗号。
- --yahoo（可选）：调用雅虎财经的非官方日线接口。雅虎条款限个人、非商业使用，并限制自动化取数
  （https://legal.yahoo.com/xw/en/yahoo/terms/otos/index.html）。是否可用由使用者自行判断并承担责任；
  抓到的数据请勿再分发，也不要提交到公开仓库。
  雅虎代码：美股 AAPL、BRK-B；港股 0700.HK；沪市 600519.SS；深市 000858.SZ。

口径：
- 时间窗：fin.csv 第一行 period_end 往前推 1 年（即最早一个财年的期初）至今；上市晚于此则从首个交易日起。
- 收盘价须已按拆股调整、未按分红复权（与现价、目标价、DCF 每股价值可比）。雅虎 close 即此口径，不要用 adjclose。
- 周线：按 ISO 周取最后一个交易日的收盘价，date 为该交易日；末行可能是未走完的当周。
- 失败（文件缺列、网络、代码错误、无数据）直接报错退出，不写文件。
"""
import csv
import datetime as dt
import json
import sys
import urllib.error
import urllib.request

UA = 'Mozilla/5.0 (value-investing-dashboard research-script)'
DATE_COLS = ('date', 'Date', 'DATE', '日期', '交易日期')
CLOSE_COLS = ('close', 'Close', 'CLOSE', '收盘', '收盘价')


def window_start(fin_path):
    with open(fin_path, encoding='utf-8-sig') as f:
        first_end = dt.date.fromisoformat(next(csv.DictReader(f))['period_end'])
    try:
        return first_end.replace(year=first_end.year - 1) + dt.timedelta(days=1)
    except ValueError:  # 2 月 29 日财年末（如 CarMax FY2024）
        return first_end.replace(year=first_end.year - 1, day=28) + dt.timedelta(days=1)


def daily_from_csv(path, start):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        dcol = next((c for c in DATE_COLS if c in cols), None)
        ccol = next((c for c in CLOSE_COLS if c in cols), None)
        if not dcol or not ccol:
            raise SystemExit(f'{path} 找不到日期列或收盘价列（现有列：{cols}）')
        out = []
        for row in reader:
            ds, cs = (row.get(dcol) or '').strip(), (row.get(ccol) or '').strip()
            if not ds or not cs:
                continue
            try:
                d = dt.date.fromisoformat(ds.replace('/', '-')[:10])
                c = float(cs)
            except ValueError:
                raise SystemExit(f'{path} 无法解析这一行：{ds} {cs}（日期用 YYYY-MM-DD，收盘价不要带逗号）')
            if d >= start:
                out.append((d, c))
    return out, {'source': path, 'currency': None}


def daily_from_yahoo(symbol, start):
    print('提示：雅虎接口为非官方接口，条款限个人非商业使用；数据请勿再分发或提交到公开仓库。', file=sys.stderr)
    p1 = int(dt.datetime(start.year, start.month, start.day, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp()) + 86400
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&period1={p1}&period2={p2}'
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            chart = json.load(r)['chart']
    except urllib.error.HTTPError as e:
        raise SystemExit(f'雅虎返回 HTTP {e.code}：{symbol} 可能不是有效代码（港股 0700.HK、沪市 .SS、深市 .SZ、BRK-B 用连字符）')
    if chart.get('error') or not chart.get('result'):
        raise SystemExit(f'雅虎返回错误：{chart.get("error")}')
    res = chart['result'][0]
    meta = res['meta']
    closes = res['indicators']['quote'][0]['close']
    offset = dt.timedelta(seconds=meta['gmtoffset'])
    out = []
    for ts, c in zip(res.get('timestamp') or [], closes):
        if c is not None:
            out.append(((dt.datetime.fromtimestamp(ts, dt.timezone.utc) + offset).date(), c))
    return out, {'source': f'{symbol}（{meta.get("fullExchangeName")}）', 'currency': meta.get('currency')}


def main():
    args = sys.argv[1:]
    if len(args) != 4 or args[0] not in ('--from-csv', '--yahoo'):
        raise SystemExit(__doc__)
    mode, src, fin_path, out_path = args
    start = window_start(fin_path)
    daily, meta = daily_from_csv(src, start) if mode == '--from-csv' else daily_from_yahoo(src, start)

    weeks = {}  # (ISO 年, ISO 周) -> (交易日, 收盘)，按日期排序后晚的覆盖早的
    for d, c in sorted(daily):
        weeks[d.isocalendar()[:2]] = (d, c)
    rows = sorted(weeks.values())
    if len(rows) < 2:
        raise SystemExit(f'{start} 之后只有 {len(rows)} 个周收盘，检查数据或代码是否正确')

    with open(out_path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['date', 'close'])
        for d, c in rows:
            w.writerow([d.isoformat(), round(c, 2)])

    print(f'{meta["source"]}：{len(rows)} 个周收盘，{rows[0][0]} 至 {rows[-1][0]}，末值 {rows[-1][1]:.2f}')
    if rows[0][0] - start > dt.timedelta(days=7):
        print(f'注意：数据从 {rows[0][0]} 开始，晚于窗口起点 {start}（上市较晚或文件不全），页面须如实说明')
    if meta['currency'] and meta['currency'] != 'USD':
        print(f'注意：币种为 {meta["currency"]}，与模板的「美元」字样不一致，页面单位要跟着改')


if __name__ == '__main__':
    main()
