// Dependency-free render tests using the project's TypeScript and React packages.
const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");
const ts = require("typescript");
const root = path.resolve(__dirname, "..");
const resolve = Module._resolveFilename;
Module._resolveFilename = function (name, ...args) {
  return resolve.call(this, name.startsWith("@/") ? path.join(root, name.slice(2)) : name, ...args);
};
for (const ext of [".ts", ".tsx"]) {
  Module._extensions[ext] = (module, filename) => {
    const code = ts.transpileModule(fs.readFileSync(filename, "utf8"), {
      compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true },
      fileName: filename,
    }).outputText;
    module._compile(code, filename);
  };
}
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const { getState, setState } = require("../lib/store.ts");
const { loadOverview, loadDecisions } = require("../lib/data.ts");
const { ControlBar, Alerts } = require("../components/TopBar.tsx");

const settings = {
  model_provider: "openrouter", model_id: "typesafe/jev-1.13", decision_tf: "5",
  tf_profiles: {}, horizon_minutes: 120, atr_tf: "15", symbols: ["BTCUSDT"],
  models: {
    "typesafe/jev-1.14": { label: "Jev 1.14", vendor: "TypeSafe via OpenRouter", model_id: "typesafe/jev-1.14", configured: true },
    "typesafe/jev-1.13": { label: "Jev 1.13", vendor: "TypeSafe via OpenRouter", model_id: "typesafe/jev-1.13", configured: true },
  },
};

test("model selector marks the selected Jev version, not the fixed provider", () => {
  setState({ ov: { settings } });
  const html = renderToStaticMarkup(React.createElement(ControlBar));
  assert.match(html, /OpenRouter/);
  assert.match(html, /aria-pressed="true"[^>]*>[^]*?Jev 1\.13/);
  assert.doesNotMatch(html, /Kairos|minara\.cloud|console\.typesafe/);
});

test("missing model credential directs the user to an OpenRouter key", () => {
  setState({ ov: { settings, kairos: { label: "Jev 1.13", configured: false }, data: {}, account: null } });
  const html = renderToStaticMarkup(React.createElement(Alerts));
  assert.match(html, /OpenRouter.*key not set/);
  assert.doesNotMatch(html, /Market data is live/);
});

test("archive preview does not prompt for Jev credentials or imply a live feed", () => {
  setState({ ov: { settings, session_mode:"xasset_archive_preview", kairos:{label:"Jev 1.13",configured:false},
    data:{ws_connected:false}, mt5:{connected:false}, account:null, executor_error:"Archive disconnected" } });
  const html=renderToStaticMarkup(React.createElement(Alerts));
  assert.match(html,/XASSET archive preview/);
  assert.match(html,/Jev and order execution are off/);
  assert.doesNotMatch(html,/key not set|Add key|Market data is live|MT5 MCP\.|Live stream reconnecting/);
});

test("switching model clears the previous model's signal and refreshes its history", async () => {
  setState({ ov: { settings: { ...settings, model_id: "typesafe/jev-1.14" } },
    decisions: [{ id: 1 }], latest: { BTCUSDT: { id: 1 } } });
  const oldFetch = global.fetch;
  global.fetch = async (url) => {
    if (url === "/api/overview") return Response.json({ settings });
    if (url.startsWith("/api/decisions?")) return Response.json([]);
    throw new Error(`Unexpected URL ${url}`);
  };
  try {
    await loadOverview();
    assert.deepEqual(getState().decisions, []);
    assert.deepEqual(getState().latest, {});
  } finally {
    global.fetch = oldFetch;
  }
});

test("a model override invalidates only the affected signal and loads effective decisions", async () => {
  const prior = { ...settings, symbols: ["BTCUSDT", "GOLD.pro"] };
  const current = { ...prior, symbol_models: { "GOLD.pro": "scraper-gold" } };
  const btc = { id: 2, symbol: "BTCUSDT", model_id: settings.model_id };
  const gold = { id: 1, symbol: "GOLD.pro", model_id: settings.model_id };
  const book = { symbol: "GOLD.pro" };
  setState({ ov: { settings: prior }, latest: { BTCUSDT: btc, "GOLD.pro": gold }, book });
  const oldFetch = global.fetch;
  const urls = [];
  global.fetch = async (url) => {
    urls.push(url);
    if (url === "/api/overview") return Response.json({ settings: current });
    if (url.startsWith("/api/decisions?")) return Response.json([btc, gold]);
    throw new Error(`Unexpected URL ${url}`);
  };
  try {
    await loadOverview();
    assert.deepEqual(getState().latest, { BTCUSDT: btc });
    assert.equal(getState().book, book);
    assert.ok(urls.some((url) => url.includes("scope=effective")));
  } finally {
    global.fetch = oldFetch;
  }
});

