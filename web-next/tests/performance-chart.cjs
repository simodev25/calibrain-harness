const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");
const ts = require("typescript");

test("a missing broker history removes its curve instead of displaying old performance", () => {
  // Canvas and React scheduling are the boundaries; run the real chart effects.
  const root = path.resolve(__dirname, "..");
  const originalLoad = Module._load, originalResolve = Module._resolveFilename;
  const react = require("react");
  const refs = [], dependencies = [], callbacks = [];
  let refIndex = 0, effectIndex = 0, state = {
    symbol: "A", ov: { settings: { symbols: ["A", "B"] } },
    perf: { A: [[1, 0], [2, 1]], B: [[1, 0], [2, -1]] },
  };
  const visible = new Set();
  const chart = {
    addSeries(_type, options) {
      const series = { title: options.title, setData() {}, applyOptions() {} };
      visible.add(series); return series;
    },
    removeSeries(series) { visible.delete(series); },
    timeScale: () => ({ fitContent() {} }),
  };
  Module._resolveFilename = function(name, ...args) {
    return originalResolve.call(this, name.startsWith("@/") ? path.join(root, name.slice(2)) : name, ...args);
  };
  Module._load = function(name, parent, ...args) {
    if (name === "react" && parent.filename.endsWith("Charts.tsx")) return {
      ...react,
      useRef(value) {
        const i = refIndex++;
        return refs[i] ||= { current: value };
      },
      useEffect(fn, deps) {
        const i = effectIndex++, old = dependencies[i];
        if (!old || deps.some((v, n) => v !== old[n])) callbacks.push(fn);
        dependencies[i] = deps;
      },
    };
    if (name === "@/lib/store" && parent.filename.endsWith("Charts.tsx")) return { useStore: (sel) => sel(state) };
    if (name === "lightweight-charts") return { createChart: () => chart, LineSeries: "Line" };
    return originalLoad.call(this, name, parent, ...args);
  };
  const oldTs = require.extensions[".ts"], oldTsx = require.extensions[".tsx"];
  for (const ext of [".ts", ".tsx"]) require.extensions[ext] = (mod, filename) => {
    const code = ts.transpileModule(fs.readFileSync(filename, "utf8"), {
      compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true },
      fileName: filename,
    }).outputText;
    mod._compile(code, filename);
  };
  try {
    const { PerfChart } = require("../components/Charts.tsx");
    const render = () => {
      refIndex = effectIndex = 0;
      PerfChart();
      callbacks.splice(0).forEach(fn => fn());
    };
    render();
    assert.deepEqual([...visible].map(s => s.title), ["A", "B"]);
    state = { ...state, perf: { B: [[1, 0], [2, 2]] } };
    render();
    assert.deepEqual([...visible].map(s => s.title), ["B"]);
    state = { ...state, perf: { B: [] } };
    render();
    assert.equal(visible.size, 0);
  } finally {
    Module._load = originalLoad;
    Module._resolveFilename = originalResolve;
    require.extensions[".ts"] = oldTs;
    require.extensions[".tsx"] = oldTsx;
  }
});
