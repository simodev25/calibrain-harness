// SMC analysis record of the selected symbol, shared by the chart, its header and the tracking card.
import { useEffect, useSyncExternalStore } from "react";
import { API_BASE } from "./api";
import { analyzeSmc, clearSmc, type SmcRecord } from "./smc";

export const POLL_MS = 10_000;

/** A selected symbol can gain its first record on a later close, so a 404 does not stop polling. */
export function nextPoll(now: number, symbol: string | null, watchers: number): number | null {
  return symbol && watchers > 0 ? now + POLL_MS : null;
}

const created = (r: SmcRecord) => Date.parse(r.result?.createdAt ?? "") || 0;

/** Keep the displayed record unless `next` is for the same symbol and not an older analysis. */
export function mergeRecord(prev: SmcRecord | null, next: SmcRecord | null): SmcRecord | null {
  if (!next) return null;
  if (!prev) return next;
  if (next.symbol !== prev.symbol) return prev;
  if (next.result?.id !== prev.result?.id && created(next) < created(prev)) return prev;
  return next;
}

// `fresh`: id of the result produced by the last `run`, revealed with the animation.
type Snap = { symbol: string | null; record: SmcRecord | null; busy: boolean; error: string | null; fresh: string | null };
let snap: Snap = { symbol: null, record: null, busy: false, error: null, fresh: null };
const subs = new Set<() => void>();
const set = (p: Partial<Snap>) => { snap = { ...snap, ...p }; subs.forEach((f) => f()); };
const subscribe = (f: () => void) => { subs.add(f); return () => { subs.delete(f); }; };

let timer: ReturnType<typeof setTimeout> | null = null;
let watchers = 0;
let gen = 0;
let inflight: { symbol: string; gen: number } | null = null;

/** Whether a poll response fetched under `g` for `symbol` may still be applied. */
export function accepts(g: number, symbol: string, current: { gen: number; symbol: string | null }): boolean {
  return g === current.gen && symbol === current.symbol;
}

/** null on 404 (no analysis for the symbol). */
async function load(symbol: string): Promise<SmcRecord | null> {
  const r = await fetch(`${API_BASE}/api/smc/${encodeURIComponent(symbol)}`, { cache: "no-store" });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(r.statusText);
  return r.json();
}

function schedule() {
  if (timer) clearTimeout(timer);
  timer = null;
  const now = Date.now();
  const at = nextPoll(now, snap.symbol, watchers);
  if (at != null) timer = setTimeout(poll, at - now);
}

async function poll() {
  const symbol = snap.symbol, g = gen;
  if (!symbol || (inflight?.symbol === symbol && inflight.gen === g)) return;
  const request = inflight = { symbol, gen: g };
  try {
    const next = await load(symbol);
    if (accepts(g, symbol, { gen, symbol: snap.symbol })) set({ record: snap.busy && !next ? snap.record : mergeRecord(snap.record, next) });
  } catch {
    // transient: keep the displayed record and retry on the next tick
  } finally {
    if (inflight === request) inflight = null;
  }
  if (g === gen) schedule();
}

function watch(symbol: string) {
  watchers++;
  if (symbol !== snap.symbol) {
    gen++;
    set({ symbol, record: null, busy: false, error: null, fresh: null });
    poll();
  } else if (!timer) poll();
  return () => {
    watchers--;
    if (watchers === 0 && timer) { clearTimeout(timer); timer = null; }
  };
}

async function run(tf: string) {
  const symbol = snap.symbol;
  if (!symbol || snap.busy) return;
  const g = ++gen; // a poll already in flight must not overwrite the new run
  set({ busy: true, error: null });
  schedule();
  try {
    const rec = await analyzeSmc(symbol, tf);
    if (g !== gen) return;
    set({ busy: false, record: rec, fresh: rec.result?.id ?? null });
  } catch (e) {
    if (g !== gen) return;
    set({ busy: false, error: e instanceof Error ? e.message : String(e) });
  }
  schedule();
}

async function clear() {
  const symbol = snap.symbol;
  if (!symbol) return;
  gen++;
  set({ record: null, error: null, busy: false });
  schedule();
  try { await clearSmc(symbol); } catch (e) { set({ error: e instanceof Error ? e.message : String(e) }); }
}

const server: Snap = { symbol: null, record: null, busy: false, error: null, fresh: null };

export function useSmc(symbol: string | null) {
  const s = useSyncExternalStore(subscribe, () => snap, () => server);
  useEffect(() => (symbol ? watch(symbol) : undefined), [symbol]);
  const mine = s.symbol === symbol;
  return {
    record: mine ? s.record : null,
    busy: mine && s.busy,
    error: mine ? s.error : null,
    fresh: mine ? s.fresh : null,
    run,
    clear,
  };
}