for (const switchModel of [true, false]) {
  test(`late history cannot overwrite a newer ${switchModel ? "model" : "same-model refresh"}`, async () => {
    const oldSettings = { ...settings, model_id: "typesafe/jev-1.14" };
    setState({ ov: { settings: oldSettings }, decisions: [], latest: {} });
    const oldFetch = global.fetch;
    let releaseOld;
    let count = 0;
    const newModel = switchModel ? settings.model_id : oldSettings.model_id;
    global.fetch = async (url) => {
      if (url === "/api/overview") return Response.json({ settings: { ...settings, model_id: newModel } });
      if (url.startsWith("/api/decisions?")) {
        if (++count === 1) return new Promise((resolve) => { releaseOld = resolve; });
        return Response.json([{ id: 2, symbol: "BTCUSDT", model_id: newModel }]);
      }
      throw new Error(`Unexpected URL ${url}`);
    };
    try {
      const pending = loadDecisions();
      if (switchModel) await loadOverview();
      else await loadDecisions();
      releaseOld(Response.json([{ id: 1, symbol: "BTCUSDT", model_id: oldSettings.model_id }]));
      await pending;
      assert.equal(getState().ov.settings.model_id, newModel);
      assert.equal(getState().latest.BTCUSDT.id, 2);
    } finally {
      global.fetch = oldFetch;
    }
  });
}

test("evaluation request gate rejects older requests and invalidates unmounted filter results", () => {
  const { createRequestGate } = require("../lib/latest-request.ts");
  const gate = createRequestGate();
  const old = gate.start();
  const recent = gate.start();
  assert.equal(old(), false);
  assert.equal(recent(), true);
  gate.cancel();
  assert.equal(recent(), false);
  assert.equal(gate.start()(), true);
});

test("MT5 controls identify the venue and never offer Bybit", () => {
  setState({ ov: { settings: { ...settings, venue_name: "mt5", market_id: "mt5:A" }, mt5: { read_only: true } } });
  const html = renderToStaticMarkup(React.createElement(ControlBar));
  assert.match(html, /MT5 Demo/);
  assert.doesNotMatch(html, /Bybit|testnet/i);
});

test("account switch clears foreign signal and market caches even for the same model", async () => {
  setState({ ov: { settings: { ...settings, market_id: "mt5:A" } },
    decisions: [{ id: 1 }], latest: { "EURUSD.pro": { id: 1 } },
    mkt: { symbol: "EURUSD.pro" }, ticks: { "EURUSD.pro": { last: "1.1" } } });
  const oldFetch = global.fetch;
  global.fetch = async (url) => {
    if (url === "/api/overview") return Response.json({ settings: { ...settings, market_id: "mt5:B" } });
    if (url.startsWith("/api/decisions?")) return Response.json([]);
    throw new Error(`Unexpected URL ${url}`);
  };
  try {
    await loadOverview();
    assert.deepEqual(getState().latest, {});
    assert.equal(getState().mkt, null);
    assert.deepEqual(getState().ticks, {});
  } finally { global.fetch = oldFetch; }
});

