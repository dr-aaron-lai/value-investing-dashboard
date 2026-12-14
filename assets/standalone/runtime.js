// 独立 HTML 模式的运行时垫片：在普通浏览器里提供看板模板需要的 dash.data / dash.calc / dash.draw。
// 由 scripts/build_page.py --standalone 内联进 standalone.html，不需要单独加载。
// 数据来自 window.__BS_DATA__ = { 数据集 id: "CSV 文本" }，字段一律保留为字符串（与 test_calcs.js 的核对口径一致）。
(function () {
  'use strict';
  var datasets = {};
  var calcs = [];
  var draws = [];

  function parseCsv(text) {
    var lines = String(text).replace(/^﻿/, '').trim().split(/\r?\n/);
    var head = lines[0].split(',');
    return lines.slice(1).filter(function (l) { return l.trim() !== ''; }).map(function (l) {
      var cells = l.split(',');
      var row = {};
      head.forEach(function (k, j) { row[k] = cells[j] === undefined ? '' : cells[j]; });
      return row;
    });
  }

  var raw = window.__BS_DATA__ || {};
  Object.keys(raw).forEach(function (id) {
    try { datasets[id] = { status: 'ok', data: parseCsv(raw[id]) }; }
    catch (e) { datasets[id] = { status: 'error' }; console.error('读取数据集失败：' + id, e); }
  });

  window.dash = {
    data: function (id) { return datasets[id] || { status: 'missing' }; },
    calc: function (id, o) { calcs.push([id, o]); },
    draw: function (name, fn) { draws.push([name, fn]); }
  };

  function runCalcs() {
    calcs.forEach(function (c) {
      var id = c[0], o = c[1];
      var ins = o.inputs.map(function (i) { return datasets[i]; });
      if (ins.some(function (d) { return !d || d.status !== 'ok'; })) { datasets[id] = { status: 'error' }; return; }
      try { datasets[id] = { status: 'ok', data: o.fn.apply(null, ins.map(function (d) { return d.data; })) }; }
      catch (e) { datasets[id] = { status: 'error' }; console.error('计算失败：' + id, e); }
    });
  }

  function render() {
    draws.forEach(function (d) {
      var els = document.querySelectorAll('[data-draw="' + d[0] + '"]');
      Array.prototype.forEach.call(els, function (el) {
        try { d[1](el); } catch (e) { console.error('绘制失败：' + d[0], e); }
      });
    });
  }

  function start() {
    runCalcs();
    render();
    var t = null;
    window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(render, 150); });
  }

  // 模板里的脚本在本文件之后同步执行并注册 calc / draw，等文档解析完再统一运行
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else setTimeout(start, 0);
})();
