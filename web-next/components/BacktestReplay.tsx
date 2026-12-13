"use client";

import { useEffect, useMemo, useRef } from "react";
import {
  CandlestickSeries, createChart, createSeriesMarkers, LineStyle,
  type IChartApi, type IPriceLine, type ISeriesApi, type ISeriesMarkersPluginApi,
  type SeriesMarker, type Time, type UTCTimestamp,
} from "lightweight-charts";
import { ChevronLeft, ChevronRight, Pause, Play, SkipBack } from "lucide-react";
import { decisionTimeframeLabel, formatReplayCash, type ReplayEvent, type ReplayFrame, type ReplaySource } from "@/lib/backtest";
import { cssVar } from "@/lib/format";
import { replayMarkerAnchor, replayPositions, replaySpeeds, summarizeReplayCash, summarizeReplayPerformance, useBacktestPlayback, visibleFrames,
  type ReplaySpeed } from "@/lib/backtest-playback";
import { baseOpts, DN, UP } from "./Charts";
import { Ph, Sym } from "./ui";
import { ReplayForecastModel } from "./ReplayForecastModel";

const utc = (ms: number) => new Date(ms).toISOString().slice(0, ms % 1000 ? 23 : 19).replace("T", " ") + " UTC";
const chartTime = (ms: number) => (ms / 1000) as UTCTimestamp;
const human = (s?: string | null) => s?.replaceAll("_", " ") || "—";
const r = (n: number | null) => n == null ? "—" : `${n > 0 ? "+" : ""}${n.toFixed(2)} R`;
type Entry = Extract<ReplayEvent, {kind:"entry"}>;

export function ReplayDecisionReason({action, reason, modelStatus, at}: {
  action: string | null; reason: string | null; modelStatus?: string | null; at?: number;
}) {
  const items = (reason ?? "").split(";").map(item => item.trim()).filter(Boolean);
  const calendar = action === "flat" && items[0] === "historical economic calendar unavailable";
  const label = action === "flat" ? "No trade" : action === "long" ? "Long signal"
    : action === "short" ? "Short signal" : human(modelStatus);
  return <>
    <p>{label}{calendar && <> — <span className="bt-warn">Historical calendar unavailable</span></>}
      {at != null && <> · <span className="muted">{utc(at)}</span></>}</p>
    {calendar ? <details className="muted"><summary>Details</summary>
      <ul className="obs">{items.map((item, index) => <li key={index}>{item}</li>)}</ul>
    </details> : <p className="muted">{reason || "No decision emitted."}</p>}
  </>;
}

function eventState(events: ReplayEvent[]) {
  let decision: Extract<ReplayEvent, {kind:"decision"}> | undefined;
  let execution: Exclude<ReplayEvent, {kind:"decision"}> | undefined;
  let entry: Entry | undefined;
  for (const e of events) {
    if (e.kind === "decision") decision = e;
    else {
      execution = e;
      if (e.kind === "entry") entry = e;
      else if (e.kind === "exit" || (e.kind === "execution_status" && e.ordinal === entry?.ordinal)) entry = undefined;
    }
  }
  return {decision, execution, entry};
}

