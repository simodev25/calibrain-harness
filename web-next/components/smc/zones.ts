import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneView, PrimitivePaneViewZOrder } from "lightweight-charts";
import type { Zone } from "@/lib/smc";
import { BASE_FONT, BasePrimitive, barsOf, fontFamily, hexRgb, rgbOf, timeToX, transparent, widthScale } from "./theme";
import { LEVEL_GUTTER } from "./levels";

// EXUNU 7759 default zone colours (`ny`) and right padding in bars (`yb`).
const OB_RGB = hexRgb("#ffcc00");
const FVG_RGB = hexRgb("#38bdf8");
const RIGHT_PAD_BARS = 3;

export type ZoneSpec = {
  top: number; bottom: number; time: number;
  fill: string; border: string; label?: string; labelColor: string;
  edge: "top" | "bottom";
};

/** EXUNU `eI`. */
export const zoneRgb = (z: Zone) => (z.type === "fvg" ? FVG_RGB : z.type === "zone" ? "148,163,184" : OB_RGB);

/** EXUNU `eF` with the default (edge-line) zone style. */
export function zoneSpec(z: Zone, faded: boolean, decimals = 2): ZoneSpec {
  const c = zoneRgb(z);
  const edge = z.bias === "bull" ? "top" : "bottom";
  const kind = z.type === "fvg" ? "FVG" : z.type === "ob" ? "OB" : "Zone";
  const label = `${z.label || kind} ${z.bottom.toFixed(decimals)}–${z.top.toFixed(decimals)}`;
  return faded
    ? { top: z.top, bottom: z.bottom, time: z.time ?? 0, fill: `rgba(${c},0)`, border: `rgba(${c},0.42)`,
        label, labelColor: `rgba(${c},0.5)`, edge }
    : { top: z.top, bottom: z.bottom, time: z.time ?? 0, fill: `rgba(${c},0.30)`, border: `rgba(${c},0.95)`,
        label: z.primary ? `ENTRY \u00b7 ${label}` : label,
        labelColor: `rgba(${c},0.95)`, edge };
}

class ZonesRenderer {
  constructor(private p: ZonesPrimitive) {}
  draw(target: CanvasRenderingTarget2D) {
    const series = this.p.series, chart = this.p.chart;
    if (!series || !chart) return;
    target.useBitmapCoordinateSpace((scope) => {
      const ctx = scope.context, hr = scope.horizontalPixelRatio, vr = scope.verticalPixelRatio;
      const bw = scope.bitmapSize.width, mw = bw / hr;
      const fontPx = BASE_FONT * widthScale(mw);
      const bars = barsOf(series);
      const last = bars.length ? bars[bars.length - 1] : null;
      const lastX = last ? timeToX(chart, series, Number(last.time)) : null;
      const spacing = chart.timeScale().options().barSpacing ?? 6;
      const right = lastX == null ? bw : Math.min(bw, (lastX + RIGHT_PAD_BARS * spacing) * hr);
      for (const z of this.p.zones) {
        const yTop = series.priceToCoordinate(z.top), yBot = series.priceToCoordinate(z.bottom);
        if (yTop == null || yBot == null) continue;
        const x = timeToX(chart, series, Number(z.time));
        if (x == null) continue;
        const px = x * hr, clipped = px < 0;
        const fadeW = clipped ? Math.max(1, Math.min(34 * hr, right / 3)) : 0;
        const left = clipped ? fadeW : px;
        const top = Math.min(yTop, yBot) * vr, height = Math.abs(yBot - yTop) * vr;
        if (right - left <= 0 || height <= 0) continue;
        const fadeIn = (color: string) => {
          const g = ctx.createLinearGradient(0, top, fadeW, top);
          g.addColorStop(0, transparent(color));
          g.addColorStop(1, color);
          return g;
        };
        const y = (z.edge === "top" ? Math.min(yTop, yBot) : Math.max(yTop, yBot)) * vr;
        const gap = 6 * hr, labelPx = fontPx * vr;
        let end = right, labelW = 0;
        if (z.label) {
          ctx.font = `700 ${labelPx}px ${fontFamily()}`;
          labelW = ctx.measureText(z.label).width;
          end = Math.min(right, bw - LEVEL_GUTTER * hr - labelW - gap) - gap;
        }
        if (end > left) {
          const thick = 2.6 * vr, thin = 0.6 * vr;
          const g = ctx.createLinearGradient(left, y, end, y);
          g.addColorStop(0, z.border);
          g.addColorStop(1, `rgba(${rgbOf(z.border)},0.38)`);
          ctx.save();
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.moveTo(left, y - thick / 2);
          ctx.lineTo(end, y - thin / 2);
          ctx.lineTo(end, y + thin / 2);
          ctx.lineTo(left, y + thick / 2);
          ctx.closePath();
          ctx.fill();
          if (clipped) {
            ctx.fillStyle = fadeIn(z.border);
            ctx.fillRect(0, y - thick / 2, fadeW, thick);
          }
          ctx.restore();
        }
        if (z.label) {
          ctx.font = `700 ${labelPx}px ${fontFamily()}`;
          ctx.textAlign = "left";
          ctx.textBaseline = "bottom";
          ctx.fillStyle = z.labelColor;
          ctx.fillText(z.label, Math.max(left, end) + gap, y - 3 * vr);
          ctx.textBaseline = "alphabetic";
        }
      }
    });
  }
}

class ZonesView implements IPrimitivePaneView {
  private r: ZonesRenderer;
  constructor(p: ZonesPrimitive) { this.r = new ZonesRenderer(p); }
  zOrder(): PrimitivePaneViewZOrder { return "bottom"; }
  renderer() { return this.r; }
}

/** EXUNU class `v`. */
export class ZonesPrimitive extends BasePrimitive {
  private view = new ZonesView(this);
  constructor(public zones: ZoneSpec[]) { super(); }
  paneViews() { return [this.view]; }
}