test("MT5 account renders lots and account currency, unavailable panels are explicit", () => {
  // Browser-only canvas library is outside this server-rendered panel test.
  const chartPath = require.resolve("../components/Charts.tsx");
  require.cache[chartPath] = { id: chartPath, filename: chartPath, loaded: true,
    exports: { IndicatorsMenu: () => null, PerfChart: () => null, PerfLegend: () => null, PriceChart: () => null } };
  const { MonitorView } = require("../components/Monitor.tsx");
  setState({ symbol: "EURUSD.pro", ov: { settings: { ...settings, venue_name: "mt5", symbols: ["EURUSD.pro"] },
    kairos: {}, data: {}, mt5: { read_only: true }, account: { wallet: { currency: "EUR", equity: 10000 },
      currency: "EUR", positions: [{ ticket: 1, symbol: "EURUSD.pro", size: .1, side: "long", owned: false }],
      open_orders: 0 } }, mon: { rows: [] }, mkt: null, decisions: [], latest: {} });
  const html = renderToStaticMarkup(React.createElement(MonitorView, { hidden: true }));
  assert.match(html, /EUR/);
  assert.match(html, /lots/);
  assert.match(html, /unavailable/i);
  assert.doesNotMatch(html, /USDT|Bybit|testnet/i);
  setState({ mon: { rows: [{ symbol: "EURUSD.pro", last: 1.1, quote_stale: true, quote_age_s: -3599 }] } });
  const skewed = renderToStaticMarkup(React.createElement(MonitorView, { hidden: true }));
  assert.match(skewed, /clock mismatch/i);
});

test("broker dashboard shows measured 24h returns and no collecting or funding countdown", () => {
  const { MonitorView } = require("../components/Monitor.tsx");
  const { StatusLine, AppHeader } = require("../components/TopBar.tsx");
  const symbol = "EURUSD.pro";
  setState({ symbol, ticks: { [symbol]: { last: "1.1", pct24h: 999, ts: Date.now() } },
    ov: { settings: { ...settings, symbols: [symbol], market_id: "mt5:A" }, kairos: {}, data: {},
      account: { wallet: {}, positions: [], opening_intents: 2, pending_orders: 1, currency: "EUR",
        open_orders: [{ ticket: 1, symbol, side: "buy", kind: "stop", volume: 0.4, price: 1.2, sl: 1.1, tp: 1.3 }] } },
    mon: { rows: [{ symbol, last: 1.1, pct24h: 2.5, quote_age_s: 1, quote_stale: false, bid: 1.0999, ask: 1.1001 }] },
    mkt: { symbol, pct24h: 2.5, ticker: { lastPrice: 1.1, price24hPcnt: 999, bid1Price: 1.0999, ask1Price: 1.1001 },
      bars: [], instrument: {}, state_preview: null }, decisions: [], latest: {} });
  const html = renderToStaticMarkup(React.createElement(MonitorView, { hidden: false }));
  const watchlist = html.match(/<section class="pnl a-mon">(.*?)<\/section>/s)[1];
  const chart = html.match(/<section class="pnl a-chart">(.*?)<\/section>/s)[1];
  const stats = html.match(/<section class="pnl a-stats">(.*?)<\/section>/s)[1];
  const acct = html.match(/<section class="pnl a-acct">(.*?)<\/section>/s)[1];
  assert.match(watchlist, /\+2\.50%/);
  assert.match(chart, /\+2\.50%/);
  assert.doesNotMatch(watchlist+chart, /999\.00%/);
  assert.match(stats, /Broker quote/);
  assert.match(stats, /ticks/);
  assert.match(stats, /unavailable/i);
  assert.doesNotMatch(stats, /collecting|Open interest|\$—|Funding 8h/);
  assert.match(acct, /2 opening intents/);
  assert.match(acct, /1 broker pending orders/);
  assert.match(acct, /Pending orders/);
  assert.match(acct, /buy stop/);
  const footer = renderToStaticMarkup(React.createElement(StatusLine));
  assert.doesNotMatch(footer, /funding in/i);
  assert.match(footer, /quote/i);
  const header = renderToStaticMarkup(React.createElement(AppHeader));
  assert.doesNotMatch(header, /cancel orders/i);
  assert.match(html, /Analyze now/);
  assert.match(html, /no order/i);
  setState({ mon: { rows: [{ symbol, bid: 1.0999, ask: 1.1001, quote_stale: false,
    quote_age_s: 0.1, quote_time_s: Date.now()/1000 - 3600 }] } });
  const old = renderToStaticMarkup(React.createElement(MonitorView, { hidden: false }));
  const statsOld = old.match(/<section class="pnl a-stats">(.*?)<\/section>/s)[1];
  assert.match(statsOld, /Stale \/ market closed/);
  assert.doesNotMatch(statsOld, />Fresh</);
  const footerOld = renderToStaticMarkup(React.createElement(StatusLine));
  assert.match(footerOld, /stale \/ closed/);
});

