import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneView, ISeriesPrimitiveAxisView, PrimitivePaneViewZOrder } from "lightweight-charts";
import type { Scheduler } from "./reveal";
import { BASE_FONT, BasePrimitive, THEME, barsOf, easeInOutSine, font, timeToX, widthScale } from "./theme";

/** EXUNU 91053 `fE`: box width in bars. */
export const BOX_BARS = 26;

const PATHS: Record<"approach" | "first" | "second", [number, number][]> = {
  approach: [[0, 0], [0.45, 0.7], [0.62, 0.48], [1, 1]],
  first: [[0, 0], [0.4, 0.62], [0.56, 0.38], [1, 1]],
  second: [[0, 0], [0.2, -0.26], [0.58, 0.64], [0.72, 0.44], [1, 1]],
};
type Pt = { time: number; price: number };
const leg = (a: Pt, b: Pt, name: keyof typeof PATHS) =>
  PATHS[name].map(([t, p]) => ({ time: a.time + (b.time - a.time) * t, price: a.price + (b.price - a.price) * p }));

export type TradeShape = {
  left: number; right: number; mid: number; entry: number; stop: number;
  tp1?: number; far: number; sell: boolean; path: Pt[];
};

/** EXUNU 91053 `c` (`B4`): box span and the illustrative price path. */
export function tradeShape(o: {
  entry: number; stop: number; tp1?: number; tp2?: number; pending: boolean;
  signalAt?: number; lastTime: number; lastClose?: number; iv: number;
}): TradeShape | null {
  const { entry, stop, iv, lastTime } = o;
  const far = o.tp2 ?? o.tp1;
  if (!Number.isFinite(entry) || !Number.isFinite(stop) || stop === entry || far == null || !(iv > 0)) return null;
  const sell = stop > entry, tp1 = o.tp2 != null ? o.tp1 : undefined;
  const left = o.pending ? lastTime + 5 * iv : o.signalAt == null ? lastTime : Math.min(lastTime, Math.floor(o.signalAt / iv) * iv);
  const right = lastTime + (o.pending ? BOX_BARS : BOX_BARS - 2) * iv, span = right - left;
  const a = { time: left + span * (o.pending ? 0.03 : 0.02), price: entry };
  const b = { time: left + 0.56 * span, price: tp1 ?? entry + (far - entry) * 0.5 };
  const c = { time: right - 0.04 * span, price: far };
  const path = o.pending
    ? [...leg({ time: lastTime, price: o.lastClose ?? entry }, a, "approach"), ...leg(a, b, "first").slice(1), ...leg(b, c, "second").slice(1)]
    : [...leg(a, b, "first"), ...leg(b, c, "second").slice(1)];
  return { left, right, mid: left + 0.5 * span, entry, stop, tp1, far, sell, path };
}

/** Drawing progress: stage 0 entry, 1 risk, 2 reward, 3 path leg `leg`, 4 done. */
export type DrawStage = { stage: number; at: number; dur: number; leg?: number };
export type TradeSpec = {
  entry: number; stop: number; tp1?: number; tp2?: number; startTime?: number;
  pending: boolean; shape?: TradeShape; draw?: DrawStage; decimals?: number;
  netTp1R?: number;
};

const clamp = (v: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
const col = (rgb: string, a: number) => `rgba(${rgb},${a})`;

/** EXUNU 91053 `m`. */
export function drawProgress(d: DrawStage | undefined, legs: number, now: number) {
  if (!d) return { entry: 1, risk: 1, reward: 1, path: legs, done: true };
  const p = d.dur > 0 ? easeInOutSine(clamp((now - d.at) / d.dur)) : 1;
  const s = d.stage, at = (i: number) => (s > i ? 1 : s === i ? p : 0);
  const path = s > 3 ? legs : s === 3 ? clamp((d.leg ?? 0) + p, 0, legs) : 0;
  return { entry: at(0), risk: at(1), reward: at(2), path, done: s > 3 };
}

type Geo = { x0: number; x1: number; xm: number; yE: number; yS: number; yT1: number | null; yT2: number; sell: boolean; path: { x: number; y: number }[] };
type Ctx = CanvasRenderingContext2D;

function hline(ctx: Ctx, x0: number, x1: number, y: number, color: string) {
  const yy = Math.round(y) + 0.5;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x0, yy);
  ctx.lineTo(x1, yy);
  ctx.stroke();
  ctx.restore();
}
const outside = (g: Geo, y: number, off: number) => y + Math.sign(g.yE - y || 1) * off;

