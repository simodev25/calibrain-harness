import type { IChartApi, ISeriesApi } from "lightweight-charts";

// EXUNU 57047 dark palette.
export const THEME = {
  text: "rgba(255,255,255,0.42)",
  ink: "220,224,232",
  faint: "150,158,172",
  bull: "52,211,153",
  bear: "240,92,108",
  ob: "96,165,250",
  fvg: "148,163,184",
  obInk: "147,197,253",
  fvgInk: "186,193,206",
  tagBg: "rgba(11,11,13,0.92)",
  trade: "255,255,255",
  tradeRed: "246,70,93",
  tradeGreen: "46,189,133",
  tradeFill: [0.015, 0.2] as [number, number],
  now: "rgba(255,255,255,0.16)",
  entry: "#f3f4f6",
  sweptTagBg: "rgba(11,15,25,0.8)",
  badgeInk: "#e8e8e8",
};

// EXUNU 20955: fonts and width scaling.
const FALLBACK_FONT = "Inter, ui-sans-serif, system-ui, sans-serif";
let fontCache: string | null = null;
export function fontFamily(): string {
  if (fontCache) return fontCache;
  if (typeof document === "undefined") return FALLBACK_FONT;
  const v = getComputedStyle(document.documentElement).getPropertyValue("--font-sans").trim();
  return v ? (fontCache = `${v}, ${FALLBACK_FONT}`) : FALLBACK_FONT;
}
export const BASE_FONT = 8.5;
export const widthScale = (w: number) => Math.max(0.6, Math.min(1, w / 640));
export function font(scale = 1, weight = 700, width?: number): string {
  const size = BASE_FONT * (width == null ? 1 : widthScale(width));
  return `${weight} ${size * scale}px ${fontFamily()}`;
}

// EXUNU 11959 `rn`.
export const easeInOutSine = (t: number) => -(Math.cos(Math.PI * t) - 1) / 2;

export const rgba = (rgb: string, a: number) => `rgba(${rgb},${a})`;
export function rgbOf(color: string): string {
  const m = color.match(/rgba?\(([^)]+)\)/);
  if (!m) return "255,255,255";
  const [r, g, b] = m[1].split(",").map((x) => x.trim());
  return `${r},${g},${b}`;
}
export function transparent(color: string): string {
  const m = color.match(/rgba?\(([^)]+)\)/);
  if (!m) return "rgba(0,0,0,0)";
  const [r, g, b] = m[1].split(",").map((x) => x.trim());
  return `rgba(${r},${g},${b},0)`;
}
export function hexRgb(hex: string): string {
  const t = hex.slice(1);
  const n = parseInt(t.length === 3 ? t.split("").map((c) => c + c).join("") : t.slice(0, 6), 16);
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
}

export type Chart = IChartApi;
export type Series = ISeriesApi<"Candlestick">;

/** Common attach bookkeeping of EXUNU primitives. */
export class BasePrimitive {
  series: Series | null = null;
  chart: Chart | null = null;
  requestUpdate?: () => void;
  attached(p: { series: unknown; chart: unknown; requestUpdate: () => void }) {
    this.series = p.series as Series;
    this.chart = p.chart as Chart;
    this.requestUpdate = p.requestUpdate;
  }
  detached() {
    this.series = null;
    this.chart = null;
    this.requestUpdate = undefined;
  }
  updateAllViews() {}
}
type Bar = { time: unknown; open?: number; high?: number; low?: number; close?: number };
export const barsOf = (s: Series) => s.data() as unknown as Bar[];

// EXUNU 27330: time -> x via fractional logical index (works beyond the last bar).
function barInterval(s: Series): number {
  const d = barsOf(s);
  if (d.length < 2) return 0;
  const a = Number(d[d.length - 2].time), b = Number(d[d.length - 1].time);
  return b - a > 0 ? b - a : 0;
}
function timeToLogical(s: Series, t: number): number | null {
  const d = barsOf(s);
  if (!d.length) return null;
  const n = d.length, first = Number(d[0].time), last = Number(d[n - 1].time), iv = barInterval(s) || 60;
  if (t <= first) return (t - first) / iv;
  if (t >= last) return n - 1 + (t - last) / iv;
  let lo = 0, hi = n - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (Number(d[mid].time) <= t) lo = mid;
    else hi = mid - 1;
  }
  const a = Number(d[lo].time), b = lo + 1 < n ? Number(d[lo + 1].time) : a + iv;
  return lo + (b > a ? (t - a) / (b - a) : 0);
}
export function timeToX(chart: Chart, s: Series, t: number): number | null {
  const ts = chart.timeScale();
  if (!barsOf(s).length) return ts.timeToCoordinate(t as never) ?? null;
  const l = timeToLogical(s, t);
  if (l == null || !Number.isFinite(l)) return null;
  const f = Math.floor(l);
  const x = ts.logicalToCoordinate(f as never);
  if (x == null) return null;
  const frac = l - f;
  if (frac === 0) return x;
  const x2 = ts.logicalToCoordinate((f + 1) as never);
  return x2 == null ? null : x + (x2 - x) * frac;
}
