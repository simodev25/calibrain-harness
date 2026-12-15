const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const ts = require("typescript");
require.extensions[".ts"] = (mod, name) => mod._compile(ts.transpileModule(fs.readFileSync(name, "utf8"), {
  compilerOptions: { module: ts.ModuleKind.CommonJS },
}).outputText, name);

const rec = (id, createdAt, extra = {}) => ({
  symbol: "XAUUSD", tf: "15", narration: "done", plan: null, updatedAt: 1,
  result: { id, createdAt, direction: "SELL" }, ...extra,
});

test("nextPoll schedules 10 s later while a record exists or a run is busy", () => {
  const { nextPoll, POLL_MS } = require("../lib/smc-store.ts");
  assert.equal(POLL_MS, 10000);
  assert.equal(nextPoll(rec("a", "2026-12-15T10:00:00Z"), 1000), 11000);
  assert.equal(nextPoll(null, 1000, true), 11000);
});

test("nextPoll stops when there is no record", () => {
  const { nextPoll } = require("../lib/smc-store.ts");
  assert.equal(nextPoll(null, 1000), null);
  assert.equal(nextPoll(undefined, 1000, false), null);
});

test("mergeRecord accepts a newer result and narration updates of the same id", () => {
  const { mergeRecord } = require("../lib/smc-store.ts");
  const a = rec("a", "2026-12-15T10:00:00Z", { narration: "pending" });
  const a2 = rec("a", "2026-12-15T10:00:00Z", { narration: "done" });
  const b = rec("b", "2026-12-15T10:05:00Z");
  assert.equal(mergeRecord(a, a2), a2);
  assert.equal(mergeRecord(a, b), b);
  assert.equal(mergeRecord(null, a), a);
});

test("mergeRecord ignores a record whose result is older than the displayed one", () => {
  const { mergeRecord } = require("../lib/smc-store.ts");
  const a = rec("a", "2026-12-15T10:00:00Z");
  const b = rec("b", "2026-12-15T10:05:00Z");
  assert.equal(mergeRecord(b, a), b);
});

test("mergeRecord ignores a record of another symbol and clears on null", () => {
  const { mergeRecord } = require("../lib/smc-store.ts");
  const a = rec("a", "2026-12-15T10:00:00Z");
  assert.equal(mergeRecord(a, { ...rec("c", "2026-12-15T11:00:00Z"), symbol: "EURUSD" }), a);
  assert.equal(mergeRecord(a, null), null);
});

test("accepts drops a poll response fetched before a run, a clear or a symbol switch", () => {
  const { accepts } = require("../lib/smc-store.ts");
  assert.equal(accepts(3, "XAUUSD", { gen: 3, symbol: "XAUUSD" }), true);
  assert.equal(accepts(3, "XAUUSD", { gen: 4, symbol: "XAUUSD" }), false); // run or clear bumped the generation
  assert.equal(accepts(3, "XAUUSD", { gen: 3, symbol: "EURUSD" }), false);
});