test("MT5 Market map renders the watchlist with signed or unavailable returns", () => {
  const { MonitorView } = require("../components/Monitor.tsx");
  const symbols = ["EURUSD.pro", "GOLD.pro", "GBPJPY.pro", "BTCUSD", "ADAUSD"];
  setState({ symbol: symbols[0], ov: { settings: { ...settings, venue_name: "mt5", symbols },
    kairos: {}, data: {}, mt5: { read_only: true }, account: null },
    mon: { rows: [], universe: [
      { symbol: symbols[0], pct24h: 2, as_of: 1795700400 },
      { symbol: symbols[1], pct24h: -2, as_of: 1795700400 },
      { symbol: symbols[2], pct24h: 0, as_of: 1795700400 },
      { symbol: symbols[3], pct24h: null, previous_close_pct: 1.25, as_of: 1795700400 },
      { symbol: "OLDUSDT", turnover24h: 1234 },
    ] }, mkt: null, decisions: [], latest: {} });
  const html = renderToStaticMarkup(React.createElement(MonitorView, { hidden: false }));
  const map = html.match(/<section class="pnl a-map">(.*?)<\/section>/s)[1];
  const tiles = [...map.matchAll(/<button[^>]*class="map-tile"[^>]*>(.*?)<\/button>/gs)];
  assert.equal(tiles.length, 5);
  for (const [i, [tone, value]] of [["up", "+2.00%"], ["down", "−2.00%"], ["flat", "0.00%"], ["up", "+1.25%"], ["unknown", "—"]].entries()) {
    assert.match(tiles[i][0], new RegExp(`data-change="${tone}"`));
    assert.ok(tiles[i][1].includes(symbols[i]) && tiles[i][1].includes(value));
  }
  assert.match(tiles[0][0], /aria-pressed="true"/);
  assert.match(tiles[3][1], /Prev close/);
  assert.match(tiles[3][0], /since previous close/);
  assert.doesNotMatch(tiles[3][0], /over 24/);
  assert.doesNotMatch(map, /OLDUSDT|Bybit|Turnover map unavailable/);
});

test("MT5 Activity shows quote observations in their own units, never trades", () => {
  const { MonitorView } = require("../components/Monitor.tsx");
  const symbol = "EURUSD.pro";
  const ts = 1795700400;
  setState({ symbol, ov: { settings: { ...settings, venue_name: "mt5", symbols: [symbol] },
    kairos: {}, data: {}, mt5: {}, account: null }, mkt: null, decisions: [], latest: {} });
  const panel = () => renderToStaticMarkup(React.createElement(MonitorView, { hidden: false }))
    .match(/<section class="pnl a-tape">(.*?)<\/section>/s)[1];
  setState({ mon: { rows: [], activity: { source: "mt5", window_min: 60, available: true, events: [
    { symbol, kind: "price_move", ts, value: -10 },
    { symbol, kind: "spread_widening", ts, value: 7, baseline: 4 },
    { symbol, kind: "tick_spike", ts, value: 50, baseline: 20 },
  ] }, tape: [{ symbol, kind: "BLOCK", ts, notional: 12345 }] } });
  const html = panel();
  assert.match(html, /MT5 Activity/);
  assert.match(html, /Price move.*−10\.0 bp/s);
  assert.match(html, /Spread widening.*4.*7.*pts/s);
  assert.match(html, /Tick spike.*50 ticks/s);
  assert.match(html, /not trades/i);
  assert.doesNotMatch(html, /BLOCK|LIQ|Notional \$/);
  setState({ mon: { rows: [], activity: { source: "mt5", window_min: 60, available: true, events: [] } } });
  assert.match(panel(), /No notable quote activity/);
  setState({ mon: { rows: [], activity: { source: "mt5", window_min: 60, available: false, events: [] } } });
  assert.match(panel(), /Quote activity unavailable/);
});

