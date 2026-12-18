import { api, post } from "./api";

export type Dir = "BUY" | "SELL" | "NEUTRAL";
export type ChartTf = "15m" | "1H" | "4H";
export type SmcAlert = { direction: "BUY" | "SELL"; issuedAt: number; entry: number; target: number };

export function smcAlertStyle(alert: SmcAlert | null | undefined, nowMs: number) {
  if (!alert) return null;
  return {
    tone: alert.direction === "BUY" ? "buy" : "sell",
    label: alert.direction,
    pulse: nowMs - alert.issuedAt < 45_000,
  };
}

export type Zone = { top: number; bottom: number; timeframe?: string; [k: string]: any };
export type LiquidityTarget = { time?: number; timeframe?: string; name?: string; [k: string]: any };
export type Marker = { time: number; [k: string]: any };
export type Level = { kind: string; price: number; label?: string; [k: string]: any };
export type DealingRange = {
  high: number; low: number; equilibrium: number;
  from?: number; highFrom?: number; lowFrom?: number; timeframe?: string;
};

export type SmcResult = {
  direction: Dir;
  setupBias?: "BUY" | "SELL" | null;
  entry?: number; stopLoss?: number; takeProfit1?: number; takeProfit2?: number;
  riskReward?: number;
  riskRewardBasis?: "tp1_net";
  decimals?: number;
  zones?: Zone[];
  entryZone?: Zone | null;
  pendingZone?: Zone | null;
  levels?: Level[];
  markers?: Marker[];
  ote?: any;
  liquidityTargets?: LiquidityTarget[];
  dealingRange?: DealingRange | null;
  plannedLevels?: { entry: number; stopLoss: number; takeProfit1: number; takeProfit2?: number | null; riskReward?: number } | null;
  [k: string]: any;
};

export type PlanState = {
  state: "pending" | "running" | "tp1" | "tp2" | "stopped" | "cancelled" | "withdrawn";
  direction: "BUY" | "SELL";
  entry: number;
  stopLoss: number;
  takeProfit1: number;
  takeProfit2: number;
  entryReached: boolean;
  issuedAt: number;
  outcome: string | null;
  hitPrice: number | null;
  partialThenStopped: boolean;
  breakeven: any;
  pips: number;
};

export type SmcExecution = {
  status: "reserved" | "not_submitted" | "uncertain" | "submitted" | "filled" | "cancelled" | "expired" | "closed";
  ticket: number | null;
  reason: string | null;
};

export type SmcRecord = {
  symbol: string;
  tf: string;
  result: SmcResult;
  narration: "pending" | "done" | "partial" | "fallback";
  plan: PlanState | null;
  execution?: SmcExecution | null;
  updatedAt: number;
};

export type Layers = {
  liquidity: LiquidityTarget[];
  markers: Marker[];
  zones: Zone[];
  range: (Omit<DealingRange, "timeframe"> & { ote: any; bias: "bear" | "bull" | null }) | null;
  levels: Level[];
  plannedOnly: boolean;
  netTp1R?: number;
};

export const REVEAL = { liquidity: 0, markers: 1, zones: 2, range: 3, levels: 4 };
export const LEVEL_ORDER: Record<string, number> = { entry: 0, sl: 1, be: 1, tp1: 2, tp2: 3 };
export const TF_LABEL: Record<string, string> = { "15": "15m", "60": "1H", "240": "4H" };
export const FLAT = 0.05;

const TF_MINUTES: Record<string, number> = { "15m": 15, "1H": 60, "4H": 240, "1D": 1440 };
const minutes = (tf: string) => TF_MINUTES[tf] ?? 0;
const tfAtLeast = (tf: string, chartTf: string) => minutes(tf) >= minutes(chartTf);

const biasOf = (d?: string | null): "bear" | "bull" | null => (d === "SELL" ? "bear" : d === "BUY" ? "bull" : null);

export function toLayers(e: SmcResult, chartTf: ChartTf): Layers {
  const keep = (x: { timeframe?: string }) => tfAtLeast(x.timeframe ?? "15m", chartTf);
  const directional = e.direction === "BUY" || e.direction === "SELL";
  const liquidity = (e.liquidityTargets ?? []).filter(keep).slice().sort((a, b) => (a.time ?? 0) - (b.time ?? 0));
  const markers = (e.markers ?? []).slice().sort((a, b) => a.time - b.time);
  const d = directional ? e.entryZone : e.pendingZone;
  const base = (e.zones ?? []).filter(keep);
  const zones = d && keep(d) && !(e.zones ?? []).some((z) => z.top === d.top && z.bottom === d.bottom) ? [...base, d] : base;
  const dr = e.dealingRange;
  const range = dr && keep(dr)
    ? {
        high: dr.high, low: dr.low, equilibrium: dr.equilibrium,
        from: dr.from, highFrom: dr.highFrom, lowFrom: dr.lowFrom,
        ote: e.ote,
        bias: biasOf(directional ? e.direction : e.setupBias),
      }
    : null;
  const g = !directional && e.plannedLevels ? e.plannedLevels : null;
  const planned: Level[] = g
    ? [
        { kind: "entry", price: g.entry, label: "Plan entry" },
        { kind: "sl", price: g.stopLoss, label: "Plan SL" },
        { kind: "tp1", price: g.takeProfit1, label: "Plan TP1" },
        ...(g.takeProfit2 != null && g.takeProfit2 !== g.takeProfit1
          ? [{ kind: "tp2", price: g.takeProfit2, label: "Plan TP2" }]
          : []),
      ]
    : [];
  const order = (k: string) => LEVEL_ORDER[k] ?? 9;
  const netTp1R = e.riskRewardBasis === "tp1_net" ? (directional ? e.riskReward : g?.riskReward) : undefined;
  return {
    liquidity, markers, zones, range,
    levels: (directional ? e.levels ?? [] : planned).slice().sort((a, b) => order(a.kind) - order(b.kind)),
    plannedOnly: !directional && planned.length > 0,
    ...(typeof netTp1R === "number" && Number.isFinite(netTp1R) ? { netTp1R } : {}),
  };
}

