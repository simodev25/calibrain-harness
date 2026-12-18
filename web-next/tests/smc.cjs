const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const ts = require("typescript");
require.extensions[".ts"] = (mod, name) => mod._compile(ts.transpileModule(fs.readFileSync(name, "utf8"), {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText, name);

const all = JSON.parse(fs.readFileSync(path.join(__dirname, "../../research/exunu/last_analysis.json"), "utf8"));
const xau = all[Object.keys(all).find((k) => k.includes("XAU/USD"))].result;
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} !~ ${b}`);

test("toLayers 15m keeps all liquidity sorted by time, neutral range", () => {
  const { toLayers } = require("../lib/smc.ts");
  const l = toLayers(xau, "15m");
  assert.equal(l.liquidity.length, 11);
  const t = l.liquidity.map((x) => x.time);
  assert.deepEqual(t, [...t].sort((a, b) => a - b));
  assert.equal(l.range.equilibrium, 3736.72);
  assert.equal(l.range.bias, null);
  assert.equal(l.plannedOnly, false);
});

test("toLayers 4H keeps only 4H and 1D liquidity", () => {
  const { toLayers } = require("../lib/smc.ts");
  const l = toLayers(xau, "4H");
  assert.equal(l.liquidity.length, 6);
  assert.ok(l.liquidity.every((x) => ["4H", "1D"].includes(x.timeframe)));
});

test("constants", () => {
  const m = require("../lib/smc.ts");
  assert.deepEqual(m.REVEAL, { liquidity: 0, markers: 1, zones: 2, range: 3, levels: 4 });
  assert.deepEqual(m.LEVEL_ORDER, { entry: 0, sl: 1, be: 1, tp1: 2, tp2: 3 });
  assert.deepEqual(m.TF_LABEL, { "15": "15m", "60": "1H", "240": "4H" });
  assert.equal(m.FLAT, 0.05);
});

test("pipResult", () => {
  const { pipResult } = require("../lib/smc.ts");
  const r = pipResult({ direction: "SELL", entry: 1.1, stopLoss: 1.101 }, 1.099, 1e-4);
  near(r.pips, 10); near(r.r, 1); assert.equal(r.tone, "up");
  assert.equal(pipResult({ direction: "NEUTRAL", entry: 1, stopLoss: 1 }, 1, 1), null);
});

test("progress, sameLevel, ratchet", () => {
  const { progress, sameLevel, ratchet } = require("../lib/smc.ts");
  assert.equal(progress(0, 10, 5), 0.5);
  assert.equal(progress(0, 10, 20), 1);
  assert.equal(progress(1, 1, 2), null);
  assert.equal(sameLevel(1.00001, 1.00002, 2), true);
  assert.equal(sameLevel(1, 1.1, 2), false);
  assert.equal(ratchet("SELL", 2, 1), 1);
  assert.equal(ratchet("BUY", 2, 1), 2);
  assert.equal(ratchet("BUY", NaN, 1), 1);
});

test("tradeStage BUY", () => {
  const { tradeStage } = require("../lib/smc.ts");
  const p = { direction: "BUY", stopLoss: 90, takeProfit1: 110, takeProfit2: 120 };
  assert.equal(tradeStage(p, 90), "stopped");
  assert.equal(tradeStage(p, 100), "running");
  assert.equal(tradeStage(p, 110), "tp1");
  assert.equal(tradeStage(p, 125), "tp2");
});

test("toLayers neutral result uses setupBias for the range bias", () => {
  const { toLayers } = require("../lib/smc.ts");
  assert.equal(toLayers({ ...xau, direction: "NEUTRAL", setupBias: "SELL" }, "15m").range.bias, "bear");
  assert.equal(toLayers({ ...xau, direction: "NEUTRAL", setupBias: "BUY" }, "15m").range.bias, "bull");
  assert.equal(toLayers({ ...xau, direction: "BUY", setupBias: "SELL" }, "15m").range.bias, "bull");
});

test("summaryOf shows one bias label and the readable texts", () => {
  const { summaryOf, trackQuote } = require("../lib/smc.ts");
  const s = summaryOf({ ...xau, direction: "NEUTRAL", setupBias: "SELL", setupName: "Bearish FVG Retracement",
    headline: "H", recommendationDetail: "Wait", insights: ["a"], marketStatus: { waitingFor: "W" } });
  assert.deepEqual([s.bias, s.title, s.headline, s.detail, s.waitingFor, s.insights], ["Sell bias", "Bearish FVG Retracement", "H", "Wait", "W", ["a"]]);
  assert.equal(summaryOf({ ...xau, direction: "BUY", setupBias: "SELL" }).bias, "Buy");
  assert.equal(summaryOf({ ...xau, direction: "NEUTRAL", setupBias: null }).bias, "No bias");
  assert.equal(trackQuote("BUY", "pending", { bid: 1, ask: 2 }), 2);
  assert.equal(trackQuote("SELL", "pending", { bid: 1, ask: 2 }), 1);
  assert.equal(trackQuote("BUY", "running", { bid: 1, ask: 2 }), 1);
  assert.equal(trackQuote("SELL", "tp1", { bid: 1, ask: 2 }), 2);
  assert.equal(trackQuote("SELL", "running", { last: 3 }), 3);
  assert.equal(trackQuote("SELL", "running", undefined), null);
});

test("Markets distinguishes Buy and Sell and pulses only for 45 seconds from issuance", () => {
  const { smcAlertStyle } = require("../lib/smc.ts");
  const plan = { direction: "BUY", issuedAt: 100000, entry: 100, target: 105 };
  assert.deepEqual(smcAlertStyle(plan, 100000), { tone: "buy", label: "BUY", pulse: true });
  assert.deepEqual(smcAlertStyle({ ...plan, direction: "SELL", target: 95 }, 144999), { tone: "sell", label: "SELL", pulse: true });
  assert.deepEqual(smcAlertStyle(plan, 145000), { tone: "buy", label: "BUY", pulse: false });
  assert.equal(smcAlertStyle(null, 100000), null);
});
test("net TP1 ratio comes from the planner for ready and projected FX levels", () => {
  const { toLayers } = require("../lib/smc.ts");
  const meta = { riskRewardBasis: "tp1_net", riskReward: 2.3 };
  assert.equal(toLayers({ direction: "BUY", ...meta }, "15m").netTp1R, 2.3);
  assert.equal(toLayers({ direction: "NEUTRAL", riskRewardBasis: "tp1_net", plannedLevels: {
    entry: 1.10, stopLoss: 1.09, takeProfit1: 1.13, takeProfit2: 1.15, riskReward: 2.3,
  } }, "15m").netTp1R, 2.3);
  assert.equal(toLayers({ direction: "SELL", riskReward: 3 }, "15m").netTp1R, undefined);
});
