import type { IChartApi, ISeriesApi, ISeriesPrimitive, Time } from "lightweight-charts";
import { REVEAL, sameLevel, toLayers, type ChartTf, type Layers, type Level, type PlanState, type SmcResult } from "../../lib/smc";
import { LevelsPrimitive, type LevelPill } from "./levels";
import { LiquidityPrimitive, type LiquiditySpec } from "./liquidity";
import { MarkersPrimitive, isSpan, markerSpec } from "./markers";
import { RangePrimitive } from "./range";
import { DURATION, Revealer, TRADE_STAGES, defaultScheduler, type Box, type RevealPrimitive, type Scheduler } from "./reveal";
import { THEME, barsOf, timeToX, type Chart, type Series } from "./theme";
import { BOX_BARS, TradeBoxPrimitive, legDurations, shapeFor, type DrawStage, type TradeSpec } from "./tradeBox";
import { ZonesPrimitive, zoneSpec } from "./zones";

export type SmcStage = { layer: keyof typeof REVEAL; label: string };
export type SmcOverlay = {
  show(result: SmcResult, animate: boolean, plan?: PlanState | null): void;
  detach(): void;
  onStage?: (s: SmcStage) => void;
  onCursor?: (point: {x: number; y: number; label: string}) => void;
};
export type SmcOverlayOptions = { decimals: number; chartTf: ChartTf; scheduler?: Scheduler; compact?: boolean };

const TF_MIN: Record<string, number> = { "15m": 15, "1H": 60, "4H": 240, "1D": 1440 };

// EXUNU `eP()` dark level colours and `eo` planned-only accents.
const PILL = {
  entry: { line: THEME.entry, accent: THEME.entry, text: THEME.entry, valueText: "#080808", fillAlpha: 1, dotted: true },
  sl: { line: "#ef4444", accent: "#ef4444", text: "#ef4444", valueText: "#ffffff", fillAlpha: 1 },
  be: { line: "#f59e0b", accent: "#f59e0b", text: "#f59e0b", valueText: "#0b0b0b", fillAlpha: 1 },
  tp: { line: "#22c55e", accent: "#22c55e", text: "#22c55e", valueText: "#ffffff", fillAlpha: 1 },
  neutral: { line: THEME.entry, accent: THEME.entry, text: THEME.entry, valueText: "#080808", fillAlpha: 1 },
};
const PLAN = { sl: "#bd4444", entry: "#777777", tp: "#489e53", ink: "#e8e8e8" };

