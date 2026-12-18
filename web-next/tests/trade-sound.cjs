const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");
const ts = require("typescript");
const resolve = Module._resolveFilename;
Module._resolveFilename = function (name, ...args) {
  return resolve.call(this, name.startsWith("@/") ? path.join(__dirname, "..", name.slice(2)) : name, ...args);
};
require.extensions[".ts"] = (mod, file) => mod._compile(ts.transpileModule(fs.readFileSync(file, "utf8"), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText, file);
const helpers = () => require("../lib/trade-sound.ts");
const event = (patch = {}) => ({ action: "opened", id: 1, market_id: "mt5:A", broker_ticket: 101,
  symbol: "EURUSD.pro", side: "long", opened_ts: 1001, confirmed_ts: 1002, ...patch });
const submitted = (patch = {}) => ({ action: "exunu_order_submitted", market_id: "mt5:A",
  broker_ticket: 102, symbol: "GBPCHF.pro", confirmed_ts: 1002, ...patch });

test("only fresh confirmed entries for the current account pass, once per ticket", () => {
  const gate = helpers().createTradeEntryGate(1000);
  assert.equal(gate.accept(event(), "mt5:A", 1003), true);
  assert.equal(gate.accept(event({ id: 2 }), "mt5:A", 1003), false);
  assert.equal(gate.accept(event({ market_id: "mt5:B" }), "mt5:A", 1003), false);
  assert.equal(gate.accept(event({ market_id: "mt5:B" }), "mt5:B", 1003), true);
  const reloaded = helpers().createTradeEntryGate(1000, gate.seenKeys());
  assert.equal(reloaded.accept(event(), "mt5:A", 1003), false);
});

for (const [name, value, now] of [
  ["no action", { action: undefined }, 1003], ["closed", { action: "closed" }, 1003],
  ["legacy", { broker_ticket: undefined }, 1003], ["bad id", { id: "1" }, 1003],
  ["bad ticket", { broker_ticket: -1 }, 1003], ["fractional ticket", { broker_ticket: 1.5 }, 1003],
  ["missing symbol", { symbol: "" }, 1003], ["bad side", { side: "buy" }, 1003],
  ["before load", { confirmed_ts: 999, opened_ts: 998 }, 1003],
  ["stale", {}, 1040], ["future", { confirmed_ts: 1004 }, 1003],
  ["reversed timestamps", { opened_ts: 1005 }, 1003],
  ["nonfinite", { confirmed_ts: NaN }, 1003],
  ["array side", { side: ["long"] }, 1003],
]) {
  test(`reject ${name} without poisoning a later valid confirmation`, () => {
    const gate = helpers().createTradeEntryGate(1000);
    assert.equal(gate.accept(event(value), "mt5:A", now), false);
    assert.equal(gate.accept(event(), "mt5:A", 1003), true);
  });
}

test("null/array/missing account are silent; persisted key memory is bounded", () => {
  const gate = helpers().createTradeEntryGate(1000, ["invalid", null, "{}"]);
  for (const value of [null, [], {}, false]) assert.equal(gate.accept(value, "mt5:A", 1003), false);
  assert.equal(gate.accept(event(), null, 1003), false);
  for (let i = 1; i <= 600; ++i) assert.equal(gate.accept(event({ broker_ticket: i }), "mt5:A", 1003), true);
  assert.ok(gate.seenKeys().length <= 256);
  const reloaded = helpers().createTradeEntryGate(1000, gate.seenKeys());
  assert.equal(reloaded.accept(event({ broker_ticket: 600 }), "mt5:A", 1003), false);
});

test("Python sub-millisecond timestamps share the browser millisecond, but later milliseconds are future", () => {
  const gate = helpers().createTradeEntryGate(1000);
  assert.equal(gate.accept(event({ confirmed_ts: 1002.0009 }), "mt5:A", 1002), true);
  assert.equal(gate.accept(event({ broker_ticket: 102, confirmed_ts: 1002.002 }), "mt5:A", 1002), false);
});

function storage() {
  const values = new Map();
  return { getItem: (k) => values.get(k) ?? null, setItem: (k, v) => values.set(k, v) };
}
function audio() {
  const notes = [];
  const param = () => ({ setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} });
  const ctx = { state: "suspended", currentTime: 4, destination: {},
    resume: async () => { ctx.state = "running"; ctx.onstatechange?.(); },
    createGain: () => ({ gain: param(), connect() {}, disconnect() {} }),
    createOscillator: () => {
      const note = { type: "", frequency: param(), connect() { note.connected = true; }, disconnect() { note.connected = false; },
        start: (at) => { note.startAt = at; notes.push(note); }, stop: (at) => { note.stopAt = at; } };
      return note;
    },
  };
  return { ctx, notes };
}
function fixture(extra = {}) {
  let now = 1000;
  const a = audio(), local = storage(), session = storage();
  const deps = { now: () => now, localStorage: () => local, sessionStorage: () => session,
    supported: () => true, createAudioContext: () => a.ctx, ...extra };
  const manager = helpers().createTradeSoundManager(deps);
  return { ...a, manager, deps, time: (t) => { now = t; } };
}

