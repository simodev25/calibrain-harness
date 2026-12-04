const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const ts = require("typescript");
require.extensions[".ts"] = (mod, name) => mod._compile(ts.transpileModule(fs.readFileSync(name, "utf8"), {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText, name);

test("rewind removes future candles and execution events, but retains warmup", () => {
  const { visibleFrames } = require("../lib/backtest-playback.ts");
  const frames = [1, 2, 4, 9].map((at_ms) => ({at_ms, events: [{kind: at_ms === 9 ? "exit" : "decision"}]}));
  assert.deepEqual(visibleFrames(frames, 9).map(f => f.at_ms), [1, 2, 4, 9]);
  assert.deepEqual(visibleFrames(frames, 2).map(f => f.at_ms), [1, 2]);
});

test("stepping handles gaps without inventing timestamps", () => {
  const { stepCursor } = require("../lib/backtest-playback.ts");
  const frames = [1, 2, 12].map(at_ms => ({at_ms}));
  assert.equal(stepCursor(frames, 2, 1), 12);
  assert.equal(stepCursor(frames, 12, -1), 2);
  assert.equal(stepCursor(frames, 12, 1), 12);
});

test("manual progress survives polling and reload within the available range", () => {
  const { replayCursor, restoreReplay } = require("../lib/backtest-playback.ts");
  assert.deepEqual(restoreReplay('{"mode":"manual","cursor":12,"speed":7}', true),
    {mode: "manual", cursor: 12, speed: 1});
  assert.deepEqual(restoreReplay('{"mode":"follow","speed":5}', false), {mode: "follow", cursor: null, speed: 5});
  assert.equal(replayCursor({mode: "manual", cursor: 12}, 10, 25), 12);
  assert.equal(replayCursor({mode: "manual", cursor: 30}, 10, 25), 25);
  assert.equal(replayCursor({mode: "follow", cursor: 12}, 10, 25), 25);
});

test("a stale source can't merge into a newly selected replay", () => {
  const { reduceReplayPage } = require("../lib/backtest-playback.ts");
  const state = {key: "run:b", page: null};
  const a = {frames: [{at_ms: 100}], available_to_ms: 100};
  assert.equal(reduceReplayPage(state, "run:a", a), state);
  const b = {frames: [{at_ms: 20}], available_to_ms: 20};
  assert.deepEqual(reduceReplayPage(state, "run:b", b).page.frames.map(f => f.at_ms), [20]);
});

test("restoring a paused cursor waits for its chart page rather than showing intermediate positions", () => {
  const { replayRestorePending } = require("../lib/backtest-playback.ts");
  const saved = {mode: "manual", cursor: 120};
  assert.equal(replayRestorePending(saved, {next_after_ms: 60, available_to_ms: 150}), true);
  assert.equal(replayRestorePending(saved, {next_after_ms: 125, available_to_ms: 150}), false);
  assert.equal(replayRestorePending(saved, {next_after_ms: null, available_to_ms: 100}), false);
});

test("entry and exit markers keep the preceding closed candle after later candles arrive", () => {
  const { replayMarkerAnchor } = require("../lib/backtest-playback.ts");
  const bars = [{start: 0, end: 300}, {start: 300, end: 600}, {start: 600, end: 900}];
  assert.equal(replayMarkerAnchor(bars.slice(0, 1), 305), 0);
  assert.equal(replayMarkerAnchor(bars, 305), 0);
  assert.equal(replayMarkerAnchor(bars, 600), 300);
  assert.equal(replayMarkerAnchor(bars, -1), null);
});

test("replay P&L uses only measured closes, not open, expired, or unknown trades", () => {
  const { summarizeReplayPerformance } = require("../lib/backtest-playback.ts");
  const events = [
    {kind: "entry", at_ms: 10},
    {kind: "exit", at_ms: 20, net_r: -.5},
    {kind: "execution_status", at_ms: 30, status: "expired"},
    {kind: "exit", at_ms: 40, net_r: 2},
    {kind: "execution_status", at_ms: 50, status: "indeterminate"},
    {kind: "exit", at_ms: 60, net_r: -.75},
    {kind: "exit", at_ms: 70, net_r: null},
    {kind: "exit", at_ms: 80, net_r: 0},
  ];
  assert.deepEqual(summarizeReplayPerformance(events), {
    curve: [[20, -.5], [40, 1.5], [60, .75], [80, .75]], closed: 4,
    net_r: .75, drawdown_r: .75, win_rate: .25, indeterminate: 2,
  });
  assert.equal(summarizeReplayPerformance(events.slice(0, 3)).drawdown_r, .5);
});

test("a replay with no measured close differs from a measured break-even", () => {
  const { summarizeReplayPerformance } = require("../lib/backtest-playback.ts");
  assert.deepEqual(summarizeReplayPerformance([{kind: "execution_status", status: "indeterminate", at_ms: 5}]), {
    curve: [], closed: 0, net_r: null, drawdown_r: null, win_rate: null, indeterminate: 1,
  });
  assert.deepEqual(summarizeReplayPerformance([{kind: "exit", at_ms: 5, net_r: 0}]), {
    curve: [[5, 0]], closed: 1, net_r: 0, drawdown_r: 0, win_rate: 0, indeterminate: 0,
  });
});
