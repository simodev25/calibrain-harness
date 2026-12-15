import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneView, PrimitivePaneViewZOrder } from "lightweight-charts";
import { BasePrimitive, timeToX } from "./theme";

export type RangeSpec = {
  high: number; low: number; equilibrium: number;
  from?: number; highFrom?: number; lowFrom?: number;
  ote?: { high: number; low: number } | null;
};

const SLATE = "148,163,184";
const GOLD = "234,179,8";
const tint = (rgb: string, a: number) => `rgba(${rgb},${Math.round(0.7 * a * 1e3) / 1e3})`;

class RangeRenderer {
  constructor(private p: RangePrimitive) {}
  draw(target: CanvasRenderingTarget2D) {
    const series = this.p.series, spec = this.p.spec;
    if (!series || !spec || !(spec.high > spec.low)) return;
    const chart = this.p.chart;
    target.useMediaCoordinateSpace((scope) => {
      const ctx = scope.context, { width, height } = scope.mediaSize;
      const fromX = spec.from != null && chart ? timeToX(chart, series, spec.from) : null;
      const hasFrom = fromX != null && Number.isFinite(fromX);
      const left = hasFrom ? Math.max(0, Math.min(fromX!, width - 2)) : 0;
      const clipped = hasFrom && fromX! < 0;
      const fadeW = clipped ? Math.min(34, width / 3) : 0;
      const paint = (rgb: string, a: number) => {
        if (!clipped) return tint(rgb, a);
        const g = ctx.createLinearGradient(0, 0, fadeW, 0);
        g.addColorStop(0, tint(rgb, 0));
        g.addColorStop(1, tint(rgb, a));
        return g;
      };
      const yHigh = series.priceToCoordinate(spec.high), yLow = series.priceToCoordinate(spec.low);
      const yEq = series.priceToCoordinate(spec.equilibrium);
      if (yHigh == null || yLow == null || yEq == null || !Number.isFinite(yHigh) || !Number.isFinite(yLow)
        || !Number.isFinite(yEq) || yLow < 0 || yHigh > height) return;
      ctx.save();
      const hy = Math.round(yHigh) + 0.5, ly = Math.round(yLow) + 0.5;
      const hx0 = spec.highFrom != null && chart ? timeToX(chart, series, spec.highFrom) : null;
      const lx0 = spec.lowFrom != null && chart ? timeToX(chart, series, spec.lowFrom) : null;
      const hx = hx0 != null && Number.isFinite(hx0) ? hx0 : left;
      const lx = lx0 != null && Number.isFinite(lx0) ? lx0 : left;
      const edgeX = (y: number) => (yLow === yHigh ? hx : hx + ((y - yHigh) * (lx - hx)) / (yLow - yHigh));
      ctx.beginPath();
      ctx.moveTo(hx, hy);
      ctx.lineTo(width, hy);
      ctx.lineTo(width, ly);
      ctx.lineTo(lx, ly);
      ctx.closePath();
      ctx.fillStyle = paint(SLATE, 0.06);
      ctx.fill();
      if (spec.ote) {
        const a = series.priceToCoordinate(spec.ote.high), b = series.priceToCoordinate(spec.ote.low);
        if (a != null && b != null && Number.isFinite(a) && Number.isFinite(b)) {
          const t = Math.round(Math.min(a, b)) + 0.5, u = Math.round(Math.max(a, b)) + 0.5;
          ctx.beginPath();
          ctx.moveTo(edgeX(t), t);
          ctx.lineTo(width, t);
          ctx.lineTo(width, u);
          ctx.lineTo(edgeX(u), u);
          ctx.closePath();
          ctx.fillStyle = paint(GOLD, 0.1);
          ctx.fill();
          ctx.strokeStyle = paint(GOLD, 0.35);
          ctx.lineWidth = 1;
          ctx.setLineDash([3, 3]);
          ctx.beginPath();
          ctx.moveTo(edgeX(t), t);
          ctx.lineTo(width, t);
          ctx.moveTo(edgeX(u), u);
          ctx.lineTo(width, u);
          ctx.stroke();
          ctx.setLineDash([]);
        }
      }
      ctx.lineWidth = 1;
      ctx.setLineDash([]);
      ctx.strokeStyle = paint(SLATE, 0.42);
      ctx.beginPath();
      ctx.moveTo(hx, hy);
      ctx.lineTo(width, hy);
      ctx.moveTo(lx, ly);
      ctx.lineTo(width, ly);
      ctx.stroke();
      ctx.strokeStyle = tint(SLATE, 0.5);
      ctx.beginPath();
      ctx.moveTo(hx, hy);
      ctx.lineTo(lx, ly);
      ctx.stroke();
      const ey = Math.round(yEq) + 0.5;
      ctx.strokeStyle = paint(SLATE, 0.6);
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(edgeX(ey), ey);
      ctx.lineTo(width, ey);
      ctx.stroke();
      ctx.setLineDash([]);
      const anchor = (time: number | undefined, y: number, up: boolean) => {
        if (time == null || !chart) return;
        const x = timeToX(chart, series, time);
        if (x == null || !Number.isFinite(x) || x < left - 1 || x > width) return;
        const s = Math.round(y) + 0.5, a = up ? s - 1.5 : s + 1.5, b = up ? a - 7 : a + 7;
        ctx.beginPath();
        ctx.moveTo(x, a);
        ctx.lineTo(x - 4.5, b);
        ctx.lineTo(x + 4.5, b);
        ctx.closePath();
        ctx.fillStyle = tint(SLATE, 1);
        ctx.fill();
      };
      anchor(spec.highFrom, yHigh, true);
      anchor(spec.lowFrom, yLow, false);
      ctx.restore();
    });
  }
}

class RangeView implements IPrimitivePaneView {
  private r: RangeRenderer;
  constructor(p: RangePrimitive) { this.r = new RangeRenderer(p); }
  zOrder(): PrimitivePaneViewZOrder { return "bottom"; }
  renderer() { return this.r; }
}

/** EXUNU class `D`: dealing range, equilibrium and OTE band. */
export class RangePrimitive extends BasePrimitive {
  private views = [new RangeView(this)];
  constructor(public spec: RangeSpec) { super(); }
  paneViews() { return this.views; }
}
