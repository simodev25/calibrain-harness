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

const get = () => require("../lib/position-supervisor.ts");
const ui = () => require("../components/PositionSupervisor.tsx");
const render = (Component, props) => renderToStaticMarkup(React.createElement(Component, props));
const state = { enabled: false, configured: true, model_id: null, models: [{ id: "fixture/reasoning", label: "Reasoning" }],
  analyses_last_hour: 0, hourly_limit: 6, mode: "observation", positions: [] };

test("supervisor selection is local and separate from Jev", async () => {
  const { saveSupervisorSettings } = get();
  const { SupervisorSettings } = ui();
  const requests = [];
  const fetch = global.fetch;
  global.fetch = async (url, opts) => { requests.push([url, opts.method, JSON.parse(opts.body)]); return Response.json(state); };
  try {
    const props = { status: state, draft: { enabled: false, model_id: "fixture/reasoning" }, busy: false,
      onChange() {}, onSave() {} };
    const html = render(SupervisorSettings, props);
    assert.match(html, /Supervisor model/);
    assert.match(html, /Reasoning/);
    assert.match(html, /may incur OpenRouter charges/);
    assert.match(html, /Observation — not executed/);
    assert.doesNotMatch(html, /Place order|Apply stop|Close position/);
    const unavailable = render(SupervisorSettings, { ...props, status: { ...state, configured: false, models: [] } });
    assert.match(unavailable, /No qualified supervisor models/);
    assert.match(unavailable, /type="checkbox"[^>]*disabled/);
    assert.equal(requests.length, 0);
    await saveSupervisorSettings({ enabled: true, model_id: "fixture/reasoning", jev: "unchanged", autoTrade: false });
    assert.deepEqual(requests, [["/api/supervisor/settings", "POST", { enabled: true, model_id: "fixture/reasoning" }]]);
  } finally { global.fetch = fetch; }
});

test("late history cannot leak after account or position changes", async () => {
  const { fetchSupervisorHistory } = get();
  const { createRequestGate } = require("../lib/latest-request.ts");
  const fetch = global.fetch;
  try {
    let release, scope = "market-A:8";
    global.fetch = async () => new Promise(r => { release = r; });
    const gate = createRequestGate(() => scope);
    const result = fetchSupervisorHistory(gate, 8, null);
    scope = "market-B:9";
    release(Response.json({ items: [{ id: 1 }], next_before_id: null }));
    assert.equal(await result, null);
    const next = fetchSupervisorHistory(gate, 9, null);
    gate.cancel();
    release(Response.json({ items: [{ id: 2 }], next_before_id: null }));
    assert.equal(await next, null);
  } finally { global.fetch = fetch; }
});

test("recommendation status separates abstain, expired and error", () => {
  const { SupervisorRecommendation, SupervisorPositionRow } = ui();
  const row = { id: 1, model_id: "fixture/reasoning", status: "accepted", current: false, reason: "Protect profit",
    position_before: { sl: 104, tp: 120 }, proposal: { action: "adjust", sl: 105, tp: null },
    expires_at: Date.now() / 1000 + 60, finished_at: 2 };
  assert.match(render(SupervisorRecommendation, { row }), /No longer current/);
  assert.match(render(SupervisorRecommendation, { row: { ...row, status: "abstain" } }), /Abstained/);
  assert.match(render(SupervisorRecommendation, { row: { ...row, status: "error", reason: "provider_timeout" } }), /Analysis error/);
  const html = render(SupervisorPositionRow, { position: { trade_id: 7, ticket: 5, symbol: "TEST", upnl: 10, currency: "EUR",
    latest: { ...row, current: true } }, allowCurrent: true, onHistory() {} });
  assert.match(html, /104 → 105/);
  assert.match(html, /10 EUR/);
  assert.match(html, /Projected P&amp;L unavailable/);
  assert.match(html, /History/);
});

test("an expired response cannot display a close recommendation as current", () => {
  const { SupervisorRecommendation } = ui();
  const row = { id: 1, model_id: "fixture/reasoning", status: "accepted", current: true,
    reason: "Expired fixture", proposal: { action: "close", sl: null, tp: null },
    expires_at: Date.now() / 1000 - 1, finished_at: 2 };
  const html = render(SupervisorRecommendation, { row });
  assert.match(html, /No longer current/);
  assert.doesNotMatch(html, /Recommend full close|Expired fixture/);
  assert.match(render(SupervisorRecommendation, { row, history: true }), /Recommend full close/);
});

test("position clock and historical review clock show separate backend durations", () => {
  const { SupervisorPositionRow, SupervisorRecommendation } = ui();
  const html = render(SupervisorPositionRow, { position: {trade_id: 8, symbol: 'US30', ticket: 3,
    minutes_remaining: 93, latest: null}, allowCurrent: true, onHistory() {} });
  assert.match(html, /93 min until time-stop/);
  const row = {status: 'accepted', reason: 'Existing protection intact', proposal: {action:'hold'},
    minutes_remaining_at_capture: 95, captured_at: 2511, expires_at: 2631};
  assert.match(render(SupervisorRecommendation, {row, history:true}), /95 min until time-stop at review/);
  assert.doesNotMatch(render(SupervisorRecommendation, {row:{...row, minutes_remaining_at_capture:null},history:true}), /0 min until/);
});

test("expiry between render and effect invalidates the rendered recommendation", (t) => {
  const { SupervisorRecommendation } = ui();
  const row = { id: 1, model_id: "fixture/reasoning", status: "accepted", current: true,
    reason: "Last instant", proposal: { action: "close", sl: null, tp: null },
    expires_at: 1000, finished_at: 2 };
  let now = 999_999, rerenders = 0, effect;
  t.mock.method(Date, "now", () => now);
  t.mock.method(React, "useState", () => [rerenders, fn => { rerenders = fn(rerenders); }]);
  t.mock.method(React, "useEffect", fn => { effect = fn; });
  const draw = () => renderToStaticMarkup(SupervisorRecommendation({ row }));
  assert.match(draw(), /Recommend full close/);
  now = 1_000_001;
  effect();
  assert.equal(rerenders, 1);
  assert.match(draw(), /No longer current/);
  effect();
  assert.equal(rerenders, 1, "an already expired render must not schedule another render");
});
