"""从 SEC XBRL companyfacts 生成看板用的 fin.csv（美股，10-K / 20-F 申报人）。

用法：
    python -B sec_facts.py <TICKER 或 CIK> <输出 fin.csv> [--years 5] [--no-ttm]

- 金额单位：百万（申报币种，通常为美元），保留 1 位小数。
- 年度取 10-K/20-F 的全年数（fp=FY，期间约 1 年）；资产负债表取财年末时点。
- 若有比最新年报更新的 10-Q，追加一行 TTM = 最新年度 + 本年累计 − 上年同期累计；资产负债表取该季末。
- adj_net_income（公司调整后口径）与 mcap（财年末市值，用于历年 PE）XBRL 没有，留空，需手动补。
- 报告币种非美元时直接退出（模板目前只支持美元）。
- 必须先设置环境变量 SEC_USER_AGENT（名称 + 联系邮箱），这是 SEC 公平访问政策的要求。
- 标准输出会列出每个字段用了哪个 XBRL 标签、哪些期间缺数，缺数不会被编造。
"""
import csv
import datetime as dt
import json
import os
import sys
import urllib.request

# SEC 公平访问政策要求请求头写明「名称 + 联系邮箱」，且每秒不超过 10 次请求：
# https://www.sec.gov/os/accessing-edgar-data
UA = os.environ.get('SEC_USER_AGENT', '').strip()

FLOW = {
    'revenue': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet', 'RevenueFromContractWithCustomerIncludingAssessedTax'],
    'cost_of_revenue': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold', 'CostOfServices'],
    'gross_profit': ['GrossProfit'],
    'operating_income': ['OperatingIncomeLoss'],
    'interest_expense': ['InterestExpense', 'InterestExpenseNonoperating', 'InterestExpenseDebt', 'InterestAndDebtExpense'],
    'income_tax': ['IncomeTaxExpenseBenefit'],
    'net_income': ['NetIncomeLoss', 'ProfitLoss'],
    'ocf': ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
    'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
    'acquisitions': ['PaymentsToAcquireBusinessesNetOfCashAcquired'],
    'sbc': ['ShareBasedCompensation', 'AllocatedShareBasedCompensationExpense'],
}
INSTANT = {
    'current_assets': ['AssetsCurrent'],
    'current_liabilities': ['LiabilitiesCurrent'],
    'deferred_revenue_current': ['ContractWithCustomerLiabilityCurrent', 'DeferredRevenueCurrent'],
    'debt_noncurrent': ['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations'],  # 注意后者在部分公司含一年内到期部分，看日志核对
    'equity': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],
    'cash': ['CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents'],
}
DEBT_CURRENT_TOTAL = ['DebtCurrent']
# 无 DebtCurrent 时 = 一年内到期长期债务（取第一个有值的）+ 短期借款（取第一个有值的，后者常已含商业票据，不可相加）
DEBT_CURRENT_MATURITIES = ['LongTermDebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent']
DEBT_SHORT_TERM = ['ShortTermBorrowings', 'NotesAndLoansPayable', 'CommercialPaper']

COLUMNS = ['period', 'label', 'period_end', 'revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'interest_expense',
           'income_tax', 'net_income', 'adj_net_income', 'ocf', 'capex', 'acquisitions', 'sbc', 'current_assets',
           'current_liabilities', 'deferred_revenue_current', 'debt_current', 'debt_noncurrent', 'equity', 'cash', 'mcap']


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def resolve_cik(arg):
    if arg.isdigit():
        return arg.zfill(10), arg
    tickers = get_json('https://www.sec.gov/files/company_tickers.json')
    for row in tickers.values():
        if row['ticker'].upper() == arg.upper():
            return str(row['cik_str']).zfill(10), row['title']
    raise SystemExit(f'找不到代码 {arg}：可能不是 SEC 申报人（港股、A 股请走手动流程）')


def d(s):
    return dt.date.fromisoformat(s)


def entries(facts, tag):
    node = facts.get('us-gaap', {}).get(tag) or facts.get('ifrs-full', {}).get(tag)
    if not node:
        return [], None
    units = node['units']
    unit = 'USD' if 'USD' in units else next(iter(units))
    return units[unit], unit


def annual_flow(facts, tag):
    """{fy_end: value}，取 10-K/20-F 全年期间，同一期末取最晚申报。"""
    rows, unit = entries(facts, tag)
    out = {}
    for e in rows:
        if e.get('form') not in ('10-K', '20-F', '10-K/A', '20-F/A') or 'start' not in e:
            continue
        days = (d(e['end']) - d(e['start'])).days
        if not 350 <= days <= 380:
            continue
        if e['end'] not in out or e['filed'] > out[e['end']][1]:
            out[e['end']] = (e['val'], e['filed'])
    return {k: v[0] for k, v in out.items()}, unit


def instant_at(facts, tag, end):
    rows, _ = entries(facts, tag)
    best = None
    for e in rows:
        if 'start' in e or e['end'] != end:
            continue
        if best is None or e['filed'] > best['filed']:
            best = e
    return None if best is None else best['val']


def ytd_flow(facts, tag, start_after, end):
    """返回 (本期累计, 上年同期累计)，期间起点须紧接上一财年末。"""
    rows, _ = entries(facts, tag)
    cur = prior = None
    for e in rows:
        if 'start' not in e or e['end'] != end:
            continue
        if abs((d(e['start']) - start_after).days) <= 7:
            cur = e
    if cur is None:
        return None, None
    span = (d(cur['end']) - d(cur['start'])).days
    for e in rows:
        if 'start' not in e:
            continue
        if abs((d(cur['end']) - d(e['end'])).days - 365) <= 10 and abs((d(e['end']) - d(e['start'])).days - span) <= 10:
            if prior is None or e['filed'] > prior['filed']:
                prior = e
    return cur['val'], (None if prior is None else prior['val'])


