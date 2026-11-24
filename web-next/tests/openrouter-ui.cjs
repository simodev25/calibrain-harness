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
const { loadOverview } = require("../lib/data.ts");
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
});

test("switching model clears the previous model's signal and refreshes its history", async () => {
  setState({ ov: { settings: { ...settings, model_id: "typesafe/jev-1.14" } },
    decisions: [{ id: 1 }], latest: { BTCUSDT: { id: 1 } } });
  const oldFetch = global.fetch;
  global.fetch = async (url) => {
    if (url === "/api/overview") return Response.json({ settings });
    if (url === "/api/decisions?limit=400") return Response.json([]);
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
