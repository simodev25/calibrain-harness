import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneView, PrimitivePaneViewZOrder } from "lightweight-charts";
import { BasePrimitive, fontFamily, type Series } from "./theme";

/** EXUNU 58760 `Ss`: right gutter kept clear of zone labels. */
export const LEVEL_GUTTER = 96;

export type LevelPill = {
  price: number; name: string; value: string;
  line?: string; accent?: string; text?: string; valueText?: string; fillAlpha?: number;
  dotted?: boolean; reached?: boolean; noRule?: boolean;
};

// "unified" display constants (EXUNU 58760 `a`).
const U = {
  radius: 3, padX: 5, divider: 1.5, minValueW: 44, ink: "#e8e8e8", tracking: "0.2px",
  font: (compact: boolean) => `600 ${compact ? 9.5 : 10.5}px ${fontFamily()}`,
  height: (compact: boolean) => (compact ? 15 : 17),
  tickW: 6, tickGap: 4,
};

function withAlpha(color: string, a: number): string {
  const m = color.match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)/i);
  if (m) return `rgba(${Math.round(+m[1])},${Math.round(+m[2])},${Math.round(+m[3])},${a})`;
  const h = color.replace("#", "");
  const r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
  return Number.isFinite(r) && Number.isFinite(g) && Number.isFinite(b) ? `rgba(${r},${g},${b},${a})` : color;
}

/** EXUNU 58760 `p`: is a hex colour light. */
function isLight(color: string): boolean {
  const h = color.replace("#", "");
  return (0.299 * parseInt(h.slice(0, 2), 16) + 0.587 * parseInt(h.slice(2, 4), 16) + 0.114 * parseInt(h.slice(4, 6), 16)) / 255 > 0.62;
}

function metrics(compact: boolean) {
  const h = compact ? 18 : 22;
  return { pillH: h, tagH: h, minGap: h + 5 };
}

/** Collision-free label rows (EXUNU 58760 `u`). */
function layout(series: Series, levels: LevelPill[], height: number, compact: boolean) {
  const { tagH, minGap } = metrics(compact);
  const rows: { spec: LevelPill; y: number; py: number }[] = [];
  for (const spec of levels) {
    const y = series.priceToCoordinate(spec.price);
    if (y != null) rows.push({ spec, y, py: y });
  }
  if (!rows.length) return rows;
  rows.sort((a, b) => a.y - b.y);
  const min = tagH / 2 + 2, max = height - tagH / 2 - 2;
  for (let i = 1; i < rows.length; i++) if (rows[i].py - rows[i - 1].py < minGap) rows[i].py = rows[i - 1].py + minGap;
  for (let i = rows.length - 1; i >= 0; i--) {
    if (rows[i].py > max) rows[i].py = max;
    if (i > 0 && rows[i].py - rows[i - 1].py < minGap) rows[i - 1].py = rows[i].py - minGap;
  }
  if (rows[0].py < min) rows[0].py = min;
  return rows;
}

function tracked(ctx: CanvasRenderingContext2D, spacing: string, fn: () => void) {
  const prev = ctx.letterSpacing;
  try { ctx.letterSpacing = spacing; } catch {}
  fn();
  try { ctx.letterSpacing = prev ?? "0px"; } catch {}
}