def first_tag(facts, tags, fn):
    for t in tags:
        res = fn(t)
        if res not in (None, {}, (None, None)):
            return t, res
    return None, None


def mn(v):
    return '' if v is None else f'{v / 1e6:.1f}'


def main():
    argv = sys.argv[1:]
    years = 5
    if '--years' in argv:
        i = argv.index('--years')
        years = int(argv[i + 1])
        del argv[i:i + 2]
    args = [a for a in argv if not a.startswith('--')]
    if len(args) != 2:
        raise SystemExit(__doc__)
    if not UA or '@' not in UA or 'example.com' in UA:
        raise SystemExit('请先设置环境变量 SEC_USER_AGENT，格式为「名称 联系邮箱」，例如：\n'
                         '  export SEC_USER_AGENT="Jane Doe jane@yourdomain.com"\n'
                         '  （PowerShell：$env:SEC_USER_AGENT = "Jane Doe jane@yourdomain.com"）\n'
                         'SEC 要求每个自动请求写明真实联系方式：https://www.sec.gov/os/accessing-edgar-data')
    cik, title = resolve_cik(args[0])
    facts = get_json(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json')['facts']
    print(f'公司：{title}（CIK {cik}）')

    # 公司常在不同年份换标签（如苹果 2018 年后改用 RevenueFromContract…），故逐期按优先级合并
    flows, log, units, used = {}, {}, set(), {}
    for field, tags in FLOW.items():
        merged = {}
        for t in tags:
            vals, unit = annual_flow(facts, t)
            for end, v in vals.items():
                if end not in merged:
                    merged[end] = v
                    used.setdefault(field, []).append(t) if t not in used.get(field, []) else None
                    units.add(unit)
        if merged:
            flows[field] = merged
            log[field] = '+'.join(used[field])
    if 'revenue' not in flows:
        raise SystemExit('XBRL 里找不到营收标签，改走手动流程')
    if units != {'USD'}:
        raise SystemExit(f'报告币种为 {sorted(units)}，看板模板目前只支持美元，请改走手动流程并换算')
    fy_ends = sorted(flows['revenue'])[-years:]

    rows = []
    for end in fy_ends:
        r = {'period': f'FY{end[:4]}', 'label': end[:4], 'period_end': end}
        for field in FLOW:
            r[field] = mn(flows.get(field, {}).get(end))
        if not r['gross_profit'] and r['revenue'] and r['cost_of_revenue']:
            r['gross_profit'] = f"{float(r['revenue']) - float(r['cost_of_revenue']):.1f}"
            log['gross_profit'] = 'revenue − cost_of_revenue'
        rows.append(r)

    def fill_instants(r, end):
        for field, tags in INSTANT.items():
            t, v = first_tag(facts, tags, lambda tg: instant_at(facts, tg, end))
            r[field] = mn(v)
            if t:
                log.setdefault(field, t)
        t, v = first_tag(facts, DEBT_CURRENT_TOTAL, lambda tg: instant_at(facts, tg, end))
        if v is None:
            t1, v1 = first_tag(facts, DEBT_CURRENT_MATURITIES, lambda tg: instant_at(facts, tg, end))
            t2, v2 = first_tag(facts, DEBT_SHORT_TERM, lambda tg: instant_at(facts, tg, end))
            v = None if v1 is None and v2 is None else (v1 or 0) + (v2 or 0)
            t = '+'.join(x for x in (t1, t2) if x) or None
        r['debt_current'] = mn(v)
        if t:
            log.setdefault('debt_current', t)

    for r in rows:
        fill_instants(r, r['period_end'])
        r['adj_net_income'] = ''
        r['mcap'] = ''

    # TTM
    if '--no-ttm' not in sys.argv:
        last_end = fy_ends[-1]
        q_ends = sorted({e['end'] for t in FLOW['revenue'] for e in entries(facts, t)[0] if e.get('form') in ('10-Q', '6-K') and e['end'] > last_end})
        if q_ends:
            qend = q_ends[-1]
            start_after = d(last_end) + dt.timedelta(days=1)
            ttm = {'period': 'TTM', 'label': f'TTM 至 {qend[:7]}', 'period_end': qend}
            for field, tags in FLOW.items():
                fy_val = flows.get(field, {}).get(last_end)
                cur = prior = None
                for tag in tags:
                    cur, prior = ytd_flow(facts, tag, start_after, qend)
                    if cur is not None and prior is not None:
                        break
                ttm[field] = mn(fy_val + cur - prior) if None not in (fy_val, cur, prior) else ''
            if not ttm['gross_profit'] and ttm['revenue'] and ttm['cost_of_revenue']:
                ttm['gross_profit'] = f"{float(ttm['revenue']) - float(ttm['cost_of_revenue']):.1f}"
            fill_instants(ttm, qend)
            ttm['adj_net_income'] = ''
            ttm['mcap'] = ''
            rows.append(ttm)

    with open(args[1], 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    print(f'币种：{", ".join(sorted(units))}；期间：{", ".join(r["period"] for r in rows)}')
    for c in COLUMNS[3:]:
        missing = [r['period'] for r in rows if not r[c]]
        print(f'  {c:26s} {log.get(c, "（无标签）"):55s} 缺：{",".join(missing) if missing else "—"}')
    shares, _ = entries(facts.get('dei', {}) and {'us-gaap': facts['dei']}, 'EntityCommonStockSharesOutstanding')
    if shares:
        last = max(shares, key=lambda e: e['end'])
        print(f'封面流通股数（dei）：{last["val"] / 1e6:.2f} 百万股，截至 {last["end"]}（多类股公司须核对）')


if __name__ == '__main__':
    main()
