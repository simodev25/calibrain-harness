const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const ts = require("typescript");
require.extensions[".ts"] = (mod, name) => mod._compile(ts.transpileModule(fs.readFileSync(name, "utf8"), {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText, name);

const T0 = 1797300000;
const bars = Array.from({ length: 60 }, (_, i) => ({ time: T0 + i * 900, open: 100, high: 101, low: 99, close: 100 }));

function fakes() {
  let now = 0, id = 0;
  const timers = new Map();
  const scheduler = {
    now: () => now,
    raf: (cb) => { const k = ++id; timers.set(k, { at: now + 16, cb }); return k; },
    caf: (k) => timers.delete(k),
    setTimeout: (cb, ms) => { const k = ++id; timers.set(k, { at: now + ms, cb }); return k; },
    clearTimeout: (k) => timers.delete(k),
  };
  const advance = (ms) => {
    const end = now + ms;
    for (;;) {
      const due = [...timers.entries()].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at)[0];
      if (!due) break;
      timers.delete(due[0]);
      now = Math.max(now, due[1].at);
      due[1].cb(now);
    }
    now = end;
  };
  const attached = [], attachLog = [], lines = [];
  const timeScale = {
    width: () => 800,
    options: () => ({ barSpacing: 6 }),
    logicalToCoordinate: (l) => l * 10,
    timeToCoordinate: () => 0,
    getVisibleLogicalRange: () => null,
  };
  const chart = { timeScale: () => timeScale, paneSize: () => ({ height: 400 }), applyOptions() {} };
  const series = {
    data: () => bars,
    priceToCoordinate: (p) => 400 - p,
    attachPrimitive(p) {
      attached.push(p); attachLog.push(p);
      p.attached?.({ chart, series, requestUpdate() {} });
    },
    detachPrimitive(p) {
      const i = attached.indexOf(p);
      assert.ok(i >= 0, "detach of unknown primitive");
      attached.splice(i, 1);
      p.detached?.();
    },
    createPriceLine(o) { const l = { o }; lines.push(l); return l; },
    removePriceLine(l) { lines.splice(lines.indexOf(l), 1); },
  };
  return { scheduler, advance, timers, attached, attachLog, lines, chart, series };
}

const result = (extra = {}) => ({
  id: "r1",
  direction: "SELL",
  createdAt: new Date((T0 + 50 * 900) * 1000).toISOString(),
  liquidityTargets: [{ price: 102, label: "BSL", side: "buy", timeframe: "15m", time: T0 + 900, state: "untapped" }],
  markers: [{ time: T0 + 20 * 900, fromTime: T0 + 10 * 900, price: 100.5, kind: "mss", bias: "bear", label: "MSS" }],
  zones: [{ top: 101, bottom: 100.5, type: "ob", bias: "bear", time: T0 + 30 * 900, timeframe: "15m" }],
  dealingRange: { high: 103, low: 97, equilibrium: 100, from: T0, highFrom: T0, lowFrom: T0 + 900, timeframe: "15m" },
  ote: { low: 101.7, high: 102.7 },
  levels: [
    { kind: "tp2", price: 96 }, { kind: "entry", price: 100.8 },
    { kind: "sl", price: 102.2 }, { kind: "tp1", price: 98 },
  ],
  ...extra,
});

test("test_reveal_order_and_liquidity_only_on_15m", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  for (const [tf, expected] of [
    ["15m", ["liquidity", "markers", "zones", "range", "levels"]],
    ["1H", ["markers", "zones", "range", "levels"]],
  ]) {
    const f = fakes();
    const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: tf, scheduler: f.scheduler });
    const stages = [];
    ov.onStage = (s) => stages.push(s);
    ov.show(result({ zones: [{ top: 101, bottom: 100.5, type: "ob", bias: "bear", time: T0 + 30 * 900, timeframe: "1H" }],
      dealingRange: { ...result().dealingRange, timeframe: "4H" },
      liquidityTargets: [{ ...result().liquidityTargets[0], timeframe: "15m" }] }), true);
    assert.deepEqual(stages.map((s) => s.layer), expected.slice(0, 1), `${tf}: only first layer starts immediately`);
    f.advance(20000);
    assert.deepEqual(stages.map((s) => s.layer), expected);
    assert.equal(stages[0].label, tf === "15m" ? "Mapping liquidity" : "Marking structure");
    assert.equal(stages.at(-1).label, "Drawing the path");
    assert.deepEqual(f.attachLog.map((p) => p.layer), expected.map((l) => (l === "levels" ? "tradeBox" : l)));
    ov.detach();
  }
});

test("reveal waits for the previous layer duration", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes();
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  const stages = [];
  ov.onStage = (s) => stages.push(s.layer);
  ov.show(result(), true);
  f.advance(649);
  assert.deepEqual(stages, ["liquidity"]);
  f.advance(1);
  assert.deepEqual(stages, ["liquidity", "markers"]);
  f.advance(550);
  assert.deepEqual(stages, ["liquidity", "markers", "zones"]);
  ov.detach();
});