function tag(ctx: Ctx, text: string, x: number, y: number, rgb: string, f: string, size: number, align: "left" | "right" = "left", muted = false) {
  ctx.save();
  ctx.font = f;
  ctx.letterSpacing = "0.5px";
  const w = ctx.measureText(text).width, h = Math.max(9, 1.85 * size), pad = Math.max(3, 0.7 * size);
  const bw = w + 2 * pad, bx = align === "left" ? x : x - bw, by = Math.round(y - h / 2);
  ctx.beginPath();
  ctx.roundRect(bx, by, bw, h, h / 2);
  ctx.fillStyle = col(rgb, 0.16);
  ctx.fill();
  ctx.fillStyle = muted ? col(rgb, 0.78) : `rgb(${rgb})`;
  ctx.textBaseline = "middle";
  ctx.textAlign = "left";
  ctx.fillText(text, bx + pad, by + h / 2 + 0.5);
  ctx.restore();
}

type Progress = ReturnType<typeof drawProgress>;

class BoxRenderer {
  constructor(private p: TradeBoxPrimitive, private layer: "fill" | "ink") {}
  draw(target: CanvasRenderingTarget2D) {
    const g = this.p.geo();
    if (!g || !this.p.spec) return;
    const pr = drawProgress(this.p.spec.draw, g.path.length - 1, this.p.clock.now());
    if (!pr.done) this.p.keepAnimating();
    target.useMediaCoordinateSpace(({ context, mediaSize }) =>
      this.layer === "fill" ? this.fills(context, g, pr) : this.ink(context, g, pr, mediaSize.width));
  }
  private fills(ctx: Ctx, g: Geo, pr: Progress) {
    const w = g.x1 - g.x0;
    const band = (y: number, k: number, rgb: string) => {
      if (k <= 0) return;
      const to = g.yE + (y - g.yE) * k;
      if (Math.abs(to - g.yE) < 0.5) return;
      const grad = ctx.createLinearGradient(0, g.yE, 0, to), [a, b] = THEME.tradeFill;
      grad.addColorStop(0, col(rgb, a));
      grad.addColorStop(1, col(rgb, b));
      ctx.fillStyle = grad;
      ctx.fillRect(g.x0, Math.min(g.yE, to), w, Math.abs(to - g.yE));
    };
    band(g.yS, pr.risk, THEME.tradeRed);
    band(g.yT2, pr.reward, THEME.tradeGreen);
  }
  private ink(ctx: Ctx, g: Geo, pr: Progress, width: number) {
    const spec = this.p.spec!, w = g.x1 - g.x0, size = BASE_FONT * widthScale(width), ink = THEME.trade;
    const red = THEME.tradeRed, green = THEME.tradeGreen;
    if (pr.entry > 0) hline(ctx, g.x0, g.x0 + w * pr.entry, g.yE, col(ink, 0.5));
    if (pr.risk > 0) hline(ctx, g.x0, g.x1, g.yE + (g.yS - g.yE) * pr.risk, col(red, 0.95));
    if (pr.reward > 0) hline(ctx, g.x0, g.x1, g.yE + (g.yT2 - g.yE) * pr.reward, col(green, 0.95));
    const showTp1 = g.yT1 != null && pr.reward > 0 && Math.abs(g.yT1 - g.yE) <= Math.abs((g.yT2 - g.yE) * pr.reward);
    if (showTp1) hline(ctx, g.x0, g.x1, g.yT1!, col(green, 0.38));
    const f = font(1, 700, width), off = 1.45 * size, x = g.x0 + 0.7 * size;
    if (pr.risk >= 1) tag(ctx, "SL", x, outside(g, g.yS, off), red, f, size);
    if (showTp1) tag(ctx, "TP1", x, outside(g, g.yT1!, off), green, f, size);
    if (pr.reward >= 1) {
      tag(ctx, spec.tp2 != null ? "TP2" : "TP1", x, outside(g, g.yT2, off), green, f, size);
      const rr = Math.abs((spec.tp2 ?? spec.tp1 ?? spec.entry) - spec.entry) / Math.abs(spec.stop - spec.entry);
      const ratio = spec.netTp1R === undefined ? `R:R 1:${rr.toFixed(1)}` : `TP1 net 1:${spec.netTp1R.toFixed(2)}`;
      tag(ctx, ratio, g.x1 - 0.7 * size, g.yE + Math.sign(g.yT2 - g.yE || -1) * off, ink, f, size, "right", true);
    }
    if (pr.path > 0 && g.path.length > 1) {
      const n = Math.floor(pr.path), frac = pr.path - n, pts = g.path.slice(0, n + 1);
      if (n < g.path.length - 1 && frac > 0) {
        const a = g.path[n], b = g.path[n + 1];
        pts.push({ x: a.x + (b.x - a.x) * frac, y: a.y + (b.y - a.y) * frac });
      }
      const complete = pr.path >= g.path.length - 1;
      const line = complete ? shortenEnd(pts, 4) : pts;
      ctx.save();
      ctx.lineJoin = "round";
      ctx.lineCap = "round";
      ctx.strokeStyle = col(ink, 0.9);
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      line.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
      ctx.stroke();
      ctx.fillStyle = col(ink, 0.95);
      ctx.beginPath();
      ctx.arc(pts[0].x, pts[0].y, 2, 0, 2 * Math.PI);
      ctx.fill();
      if (complete) {
        const tip = g.path[g.path.length - 1], prev = g.path[g.path.length - 2];
        const ang = Math.atan2(tip.y - prev.y, tip.x - prev.x), bx = tip.x - 7 * Math.cos(ang), by = tip.y - 7 * Math.sin(ang);
        ctx.beginPath();
        ctx.moveTo(tip.x, tip.y);
        ctx.lineTo(bx + 3.4 * Math.sin(ang), by - 3.4 * Math.cos(ang));
        ctx.lineTo(bx - 3.4 * Math.sin(ang), by + 3.4 * Math.cos(ang));
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
    }
  }
}

function shortenEnd(pts: { x: number; y: number }[], by: number) {
  if (pts.length < 2) return pts;
  const a = pts[pts.length - 2], b = pts[pts.length - 1], d = Math.hypot(b.x - a.x, b.y - a.y);
  if (d <= by) return pts;
  const k = (d - by) / d;
  return [...pts.slice(0, -1), { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k }];
}

type Which = "entry" | "sl" | "tp1" | "tp2";

/** EXUNU 91053 `y`: price-axis labels revealed with their stage. */
class AxisLabel implements ISeriesPrimitiveAxisView {
  constructor(private p: TradeBoxPrimitive, private which: Which) {}
  private price() {
    const s = this.p.spec;
    if (!s) return undefined;
    return this.which === "entry" ? s.entry : this.which === "sl" ? s.stop
      : this.which === "tp1" ? (s.tp2 != null ? s.tp1 : undefined) : s.tp2 ?? s.tp1;
  }
  coordinate() {
    const v = this.price(), y = v != null ? this.p.series?.priceToCoordinate(v) : null;
    return y ?? -1e3;
  }
  text() {
    const v = this.price(), d = this.p.spec?.decimals ?? 2;
    return v != null ? v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) : "";
  }
  textColor() { return this.which === "entry" ? "#f4f4f5" : this.which === "sl" ? "#ffffff" : "#04140a"; }
  backColor() {
    return this.which === "entry" ? "#3f3f46" : this.which === "sl" ? `rgb(${THEME.tradeRed})` : `rgb(${THEME.tradeGreen})`;
  }
  visible() {
    const s = this.p.spec;
    if (!s || this.price() == null) return false;
    const pr = drawProgress(s.draw, 1, this.p.clock.now());
    if (this.which === "entry") return pr.entry >= 1;
    if (this.which === "sl") return pr.risk >= 1;
    if (this.which === "tp2") return pr.reward >= 1;
    const span = Math.abs((s.tp2 ?? s.entry) - s.entry);
    return span > 0 && Math.abs((s.tp1 ?? s.entry) - s.entry) <= span * pr.reward;
  }
  tickVisible() { return false; }
}