test("locked and muted entries are discarded, Test and fresh entries schedule short quiet tones", async () => {
  const f = fixture(), m = f.manager;
  m.initialize();
  f.time(1003);
  m.handleTradeEntry(event(), "mt5:A");
  assert.equal(f.notes.length, 0);
  await m.activate();
  assert.equal(m.getSnapshot(), "on");
  m.handleTradeEntry(event(), "mt5:A"); // not queued while locked/off
  assert.equal(f.notes.length, 0);
  m.test();
  m.handleTradeEntry(event({ broker_ticket: 102 }), "mt5:A");
  m.handleTradeEntry(event({ broker_ticket: 102 }), "mt5:A");
  assert.equal(f.notes.length, 2);
  for (const n of f.notes) assert.ok(n.stopAt - n.startAt <= .25 && n.stopAt > n.startAt);
  m.mute();
  assert.equal(m.getSnapshot(), "off");
  m.handleTradeEntry(event({ broker_ticket: 103 }), "mt5:A");
  await m.activate();
  m.handleTradeEntry(event({ broker_ticket: 103 }), "mt5:A");
  assert.equal(f.notes.length, 2);
});

test("reload restores preference but requires activation; session keys suppress replay", async () => {
  const f = fixture(), m = f.manager;
  await m.activate(); f.time(1003);
  m.handleTradeEntry(event(), "mt5:A");
  const next = helpers().createTradeSoundManager(f.deps);
  next.initialize();
  assert.equal(next.getSnapshot(), "locked");
  await next.activate();
  next.handleTradeEntry(event(), "mt5:A");
  assert.equal(f.notes.length, 1);
});

test("new confirmed EXUNU LIMIT plays the existing sound once and stays silent when muted", async () => {
  const f = fixture(), m = f.manager;
  await m.activate();
  f.time(1003);
  for (const payload of [submitted({ confirmed_ts: 999 }), submitted({ market_id: "mt5:B" }),
    submitted({ broker_ticket: undefined }), submitted({ action: "not_submitted" })])
    m.handleTradeEntry(payload, "mt5:A");
  assert.equal(f.notes.length, 0);
  m.handleTradeEntry(submitted(), "mt5:A");
  m.handleTradeEntry(submitted(), "mt5:A");
  m.handleTradeEntry(event(), "mt5:A");
  assert.equal(f.notes.length, 2);
  assert.equal(f.notes[0].stopAt - f.notes[0].startAt, f.notes[1].stopAt - f.notes[1].startAt);

  m.mute();
  const muted = submitted({ broker_ticket: 103 });
  m.handleTradeEntry(muted, "mt5:A");
  await m.activate();
  m.handleTradeEntry(muted, "mt5:A");
  const next = helpers().createTradeSoundManager(f.deps);
  await next.activate();
  next.handleTradeEntry(submitted(), "mt5:A");
  assert.equal(f.notes.length, 2);
});

