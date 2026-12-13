const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");
const ts = require("typescript");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
// Canvas and Lightweight Charts are exercised in browser_backtest.py. Its
// ESM-only package is not loaded by these CommonJS static-render tests.
const load = Module._load;
Module._load = function (name, ...args) {
  return name === "lightweight-charts" ? {} : load.call(this, name, ...args);
};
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
  assert.match(html, /Symbol<select[^>]*required[^>]*><option[^>]*value=""/);
});

test("Scraper Gold accepts the validated symbols, not only gold", () => {
  const { scraperGoldSymbols } = require("../lib/backtest.ts");
  assert.deepEqual(scraperGoldSymbols, ["GOLD.pro", "SILVER.pro", "OILWTI.pro", "ETHUSD", "BTCUSD", "SOLUSD", "US100.pro", "US500.pro"]);
  assert.ok(scraperGoldSymbols.includes("ETHUSD"));
  assert.ok(!scraperGoldSymbols.includes("EURUSD.pro"));
});

test("calendar veto is summarized and other reasons are still available", () => {
  const { ReplayDecisionReason } = require("../components/BacktestReplay.tsx");
  const reason = "historical economic calendar unavailable; no market event on this bar; not validated: insufficient";
  const html = render(ReplayDecisionReason, { action: "flat", reason });
  assert.match(html, /Historical calendar unavailable.*<details[^>]*><summary>Details/);
  assert.match(html, /no market event on this bar/);
  assert.match(render(ReplayDecisionReason, { action: "flat", reason: "custom strategy gate" }), /custom strategy gate/);
  assert.doesNotMatch(render(ReplayDecisionReason, { action: "long", reason: "Long signal detail" }), /Historical calendar unavailable/);
});

test("calendar mode is explicit and defaults to strict", () => {
  const { BacktestView } = require("../components/Backtest.tsx");
  const html = render(BacktestView);
  assert.match(html, /aria-label="Calendar filter"[^>]*><option value="strict" selected=""/);
  assert.match(html, /<option value="disabled">No calendar filter \(simulation only\)/);
});

test("completed zero, missing, and partial are not represented alike", () => {
  const { ResultNet } = require("../components/Backtest.tsx");
  assert.match(render(ResultNet, {net: 0}), /0\.00 R/);
  assert.match(render(ResultNet, {net: null, partial: true}), /—.*Partial/);
});

test("forecast and executable P&L explain their distinct price bases", () => {
  const { ForecastSummary } = require("../components/Backtest.tsx");
  const html = render(ForecastSummary, { forecast: { windows: 30, skill: .1, interval: [.01, .2], verdict: "skill" }});
  assert.match(html, /Forecast at decision price/);
  assert.match(html, /after.*response/i);
});

test("F7 does not leave a field or open dialog", () => {
  const { backtestShortcut } = require("../lib/backtest.ts");
  assert.equal(backtestShortcut("F7", "INPUT", false, false), false);
  assert.equal(backtestShortcut("F7", "BODY", true, false), false);
  assert.equal(backtestShortcut("F7", "BODY", false, false), true);
});

test("backtest cadence metadata matches the Monitor", () => {
  const { decisionTimeframeLabel, decisionPeriodError, previewBudgetText } = require("../lib/backtest.ts");
  assert.deepEqual(["1", "5", "15", "60"].map(decisionTimeframeLabel), ["M1", "M5", "M15", "H1"]);
  assert.equal(decisionPeriodError("2026-11-27", "2026-12-03", 7), "");
  assert.match(decisionPeriodError("2026-11-26", "2026-12-03", 7), /7 UTC days/);
  assert.match(previewBudgetText({calls: 10080, max_calls: 10000}), /10080.*10000/);
});

test("every Scraper model is a local replay with no API cost", () => {
  const { isLocalScraperModel } = require("../lib/backtest.ts");
  for (const m of ["scraper-gold", "scraper-eth", "scraper-btc", "scraper-sol", "scraper-us100", "scraper-us500"])
    assert.ok(isLocalScraperModel(m), m);
  for (const m of ["jev", "laya-classic", "", null, undefined])
    assert.ok(!isLocalScraperModel(m), String(m));
});
