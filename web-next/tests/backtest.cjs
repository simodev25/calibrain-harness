const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");
const ts = require("typescript");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const resolve = Module._resolveFilename;
Module._resolveFilename = function (name, ...args) {
  return resolve.call(this, name.startsWith("@/") ? path.join(__dirname, "..", name.slice(2)) : name, ...args);
};
for (const ext of [".ts", ".tsx"]) {
  Module._extensions[ext] = (mod, name) => mod._compile(ts.transpileModule(fs.readFileSync(name, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
  }).outputText, name);
}
const render = (Component, props) => renderToStaticMarkup(React.createElement(Component, props));

test("calendar month preset ends on the completed UTC day", () => {
  const { presetDates } = require("../lib/backtest.ts");
  assert.deepEqual(presetDates("month", new Date("2026-03-19T15:00:00Z")), {start:"2026-02-19", end:"2026-03-18"});
  assert.deepEqual(presetDates("week", new Date("2026-03-19T15:00:00Z")), {start:"2026-03-12", end:"2026-03-18"});
});

test("backtest starts in simulation mode with visible labelled controls", () => {
  const { BacktestView } = require("../components/Backtest.tsx");
  const html = render(BacktestView);
  for (const label of ["Simulation", "Symbol", "Period", "From", "To", "Timeframe", "Preview", "1 week", "1 month"])
    assert.ok(html.includes(label), label);
});

test("completed zero, missing, and partial are not represented alike", () => {
  const { ResultNet } = require("../components/Backtest.tsx");
  assert.match(render(ResultNet, {net: 0}), /0\.00 R/);
  assert.match(render(ResultNet, {net: null, partial: true}), /—.*Partial/);
});

test("F7 does not leave a field or open dialog", () => {
  const { backtestShortcut } = require("../lib/backtest.ts");
  assert.equal(backtestShortcut("F7", "INPUT", false, false), false);
  assert.equal(backtestShortcut("F7", "BODY", true, false), false);
  assert.equal(backtestShortcut("F7", "BODY", false, false), true);
});
