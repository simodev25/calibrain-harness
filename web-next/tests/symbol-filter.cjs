const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const ts = require("typescript");

require.extensions[".ts"] = (module, filename) => {
  module._compile(ts.transpileModule(fs.readFileSync(filename, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
    fileName: filename,
  }).outputText, filename);
};
const helpers = () => require("../lib/symbol-filter.ts");

for (const [path, expected] of [
  ["Crypto\\BTCUSD", "crypto"], ["Forex\\EURUSD", "forex"],
  ["PRO\\FX\\Major\\EURUSD.pro", "forex"], ["PRO\\FX\\Non-Major\\GBPJPY.pro", "forex"],
  ["PRO\\Indices\\Major\\DE30.pro", "indices"], ["PRO\\Indices\\Non-Major\\ES35.pro", "indices"],
  ["PRO\\Noble\\GOLD.pro", "metals"], ["PRO\\Energy\\OILWTI.pro", "energy"],
  ["PRO\\Commodities\\COFFEE.pro", "commodities"],
  ["Equities_CFD\\US\\AAPL", "stocks"], ["ETF_CFD\\ASHR_CFD.ETF", "etfs"],
  [" pro / indices / Major / US500.pro ", "indices"],
  ["Unknown\\BTCUSD", "other"], ["", "other"], ["NewCrypto\\Something", "other"],
  ["PRO\\constructor\\X", "other"], ["PRO\\__proto__\\X", "other"],
]) {
  test(`broker folder ${JSON.stringify(path)} is ${expected}`, () => {
    assert.equal(helpers().brokerSymbolCategory({ path }), expected);
  });
}

test("missing folder uses the attributed asset_type, never guesses from a symbol", () => {
  const { brokerSymbolCategory } = helpers();
  assert.equal(brokerSymbolCategory({ asset_type: "Crypto\\BTCUSD" }), "crypto");
  assert.equal(brokerSymbolCategory({}), "other");
  assert.equal(brokerSymbolCategory({ path: "Unknown\\X", asset_type: "Crypto" }), "other");
});

const rows = Object.freeze([
  Object.freeze({ symbol: "BTCUSD", path: "Crypto\\BTCUSD", selected: false }),
  Object.freeze({ symbol: "ADAUSD", path: "Crypto\\ADAUSD", selected: true }),
  Object.freeze({ symbol: "EURUSD.pro", path: "PRO\\FX\\Major\\EURUSD.pro" }),
  Object.freeze({ symbol: "DE30.pro", path: "PRO\\Indices\\Major\\DE30.pro" }),
  Object.freeze({ symbol: "UNKNOWN", path: "Future\\UNKNOWN" }),
]);

test("category and trimmed case-insensitive symbol search intersect without modifying the draft", () => {
  const { filterBrokerSymbols } = helpers();
  const selected = Object.freeze(["EURUSD.pro", "BTCUSD"]);
  assert.deepEqual(filterBrokerSymbols(rows, "crypto", "  btc ", selected), [rows[0]]);
  assert.deepEqual(filterBrokerSymbols(rows, "indices", "usd", selected), []);
  assert.deepEqual(filterBrokerSymbols(rows, "all", "", selected), [...rows]);
  assert.deepEqual(filterBrokerSymbols(rows, "other", "", selected), [rows[4]]);
  assert.deepEqual(selected, ["EURUSD.pro", "BTCUSD"]);
});

test("Selected follows the current draft across categories, not the saved broker flags", () => {
  const { filterBrokerSymbols } = helpers();
  assert.deepEqual(filterBrokerSymbols(rows, "selected", "", ["DE30.pro", "BTCUSD"]), [rows[0], rows[3]]);
  assert.deepEqual(filterBrokerSymbols(rows, "selected", "de30", ["DE30.pro", "BTCUSD"]), [rows[3]]);
  assert.deepEqual(filterBrokerSymbols(rows, "selected", "", []), []);
});
