import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type {
  IPrimitivePaneRenderer, IPrimitivePaneView, ISeriesPrimitive, SeriesAttachedParameter, Time,
} from "lightweight-charts";
import { easeInOutSine } from "./theme";

export type Scheduler = {
  now(): number;
  raf(cb: (t: number) => void): number;
  caf(id: number): void;
  setTimeout(cb: () => void, ms: number): number;
  clearTimeout(id: number): void;
};

export const defaultScheduler = (): Scheduler => ({
  now: () => performance.now(),
  raf: (cb) => requestAnimationFrame(cb),
  caf: (id) => cancelAnimationFrame(id),
  setTimeout: (cb, ms) => setTimeout(cb, ms) as unknown as number,
  clearTimeout: (id) => clearTimeout(id),
});

export type RevealDir = "ltr" | "rtl" | "ttb";
export type Box = { x0: number; x1: number; y0: number; y1: number };

// Reveal durations (ms) of EXUNU 81895 attach effect.
export const DURATION = { zones: 850, range: 900, markerSpan: 550, markerDot: 320, liquidity: 650, levels: 550, planBox: 700 };
// Trade box drawing stages (EXUNU signals-page: entry, risk, reward).
export const TRADE_STAGES = [650, 760, 960];

/** Part of `box` still hidden after progress `p` (EXUNU e2 inner). */
export function hiddenPart(box: Box, dir: RevealDir, p: number): Box | null {
  if (p >= 1) return null;
  const w = box.x1 - box.x0, h = box.y1 - box.y0;
  switch (dir) {
    case "ltr": return { x0: box.x0 + w * p, x1: box.x1, y0: box.y0, y1: box.y1 };
    case "rtl": return { x0: box.x0, x1: box.x1 - w * p, y0: box.y0, y1: box.y1 };
    case "ttb": return { x0: box.x0, x1: box.x1, y0: box.y0 + h * p, y1: box.y1 };
  }
}

type Item = { start: number; dur: number; dir: RevealDir; box: () => Box | null };
type Target = CanvasRenderingTarget2D;
type Ctx = CanvasRenderingContext2D;

function clipHoles(ctx: Ctx, w: number, h: number, hr: number, vr: number, holes: Box[], fn: () => void) {
  if (!holes.length) return fn();
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 0, w, h);
  for (const b of holes) {
    const bw = (b.x1 - b.x0) * hr, bh = (b.y1 - b.y0) * vr;
    if (bw > 0 && bh > 0) ctx.rect(b.x0 * hr, b.y0 * vr, bw, bh);
  }
  ctx.clip("evenodd");
  try { fn(); } finally { ctx.restore(); }
}

type BitmapScope = Parameters<Parameters<Target["useBitmapCoordinateSpace"]>[0]>[0];
type MediaScope = Parameters<Parameters<Target["useMediaCoordinateSpace"]>[0]>[0];

function clippedTarget(t: Target, holes: Box[]): Target {
  return {
    useBitmapCoordinateSpace: (f: (s: BitmapScope) => unknown) => t.useBitmapCoordinateSpace((s) => {
      let out: unknown;
      clipHoles(s.context, s.bitmapSize.width, s.bitmapSize.height, s.horizontalPixelRatio, s.verticalPixelRatio, holes, () => { out = f(s); });
      return out;
    }),
    useMediaCoordinateSpace: (f: (s: MediaScope) => unknown) => t.useMediaCoordinateSpace((s) => {
      let out: unknown;
      clipHoles(s.context, s.mediaSize.width, s.mediaSize.height, 1, 1, holes, () => { out = f(s); });
      return out;
    }),
  } as unknown as Target;
}

class ClippedRenderer implements IPrimitivePaneRenderer {
  constructor(private inner: IPrimitivePaneRenderer, private holes: () => Box[]) {}
  draw(t: Target) { this.inner.draw(clippedTarget(t, this.holes())); }
  drawBackground(t: Target) { this.inner.drawBackground?.(clippedTarget(t, this.holes())); }
}

class ClippedView implements IPrimitivePaneView {
  zOrder?: IPrimitivePaneView["zOrder"];
  constructor(private inner: IPrimitivePaneView, private holes: () => Box[]) {
    if (inner.zOrder) this.zOrder = () => inner.zOrder!();
  }
  renderer() {
    const r = this.inner.renderer();
    return r ? new ClippedRenderer(r, this.holes) : null;
  }
}

/** Wraps a primitive so its pane views are clipped by the not-yet-revealed boxes (EXUNU class S). */
export class RevealPrimitive implements ISeriesPrimitive<Time> {
  requestUpdate?: () => void;
  items: Item[] = [];
  constructor(public inner: ISeriesPrimitive<Time>, public layer: string, private clock: Scheduler) {}
  attached(p: SeriesAttachedParameter<Time>) { this.requestUpdate = p.requestUpdate; this.inner.attached?.(p); }
  detached() { this.requestUpdate = undefined; this.inner.detached?.(); }
  updateAllViews() { this.inner.updateAllViews?.(); }
  paneViews() { return (this.inner.paneViews?.() ?? []).map((v) => new ClippedView(v, () => this.holes())); }
  priceAxisViews() { return this.inner.priceAxisViews?.() ?? []; }
  timeAxisViews() { return this.inner.timeAxisViews?.() ?? []; }
  priceAxisPaneViews() { return this.inner.priceAxisPaneViews?.() ?? []; }
  timeAxisPaneViews() { return this.inner.timeAxisPaneViews?.() ?? []; }
  autoscaleInfo(a: never, b: never) { return this.inner.autoscaleInfo?.(a, b) ?? null; }
  hitTest(x: number, y: number) { return this.inner.hitTest?.(x, y) ?? null; }
  animating() {
    const now = this.clock.now();
    return this.items.some((it) => now < it.start + it.dur);
  }
  holes(): Box[] {
    const now = this.clock.now(), out: Box[] = [];
    this.items = this.items.filter((it) => {
      const r = it.dur <= 0 ? 1 : (now - it.start) / it.dur;
      const p = r >= 1 ? 1 : r <= 0 ? 0 : easeInOutSine(r);
      if (p >= 1) return false;
      const b = it.box();
      const h = b && hiddenPart(b, it.dir, p);
      if (h) out.push(h);
      return true;
    });
    return out;
  }
}

const reducedMotion = () =>
  typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/** Drives reveal items of all wrapped primitives with one RAF loop (EXUNU e3/e4/e5). */
export class Revealer {
  private wrapped = new Set<RevealPrimitive>();
  private frame = 0;
  constructor(private clock: Scheduler) {}
  wrap(inner: ISeriesPrimitive<Time>, layer: string) {
    const w = new RevealPrimitive(inner, layer, this.clock);
    this.wrapped.add(w);
    return w;
  }
  reveal(w: RevealPrimitive, dir: RevealDir, dur: number, box: () => Box | null) {
    w.items.push({ start: this.clock.now(), dur: reducedMotion() ? 0 : dur, dir, box });
    if (!this.frame) this.frame = this.clock.raf(this.tick);
  }
  private tick = () => {
    this.frame = 0;
    let busy = false;
    this.wrapped.forEach((w) => {
      if (!w.requestUpdate) { this.wrapped.delete(w); return; }
      if (!w.items.length) return;
      w.requestUpdate();
      if (w.animating()) busy = true;
      else w.items = [];
    });
    if (busy) this.frame = this.clock.raf(this.tick);
  };
  cancel() {
    if (this.frame) this.clock.caf(this.frame);
    this.frame = 0;
    this.wrapped.clear();
  }
}
