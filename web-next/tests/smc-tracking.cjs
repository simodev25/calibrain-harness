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
const { TradeTrack } = require("../components/smc/TradeTrack.tsx");
const stopped = {
  issuedAt: 1797300000000, direction: "BUY", entryReached: true, state: "stopped",
  entry: 100, stopLoss: 98, takeProfit1: 102, takeProfit2: 104,
  hitPrice: 98, outcome: "sl", pips: -20, breakeven: null,
};
const card = (plan, price) => renderToStaticMarkup(React.createElement(TradeTrack, { plan, price, pip: .1, decimals: 2 }));

test("a stopped trade cannot turn profitable on a later tick", () => {
  const html = card(stopped, 110);
  assert.match(html, /Closed result −20\.0 pips/);
  assert.doesNotMatch(html, /Open result|Running to TP2/);
});

test("a completed plan shows its final result even without a current tick", () => {
  const html = card({ ...stopped, state: "tp2", outcome: "tp2", hitPrice: 104, pips: 40 }, null);
  assert.match(html, /Closed result \+40\.0 pips/);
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