function ReplayPnl({events, start, cursor, cash}: {events: ReplayEvent[]; start: number; cursor: number; cash: boolean}) {
  const pnl = useMemo(() => {
    if (cash) {
      const value = summarizeReplayCash(events);
      return {...value, net: value.net_cents, drawdown: value.drawdown_cents, indeterminate: 0};
    }
    const value = summarizeReplayPerformance(events);
    return {...value, net: value.net_r, drawdown: value.drawdown_r};
  }, [events, cash]);
  const format = cash ? formatReplayCash : r;
  let low = 0, high = 0;
  for (const [, value] of pnl.curve) {
    low = Math.min(low, value);
    high = Math.max(high, value);
  }
  const x = (t: number) => 8 + (t - start) / Math.max(1, cursor - start) * 484;
  const y = (v: number) => high === low ? 44 : 8 + (high - v) / (high - low) * 72;
  const zero = y(0);
  return <section className="pb bt-replay-pnl" aria-label="P&L at replay time">
    <div className="bt-pnl-heading"><b>P&amp;L at replay time</b><span className="muted">{cash ? "Realized P&L · USD" : "Original strategy · R = risk units"}</span></div>
    <dl className="bt-pnl-stats">
      <div><dt>Net P&amp;L</dt><dd className={pnl.net == null ? "muted" : pnl.net > 0 ? "up" : pnl.net < 0 ? "dn" : ""}>{format(pnl.net)}</dd></div>
      <div><dt>Max drawdown</dt><dd>{format(pnl.drawdown == null ? null : -pnl.drawdown)}</dd></div>
      <div><dt>Closed trades</dt><dd>{pnl.closed}</dd></div>
      <div><dt>Win rate</dt><dd>{pnl.win_rate == null ? "—" : `${(pnl.win_rate * 100).toFixed(0)}%`}</dd></div>
    </dl>
    {pnl.net == null ? <p className="muted">No measured closes yet</p> :
      <svg className="bt-pnl-curve" viewBox="0 0 500 88" preserveAspectRatio="none" role="img" aria-label={`Cumulative net P&L in ${cash ? "USD" : "R"}`}>
        <path d={`M8 ${zero} H492`} fill="none" stroke="var(--muted)" strokeDasharray="4 4" vectorEffect="non-scaling-stroke"/>
        <path d={`M8 ${zero} ${pnl.curve.map(([t, v]) => `H${x(t)} V${y(v)}`).join(" ")} H${x(cursor)}`}
          fill="none" stroke="var(--accent)" strokeWidth="2" vectorEffect="non-scaling-stroke"/>
      </svg>}
    {pnl.indeterminate > 0 && <p className="bt-warn">{pnl.indeterminate} indeterminate {pnl.indeterminate === 1 ? "outcome" : "outcomes"} excluded from P&amp;L.</p>}
  </section>;
}

function ReplayChart({frames, digits, positions}: {frames: ReplayFrame[]; digits: number | null; positions: Entry[]}) {
  const host = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const candles = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const markers = useRef<ISeriesMarkersPluginApi<Time> | null>(null);
  const lines = useRef<IPriceLine[]>([]);
  const drawn = useRef<{length: number; last?: number}>({length: 0});
  const data = useMemo(() => frames.flatMap(({candle}) => candle ? [{
    time: chartTime(candle[0]), open: candle[2], high: candle[3], low: candle[4], close: candle[5],
  }] : []), [frames]);
  const marks = useMemo(() => {
    const visible: SeriesMarker<Time>[] = [];
    const anchors = frames.flatMap(({candle}) => candle ? [{start: candle[0], end: candle[1]}] : []);
    for (const f of frames) {
      for (const e of f.events) {
        if (e.kind !== "entry" && e.kind !== "exit") continue;
        const anchor = replayMarkerAnchor(anchors, e.at_ms, e.position_id != null);
        if (anchor == null) continue;
        if (e.kind === "entry") visible.push({
          time: chartTime(anchor), position: e.action === "long" ? "belowBar" : "aboveBar",
          shape: e.action === "long" ? "arrowUp" : "arrowDown", color: e.action === "long" ? UP : DN,
          text: `${e.action === "long" ? "Long entry" : "Short entry"}${e.position_id == null ? "" : ` #${e.position_id}`}`,
        });
        if (e.kind === "exit") {
          const value = e.pnl_cents ?? e.net_r;
          visible.push({time: chartTime(anchor), position: "aboveBar", shape: "circle",
            color: value == null || value === 0 ? cssVar("--muted") : value > 0 ? UP : DN,
            text: e.position_id == null ? "Exit" : `Exit #${e.position_id} ${formatReplayCash(e.pnl_cents)}`});
        }
      }
    }
    return visible;
  }, [frames]);

  useEffect(() => {
    if (!host.current) return;
    const opts = baseOpts();
    const c = createChart(host.current, {...opts, localization: {
      timeFormatter: (time: Time) => utc(Number(time) * 1000),
    }} as Parameters<typeof createChart>[1]);
    const s = c.addSeries(CandlestickSeries, {upColor: UP, downColor: DN, borderVisible: false,
      wickUpColor: UP, wickDownColor: DN, priceLineColor: cssVar("--accent"), priceLineStyle: LineStyle.Dashed});
    chart.current = c;
    candles.current = s;
    markers.current = createSeriesMarkers(s, []);
    return () => {
      c.remove();
      chart.current = candles.current = markers.current = null;
      drawn.current = {length: 0};
      lines.current = [];
    };
  }, []);

  useEffect(() => {
    const s = candles.current;
    if (!s || digits == null) return;
    s.applyOptions({priceFormat: {type: "price", precision: digits, minMove: 10 ** -digits}});
  }, [digits]);

  useEffect(() => {
    const s = candles.current;
    if (!s || !chart.current) return;
    const old = drawn.current;
    if (old.length > 0 && data.length >= old.length && data[old.length - 1].time === old.last) {
      for (const point of data.slice(old.length)) s.update(point);
    } else {
      s.setData(data);
    }
    if (!old.length && data.length) chart.current.timeScale().fitContent();
    else if (data.length !== old.length) chart.current.timeScale().scrollToRealTime();
    markers.current?.setMarkers(marks);
    drawn.current = {length: data.length, last: data.at(-1)?.time};
  }, [data, marks]);

  useEffect(() => {
    const s = candles.current;
    if (!s) return;
    lines.current.forEach(line => s.removePriceLine(line));
    lines.current = [];
    for (const entry of positions) {
      const suffix = entry.position_id == null ? "" : ` #${entry.position_id}`;
      for (const [price, title, color] of [
        [entry.price, `Entry${suffix}`, cssVar("--accent")], [entry.sl, `SL${suffix}`, DN], [entry.tp, `TP${suffix}`, UP],
      ] as const) {
        if (price != null) lines.current.push(s.createPriceLine({price, title, color, lineStyle: LineStyle.Dashed}));
      }
    }
  }, [positions]);

  return <div className="chart-wrap bt-replay-chart"><div className="chart-host" ref={host}/></div>;
}

