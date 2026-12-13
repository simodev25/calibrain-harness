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
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2022 },
  }).outputText, name);
}

test("XASSET shows real zero relationships without offering a disabled research control", () => {
  const { XAssetStatus } = require("../components/XAsset.tsx");
  const markup = renderToStaticMarkup(React.createElement(XAssetStatus, {
    overview: { mode: "DISABLED", active_relationships: 0, signal_status: "DISABLED", controls: false },
  }));
  assert.match(markup, /0 active relationships/);
  assert.match(markup, /No validated predictions/);
  assert.doesNotMatch(markup, /Start research/);
});

test("correlation shows a measured zero separately from missing evidence", () => {
  const { Heatmap } = require("../components/XAsset.tsx");
  const markup = renderToStaticMarkup(React.createElement(Heatmap, {
    rows: [
      { source: "gold-cfd", target: "wti-cfd", correlation: 0, n: 31 },
      { source: "wti-cfd", target: "gold-cfd", correlation: null, n: 0 },
    ],
  }));
  assert.match(markup, /0\.00.*n=31/);
  assert.match(markup, /—.*n=0/);
});

test("shadow forecast shows a pending outcome without presenting a probability", () => {
  const { ShadowPanel } = require("../components/XAsset.tsx");
  const markup = renderToStaticMarkup(React.createElement(ShadowPanel, {
    predictions: [{ id: "p1", target: "gold-cfd", version: 1, issued: 900, entry: 1200, exit: 1500,
      forecast_return: .002, baseline_return: .001, actual_return: null, status: "PENDING" }],
    performance: [], status: "SHADOW_FORECAST",
  }));
  assert.match(markup, /PENDING/);
  assert.match(markup, /\+0\.200%/);
  assert.match(markup, /not a probability/i);
});

test("correlation break labels evidence as exploratory and not a signal", () => {
  const { BreakPanel } = require("../components/XAsset.tsx");
  const markup = renderToStaticMarkup(React.createElement(BreakPanel, { events: [{ source: "aa", target: "bb", minutes: 5,
    reference_r: .90, recent_r: -.85, reference_n: 250, recent_n: 120, delta_ci95: [-1.78, -1.65], recent_end: 600,
    observed_at: 620 }] }));
  assert.match(markup, /Exploratory.*not predictive/);
  assert.match(markup, /\+0\.90.*-0\.85/);
});

test("reaction radar demarcates one-bar diagnostic from actionable forecasts", () => {
  const { TimingRadar } = require("../components/XAsset.tsx");
  const html = renderToStaticMarkup(React.createElement(TimingRadar, {
    rows:[{ source:"aa",target:"bb",reaction_bars:1,correlation:-.93,n:236 }], names:{ aa:"A",bb:"B" },
  }));
  assert.match(html,/One-bar reaction diagnostic/);
  assert.match(html,/-0\.93/);
  assert.match(html,/Not executable/);
});

test("published directed relationship graph does not plot rejected edges", () => {
  const { RelationshipGraph } = require("../components/XAsset.tsx");
  const html = renderToStaticMarkup(React.createElement(RelationshipGraph, {
    edges:[{source:"aa",target:"bb",id:"proof1",lag_bars:2,state:"VALIDATED"},
      {source:"cc",target:"dd",id:"nogo",lag_bars:1,state:"REJECTED"}],
  }));
  assert.match(html,/Validated information edges/);
  const text = html.replace(/<[^>]+>/g, "");
  assert.match(text,/aa → bb/);
  assert.doesNotMatch(text,/cc → dd/);
});

test("a structurally valid calendar is not labelled broker-attested", () => {
  const { XAssetStatus } = require("../components/XAsset.tsx");
  const html = renderToStaticMarkup(React.createElement(XAssetStatus, {
    overview: { mode: "SHADOW", signal_status: "INSUFFICIENT_EVIDENCE", active_relationships: 0,
      calendar_status: "VALID_STRUCTURE_ORIGIN_NOT_ATTESTED" },
  }));
  assert.match(html,/Calendar format valid; broker origin not attested/);
});

test("an unqualified market policy is not described only as missing data", () => {
  const { XAssetStatus } = require("../components/XAsset.tsx");
  const html = renderToStaticMarkup(React.createElement(XAssetStatus, {
    overview: {mode:"SHADOW",signal_status:"DATA_STALE",active_relationships:0,market_policy_status:"NOT_QUALIFIED"},
  }));
  assert.match(html,/Market validation policy not qualified/);
  assert.match(html,/DATA_STALE/);
});

test("a connected research pilot with stale broker quotes must not show a live label", () => {
  const { XAssetStatus } = require("../components/XAsset.tsx");
  const html=renderToStaticMarkup(React.createElement(XAssetStatus, {
    overview: {mode:"RESEARCH",signal_status:"DATA_STALE",active_relationships:0,market_policy_status:"NOT_QUALIFIED",
      pilot_feed:{status:"CONNECTED_QUOTES_STALE",fresh:0,stale:3}},
  }));
  assert.match(html,/MT5 demo connected; no fresh quotes/);
  assert.match(html,/Market validation policy not qualified/);
  assert.doesNotMatch(html,/Live MT5 demo/);
});