class BoxView implements IPrimitivePaneView {
  private r: BoxRenderer;
  constructor(p: TradeBoxPrimitive, private layer: "fill" | "ink") { this.r = new BoxRenderer(p, layer); }
  zOrder(): PrimitivePaneViewZOrder { return this.layer === "fill" ? "bottom" : "top"; }
  renderer() { return this.r; }
}

/** EXUNU 91053 `n$`: animated risk/reward box with illustrative path. */
export class TradeBoxPrimitive extends BasePrimitive {
  readonly layer = "tradeBox";
  private raf = 0;
  private views = [new BoxView(this, "fill"), new BoxView(this, "ink")];
  private axis = (["entry", "sl", "tp1", "tp2"] as Which[]).map((w) => new AxisLabel(this, w));
  constructor(public spec: TradeSpec | null, public clock: Scheduler) { super(); }
  attached(p: Parameters<BasePrimitive["attached"]>[0]) { super.attached(p); this.keepAnimating(); }
  detached() {
    if (this.raf) this.clock.caf(this.raf);
    this.raf = 0;
    super.detached();
  }
  paneViews() { return this.views; }
  priceAxisViews() { return this.axis; }
  update(spec: TradeSpec) { this.spec = spec; this.keepAnimating(); }
  autoscaleInfo() {
    const s = this.spec;
    if (!s) return null;
    const v = [s.entry, s.stop, s.tp1, s.tp2].filter((x): x is number => x != null && Number.isFinite(x));
    return v.length ? { priceRange: { minValue: Math.min(...v), maxValue: Math.max(...v) } } : null;
  }
  keepAnimating() {
    if (this.raf || !this.requestUpdate) return;
    this.raf = this.clock.raf(() => { this.raf = 0; this.requestUpdate?.(); });
  }
  shape(): TradeShape | null {
    const s = this.spec, series = this.series;
    if (!s) return null;
    if (s.shape) return s.shape;
    if (!series) return null;
    return shapeFor(s, barsOf(series));
  }
  geo(): Geo | null {
    const sh = this.shape(), chart = this.chart, series = this.series;
    if (!sh || !chart || !series) return null;
    const X = (t: number) => timeToX(chart, series, t);
    const Y = (p: number) => { const y = series.priceToCoordinate(p); return y != null && Number.isFinite(y) ? y : null; };
    const x0 = X(sh.left), x1 = X(sh.right), xm = X(sh.mid), yE = Y(sh.entry), yS = Y(sh.stop), yT2 = Y(sh.far);
    if (x0 == null || x1 == null || xm == null || yE == null || yS == null || yT2 == null) return null;
    const path: { x: number; y: number }[] = [];
    for (const pt of sh.path) {
      const x = X(pt.time), y = Y(pt.price);
      if (x == null || y == null) return null;
      path.push({ x, y });
    }
    return { x0, x1, xm, yE, yS, yT1: sh.tp1 != null ? Y(sh.tp1) : null, yT2, sell: sh.sell, path };
  }
}