class PaneRenderer {
  constructor(private p: LevelsPrimitive) {}
  draw(target: CanvasRenderingTarget2D) {
    const series = this.p.series;
    if (!series || !this.p.levels.length) return;
    target.useMediaCoordinateSpace((scope) => {
      const ctx = scope.context, width = scope.mediaSize.width, compact = this.p.compact;
      const rows = layout(series, this.p.levels, scope.mediaSize.height, compact);
      if (!rows.length) return;
      ctx.save();
      for (const row of rows) {
        const t = row.spec, accent = t.accent ?? "#ffcc00", y = row.py;
        const ry = Math.round(y) + 0.5;
        const rule = (to: number, alpha = 0.6) => {
          if (t.noRule) return;
          ctx.save();
          ctx.lineWidth = 1;
          ctx.setLineDash(t.dotted ? [1.5, 4] : [6, 5]);
          ctx.lineCap = t.dotted ? "round" : "butt";
          ctx.strokeStyle = withAlpha(accent, alpha);
          ctx.beginPath();
          ctx.moveTo(0, ry);
          ctx.lineTo(Math.max(0, to), ry);
          ctx.stroke();
          ctx.restore();
        };
        const h = U.height(compact);
        ctx.font = U.font(compact);
        let nameW = 0;
        tracked(ctx, U.tracking, () => { nameW = ctx.measureText(t.name).width; });
        const ink = isLight(accent) ? "#0b0b0b" : U.ink;
        const tick = t.reached ? U.tickW + U.tickGap : 0;
        const w = nameW + tick + 2 * U.padX, x = width - U.divider - w;
        rule(x - 6);
        const top = Math.round(y - h / 2), bot = top + h, r = U.radius;
        ctx.fillStyle = accent;
        ctx.beginPath();
        ctx.moveTo(x + r, top);
        ctx.lineTo(x + w, top);
        ctx.lineTo(x + w, bot);
        ctx.lineTo(x + r, bot);
        ctx.arcTo(x, bot, x, bot - r, r);
        ctx.lineTo(x, top + r);
        ctx.arcTo(x, top, x + r, top, r);
        ctx.closePath();
        ctx.fill();
        if (t.reached) {
          const tx = x + U.padX;
          ctx.save();
          ctx.strokeStyle = withAlpha(ink, 0.95);
          ctx.lineWidth = 1.2;
          ctx.lineCap = "round";
          ctx.lineJoin = "round";
          ctx.beginPath();
          ctx.moveTo(tx, y + 0.3);
          ctx.lineTo(tx + 2.1, y + 2.4);
          ctx.lineTo(tx + U.tickW, y - 2.4);
          ctx.stroke();
          ctx.restore();
        }
        ctx.font = U.font(compact);
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillStyle = ink;
        tracked(ctx, U.tracking, () => ctx.fillText(t.name, x + U.padX + tick, y + 0.5));
      }
      ctx.restore();
    });
  }
}

class AxisRenderer {
  constructor(private p: LevelsPrimitive) {}
  draw(target: CanvasRenderingTarget2D) {
    const series = this.p.series;
    if (!series || !this.p.levels.length) return;
    target.useMediaCoordinateSpace((scope) => {
      const ctx = scope.context, width = scope.mediaSize.width, compact = this.p.compact;
      const rows = layout(series, this.p.levels, scope.mediaSize.height, compact);
      if (!rows.length) return;
      ctx.save();
      const pillH = metrics(compact).pillH;
      for (const row of rows) {
        const t = row.spec, accent = t.accent ?? "#ffcc00";
        const ink = isLight(accent) ? "#0b0b0b" : U.ink;
        const h = U.height(compact), top = Math.round(row.py - h / 2), bandH = Math.max(h, pillH);
        ctx.fillStyle = "#080808";
        ctx.fillRect(0, Math.round(row.py - bandH / 2), width, bandH);
        ctx.font = U.font(compact);
        let vw = 0;
        tracked(ctx, U.tracking, () => { vw = ctx.measureText(t.value).width; });
        const w = Math.max(U.minValueW, vw + 2 * U.padX), r = U.radius, bot = top + h;
        ctx.beginPath();
        ctx.moveTo(0, top);
        ctx.lineTo(w - r, top);
        ctx.arcTo(w, top, w, top + r, r);
        ctx.lineTo(w, bot - r);
        ctx.arcTo(w, bot, w - r, bot, r);
        ctx.lineTo(0, bot);
        ctx.closePath();
        ctx.fillStyle = accent;
        ctx.fill();
        ctx.textBaseline = "middle";
        ctx.textAlign = "center";
        ctx.fillStyle = ink;
        tracked(ctx, U.tracking, () => ctx.fillText(t.value, w / 2, row.py + 0.5));
      }
      ctx.restore();
    });
  }
}

class TopView implements IPrimitivePaneView {
  constructor(private r: { draw(t: CanvasRenderingTarget2D): void }) {}
  zOrder(): PrimitivePaneViewZOrder { return "top"; }
  renderer() { return this.r; }
}

/** EXUNU 58760 `Gu` in its "unified" display. */
export class LevelsPrimitive extends BasePrimitive {
  private paneView = new TopView(new PaneRenderer(this));
  private axisView = new TopView(new AxisRenderer(this));
  constructor(public levels: LevelPill[], public compact = false) { super(); }
  paneViews() { return [this.paneView]; }
  priceAxisPaneViews() { return [this.axisView]; }
  autoscaleInfo() {
    if (!this.levels.length) return null;
    let lo = Infinity, hi = -Infinity;
    for (const l of this.levels) if (Number.isFinite(l.price)) { lo = Math.min(lo, l.price); hi = Math.max(hi, l.price); }
    return Number.isFinite(lo) && Number.isFinite(hi) ? { priceRange: { minValue: lo, maxValue: hi } } : null;
  }
}
