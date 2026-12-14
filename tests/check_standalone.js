// 用 jsdom 打开 standalone.html，确认无脚本报错、所有数值标记、图表和表格都已渲染。
// 用法：node tests/check_standalone.js <standalone.html>（先在 tests 目录 npm ci）
const { JSDOM, VirtualConsole } = require('jsdom');
const fs = require('fs');
const file = process.argv[2];
const errors = [];
const vc = new VirtualConsole();
vc.on('error', (...a) => errors.push(a.map(String).join(' ')));
vc.on('jsdomError', (e) => errors.push('jsdomError: ' + e.message));
const dom = new JSDOM(fs.readFileSync(file, 'utf8'), {
  runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
  beforeParse(w) { w.SVGElement.prototype.getComputedTextLength = function () { return (this.textContent || '').length * 6; }; }
});
setTimeout(() => {
  const doc = dom.window.document;
  const vals = [...doc.querySelectorAll('[data-draw="val"]')];
  const empty = vals.filter((e) => e.textContent.trim() === '—').map((e) => `${e.dataset.source}.${e.dataset.field} ${e.dataset.where || ''}`);
  const charts = [...doc.querySelectorAll('[data-draw^="ch-"]')];
  const noSvg = charts.filter((e) => !e.querySelector('svg')).map((e) => e.dataset.draw + '：' + e.textContent.trim().slice(0, 40));
  const tables = [...doc.querySelectorAll('[data-draw^="tb-"]')];
  const emptyT = tables.filter((e) => !e.querySelector('tr')).map((e) => e.dataset.draw);
  console.log(`数值标记 ${vals.length} 个，空值 ${empty.length}；图表 ${charts.length} 个，未出图 ${noSvg.length}；表格 ${tables.length} 个，空表 ${emptyT.length}；脚本错误 ${errors.length}`);
  empty.forEach((x) => console.log('  空值：' + x));
  noSvg.forEach((x) => console.log('  未出图：' + x));
  emptyT.forEach((x) => console.log('  空表：' + x));
  errors.forEach((x) => console.log('  错误：' + x.slice(0, 300)));
  process.exit(errors.length || empty.length || noSvg.length || emptyT.length ? 1 : 0);
}, 500);