test("a pilot does not label quotes live before checking the client clock", () => {
  const { XAssetStatus } = require("../components/XAsset.tsx");
  const html=renderToStaticMarkup(React.createElement(XAssetStatus, {
    overview:{mode:"RESEARCH",signal_status:"INSUFFICIENT_EVIDENCE",active_relationships:0,
      pilot_feed:{status:"FRESH_DEMO_QUOTES",fresh:2,stale:1,expires_at:Date.now() / 1000 + 10}},
  }));
  assert.match(html,/Checking MT5 quote freshness/);
  assert.doesNotMatch(html,/Live MT5 demo quotes|2 fresh/);
});

test("an expired pilot sample cannot advertise live quotes", () => {
  const { XAssetStatus } = require("../components/XAsset.tsx");
  const html=renderToStaticMarkup(React.createElement(XAssetStatus, {
    overview:{mode:"RESEARCH",signal_status:"INSUFFICIENT_EVIDENCE",active_relationships:0,
      pilot_feed:{status:"FRESH_DEMO_QUOTES",fresh:2,stale:1,expires_at:1}},
  }));
  assert.match(html,/Checking MT5 quote freshness/);
  assert.doesNotMatch(html,/Live MT5 demo/);
});

test("replay date is interpreted as UTC and advances to the first M5 close", () => {
  const { replayStart } = require("../components/XAssetReplay.tsx");
  assert.equal(replayStart("2026-12-10T09:01"), Date.parse("2026-12-10T09:05:00Z") / 1000);
  assert.equal(replayStart("2026-02-30T09:00"), null);
});

test("failed shadow and break feeds never render an empty-result claim", () => {
  const { ShadowPanel, BreakPanel } = require("../components/XAsset.tsx");
  const shadow = renderToStaticMarkup(React.createElement(ShadowPanel, {
    predictions: [], performance: [], status: "SHADOW_FORECAST", predictionState: "UNAVAILABLE", performanceState: "NOT_QUALIFIED",
  }));
  assert.match(shadow, /Forecast history unavailable/);
  assert.match(shadow, /Market forecasting policy is not qualified/);
  assert.doesNotMatch(shadow, /No shadow forecast recorded|No evaluation results/);
  const breaks = renderToStaticMarkup(React.createElement(BreakPanel, { events: [], unavailable: true }));
  assert.match(breaks, /Correlation break history unavailable/);
  assert.doesNotMatch(breaks, /No correlation break recorded/);
});

test("research distinguishes data-limited results from rejected and pending hypotheses", () => {
  const { experimentVerdict } = require("../components/XAsset.tsx");
  assert.equal(experimentVerdict({ decision:"REJECTED", evidence:{ challenge:["INSUFFICIENT_OBSERVATIONS", "UNSTABLE_ACROSS_WINDOWS"] } }), "INSUFFICIENT_DATA");
  assert.equal(experimentVerdict({ decision:"REJECTED", evidence:{ challenge:["NO_ROBUST_INCREMENTAL_SKILL"] } }), "REJECTED");
  assert.equal(experimentVerdict({ decision:"CANDIDATE", evidence:{ challenge:[] } }), "CANDIDATE");
  assert.equal(experimentVerdict(undefined), "PENDING");
});

test("discovery coverage displays zero and warns only below the indicated minimum", () => {
  const { DiscoveryCoverage } = require("../components/XAsset.tsx");
  function render(coverage) {
    return renderToStaticMarkup(React.createElement(DiscoveryCoverage, { coverage }));
  }
  assert.equal(render(undefined), "");
  for (const n of [0, 199]) {
    const html = render({ nonoverlapping_n: n, min_scored: 200 });
    assert.match(html, new RegExp(`Couverture indicative : ${n} cas sans chevauchement sur la première moitié`));
    assert.match(html, /Historique plus long recommandé ; le test continue/);
  }
  assert.doesNotMatch(render({ nonoverlapping_n: 200, min_scored: 200 }), /Historique plus long recommandé/);
});

test("replay separates an observation from a missing candle and hides another step's AI reply", () => {
  const { ReplayObservation } = require("../components/XAssetReplay.tsx");
  const step = {symbol:"eur",at:300,as_of:305,bars:[],facts:[{id:"eur",symbol:"EURUSD.pro",status:"NO_BAR",change_pct:null,score:null}]};
  const html = renderToStaticMarkup(React.createElement(ReplayObservation, {
    step, comment:{symbol:"eur",at:600,status:"EXPLAINED",text:"Un autre instant"}, onExplain:() => {},
  }));
  assert.match(html,/Aucune bougie disponible/);
  assert.match(html,/ni prévision ni ordre/);
  assert.doesNotMatch(html,/Un autre instant/);
});
