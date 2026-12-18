"use client";
// Loaders (REST, for slow-changing data) and the live socket (/ws, for everything that moves).
import { api, post, WS_URL } from "./api";
import { getState, liveScope, pushBar, setState, type Book, type Tick } from "./store";
import { createRequestGate } from "./latest-request";
import { handleTradeEntry } from "./trade-sound";
import { overrideFor, type ModelOverrides } from "./symbol-models";

const overviewRequests = createRequestGate(), decisionRequests = createRequestGate();
const newsRequests = createRequestGate(() => JSON.stringify([getState().ov?.settings.market_id,getState().ov?.settings.symbols]));
const monitorRequests = createRequestGate(liveScope), performanceRequests = createRequestGate(liveScope);
const bookRequests = createRequestGate(() => JSON.stringify([getState().ov?.settings.market_id, getState().symbol]));
const modelRouteKey = (settings?: { model_id?: string; symbol_models?: ModelOverrides; market_id?: string }) =>
  JSON.stringify([settings?.market_id, settings?.model_id, Object.entries(settings?.symbol_models ?? {}).sort()]);

export async function requestStopAll() {
  const revision = getState().stopAll.revision + 1;
  setState({ stopAll: { revision, pending: true } });
  try {
    return await post("/api/kill");
  } finally {
    if (getState().stopAll.revision === revision) setState({ stopAll: { revision, pending: false } });
  }
}

export async function loadOverview(opts?: RequestInit) {
  const current = overviewRequests.start();
  const previous = getState().ov?.settings;
  const ov = await api("/api/overview", opts);
  if (!current()) return;
  const changed = !!previous && (previous.model_id !== ov.settings.model_id || previous.market_id !== ov.settings.market_id);
  const modelChanges = new Set<string>((ov.settings.symbols as string[]).filter((symbol) => !!previous &&
    overrideFor(previous.symbol_models ?? {}, symbol) !== overrideFor(ov.settings.symbol_models ?? {}, symbol)));
  const newsChanged = !!previous && (previous.market_id !== ov.settings.market_id || JSON.stringify(previous.symbols) !== JSON.stringify(ov.settings.symbols));
  if (changed) bookRequests.cancel();
  if (modelChanges.size) monitorRequests.cancel();
  setState((s) => ({
    ov,
    ...(newsChanged ? {news:{headlines:[],forecasts:[]}} : {}),
    symbol: ov.settings.symbols.includes(s.symbol) ? s.symbol : ov.settings.symbols[0],
    tf: s.ov ? s.tf : String(ov.settings.decision_tf_minutes),
    ...(changed ? { decisions: [], latest: {}, mkt: null, ticks: {}, book: null, mon: null, perf: {} } : {}),
    ...(!changed && modelChanges.size ? {
      decisions: s.decisions.filter((d) => !modelChanges.has(d.symbol)),
      latest: Object.fromEntries(Object.entries(s.latest).filter(([symbol]) => !modelChanges.has(symbol))),
      mon: s.mon?.rows ? { ...s.mon, rows: s.mon.rows.map((r: any) =>
        modelChanges.has(r.symbol) ? { ...r, decision: null } : r) } : s.mon,
    } : {}),
  }));
  if (changed || modelChanges.size) await loadDecisions();
  if (newsChanged) await loadNews();
}
export async function loadMonitor() {
  const current = monitorRequests.start();
  const mon = await api("/api/monitor");
  if (current()) setState({ mon });
}
export async function loadMarket() {
  const { symbol, tf, ov } = getState();
  if (!symbol) return;
  const mkt = await api(`/api/market/${encodeURIComponent(symbol)}?tf=${tf}`);
  // drop a stale response if the user switched symbol/timeframe meanwhile
  if (getState().symbol === mkt.symbol && getState().tf === mkt.tf &&
      getState().ov?.settings.market_id === ov?.settings.market_id) setState({ mkt });
}
export async function loadDecisions() {
  const current = decisionRequests.start();
  const settings = getState().ov?.settings;
  const route = modelRouteKey(settings);
  const modelId = settings?.model_id;
  const marketId = settings?.market_id;
  const overrides: ModelOverrides = settings?.symbol_models ?? {};
  const q = new URLSearchParams({ limit: "400" });
  if (Object.keys(overrides).length) q.set("scope", "effective");
  else if (modelId) q.set("model_id", modelId);
  const rows = await api<any[]>("/api/decisions?" + q);
  if (!current() || route !== modelRouteKey(getState().ov?.settings)) return;
  const decisions = rows.filter((d) => {
    const selected = overrideFor(overrides, d.symbol) || modelId;
    return (!selected || d.model_id === selected) && (!marketId || d.market_id === marketId);
  });
  const latest: Record<string, any> = {};
  for (const d of decisions) if (!latest[d.symbol] && !d.probe) latest[d.symbol] = d;
  setState({ decisions, latest });
}
export async function loadPerf() {
  const current = performanceRequests.start();
  const perf = await api("/api/perf");
  if (current()) setState({ perf });
}
export async function loadNews() {
  const current = newsRequests.start();
  try {
    const news = await api("/api/news");
    if (current()) setState({ news });
  } catch {
    if (current()) setState(s => ({news:{...s.news,headlines:[],unavailable:true}}));
  }
}