/** Shape from the series' bars (the default when `spec.shape` is not given). */
export function shapeFor(s: TradeSpec, bars: { time: unknown; close?: number }[]): TradeShape | null {
  const n = bars.length;
  if (!n) return null;
  const last = Number(bars[n - 1].time), iv = n > 1 ? last - Number(bars[n - 2].time) : 0;
  return tradeShape({
    entry: s.entry, stop: s.stop, tp1: s.tp1, tp2: s.tp2, pending: s.pending, signalAt: s.startTime,
    lastTime: last, lastClose: bars[n - 1].close, iv: iv > 0 ? iv : 900,
  });
}

/** Per-leg path durations of EXUNU's drawing sequence (signals-page `stage: 3`). */
export function legDurations(sh: TradeShape): number[] {
  const y = sh.path, span = sh.right - sh.left || 1;
  const prices = [sh.stop, sh.far, ...y.map((p) => p.price)];
  const range = Math.max(...prices) - Math.min(...prices) || 1;
  const d = y.slice(1).map((p, i) => Math.hypot((p.time - y[i].time) / span, (1.4 * (p.price - y[i].price)) / range));
  const total = d.reduce((a, b) => a + b, 0) || 1;
  return d.map((x) => Math.round(Math.min(720, Math.max(170, (2700 * x) / total))));
}