test("storage failure is harmless; denied/resuspended/unsupported audio is honest and silent", async () => {
  const f = fixture({ localStorage: () => { throw Error("privacy"); }, sessionStorage: () => { throw Error("privacy"); } });
  f.manager.initialize();
  await f.manager.activate(); f.time(1003);
  f.manager.handleTradeEntry(event(), "mt5:A");
  assert.equal(f.notes.length, 1);
  f.ctx.state = "suspended"; f.ctx.onstatechange();
  assert.equal(f.manager.getSnapshot(), "locked");
  f.manager.handleTradeEntry(event({ broker_ticket: 102 }), "mt5:A");
  assert.equal(f.notes.length, 1);
  f.ctx.resume = async () => { throw Error("NotAllowed"); };
  await f.manager.activate();
  assert.equal(f.manager.getSnapshot(), "blocked");
  const unsupported = fixture({ supported: () => false });
  unsupported.manager.initialize();
  assert.equal(unsupported.manager.getSnapshot(), "unavailable");
});

test("mute cancels pending enable and playback errors never escape", async () => {
  const f = fixture();
  let resume;
  f.ctx.resume = () => new Promise(r => { resume = () => { f.ctx.state = "running"; r(); }; });
  const pending = f.manager.activate();
  f.manager.mute();
  resume(); await pending;
  assert.equal(f.manager.getSnapshot(), "off");
  assert.equal(f.notes.length, 0);
  await f.manager.activate(); // already running
  f.ctx.createOscillator = () => { throw Error("device gone"); };
  f.time(1003);
  assert.doesNotThrow(() => f.manager.handleTradeEntry(event(), "mt5:A"));
  assert.equal(f.manager.getSnapshot(), "blocked");
});

for (const explicit of [false, true]) {
  test(`suspension disconnects scheduled tones before ${explicit ? "explicit" : "automatic"} resume`, async () => {
    const f = fixture(), m = f.manager;
    await m.activate(); f.time(1003);
    m.handleTradeEntry(event(), "mt5:A");
    assert.equal(f.notes[0].connected, true);
    f.ctx.state = "suspended"; f.ctx.onstatechange();
    assert.equal(m.getSnapshot(), "locked");
    assert.equal(f.notes[0].connected, false);
    if (explicit) await m.activate();
    else { f.ctx.state = "running"; f.ctx.onstatechange(); }
    assert.equal(f.notes.length, 1);
    assert.equal(f.notes[0].connected, false, "old node must never become audible again");
  });
}

test("live socket sends trade and EXUNU confirmation messages to the sound manager, with current market", () => {
  const realSound = helpers();
  const soundFile = require.resolve("../lib/trade-sound.ts");
  const calls = [];
  require.cache[soundFile].exports = { ...realSound, handleTradeEntry: (...args) => calls.push(args) };
  delete require.cache[require.resolve("../lib/data.ts")];
  const { setState, getState } = require("../lib/store.ts");
  let socket;
  global.location = { protocol: "http:", host: "localhost" };
  global.window = { location: global.location };
  global.WebSocket = class { constructor() { socket = this; } close() {} };
  const oldTimeout = global.setTimeout;
  global.setTimeout = () => 1; // don't issue REST refreshes in isolated socket proof
  try {
    const { connectSocket } = require("../lib/data.ts");
    setState({ ov: { settings: { market_id: "mt5:A" } } });
    const disconnect = connectSocket();
    for (const kind of ["account", "decision", "event", "labels"])
      socket.onmessage({ data: JSON.stringify({ kind, data: event() }) });
    assert.equal(calls.length, 0);
    socket.onmessage({ data: JSON.stringify({ kind: "trade", data: event() }) });
    assert.deepEqual(calls, [[event(), "mt5:A"]]);
    assert.ok(getState().rev.trades > 0);
    const revision = getState().rev.trades;
    socket.onmessage({ data: JSON.stringify({ kind: "event", data: submitted() }) });
    socket.onmessage({ data: JSON.stringify({ kind: "exunu_order_submitted", data: submitted() }) });
    assert.deepEqual(calls, [[event(), "mt5:A"], [submitted(), "mt5:A"]]);
    assert.equal(getState().rev.trades, revision, "a pending order is not a trade opening");
    disconnect();
  } finally {
    global.setTimeout = oldTimeout;
    require.cache[soundFile].exports = realSound;
    delete global.WebSocket;
    delete global.location;
    delete global.window;
  }
});