export async function loadBook(signal: AbortSignal) {
  const { symbol, ov } = getState();
  const marketId = ov?.settings.market_id;
  if (!symbol || !marketId || signal.aborted) return;
  const current = bookRequests.start();
  try {
    const book = await api<Omit<Book, "ts">>(`/api/order-book/${encodeURIComponent(symbol)}`, { signal });
    if (!current() || signal.aborted) return;
    setState({ book: book?.symbol === symbol && book.market_id === marketId ? { ...book, ts: Date.now() } : null });
  } catch {
    if (!signal.aborted && current()) setState({ book: null });
  }
}

export function selectSymbol(symbol: string) {
  bookRequests.cancel();
  setState({ symbol, mkt: null, book: null });
  sendWatch();
  loadMarket().catch(() => {});
}
export function selectTf(tf: string) {
  setState({ tf });
  sendWatch();
  loadMarket().catch(() => {});
}

let ws: WebSocket | null = null;
function sendWatch() {
  const { symbol, tf } = getState();
  if (ws?.readyState === WebSocket.OPEN && symbol) ws.send(JSON.stringify({ op: "watch", symbol, tf }));
}

const debounced = new Map<string, ReturnType<typeof setTimeout>>();
function soon(key: string, fn: () => Promise<unknown>, ms = 150) {
  clearTimeout(debounced.get(key));
  debounced.set(key, setTimeout(() => fn().catch(() => {}), ms));
}

export function connectSocket() {
  let retry = 500;
  const open = () => {
    ws = new WebSocket(WS_URL());
    ws.onopen = () => {
      retry = 500;
      setState((s) => ({ socket: { ...s.socket, connected: true } }));
      sendWatch();
    };
    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data);
      const now = Date.now();
      if (msg.kind === "market") {
        const d = msg.data;
        const latencyMs = d.ts ? Math.max(0, now - d.ts * 1000) : null;
        setState((s) => {
          const patch: any = { socket: { connected: true, lastMsg: now, latencyMs, msgs: s.socket.msgs + 1 } };
          if (d.ticks) {
            const ticks = { ...s.ticks };
            for (const [sym, t] of Object.entries<Tick>(d.ticks)) ticks[sym] = { ...ticks[sym], ...t, ts: now };
            patch.ticks = ticks;
          }
          return patch;
        });
        if (d.bar) pushBar(d.bar);
        return;
      }
      setState((s) => ({ socket: { ...s.socket, lastMsg: now, msgs: s.socket.msgs + 1 } }));
      const kind: string = msg.kind;
      if (kind === "account") setState((s) => (s.ov ? { ov: { ...s.ov, account: msg.data } } : {}));
      else if (kind === "stop_all" && typeof msg.data?.pending === "boolean") {
        setState(s => ({ stopAllStream: { revision: s.stopAllStream.revision + 1, pending: msg.data.pending } }));
      }
      else if (kind === "decision" || kind === "probe" || kind === "labels") soon("dec", loadDecisions);
      else if (kind === "trade") {
        handleTradeEntry(msg.data, getState().ov?.settings.market_id ?? null);
        soon("ov", loadOverview);
        setState((s) => ({ rev: { ...s.rev, trades: s.rev.trades + 1 } }));
      } else if (kind === "exunu_order_submitted") {
        handleTradeEntry(msg.data, getState().ov?.settings.market_id ?? null);
      } else if (kind === "news") soon("news", loadNews, 500);
      else if (kind === "settings") soon("ov", loadOverview);
      else if (kind === "event") setState((s) => ({ rev: { ...s.rev, events: s.rev.events + 1 } }));
    };
    ws.onclose = () => {
      setState(s => ({ socket: { ...s.socket, connected: false },
        stopAllStream: { revision: s.stopAllStream.revision + 1, pending: null } }));
      setTimeout(open, retry);
      retry = Math.min(retry * 2, 8000);
    };
    ws.onerror = () => ws?.close();
  };
  open();
  return () => {
    if (ws) {
      ws.onclose = null;
      ws.close();
    }
  };
}
