const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const ts = require("typescript");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");

require.extensions[".tsx"] = require.extensions[".ts"] = (mod, name) => {
  const load = mod.require.bind(mod);
  mod.require = id => id === "@/lib/smc" ? require("../lib/smc.ts") : load(id);
  mod._compile(ts.transpileModule(fs.readFileSync(name, "utf8"), {
    fileName: name,
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
  }).outputText, name);
};
const { ProjectedEntry, TradeTrack } = require("../components/smc/TradeTrack.tsx");
const stopped = {
  issuedAt: 1797300000000, direction: "BUY", entryReached: true, state: "stopped",
  entry: 100, stopLoss: 98, takeProfit1: 102, takeProfit2: 104,
  hitPrice: 98, outcome: "sl", pips: -20, breakeven: null,
};
const card = (plan, price, execution) => renderToStaticMarkup(React.createElement(TradeTrack, { plan, price, execution, pip: .1, decimals: 2 }));
const reached = { ...stopped, state: "running", hitPrice: null, pips: 0 };

test("a reached price and refused submission are not a real trade", () => {
  const html = card(reached, 100, { status: "not_submitted", ticket: null, reason: "Entry already reached" });
  assert.match(html, /Entry level reached/);
  assert.match(html, /No MT5 order sent/);
  assert.match(html, /Entry already reached/);
  assert.doesNotMatch(html, /MT5 position open|Open result|· Open/);
});

test("only an MT5 fill with a ticket shows an open position, even when the quote is missing", () => {
  assert.match(card(reached, null, { status: "filled", ticket: 321, reason: null }), /MT5 position open.*#321/);
  assert.match(card(reached, 100, { status: "submitted", ticket: 123, reason: null }), /MT5 order submitted.*#123/);
  assert.match(card(reached, 100, { status: "uncertain", ticket: 321, reason: null }), /MT5 execution unconfirmed/);
  assert.match(card(reached, 100, null), /No MT5 order recorded/);
  for (const execution of [null, { status: "submitted", ticket: 123 }, { status: "filled", ticket: null }]) {
    assert.doesNotMatch(card(reached, 100, execution), /MT5 position open/);
  }
});

test("a stopped trade cannot turn profitable on a later tick", () => {
  const html = card(stopped, 110);
  assert.match(html, /Closed plan result −20\.0 pips/);
  assert.doesNotMatch(html, /Open result|Tracking TP2/);
});

test("a completed plan shows its final result even without a current tick", () => {
  const html = card({ ...stopped, state: "tp2", outcome: "tp2", hitPrice: 104, pips: 40 }, null);
  assert.match(html, /Closed plan result \+40\.0 pips/);
  assert.match(html, /Target Complete/);
});

test("pending plans show distance to entry instead of floating profit", () => {
  const html = card({ ...stopped, state: "pending", entryReached: false, hitPrice: null, pips: 0 }, 101);
  assert.match(html, /10\.0 pips to entry/);
  assert.doesNotMatch(html, /Open result|· Open/);
});

test("withdrawn and cancelled plans never present an active result", () => {
  for (const state of ["withdrawn", "cancelled"]) assert.equal(card({ ...stopped, state }, 110), "");
});

test("an expired MT5 order stays visible even after the analysis plan is cancelled", () => {
  const html = card({ ...reached, state: "cancelled" }, null, { status: "expired", ticket: 321, reason: null });
  assert.match(html, /Plan cancelled/);
  assert.match(html, /MT5 order expired.*#321/);
  assert.doesNotMatch(html, /Current plan result/);
});

test("a projected limit shows the broker ticket without claiming the retest is confirmed", () => {
  const html = renderToStaticMarkup(React.createElement(ProjectedEntry, {
    execution: { status: "submitted", ticket: 321, reason: null },
  }));
  assert.match(html, /Awaiting retrace/);
  assert.match(html, /MT5 order submitted.*#321/);
  assert.doesNotMatch(html, /Entry level reached|MT5 position open/);
});