export function BacktestReplay({source, symbol, timeframe, recordedModel, cashReplay = false}: {
  source: ReplaySource; symbol: string; timeframe: string | null; recordedModel?: string; cashReplay?: boolean;
}) {
  const p = useBacktestPlayback(source, cashReplay);
  const visible = useMemo(() => visibleFrames(p.frames, p.cursorMs), [p.frames, p.cursorMs]);
  const events = useMemo(() => visible.flatMap(f => f.events), [visible]);
  const {decision, execution, entry} = useMemo(() => eventState(events), [events]);
  const openPositions = useMemo(() => replayPositions(events), [events]);
  const positions = useMemo(() => cashReplay ? openPositions : entry ? [entry] : [], [cashReplay, openPositions, entry]);
  const exits = useMemo(() => {
    if (!cashReplay) return [];
    const visibleExits = events.filter(e => e.kind === "exit");
    const latest = visibleExits.at(-1)?.at_ms;
    return visibleExits.filter(e => e.at_ms === latest);
  }, [cashReplay, events]);
  const lastCandle = visible.findLast(f => f.candle)?.candle;
  const digits = p.page?.digits ?? null;
  const price = (n: number | null | undefined) => n == null ? "—" : digits == null ? n.toPrecision(7) : n.toFixed(digits);
  const index = Math.max(0, visibleFrames(p.timeline, p.cursorMs).length - 1);
  const selectedAt = p.timeline[index]?.at_ms;
  const currentExec = execution?.ordinal === decision?.ordinal || execution?.at_ms === p.cursorMs ? execution : undefined;
  const caption = source.kind === "preview" ? "Price preview only" : p.following && source.active ? "Following run" : p.playing ? "Playing" : "Paused";

  return <section className="pnl" aria-label="Price replay">
    <Ph code="BT">Price replay</Ph>
    <div className="ph chart-head">
      <Sym symbol={symbol} full/>{timeframe && <span>{decisionTimeframeLabel(timeframe)}</span>}<span className="vchip">{caption}</span>
      {p.page && !p.restoring && <span className="muted">{utc(p.cursorMs)}</span>}
      {lastCandle && <span className="muted">O {price(lastCandle[2])} · H {price(lastCandle[3])}
        {" · L "}{price(lastCandle[4])}{" · C "}{price(lastCandle[5])}</span>}
    </div>
    <div className="bt-replay-grid">
      <div>
        {p.error && <p className="empty bt-warn" role="alert">{p.error}</p>}
        {p.loading ? <p className="empty" role="status">Loading frozen history…</p>
          : p.page && !p.page.price_available ? <p className="empty">Price history unavailable</p>
          : p.page && <ReplayChart frames={visible} digits={digits} positions={positions}/>}
      </div>
      <aside className="pb bt-body">
        <b>{cashReplay ? "Positions at replay time" : "Decision at replay time"}</b>
        {p.restoring ? <p className="muted">Restoring the saved replay position…</p>
        : cashReplay ? <>
          {!positions.length && <p className="muted">No open position at this time.</p>}
          {openPositions.map(position => <p key={position.position_id}>
            #{position.position_id} · {position.action === "long" ? "Long" : "Short"} · Entry {price(position.price)} · SL {price(position.sl)} · TP {price(position.tp)}
            {position.initial_sl != null && position.initial_sl !== position.sl && <> · Initial SL {price(position.initial_sl)}</>}
            <br/><span className="muted">{utc(position.at_ms)}</span></p>)}
          {exits.map(e => <p key={e.ordinal}>Exit #{e.position_id} · {human(e.reason)} · {price(e.price)} · <b>{formatReplayCash(e.pnl_cents)}</b>
            <br/><span className="muted">{utc(e.at_ms)}</span></p>)}
        </>
        : !decision ? <p className="muted">{source.kind === "preview" ? "No model calls. Browse historical prices for free."
          : "Waiting for a saved decision at this time."}</p> :
          <ReplayDecisionReason key={decision.ordinal} action={decision.action} reason={decision.reason}
            modelStatus={decision.model_status} at={decision.at_ms}/>}
        {!cashReplay && entry && <p>Simulated position · Entry {price(entry.price)} · SL {price(entry.sl)} · TP {price(entry.tp)}
          <br/><span className="muted">{utc(entry.at_ms)}</span></p>}
        {!cashReplay && currentExec?.kind === "exit" && <p>Simulated exit · {human(currentExec.reason)} · {price(currentExec.price)}
          {" · "}<span className={currentExec.net_r == null || currentExec.net_r === 0 ? "" : currentExec.net_r > 0 ? "up" : "dn"}>
            {r(currentExec.net_r)}</span><br/><span className="muted">{utc(currentExec.at_ms)}</span></p>}
        {currentExec?.kind === "execution_status" && <p className="bt-warn">
          {currentExec.status === "expired" ? "Signal expired" : "Execution data insufficient"} · {human(currentExec.reason)}
        </p>}
        {p.page && p.cursorMs > p.page.end_ms && <p className="muted">Exit history after the decision period.</p>}
      </aside>
    </div>
    <div className="pb toolbar bt-replay-controls">
      <button type="button" className="btn sm" aria-label="Replay start" disabled={!p.page || p.restoring} onClick={() => p.seek(p.page!.start_ms)}><SkipBack size={15}/></button>
      <button type="button" className="btn sm" aria-label="Previous replay step" disabled={index === 0}
        onClick={() => p.step(-1)}><ChevronLeft size={15}/></button>
      <button type="button" className="btn sm" disabled={!p.canPlay}
        onClick={p.togglePlay}>{p.playing ? <><Pause size={15}/>Pause</> : <><Play size={15}/>Play</>}</button>
      <button type="button" className="btn sm" aria-label="Next replay step" disabled={index >= p.timeline.length - 1}
        onClick={() => p.step(1)}><ChevronRight size={15}/></button>
      <label>Speed <select value={p.speed} onChange={e => p.setSpeed(Number(e.target.value) as ReplaySpeed)}>
        {replaySpeeds.map(s => <option value={s} key={s}>{s}×</option>)}</select></label>
      <input aria-label="Replay timeline" aria-valuetext={selectedAt == null ? undefined : utc(selectedAt)} type="range"
        min={0} max={Math.max(1, p.timeline.length - 1)} value={index} disabled={p.timeline.length < 2}
        onChange={e => p.seek(p.timeline[Number(e.target.value)].at_ms)}/>
      {!cashReplay && source.active && !p.restoring && (p.following
        ? <button type="button" className="btn sm" onClick={() => p.seek(p.cursorMs)}>Pause follow</button>
        : <button type="button" className="btn sm" onClick={p.follow}>Follow run</button>)}
    </div>
    {source.kind === "run" && symbol === "EURUSD.pro" && timeframe === "15" &&
      <ReplayForecastModel key={source.id} runId={source.id} ordinal={p.restoring ? undefined : decision?.ordinal} recorded={recordedModel}/>}
    {source.kind === "run" && p.page && !p.restoring && <ReplayPnl events={events} start={p.page.start_ms} cursor={p.cursorMs} cash={cashReplay}/>}
  </section>;
}
