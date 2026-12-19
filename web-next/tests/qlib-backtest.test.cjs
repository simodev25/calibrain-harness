const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const Module = require('node:module');
const ts = require('typescript');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');

for (const ext of ['.ts', '.tsx']) {
  Module._extensions[ext] = (mod, name) => mod._compile(ts.transpileModule(fs.readFileSync(name, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
  }).outputText, name);
}
Module._extensions['.css'] = mod => { mod.exports = { default: {} }; };

test('Qlib results clearly distinguish an empty simulation from a missing report', () => {
  const { QlibResults } = require('../components/QlibBacktest.tsx');
  const report = { net_return_pct: 0, gross_return_pct: 0, max_drawdown_pct: 0, cost_points: 0, trades: 0,
    curve: [{at: 1796634000, net: 100, gross: 100}, {at: 1796634900, net: 100, gross: 100}], fills: [] };
  const html = renderToStaticMarkup(React.createElement(QlibResults, {report, id: 'a'.repeat(32)}));
  assert.match(html, /Aucune transaction/);
  assert.match(html, /Rendement net/);
  assert.match(html, /Indice net/);
  assert.match(html, /Indice brut/);
  assert.match(html, /\/api\/qlib-backtests\/runs\/a{32}\/trades\.csv/);
});

test('dashboard starts in simulation mode without displaying fabricated performance', () => {
  const { QlibBacktest } = require('../components/QlibBacktest.tsx');
  const html = renderToStaticMarkup(React.createElement(QlibBacktest));
  assert.match(html, /Simulation hors ligne/);
  assert.match(html, /Aucun résultat affiché/);
  assert.doesNotMatch(html, /Rendement net/);
});

test('F7 still opens the backtest without stealing focus from an editor', () => {
  const { backtestShortcut } = require('../lib/qlib-backtest.ts');
  assert.equal(backtestShortcut('F7', 'INPUT', false, false), false);
  assert.equal(backtestShortcut('F7', 'BODY', true, false), false);
  assert.equal(backtestShortcut('F7', 'BODY', false, false), true);
});

test('initial history cannot clear a locally launched run', () => {
  const { mergeRuns } = require('../lib/qlib-backtest.ts');
  const local = { id: 'new', status: 'running' };
  const stale = { id: 'new', status: 'queued' };
  const older = { id: 'old', status: 'succeeded' };
  assert.deepEqual(mergeRuns([local], [stale, older]), [local, older]);
});
