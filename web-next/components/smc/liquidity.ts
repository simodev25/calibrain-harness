import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneView, PrimitivePaneViewZOrder } from "lightweight-charts";
import { BASE_FONT, BasePrimitive, THEME, barsOf, font, fontFamily, widthScale } from "./theme";

export type LiquiditySpec = {
  price: number; side: "buy" | "sell" | string; label?: string; time: number;
  state?: string; external?: boolean; merged?: boolean;
  chartMinutes?: number; levelMinutes?: number;
};

type Bar = { time: unknown; high?: number; low?: number };
const BUY_RGB = "255,204,0";
const SELL_RGB = "176,180,188";
const col = (rgb: string, a: number) => `rgba(${rgb},${a})`;
const BLOCK_PX = Math.round(1.32 * BASE_FONT) / 2;

/** Snap an HTF level to the chart-TF extreme of the first bars it covers (EXUNU 62347 `r`). */
function snapPrice(bars: Bar[], price: number, side: string, time: number, chartMin?: number, levelMin?: number) {
  if (!chartMin || !levelMin || levelMin <= chartMin) return price;
  const span = Math.ceil(levelMin / chartMin), buy = side === "buy";
  let best: number | null = null, range = 0, n = 0;
  for (const b of bars) {
    if (Number(b.time) < time) continue;
    if (n >= span) break;
    n++;
    if (b.high != null && b.low != null) range += b.high - b.low;
    const v = buy ? b.high : b.low;
    if (v != null && (best == null || (buy ? v > best : v < best))) best = v;
  }
  return best == null || n === 0 ? price : Math.abs(best - price) <= (range / n) * 0.75 ? best : price;
}

/** EXUNU 62347 `A6`: is a y coordinate already occupied by a trade level. */
export const blockedAt = (y: number, ys: number[]) => ys.some((b) => Number.isFinite(b) && Math.abs(b - y) <= BLOCK_PX);

class LiquidityRenderer {
  constructor(private p: LiquidityPrimitive) {}
  draw(target: CanvasRenderingTarget2D) {
    const series = this.p.series, chart = this.p.chart;
    if (!series || !chart || !this.p.levels.length) return;
    const ts = chart.timeScale(), bars = barsOf(series) as Bar[];
    target.useMediaCoordinateSpace((scope) => {
      const ctx = scope.context, width = scope.mediaSize.width, height = scope.mediaSize.height;
      const k = widthScale(width);
      const blocked = this.p.blocked.map((b) => series.priceToCoordinate(b))
        .filter((y): y is NonNullable<typeof y> => y != null && Number.isFinite(y)) as number[];
      for (const lv of this.p.levels) {
        if (!lv.time) continue;
        const price = snapPrice(bars, lv.price, lv.side, lv.time, lv.chartMinutes, lv.levelMinutes);
        const y = series.priceToCoordinate(price);
        if (y == null || !Number.isFinite(y)) continue;
        const x = ts.timeToCoordinate(lv.time as never);
        if (x == null || !Number.isFinite(x)) continue;
        const buy = lv.side === "buy";
        let sweptX: number | null = null, swept = false;
        for (const b of bars) {
          if (Number(b.time) > lv.time && (buy ? b.high != null && b.high > price : b.low != null && b.low < price)) {
            swept = true;
            const bx = ts.timeToCoordinate(b.time as never);
            if (bx != null && Number.isFinite(bx)) sweptX = bx;
            break;
          }
        }
        const xStart = Math.max(0, x);
        const xEnd = swept ? (sweptX != null ? Math.min(sweptX, width - 6) : -Infinity) : width - 6;
        const visible = xEnd > xStart + 0.5;
        const hidden = blockedAt(y, blocked);
        if (y < 0 || y > height) continue;
        const onScreen = x >= 0 && x <= width;
        const yy = Math.round(y) + 0.5;
        const isSwept = lv.state === "swept", ext = lv.external === true;
        const rgb = buy ? BUY_RGB : SELL_RGB, gap = 2 * k;
        const alpha = isSwept ? (buy ? 0.3 : 0.28) : ext ? (buy ? 0.6 : 0.56) : buy ? 0.42 : 0.4;
        if (!hidden && !lv.merged && visible) {
          ctx.save();
          ctx.lineWidth = ext && !isSwept ? 0.9 : 0.7;
          ctx.setLineDash(isSwept ? [2, 4] : [3, 4]);
          ctx.strokeStyle = col(rgb, alpha);
          ctx.beginPath();
          ctx.moveTo(xStart, yy);
          ctx.lineTo(xEnd, yy);
          ctx.stroke();
          ctx.restore();
        }
        const triW = (ext ? 9 : 8) * k, triH = (ext ? 5.5 : 5) * k, triLine = (ext ? 2 : 1.7) * k;
        if (!onScreen) continue;
        if (lv.label && !lv.merged) {
          const fs = BASE_FONT * k;
          ctx.save();
          ctx.font = font(1, 700, width);
          const w = ctx.measureText(lv.label).width;
          const ty = buy ? yy - gap - triH - 3 * k : yy + gap + triH + 3 * k;
          ctx.textAlign = "center";
          ctx.textBaseline = buy ? "bottom" : "top";
          ctx.fillStyle = THEME.sweptTagBg;
          ctx.fillRect(x - w / 2 - 3 * k, buy ? ty - 1.06 * fs : ty - 0.26 * fs, w + 6 * k, 1.32 * fs);
          ctx.fillStyle = col(rgb, isSwept ? 0.6 : 1);
          ctx.fillText(lv.label, x, ty);
          ctx.restore();
        }
        const tipY = buy ? yy - gap : yy + gap;
        const baseY = buy ? tipY - triH : tipY + triH;
        ctx.save();
        ctx.globalAlpha = isSwept ? 0.5 : 1;
        ctx.beginPath();
        ctx.moveTo(x, tipY);
        ctx.lineTo(x + triW / 2, baseY);
        ctx.lineTo(x - triW / 2, baseY);
        ctx.closePath();
        ctx.fillStyle = col(rgb, 1);
        ctx.strokeStyle = col(rgb, 1);
        ctx.lineJoin = "round";
        ctx.lineCap = "round";
        ctx.lineWidth = triLine;
        ctx.stroke();
        ctx.fill();
        ctx.restore();
      }
    });
  }
}