type PlanLike = { direction: string; entry?: number; stopLoss?: number; takeProfit1?: number; takeProfit2?: number };

export function pipResult(plan: PlanLike, price: number, pip: number) {
  const { direction, entry, stopLoss } = plan;
  if ((direction !== "BUY" && direction !== "SELL") || !Number.isFinite(price) || !Number.isFinite(entry as number) || !(pip > 0)) return null;
  const pips = ((price - entry!) / pip) * (direction === "BUY" ? 1 : -1);
  const risk = Math.abs(entry! - stopLoss!) / pip;
  return { pips, r: risk > 0 ? pips / risk : 0, tone: pips > FLAT ? "up" : pips < -FLAT ? "down" : "flat" };
}

export function progress(a: number, b: number, price: number): number | null {
  const n = b - a;
  if (!Number.isFinite(price) || !Number.isFinite(n) || n === 0) return null;
  const r = (price - a) / n;
  return r < 0 ? 0 : r > 1 ? 1 : r;
}

export function sameLevel(a: number, b: number, decimals: number): boolean {
  return !(Number.isFinite(a) && Number.isFinite(b)) || Math.abs(a - b) < Math.pow(10, -decimals) / 2;
}

export function tradeStage(plan: PlanLike, price: number): "stopped" | "tp2" | "tp1" | "running" | null {
  const { direction, stopLoss, takeProfit1, takeProfit2 } = plan;
  if ((direction !== "BUY" && direction !== "SELL") || !Number.isFinite(price)) return null;
  const s = direction === "BUY" ? 1 : -1;
  const hit = (lvl: number) => (price - lvl) * s >= 0;
  return (price - stopLoss!) * s <= 0 ? "stopped" : hit(takeProfit2!) ? "tp2" : hit(takeProfit1!) ? "tp1" : "running";
}

export function ratchet(direction: string, prev: number, price: number): number {
  return Number.isFinite(prev)
    ? Number.isFinite(price)
      ? direction === "SELL" ? Math.min(prev, price) : Math.max(prev, price)
      : prev
    : price;
}

export const analyzeSmc = (symbol: string, tf: string) => post<SmcRecord>("/api/smc/analyze", { symbol, tf });
export const fetchSmc = (symbol: string) => api<SmcRecord>(`/api/smc/${encodeURIComponent(symbol)}`);
export const clearSmc = (symbol: string) => api(`/api/smc/${encodeURIComponent(symbol)}`, { method: "DELETE", headers: { "Content-Type": "application/json" } });

export type SmcSummary = { bias: string; title: string; headline: string; detail: string; waitingFor: string; insights: string[] };

/** Readable texts of a result; one bias label: the trade direction once ready, else the setup bias. */
export function summaryOf(e: SmcResult): SmcSummary {
  const ready = e.direction === "BUY" || e.direction === "SELL";
  const d = ready ? e.direction : e.setupBias;
  const word = d === "BUY" ? "Buy" : d === "SELL" ? "Sell" : null;
  const str = (v: unknown) => (typeof v === "string" ? v : "");
  return {
    bias: word ? (ready ? word : `${word} bias`) : "No bias",
    title: str(e.setupName), headline: str(e.headline), detail: str(e.recommendationDetail),
    waitingFor: str(e.marketStatus?.waitingFor),
    insights: Array.isArray(e.insights) ? e.insights.filter((x: unknown): x is string => typeof x === "string" && x.trim() !== "") : [],
  };
}

type Quote = { bid?: number | string | null; ask?: number | string | null; last?: number | string | null };

/** Quote to track a plan with: entry side (ask BUY / bid SELL) while pending, exit side after activation. */
export function trackQuote(direction: string, state: string, tick: Quote | undefined): number | null {
  const entrySide = state === "pending";
  const buy = direction === "BUY";
  const side = buy === entrySide ? tick?.ask : tick?.bid;
  const raw = side ?? tick?.last;
  const n = raw != null ? Number(raw) : NaN;
  return Number.isFinite(n) ? n : null;
}