test("the cursor visits the actual structure marker, entry edge, stop and target on the price scale", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes();
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  const points = [];
  ov.onCursor = p => points.push([p.x, p.y, p.label]);
  ov.show(result(), true);
  f.advance(20000);
  assert.ok(points.some(([x,y]) => x === 200 && y === 299.5), "20th bar, broken price 100.5");
  assert.ok(points.some(([x,y]) => x === 300 && y === 299.5), "30th bar, bearish zone bottom");
  assert.ok(points.some(([,y,label]) => y === 297.8 && label === "Placing SL"));
  assert.ok(points.some(([,y,label]) => y === 304 && label === "Placing TP2"));
  ov.detach();
});

test("show without animation draws everything at once", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes();
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  ov.show(result(), false);
  assert.equal(f.attached.length, 5);
  ov.show(result({ levels: [{ kind: "entry", price: 100 }] }), false);
  assert.equal(f.attached.length, 5);
  assert.equal(f.attached.at(-1).layer, "levels");
  ov.detach();
  assert.equal(f.attached.length, 0);
});

test("test_detach_removes_everything_and_cancels_timers", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes();
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  ov.show(result(), true);
  f.advance(1300);
  assert.ok(f.attached.length >= 2);
  ov.detach();
  assert.equal(f.attached.length, 0);
  assert.equal(f.lines.length, 0);
  assert.equal(f.timers.size, 0, String([...f.timers.values()].map((t) => t.cb.toString().slice(0, 80))));
  const before = f.attachLog.length;
  f.advance(30000);
  assert.equal(f.attachLog.length, before);
  assert.equal(f.attached.length, 0);
});

test("test_tradebox_autoscale_covers_levels", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes();
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  ov.show(result(), false);
  const box = f.attached.find((p) => p.layer === "tradeBox");
  assert.ok(box);
  assert.deepEqual(box.autoscaleInfo(0, 100), { priceRange: { minValue: 96, maxValue: 102.2 } });
  ov.detach();
});

test("an updated stop or a cancellation replaces the original risk box even with the same result id", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes();
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  const r = result();
  ov.show(r, false);
  assert.ok(f.attached.some(p => p.layer === "tradeBox"));
  ov.show(r, false, { state: "tp1", entry: 100.8, stopLoss: 100.8, breakeven: {previousStopLoss: 102.2} });
  assert.equal(f.attached.at(-1).layer, "levels");
  ov.show(r, false, { state: "cancelled" });
  assert.deepEqual(f.attached.map(p => p.layer), ["liquidity", "markers", "zones", "range"]);
  ov.detach();
});

test("tradeShape geometry matches EXUNU", () => {
  const { tradeShape, BOX_BARS } = require("../components/smc/tradeBox.ts");
  assert.equal(BOX_BARS, 26);
  const s = tradeShape({ entry: 100, stop: 101, tp1: 98, tp2: 96, pending: false, lastTime: 9000, iv: 900 });
  assert.equal(s.left, 9000);
  assert.equal(s.right, 9000 + 24 * 900);
  assert.equal(s.sell, true);
  assert.equal(s.path.length, 8);
  assert.deepEqual(s.path.at(-1), { time: s.right - 0.04 * (s.right - s.left), price: 96 });
});

test("planned levels start ahead of price and coincident targets are drawn once", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes();
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  ov.show(result({ direction: "NEUTRAL", plannedLevels: { entry: 100.8, stopLoss: 102.2, takeProfit1: 96, takeProfit2: 96 } }), false);
  assert.equal(f.attached.at(-1).spec.pending, true);
  ov.show(result({levels: result().levels.map(l => l.kind === "tp1" ? {...l, price: 96} : l)}), false);
  const { tp1, tp2 } = f.attached.at(-1).spec;
  assert.equal(tp1, 96);
  assert.equal(tp2, undefined);
  ov.detach();
});

test("unlabelled engine zones expose type and both boundaries", () => {
  const { zoneSpec } = require("../components/smc/zones.ts");
  const z = { top: 1.07864, bottom: 1.0782, bias: "bear", time: T0 };
  assert.match(zoneSpec({...z,type:"fvg"}, true, 5).label, /FVG.*1\.07820.*1\.07864/);
  assert.match(zoneSpec({...z,type:"ob",primary:true}, false, 5).label, /ENTRY.*OB.*1\.07820.*1\.07864/);
  assert.match(zoneSpec({...z,type:"ob",label:"London OB"}, true, 5).label, /London OB.*1\.07820.*1\.07864/);
});

test("entry cursor follows a scrolling chart and a seconds timestamp remains in chart time", () => {
  const { attachSmc } = require("../components/smc/overlay.ts");
  const f = fakes(), ts = f.chart.timeScale(), points = [];
  let start = 0;
  ts.getVisibleLogicalRange = () => ({ from: 0, to: 59 });
  ts.setVisibleLogicalRange = range => { start = range.from; };
  ts.logicalToCoordinate = n => (n - start) * 10;
  const ov = attachSmc(f.chart, f.series, { decimals: 2, chartTf: "15m", scheduler: f.scheduler });
  ov.onCursor = p => points.push(p);
  ov.show(result({ liquidityTargets: [], markers: [], zones: [], dealingRange: null }), true,
    {state:"running",issuedAt:T0 + 50 * 900,stopLoss:102.2});
  f.advance(600);
  assert.equal(f.attached.at(-1).spec.startTime, T0 + 50 * 900);
  assert.ok(start > 0);
  assert.equal(points.at(-1).x, (50 - start) * 10);
  ov.detach();
});
