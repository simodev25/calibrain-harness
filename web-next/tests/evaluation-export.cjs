// Exercise EvalView's actual controls/HTTP boundary; no browser, broker or model calls.
const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");
const ts = require("typescript");
const React = require("react");
const root = path.resolve(__dirname, "..");
const resolve = Module._resolveFilename;
Module._resolveFilename = function (name, ...args) {
  return resolve.call(this, name.startsWith("@/") ? path.join(root, name.slice(2)) : name, ...args);
};
for (const ext of [".ts", ".tsx"]) {
  Module._extensions[ext] = (module, filename) => {
    module._compile(ts.transpileModule(fs.readFileSync(filename, "utf8"), {
      compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true },
      fileName: filename,
    }).outputText, filename);
  };
}

// A synchronous hook driver exposes handlers without mocking application logic.
// Effects are not scheduled: each test explicitly invokes Refresh/Export.
let slots = [], cursor = 0;
const hooks = {
  ...React,
  useState(initial) {
    const i = cursor++;
    if (!(i in slots)) slots[i] = initial;
    return [slots[i], value => { slots[i] = typeof value === "function" ? value(slots[i]) : value; }];
  },
  useRef(initial) {
    const i = cursor++;
    if (!(i in slots)) slots[i] = { current: initial };
    return slots[i];
  },
  useEffect() {},
  useCallback: callback => callback,
  useSyncExternalStore: (_subscribe, snapshot) => snapshot(),
};
const load = Module._load;
Module._load = function (name, ...args) {
  // ESM-only canvas dependency is not used by evaluation controls.
  if (name === "lightweight-charts") return {};
  return name === "react" ? hooks : load.call(this, name, ...args);
};
const { EvalView } = require("../components/Views.tsx");
const { setState } = require("../lib/store.ts");
Module._load = load;

const settings = {
  model_id: "typesafe/jev-1.14", market_id: "mt5:test", decision_tf: "5",
  symbols: ["EURUSD.pro"], tf_profiles: {}, models: {},
};
const metrics = execution => ({
  model_quality: {}, ops: {}, edge: {}, consistency: {}, policy: { actions: {} },
  trading: { execution, attempts_by_status: {} },
});
const render = () => { cursor = 0; return EvalView(); };
function nodes(tree, predicate) {
  if (!tree || typeof tree !== "object") return [];
  if (Array.isArray(tree)) return tree.flatMap(node => nodes(node, predicate));
  return [...(predicate(tree) ? [tree] : []), ...nodes(tree.props?.children, predicate)];
}
const button = (tree, label) => nodes(tree, node =>
  node.type === "button" && React.Children.toArray(node.props.children).includes(label))[0];
function setFilters(filters) {
  const index = { symbol: 0, tf: 1, model: 2, run: 3, qset: 4, hours: 5 };
  for (const [key, value] of Object.entries(filters)) {
    const selects = nodes(render(), node => node.type === "select");
    selects[index[key]].props.onChange({ target: { value } });
  }
}
function setup(execution = {}, metricOverrides = {}) {
  slots = [];
  setState({ ov: { settings } });
  const saved = { fetch: global.fetch, document: global.document,
    create: URL.createObjectURL, revoke: URL.revokeObjectURL };
  const requests = [], downloads = [], revoked = [];
  let fail = false;
  global.fetch = async url => {
    requests.push(url);
    return fail ? Response.json({ error: "Export unavailable" }, { status: 503 }) :
      url.startsWith("/api/report") ? new Response("# scoped report", { headers: { "content-type": "text/markdown" } }) :
        Response.json({ ...metrics(execution), ...metricOverrides });
  };
  global.document = { createElement: () => ({ click() { downloads.push(this.download); } }) };
  URL.createObjectURL = () => "blob:report";
  URL.revokeObjectURL = url => revoked.push(url);
  return { requests, downloads, revoked, fail: () => { fail = true; }, cleanup() {
    global.fetch = saved.fetch; global.document = saved.document;
    URL.createObjectURL = saved.create; URL.revokeObjectURL = saved.revoke;
  } };
}

