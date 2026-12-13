const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const ts = require("typescript");

function helpers() {
  const filename = require.resolve("../lib/symbol-models.ts");
  const compiled = ts.transpileModule(fs.readFileSync(filename, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS },
  }).outputText;
  const out = { exports: {} };
  new Function("module", "exports", compiled)(out, out.exports);
  return out.exports;
}

test("the inherited choice names the current global model; each Scraper model is offered on its symbol", () => {
  const { symbolModelChoices } = helpers();
  const models = [
    { id: "typesafe/jev-1.14", label: "Jev 1.14" },
    { id: "typesafe/jev-1.13", label: "Jev 1.13" },
    { id: "scraper-gold", label: "Scraper Gold", symbol: "GOLD.pro" },
    { id: "scraper-eth", label: "Scraper ETH", symbol: "ETHUSD" },
  ];
  assert.deepEqual(symbolModelChoices(models, "typesafe/jev-1.14", "EURUSD.pro"), [
    { id: "", label: "Default (Jev 1.14)" }, ...models.slice(0, 2),
  ]);
  assert.equal(symbolModelChoices(models, "typesafe/jev-1.13", "GOLD.pro")[0].label, "Default (Jev 1.13)");
  assert.equal(symbolModelChoices(models, "typesafe/jev-1.13", "GOLD.pro").at(-1).id, "scraper-gold");
  assert.equal(symbolModelChoices(models, "typesafe/jev-1.13", "ETHUSD").at(-1).id, "scraper-eth");
  assert.equal(symbolModelChoices(models, "typesafe/jev-1.13", "GOLD.PRO").length, 3);
});

test("only changed watched models are sent and a reset is explicit", () => {
  const { modelEdits } = helpers();
  assert.deepEqual(modelEdits(["GOLD.pro", "EURUSD.pro", "USDJPY.pro"],
    { "GOLD.pro": "scraper-gold", "EURUSD.pro": "typesafe/jev-1.13" },
    { "EURUSD.pro": "typesafe/jev-1.13", "USDJPY.pro": "typesafe/jev-1.14", "GBPUSD.pro": "typesafe/jev-1.13" }),
    { "GOLD.pro": null, "USDJPY.pro": "typesafe/jev-1.14" });
});

test("no Scraper route needs Jev requests, and the budget ignores every one of them", () => {
  const { needsJevRequests, isScraperModel } = helpers();
  for (const m of ["scraper-gold", "scraper-eth", "scraper-btc", "scraper-sol", "scraper-us100", "scraper-us500"])
    assert.ok(isScraperModel(m), m);
  for (const m of ["typesafe/jev-1.14", "", null, undefined])
    assert.ok(!isScraperModel(m), String(m));
  assert.equal(needsJevRequests({ ETHUSD: "scraper-eth" }, "ETHUSD", "typesafe/jev-1.14"), false);
  assert.equal(needsJevRequests({ "US500.pro": "scraper-us500" }, "US500.pro", "typesafe/jev-1.14"), false);
  assert.equal(needsJevRequests({}, "ETHUSD", "typesafe/jev-1.14"), true);
  assert.equal(needsJevRequests({ "GOLD.pro": "scraper-gold" }, "GOLD.pro", "typesafe/jev-1.14"), false);
});

test("each Scraper id maps to its own label for the monitor", () => {
  const { scraperModelLabel } = helpers();
  assert.equal(scraperModelLabel("scraper-gold"), "Scraper Gold");
  assert.equal(scraperModelLabel("scraper-eth"), "Scraper ETH");
  assert.equal(scraperModelLabel("scraper-us500"), "Scraper US500");
  assert.equal(scraperModelLabel("typesafe/jev-1.14"), null);
  assert.equal(scraperModelLabel(undefined), null);
});
