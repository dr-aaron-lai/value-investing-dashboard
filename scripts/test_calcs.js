// 交付前核对：用 Node 执行页面里的全部 dash.calc，并检查每个数据标记都能取到值。
// 用法：node test_calcs.js <index.html> <CSV 目录>
// CSV 目录须含 fin.csv、market.csv、analysts.csv、dcf_inputs.csv、prices.csv（数据集 id = 文件名）。
// 退出码非 0 即有问题；只打印问题与计算结果，不改任何文件。
const fs = require('fs');
const path = require('path');

const [htmlPath, dir] = process.argv.slice(2);
if (!htmlPath || !dir) { console.error('用法：node test_calcs.js <index.html> <CSV 目录>'); process.exit(2); }
const problems = [];

function readCsv(id) {
  const file = path.join(dir, id + '.csv');
  const lines = fs.readFileSync(file, 'utf8').replace(/^﻿/, '').trim().split(/\r?\n/);
  const head = lines[0].split(',');
  return lines.slice(1).map((l, i) => {
    const cells = l.split(',');
    if (cells.length !== head.length) problems.push(`${id}.csv 第 ${i + 2} 行有 ${cells.length} 列，表头 ${head.length} 列（字段里混入了半角逗号？）`);
    return Object.fromEntries(head.map((k, j) => [k, cells[j] ?? '']));
  });
}

const data = {};
for (const id of ['fin', 'market', 'analysts', 'dcf_inputs', 'prices']) data[id] = readCsv(id);
for (const k of ['price', 'shares', 'net_debt', 'rev_base', 'base_year'])
  if (!data.market.some((r) => r.key === k)) problems.push(`market.csv 缺少必需的 key：${k}`);

const html = fs.readFileSync(htmlPath, 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
const calcScript = scripts.find((s) => s.includes('dash.calc('));
const sorted = (a) => [...a].sort((x, y) => x - y);
global.window = {};
global.d3 = {
  mean: (a) => a.reduce((x, y) => x + y, 0) / a.length,
  median: (a) => { const s = sorted(a), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; },
  min: (a) => Math.min(...a), max: (a) => Math.max(...a)
};
const calcs = {};
global.dash = { calc: (id, o) => { calcs[id] = o; } };
eval(calcScript);

for (const [id, o] of Object.entries(calcs)) {
  let out;
  try { out = o.fn(...o.inputs.map((i) => data[i])); } catch (e) { problems.push(`calc ${id} 抛错：${e.message}`); continue; }
  data[id] = out;
  console.log(id, JSON.stringify(out));
  JSON.stringify(out, (k, v) => { if (typeof v === 'number' && !isFinite(v)) problems.push(`calc ${id}.${k} = ${v}`); return v; });
}

// 股价序列末点要与 market.csv 的现价对得上：日期相差 ≤ 10 天、价格偏差 ≤ 10%（抓代码填错、币种或 ADR 比例不一致、序列过期）
const px = data.market.find((r) => r.key === 'price'), lastP = data.prices[data.prices.length - 1];
if (px && lastP) {
  const gap = Math.abs(new Date(lastP.date) - new Date(px.as_of)) / 864e5, dev = Math.abs(lastP.close / px.value - 1);
  if (!(gap <= 10)) problems.push(`prices.csv 末行 ${lastP.date} 与现价日期 ${px.as_of} 相差 ${Math.round(gap)} 天`);
  if (!(dev <= 0.1)) problems.push(`prices.csv 末行收盘 ${lastP.close} 与现价 ${px.value} 偏差 ${(dev * 100).toFixed(1)}%`);
}

// 每个 data-draw="val" 标记都要能取到非空值
const marks = [...html.matchAll(/<[^>]*data-draw="val"[^>]*>/g)].map((m) => m[0]);
const attr = (tag, a) => (tag.match(new RegExp(`${a}="([^"]*)"`)) || [])[1];
for (const tag of marks) {
  const src = attr(tag, 'data-source'), field = attr(tag, 'data-field'), where = attr(tag, 'data-where'), row = attr(tag, 'data-row');
  const rows = data[src];
  if (!rows) { problems.push(`标记指向不存在的数据源：${src}`); continue; }
  let r;
  if (where) { const [k, v] = where.split('='); r = rows.find((x) => String(x[k]) === decodeURIComponent(v)); }
  else r = rows[+(row || 0)];
  if (!r) problems.push(`标记找不到行：${src} ${where || 'row=' + (row || 0)}`);
  else if (r[field] === undefined || r[field] === null || r[field] === '') problems.push(`标记取到空值：${src}.${field} ${where || ''}（页面将显示 —，确认是否属实）`);
}

if (problems.length) { console.log('\n⚠️ 发现问题：'); problems.forEach((p) => console.log(' - ' + p)); process.exit(1); }
console.log(`\n✅ ${Object.keys(calcs).length} 个计算、${marks.length} 个数值标记全部可取值`);