class AxisRenderer {
  constructor(private p: LiquidityPrimitive) {}
  draw(target: CanvasRenderingTarget2D) {
    const series = this.p.series;
    if (!series || !this.p.levels.length) return;
    target.useMediaCoordinateSpace((scope) => {
      const ctx = scope.context, width = scope.mediaSize.width, height = scope.mediaSize.height;
      const fmt = series.priceFormatter(), bars = barsOf(series) as Bar[];
      ctx.save();
      ctx.font = `600 8px ${fontFamily()}`;
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      for (const lv of this.p.levels) {
        const price = snapPrice(bars, lv.price, lv.side, lv.time, lv.chartMinutes, lv.levelMinutes);
        const y = series.priceToCoordinate(price);
        if (y == null || !Number.isFinite(y) || y < 5 || y > height - 5) continue;
        if (this.p.blocked.some((b) => {
          const by = series.priceToCoordinate(b);
          return by != null && Number.isFinite(by) && Math.abs(by - y) < 11;
        })) continue;
        const rgb = lv.side === "buy" ? BUY_RGB : SELL_RGB;
        const text = fmt.format(price), w = ctx.measureText(text).width;
        ctx.fillStyle = "#0b0b0c";
        ctx.fillRect(0, Math.round(y - 5.5), Math.min(width, w + 6), 11);
        ctx.fillStyle = col(rgb, lv.state === "swept" ? 0.6 : 1);
        ctx.fillText(text, 3, y + 0.5);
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

/** EXUNU 62347 `Pw`: liquidity pools (BSL/SSL) with sweep cut-off and axis tags. */
export class LiquidityPrimitive extends BasePrimitive {
  private view = new TopView(new LiquidityRenderer(this));
  private axisView = new TopView(new AxisRenderer(this));
  constructor(public levels: LiquiditySpec[], public blocked: number[] = []) { super(); }
  paneViews() { return [this.view]; }
  priceAxisPaneViews() { return [this.axisView]; }
}