test("bracket rows distinguish side scores, shared fit windows and live weight", async () => {
  const shared = { independent_windows: 15, best_w: 0.75, w: 0.5, fitted: false };
  const env = setup({}, { vs_base_rates: {
    long_bracket: { ...shared, n: 30, brier_kairos: 0 }, short_bracket: { ...shared, n: 29, brier_kairos: 2 },
  }, calibration_weights: { weights: { long_bracket: { model: 1 }, short_bracket: { model: 1 } },
    report: { long_bracket: { fitted: true }, short_bracket: { fitted: true } } } });
  try {
    await button(render(), "Refresh").props.onClick();
    const panel = nodes(render(), node => node.props?.code === "BASE")[0];
    const headers = nodes(panel, n => n.type === "th").map(n => n.props.children);
    const table = nodes(panel, n => n.type === "tr").slice(1).map(row => Object.fromEntries(
      nodes(row, n => n.type === "td").map((n, i) => [headers[i], React.Children.toArray(n.props.children).join("")])));
    assert.deepEqual(table.map(r => [r.Question, r.Scores, r["Fit windows"], r["Brier model"], r["Best w"], r["Sample w"], r["Live w"]]), [
      ["long_bracket", "30", "15", "0.0000", "0.75", "0.50", "1.00"],
      ["short_bracket", "29", "15", "2.0000", "0.75", "0.50", "1.00"],
    ]);
  } finally { env.cleanup(); }
});

for (const [filters, expected] of [
  [{ symbol: "EURUSD.pro", tf: "15", hours: "6", qset: "perp-v1" },
    { symbol: "EURUSD.pro", tf: "15", hours: "6", qset: "perp-v1", model_id: "typesafe/jev-1.14" }],
  [{ run: "42", symbol: "OLDUSDT", hours: "24" }, { run: "42", symbol: "OLDUSDT", hours: "24" }],
  [{ run: "42", model: "typesafe/jev-1.13" }, { run: "42", model_id: "typesafe/jev-1.13" }],
]) {
  test(`metrics and export share the exact UI filters: ${JSON.stringify(filters)}`, async () => {
    const env = setup();
    try {
      setFilters(filters);
      await button(render(), "Refresh").props.onClick();
      await button(render(), "Export report").props.onClick();
      const queries = env.requests.map(url => Object.fromEntries(new URL(url, "http://local").searchParams));
      assert.deepEqual(queries, [expected, expected]);
      assert.equal(env.downloads.length, 1);
      if (filters.run && !filters.model) assert.doesNotMatch(env.downloads[0], /jev-1\.14/);
      // Allow delayed cleanup so browsers can start consuming the blob.
      await new Promise(resolve => setTimeout(resolve, 20));
      assert.deepEqual(env.revoked, ["blob:report"]);
    } finally { env.cleanup(); }
  });
}

test("failed export is handled and shown rather than rejecting its click handler", async () => {
  const env = setup();
  try {
    env.fail();
    await assert.doesNotReject(() => button(render(), "Export report").props.onClick());
    const alerts = nodes(render(), node => node.props?.role === "alert");
    assert.match(JSON.stringify(alerts.map(node => node.props.children)), /Export unavailable/);
    assert.deepEqual(env.downloads, []);
  } finally { env.cleanup(); }
});

test("execution quality distinguishes missing measurements and labels confirmation latency honestly", async () => {
  const env = setup();
  try {
    await button(render(), "Refresh").props.onClick();
    const panel = nodes(render(), node => node.props?.code === "EXEC")[0];
    const rows = panel.props.children.props.rows;
    for (const label of ["Entry slippage", "Stop exit slippage", "Target exit slippage", "Fill ratio"]) {
      assert.equal(rows.find(row => row[0] === label)[1], "Not measured", label);
    }
    const latency = rows.find(row => /latency/i.test(row[0]));
    assert.equal(latency[1], "Not measured");
    assert.match(latency[0] + " " + latency[2], /RPC confirmation/);
    assert.match(latency[2], /not exact.*fill time/i);
  } finally { env.cleanup(); }
});

test("measured zero slippage and zero latency remain actual measurements", async () => {
  const env = setup({
    entry_slip_bp: { mean: 0, p90: 0, max: 0, n: 1 },
    entry_latency_ms: { p50: 0, p90: 0, n: 1 }, fill_ratio_mean: 0,
  });
  try {
    await button(render(), "Refresh").props.onClick();
    const rows = nodes(render(), node => node.props?.code === "EXEC")[0].props.children.props.rows;
    assert.match(rows.find(row => row[0] === "Entry slippage")[1], /0\.0bp/);
    assert.match(rows.find(row => /latency/i.test(row[0]))[1], /0 ms/);
    assert.equal(rows.find(row => row[0] === "Fill ratio")[1], "0.0%");
  } finally { env.cleanup(); }
});

test("historical maker fill timing is not relabelled as MT5 RPC latency", async () => {
  const env = setup({ entry_latency_ms: { n: 1, p50: 4200, p90: 4200 }, entry_latency_kind: "order_to_fill" });
  try {
    await button(render(), "Refresh").props.onClick();
    const rows = nodes(render(), node => node.props?.code === "EXEC")[0].props.children.props.rows;
    const row = rows.find(row => /latency/i.test(row[0]));
    assert.match(row[0] + " " + row[2], /fill/i);
    assert.doesNotMatch(row[0] + " " + row[2], /RPC/);
  } finally { env.cleanup(); }
});