test("Order book shows broker sizes only for the selected, current depth; otherwise quotes", () => {
  const { MonitorView } = require("../components/Monitor.tsx");
  const symbol = "EURUSD.pro";
  setState({ symbol, ov: { settings: { ...settings, symbols: [symbol], market_id: "mt5:A", venue_name: "mt5" },
    kairos: {}, data: {}, mt5: {}, account: null }, ticks: {},
    mon: { rows: [] }, mkt: { symbol, ticker: { bid1Price: 1.09725, ask1Price: 1.09733 }, instrument: { digits: 5 } },
    book: null, decisions: [], latest: {} });
  const renderBook = () => renderToStaticMarkup(React.createElement(MonitorView, { hidden: false }))
    .match(/<section class="pnl a-book">(.*?)<\/section>/s)[1];
  const depth = { symbol, market_id: "mt5:A", broker: "OANDATMS-MT5", available: true, size_unit: "broker",
    sampled_at: 1795700400, ts: Date.now(), bids: [[1.09725, 1000000.25]], asks: [[1.09733, 2500000]] };
  setState({ book: depth });
  const visible = renderBook();
  assert.match(visible, /MT5 broker depth/);
  assert.match(visible, /OANDATMS-MT5/);
  assert.match(visible, /1,000,000\.25/);
  assert.match(visible, /Broker size/);
  assert.doesNotMatch(visible.replace(/<[^>]*>/g, " "), /Level \$|Cum \$|\blots\b/i);
  for (const book of [null, { ...depth, symbol: "GOLD.pro" }, { ...depth, market_id: "mt5:B" },
                      { ...depth, ts: Date.now() - 20000 }, { ...depth, available: false }]) {
    setState({ book });
    const fallback = renderBook();
    assert.match(fallback, /Quotes only/);
    assert.match(fallback, /1\.09725/);
    assert.match(fallback, /1\.09733/);
    assert.match(fallback, /0\.00008/);
    assert.doesNotMatch(fallback, /1,000,000|Broker size/);
  }
});

test("late or aborted broker depth never replaces the displayed symbol's book", async () => {
  const { loadBook } = require("../lib/data.ts");
  const symbols = ["EURUSD.pro", "GOLD.pro"];
  const previousFetch = global.fetch;
  let resolve;
  global.fetch = () => new Promise((done) => { resolve = done; });
  try {
    setState({ ov: { settings: { ...settings, symbols, market_id: "mt5:A" } }, symbol: symbols[0], book: null });
    const busy = loadBook(new AbortController().signal);
    const active = { symbol: symbols[1], market_id: "mt5:A", available: true };
    setState({ symbol: symbols[1], book: active });
    resolve(Response.json({ symbol: symbols[0], market_id: "mt5:A", available: true }));
    await busy;
    assert.deepEqual(getState().book, active);
    const controller = new AbortController();
    const cancelled = loadBook(controller.signal);
    controller.abort();
    resolve(Response.json({ ...active, available: false }));
    await cancelled;
    assert.deepEqual(getState().book, active);
  } finally { global.fetch = previousFetch; }
});

for (const kind of ["monitor", "perf"]) {
  test(`late account-A ${kind} response cannot overwrite account B`, async () => {
    const data = require("../lib/data.ts");
    const load = kind === "monitor" ? data.loadMonitor : data.loadPerf;
    const field = kind === "monitor" ? "mon" : "perf";
    setState({ ov: { settings: { ...settings, market_id: "mt5:A" } }, [field]: null });
    const oldFetch = global.fetch;
    let release;
    global.fetch = async () => new Promise(resolve => { release = resolve; });
    try {
      const pending = load();
      setState({ ov: { settings: { ...settings, market_id: "mt5:B" } }, [field]: { account: "B" } });
      release(Response.json({ account: "A" }));
      await pending;
      assert.deepEqual(getState()[field], { account: "B" });
    } finally { global.fetch = oldFetch; }
  });
}

test("view request gates invalidate same-model account and timeframe changes", () => {
  const { createRequestGate } = require("../lib/latest-request.ts");
  const { liveScope } = require("../lib/store.ts");
  setState({ ov: { settings: { ...settings, market_id: "mt5:A" } } });
  const gate = createRequestGate(liveScope);
  const accountA = gate.start();
  setState({ ov: { settings: { ...settings, market_id: "mt5:B" } } });
  assert.equal(accountA(), false);
  const timeframe = gate.start();
  setState({ ov: { settings: { ...settings, market_id: "mt5:B", decision_tf: "15" } } });
  assert.equal(timeframe(), false);
});