function fadeLine(c: string): string {
  const m = c.match(/rgba?\(([^)]+)\)/);
  if (m) {
    const p = m[1].split(",").map((x) => x.trim()), a = p.length > 3 ? Number(p[3]) : 1;
    return `rgba(${p[0]},${p[1]},${p[2]},${(Number.isFinite(a) ? a : 1) * 0.4})`;
  }
  const h = c.trim().replace("#", "");
  if (h.length !== 6) return c;
  const n = parseInt(h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},0.4)`;
}

/** Price pills of the EXUNU attach effect (l.3468-3583). */
export function levelPills(levels: Level[], decimals: number, plannedOnly: boolean, entryReached: boolean): LevelPill[] {
  const fmt = (p: number) => p.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const find = (k: string) => levels.find((l) => l.kind === k);
  const entry = find("entry"), sl = find("sl"), be = find("be"), tp1 = find("tp1"), tp2 = find("tp2");
  const out: LevelPill[] = [];
  const add = (l: Level, name: string, style: keyof typeof PILL) => out.push({ price: l.price, name, value: fmt(l.price), ...PILL[style] });
  if ((sl || be) && tp1) {
    if (be) add(be, "BE", "be");
    else if (sl) add(sl, "SL", "sl");
    if (entry && !(be && sameLevel(be.price, entry.price, decimals))) add(entry, "Entry", "entry");
    const merged = !!tp2 && sameLevel(tp1.price, tp2.price, decimals);
    add(tp1, merged ? "TP" : "TP1", "tp");
    if (tp2 && !merged) add(tp2, "TP2", "tp");
  } else if (entry) add(entry, "Price", "neutral");
  if (plannedOnly)
    for (const p of out) {
      const reached = p.name === "Entry" && entryReached;
      p.name = `Plan ${p.name}`;
      p.line = fadeLine(p.line!);
      p.accent = PLAN[p.name === "Plan Entry" ? "entry" : p.name === "Plan SL" ? "sl" : "tp"];
      p.valueText = PLAN.ink;
      p.text = PLAN.ink;
      p.fillAlpha = 1;
      p.reached = reached;
      p.noRule = true;
    }
  return out;
}

/** EXUNU `zz`: prefix HTF liquidity labels with their timeframe. */
const liquidityLabel = (label: string | undefined, tf: string | undefined) =>
  label && tf && (TF_MIN[tf] ?? 0) > TF_MIN["15m"] ? `${tf} ${label}` : label;

type Step = { layer: keyof typeof REVEAL; label: string; run(animate: boolean): number };

export function attachSmc(chart: IChartApi, series: ISeriesApi<"Candlestick">, opts: SmcOverlayOptions): SmcOverlay {
  const clock = opts.scheduler ?? defaultScheduler();
  const c = chart as Chart, s = series as Series;
  let attached: ISeriesPrimitive<Time>[] = [];
  const timeouts = new Set<number>();
  let frames = new Set<number>();
  let revealer = new Revealer(clock);
  let tradeKey = "";

  const later = (cb: () => void, ms: number) => {
    const id = clock.setTimeout(() => { timeouts.delete(id); cb(); }, ms);
    timeouts.add(id);
  };
  const frame = (cb: () => void) => {
    const id = clock.raf(() => { frames.delete(id); cb(); });
    frames.add(id);
  };
  const attach = (p: ISeriesPrimitive<Time>) => { series.attachPrimitive(p); attached.push(p); };
  const view = () => {
    const W = chart.timeScale().width(), H = chart.paneSize().height;
    return {
      W, H,
      X: (t: number) => timeToX(c, s, t),
      Y: (p: number) => { const y = series.priceToCoordinate(p); return y != null && Number.isFinite(y) ? y : null; },
    };
  };
  const wrapped = (inner: ISeriesPrimitive<Time>, layer: string) => { const w = revealer.wrap(inner, layer); attach(w); return w; };

  // Resolve anchors at the moment of drawing, after any scroll/price-scale changes.
  function pointAt(label: string, time: number | undefined, price: number) {
    if (!overlay.onCursor) return;
    const v = view(), x = time == null ? null : v.X(time), y = v.Y(price);
    if (y == null || !v.W || !v.H) return;
    overlay.onCursor({ label, x: Math.max(10, Math.min(v.W - 10, x ?? v.W - 12)),
      y: Math.max(62, Math.min(v.H - 10, y)) });
  }

  function clear() {
    for (const p of attached) series.detachPrimitive(p);
    attached = [];
    timeouts.forEach((id) => clock.clearTimeout(id));
    timeouts.clear();
    frames.forEach((id) => clock.caf(id));
    frames = new Set();
    revealer.cancel();
    revealer = new Revealer(clock);
  }

  function scrollIntoView(animated: boolean, onMove: () => void) {
    const n = barsOf(s).length, range = chart.timeScale().getVisibleLogicalRange?.();
    if (!range || !n) return;
    const shift = n - 1 + BOX_BARS + 2 - range.to;
    if (shift <= 0.5) return;
    const t0 = clock.now();
    const step = () => {
      const k = animated ? Math.min(1, (clock.now() - t0) / 560) : 1;
      const e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      chart.timeScale().setVisibleLogicalRange({ from: range.from + shift * e, to: range.to + shift * e });
      if (animated) onMove();
      if (k < 1) frame(step);
    };
    if (animated) frame(step);
    else step();
  }

  function steps(result: SmcResult, L: Layers, plan?: PlanState | null): Step[] {
    const decimals = result.decimals ?? opts.decimals;
    if (plan?.state === "cancelled" || plan?.state === "withdrawn") {
      L.levels = [];
    } else if (plan) {
      L.levels = L.levels.map(l => l.kind === "sl"
        ? { ...l, kind: plan.breakeven ? "be" : "sl", price: plan.stopLoss } : l);
    }
    const pills = levelPills(L.levels, decimals, L.plannedOnly, plan?.entryReached ?? !!result.entryReached);
    const out: Step[] = [];
    const liq: LiquiditySpec[] = opts.chartTf === "15m"
      ? L.liquidity.filter((l) => !!l.time).map((l) => ({
          price: l.price, side: l.side, label: liquidityLabel(l.label ?? l.name, l.timeframe), time: l.time!,
          state: l.state, external: l.external, chartMinutes: 15,
          levelMinutes: l.timeframe ? TF_MIN[l.timeframe] : undefined,
        }))
      : [];
    if (liq.length)
      out.push({ layer: "liquidity", label: "Mapping liquidity", run: (animate) => {
        const w = wrapped(new LiquidityPrimitive(liq, pills.map((p) => p.price)), "liquidity");
        const anchor = L.liquidity.find(l => l.primary && l.time) ?? liq[liq.length - 1];
        if (animate) pointAt("Mapping liquidity", anchor.time, anchor.price);
        if (animate)
          for (const l of liq)
            revealer.reveal(w, "ltr", DURATION.liquidity, () => {
              const v = view(), y = v.Y(l.price);
              return y == null ? null : { x0: Math.max(0, (v.X(l.time) ?? 0) - 14), x1: v.W, y0: y - 20, y1: y + 20 };
            });
        return DURATION.liquidity;
      } });
    if (L.markers.length)
      out.push({ layer: "markers", label: "Marking structure", run: (animate) => {
        const w = wrapped(new MarkersPrimitive(L.markers.map(markerSpec)), "markers");
        const latest = L.markers[L.markers.length - 1];
        if (animate) pointAt("Marking structure", latest.time, latest.price);
        let dur = 0;
        for (const m of L.markers) {
          const span = isSpan(m), d = span ? DURATION.markerSpan : DURATION.markerDot;
          dur = Math.max(dur, d);
          if (!animate) continue;
          revealer.reveal(w, span ? "ltr" : "ttb", d, (): Box | null => {
            const v = view(), y = v.Y(m.price), x = v.X(m.time);
            if (y == null || x == null) return null;
            if (span) {
              const x0 = v.X(m.fromTime) ?? x;
              return { x0: Math.min(x0, x) - 4, x1: Math.max(x0, x) + 40, y0: y - 20, y1: y + 20 };
            }
            return { x0: x - 20, x1: x + 70, y0: y - 46, y1: y + 46 };
          });
        }
        return dur;
      } });
    if (L.zones.length)
      out.push({ layer: "zones", label: "Drawing entry zone", run: (animate) => {
        const w = wrapped(new ZonesPrimitive(L.zones.map((z) => zoneSpec(z, !z.primary, decimals))), "zones");
        const z = L.zones.find(z => z.primary) ?? L.zones[0];
        if (animate) pointAt("Drawing entry zone", z.time, z.bias === "bull" ? z.top : z.bottom);
        if (animate)
          for (const z of L.zones)
            revealer.reveal(w, "ltr", DURATION.zones, () => {
              const v = view(), top = v.Y(Math.max(z.top, z.bottom)), bot = v.Y(Math.min(z.top, z.bottom));
              if (top == null || bot == null) return null;
              const x = z.time != null ? v.X(z.time) : null;
              return { x0: Math.max(0, (x ?? 0) - 2), x1: v.W, y0: top - 22, y1: bot + 8 };
            });
        return DURATION.zones;
      } });
    const r = L.range;
    if (r)
      out.push({ layer: "range", label: "Drawing range", run: (animate) => {
        const w = wrapped(new RangePrimitive({ ...r }), "range");
        if (animate) pointAt("Drawing range", r.from, r.equilibrium);
        if (animate)
          revealer.reveal(w, "ttb", DURATION.range, () => {
            const v = view(), hy = v.Y(r.high), ly = v.Y(r.low);
            if (hy == null || ly == null) return null;
            const x = r.from != null ? v.X(r.from) : null;
            return { x0: Math.max(0, (x ?? 0) - 2), x1: v.W, y0: hy - 24, y1: ly + 24 };
          });
        return DURATION.range;
      } });
    const price = (k: string) => L.levels.find((l) => l.kind === k)?.price;
    if (price("entry") != null && price("sl") != null && plan?.state !== "tp2" && plan?.state !== "stopped") {
      const created = typeof result.createdAt === "string" ? Date.parse(result.createdAt) / 1000 : Number(result.createdAt);
      const bars = barsOf(s);
      const tp1 = price("tp1"), tp2 = price("tp2");
      const spec: TradeSpec = {
        entry: price("entry")!, stop: price("sl")!, tp1,
        tp2: tp1 != null && tp2 != null && sameLevel(tp1, tp2, decimals) ? undefined : tp2,
        startTime: plan?.issuedAt ? plan.issuedAt / (plan.issuedAt < 1e12 ? 1 : 1000) : Number.isFinite(created) ? created : bars.length ? Number(bars[bars.length - 1].time) : undefined,
        pending: L.plannedOnly || plan?.state === "pending", decimals, netTp1R: L.netTp1R,
      };
      out.push({ layer: "levels", label: "Drawing the path", run: (animate) => {
        const key = `${spec.entry}:${spec.stop}:${spec.tp1}:${spec.tp2}:${spec.pending}`;
        const shape = shapeFor(spec, bars);
        const pointAtEntry = () => { if (shape) pointAt("Placing entry", shape.left, shape.entry); };
        if (tradeKey !== key) { tradeKey = key; scrollIntoView(animate, pointAtEntry); }
        const box = new TradeBoxPrimitive(animate ? { ...spec, draw: { stage: -1, at: 0, dur: 0 } } : spec, clock);
        attach(box);
        if (!animate) return 0;
        const legs = shape ? legDurations(shape) : [];
        const plan: DrawStage[] = [
          ...TRADE_STAGES.map((dur, stage) => ({ stage, at: 0, dur })),
          ...legs.map((dur, leg) => ({ stage: 3, leg, at: 0, dur })),
        ];
        let at = 0;
        for (const d of plan) {
          const startAt = at;
          const go = () => {
            box.update({ ...spec, draw: { ...d, at: clock.now() } });
            if (!shape) return;
            if (d.stage === 0) pointAtEntry();
            else if (d.stage === 1) pointAt("Placing SL", shape.mid, shape.stop);
            else if (d.stage === 2) pointAt(spec.tp2 == null ? "Placing TP" : "Placing TP2", shape.mid, shape.far);
            else {
              const end = shape.path[(d.leg ?? 0) + 1];
              if (end) pointAt("Drawing the path", end.time, end.price);
            }
          };
          if (startAt === 0) go();
          else later(go, startAt);
          at += d.dur;
        }
        later(() => box.update({ ...spec, draw: { stage: 4, at: 0, dur: 0 } }), at);
        return at;
      } });
    } else if (pills.length)
      out.push({ layer: "levels", label: `Placing ${pills[0].name}`, run: (animate) => {
        const w: RevealPrimitive = wrapped(new LevelsPrimitive(pills, opts.compact), "levels");
        if (animate) pointAt(`Placing ${pills[0].name}`, undefined, pills[0].price);
        if (animate)
          for (const p of pills)
            revealer.reveal(w, "rtl", DURATION.levels, () => {
              const v = view(), y = v.Y(p.price);
              return y == null ? null : { x0: 0, x1: v.W, y0: y - 16, y1: y + 16 };
            });
        return DURATION.levels;
      } });
    return out;
  }

  const overlay: SmcOverlay = {
    show(result, animate, plan) {
      clear();
      const list = steps(result, toLayers(result, opts.chartTf), plan);
      if (!animate) {
        for (const st of list) st.run(false);
        return;
      }
      const runFrom = (i: number) => {
        const st = list[i];
        if (!st) return;
        overlay.onStage?.({ layer: st.layer, label: st.label });
        const dur = st.run(true);
        if (i + 1 < list.length) later(() => runFrom(i + 1), dur);
      };
      runFrom(0);
    },
    detach() {
      clear();
      tradeKey = "";
    },
  };
  return overlay;
}
