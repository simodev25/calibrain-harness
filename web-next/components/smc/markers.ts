import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneView, PrimitivePaneViewZOrder } from "lightweight-charts";
import type { Marker } from "@/lib/smc";
import { BasePrimitive, barsOf, font, timeToX } from "./theme";

export type MarkerSpec = {
  time: number; price: number; kind: string; bias?: string; label?: string; fromTime?: number;
};

/** EXUNU marker mapping: CHoCH draws as MSS, BOS lines carry no label. */
export const markerSpec = (m: Marker): MarkerSpec => ({
  time: m.time, price: m.price, kind: m.kind === "choch" ? "mss" : m.kind, bias: m.bias,
  label: m.kind === "bos" ? undefined : m.label, fromTime: m.fromTime ?? undefined,
});

/** A BOS/MSS marker with a distinct origin draws as a span (ltr reveal); others as a dot (ttb). */
export const isSpan = (m: Marker) => (m.kind === "bos" || m.kind === "mss") && m.fromTime != null && m.fromTime !== m.time;

class MarkersRenderer {
  constructor(private p: MarkersPrimitive) {}
  draw(target: CanvasRenderingTarget2D) {
    const series = this.p.series, chart = this.p.chart;
    if (!series || !chart || !barsOf(series).length) return;
    target.useBitmapCoordinateSpace((scope) => {
      const ctx = scope.context, hr = scope.horizontalPixelRatio, vr = scope.verticalPixelRatio;
      const px = Math.max(hr, vr), mw = scope.bitmapSize.width / hr;
      for (const m of this.p.markers) {
        if ((m.kind !== "mss" && m.kind !== "bos") || m.fromTime == null) continue;
        const x0 = timeToX(chart, series, Number(m.fromTime)), x1 = timeToX(chart, series, Number(m.time));
        const y = series.priceToCoordinate(m.price);
        if (x0 == null || x1 == null || y == null || !Number.isFinite(x0) || !Number.isFinite(x1)
          || !Number.isFinite(y) || !(x1 > x0)) continue;
        const rgb = m.bias === "bear" ? "148,163,184" : "255,204,0";
        const mss = m.kind === "mss";
        const yy = Math.round(y * vr) + 0.5;
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(x0 * hr, yy);
        ctx.lineTo(x1 * hr, yy);
        ctx.lineWidth = px;
        ctx.setLineDash([3 * px, 3 * px]);
        ctx.strokeStyle = `rgba(${rgb},${mss ? 0.9 : 0.62})`;
        ctx.stroke();
        ctx.setLineDash([]);
        if (m.label) {
          ctx.font = font(px, 700, mw);
          ctx.textAlign = "center";
          ctx.textBaseline = "bottom";
          ctx.fillStyle = `rgba(${rgb},0.95)`;
          ctx.fillText(m.label, ((x0 + x1) / 2) * hr, yy - 3 * px);
        }
        ctx.restore();
      }
    });
  }
}

class MarkersView implements IPrimitivePaneView {
  private r: MarkersRenderer;
  constructor(p: MarkersPrimitive) { this.r = new MarkersRenderer(p); }
  zOrder(): PrimitivePaneViewZOrder { return "top"; }
  renderer() { return this.r; }
}

/** EXUNU class `A`: BOS / MSS structure lines. */
export class MarkersPrimitive extends BasePrimitive {
  private view = new MarkersView(this);
  constructor(public markers: MarkerSpec[]) { super(); }
  paneViews() { return [this.view]; }
}
