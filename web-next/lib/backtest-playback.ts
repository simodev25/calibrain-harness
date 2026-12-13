"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { getReplay, type ReplayEvent, type ReplayFrame, type ReplayPage, type ReplaySource } from "./backtest";
import { createRequestGate } from "./latest-request";

export const replaySpeeds = [1, 2, 5] as const;
export type ReplaySpeed = typeof replaySpeeds[number];
type Preferences = { mode: "manual" | "follow"; cursor: number | null; speed: ReplaySpeed };
type ReplayData = {key: string; page: ReplayPage | null};

function frameEnd(frames: ReplayFrame[], cursor: number) {
  let lo = 0, hi = frames.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if (frames[mid].at_ms <= cursor) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

export const visibleFrames = (frames: ReplayFrame[], cursor: number) => frames.slice(0, frameEnd(frames, cursor));

export function summarizeReplayPerformance(events: readonly ReplayEvent[]) {
  const curve: [number, number][] = [];
  let net = 0, peak = 0, drawdown = 0, wins = 0, indeterminate = 0;
  for (const event of events) {
    if (event.kind === "execution_status" && event.status === "indeterminate") indeterminate++;
    if (event.kind !== "exit") continue;
    if (event.net_r == null || !Number.isFinite(event.net_r)) {
      indeterminate++;
      continue;
    }
    net += event.net_r;
    peak = Math.max(peak, net);
    drawdown = Math.max(drawdown, peak - net);
    if (event.net_r > 0) wins++;
    curve.push([event.at_ms, net]);
  }
  const closed = curve.length;
  return {curve, closed, net_r: closed ? net : null, drawdown_r: closed ? drawdown : null,
    win_rate: closed ? wins / closed : null, indeterminate};
}

export function replayPositions(events: readonly ReplayEvent[]) {
  type OpenPosition = Extract<ReplayEvent, {kind: "entry"}> & {initial_sl?: number | null};
  const open = new Map<number, OpenPosition>();
  for (const event of events) {
    if (event.kind === "entry" && event.position_id != null) open.set(event.position_id, event);
    else if (event.kind === "stop_update") {
      const position = open.get(event.position_id);
      if (position) open.set(event.position_id, {...position, initial_sl: position.initial_sl ?? position.sl, sl: event.sl});
    } else if (event.kind === "exit" && event.position_id != null) open.delete(event.position_id);
  }
  return Array.from(open.values());
}

export function summarizeReplayCash(events: readonly ReplayEvent[]) {
  const curve: [number, number][] = [];
  let net = 0, peak = 0, drawdown = 0, wins = 0;
  for (const event of events) {
    if (event.kind !== "exit" || event.pnl_cents == null) continue;
    net += event.pnl_cents;
    peak = Math.max(peak, net);
    drawdown = Math.max(drawdown, peak - net);
    if (event.pnl_cents > 0) wins++;
    curve.push([event.at_ms, net]);
  }
  const closed = curve.length;
  return {curve, closed, net_cents: closed ? net : null, drawdown_cents: closed ? drawdown : null,
    win_rate: closed ? wins / closed : null};
}

export function stepCursor(frames: ReplayFrame[], cursor: number, direction: -1 | 1) {
  const i = frameEnd(frames, cursor);
  if (direction === 1) return frames[i]?.at_ms ?? cursor;
  const prev = frames[i - 1]?.at_ms;
  return (prev === cursor ? frames[i - 2]?.at_ms : prev) ?? cursor;
}

export function candlePlayTimeline(frames: ReplayFrame[], endAt?: number) {
  const candles = frames.filter(f => f.candle);
  if (endAt != null && (candles.at(-1)?.at_ms ?? -Infinity) < endAt) {
    candles.push({at_ms: endAt, events: []});
  }
  return candles;
}

export function restoreReplay(raw: string | null, follow: boolean): Preferences {
  const fallback: Preferences = {mode: follow ? "follow" : "manual", cursor: null, speed: 1};
  if (!raw) return fallback;
  try {
    const value = JSON.parse(raw);
    if (value?.mode !== "manual" && value?.mode !== "follow") return fallback;
    return {
      mode: value.mode,
      cursor: Number.isSafeInteger(value.cursor) ? value.cursor : null,
      speed: replaySpeeds.includes(value.speed) ? value.speed : 1,
    };
  } catch { return fallback; }
}

export function replayCursor(pref: Pick<Preferences, "mode" | "cursor">, start: number, bound: number) {
  return pref.mode === "follow" ? bound : Math.max(start, Math.min(bound, pref.cursor ?? start));
}

export function replayRestorePending(pref: Pick<Preferences, "mode" | "cursor">,
  page: Pick<ReplayPage, "available_to_ms" | "next_after_ms">) {
  return pref.mode === "manual" && pref.cursor != null && page.next_after_ms != null
    && Math.min(pref.cursor, page.available_to_ms) > page.next_after_ms;
}

export function replayMarkerAnchor(bars: {start: number; end: number}[], at: number, tradeCandle = false) {
  let lo = 0, hi = bars.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if (bars[mid].end <= at) lo = mid + 1;
    else hi = mid;
  }
  if (!tradeCandle) return bars[lo - 1]?.start ?? null;
  const bar = bars[lo];
  return bar && bar.start <= at ? bar.start : null;
}

export function reduceReplayPage(state: ReplayData, key: string, page: ReplayPage): ReplayData {
  if (state.key !== key) return state;
  if (!state.page) return {key, page};
  const prev = state.page.frames;
  const head = page.frames[0]?.at_ms;
  const retained = head == null ? prev : prev.slice(0, frameEnd(prev, head - 1));
  return {key, page: {...page, frames: [...retained, ...page.frames]}};
}

export function useBacktestPlayback(source: ReplaySource, candlePlayback = false) {
  const {kind, id} = source, key = `${kind}:${id}`;
  const [data, setData] = useState<ReplayData>(() => ({key, page: null}));
  const [error, setError] = useState("");
  const storage = `calibrain.replay.${id}`;
  const [pref, setPref] = useState<Preferences>(() => {
    if (kind !== "run") return restoreReplay(null, false);
    if (typeof window !== "undefined") {
      try {
        const saved = restoreReplay(localStorage.getItem(storage), !candlePlayback && !!source.active);
        return candlePlayback && saved.mode === "follow" ? {...saved, mode: "manual", cursor: null} : saved;
      } catch { /* optional persistence */ }
    }
    return restoreReplay(null, !candlePlayback && !!source.active);
  });
  const [playing, setPlaying] = useState(false);
  const last = useRef<{key: string; at: number | null}>({key, at: null});

  useEffect(() => {
    const gate = createRequestGate(), current = gate.start(), controller = new AbortController();
    const previous = last.current.key === key ? last.current.at : null;
    // Re-read the last frame: a decision can share the timestamp of an
    // existing candle when a run processes its first step.
    let after = previous == null ? null : previous - 1;
    async function refresh() {
      try {
        while (current()) {
          const page = await getReplay(kind, id, after, controller.signal);
          if (!current()) return;
          setData(prev => reduceReplayPage(prev.key === key ? prev : {key, page: null}, key, page));
          setError("");
          const at = page.frames.at(-1)?.at_ms;
          if (at != null) last.current = {key, at};
          after = page.next_after_ms ?? page.frames.at(-1)?.at_ms ?? after;
          if (page.next_after_ms == null) break;
        }
      } catch (e) {
        if (current()) setError(e instanceof Error ? e.message.replaceAll("_", " ") : "Replay unavailable");
      }
    }
    void refresh();
    return () => { gate.cancel(); controller.abort(); };
  }, [kind, id, key, source.revision]);

  useEffect(() => {
    if (kind === "run") {
      try { localStorage.setItem(storage, JSON.stringify(pref)); } catch { /* optional persistence */ }
    }
  }, [kind, storage, pref]);

  const page = data.key === key ? data.page : null;
  const restoring = !!page && replayRestorePending(pref, page);
  // Avoid jumping to the server's best bound before those pages arrive.
  const bound = page ? (page.next_after_ms ?? page.available_to_ms) : 0;
  const start = page?.start_ms ?? 0;
  const cursorMs = replayCursor(pref, start, Math.max(start, bound));
  const frames = useMemo(() => restoring ? [] : page?.frames ?? [], [page, restoring]);
  const timeline = useMemo(() => {
    const tail = frames.filter(f => f.at_ms > start);
    return [{at_ms: start, events: []}, ...tail];
  }, [frames, start]);
  const playTimeline = useMemo(() => candlePlayback
    ? candlePlayTimeline(timeline, page && !source.active && page.next_after_ms == null && bound > start ? bound : undefined)
    : timeline, [candlePlayback, timeline, page, source.active, bound, start]);
  const hasNext = stepCursor(playTimeline, cursorMs, 1) !== cursorMs;
  const canRestart = candlePlayback && !source.active && page?.next_after_ms == null && !!playTimeline.length;
  const canPlay = !restoring && (playing || hasNext || canRestart);
  useEffect(() => {
    if (!playing) return;
    const timer = window.setTimeout(() => {
      const next = stepCursor(playTimeline, cursorMs, 1);
      if (next === cursorMs) {
        if (!source.active && page?.next_after_ms == null) setPlaying(false);
      } else {
        setPref(p => ({...p, mode: "manual", cursor: next}));
      }
    }, 850 / pref.speed);
    return () => window.clearTimeout(timer);
  }, [playing, cursorMs, playTimeline, pref.speed, source.active, page?.next_after_ms]);

  function seek(cursor: number) {
    setPlaying(false);
    setPref(p => ({...p, mode: "manual", cursor: replayCursor({mode: "manual", cursor}, start, Math.max(start, bound))}));
  }
  function togglePlay() {
    if (playing) return setPlaying(false);
    if (!canPlay) return;
    setPref(p => ({...p, mode: "manual", cursor: hasNext ? cursorMs : start}));
    setPlaying(true);
  }
  return {page, frames, timeline, cursorMs, loading: !error && (!page || restoring), restoring, error, playing, canPlay, speed: pref.speed,
    following: pref.mode === "follow", seek, togglePlay,
    step: (direction: -1 | 1) => seek(stepCursor(timeline, cursorMs, direction)),
    follow: () => { setPlaying(false); setPref(p => ({...p, mode: "follow", cursor: null})); },
    setSpeed: (speed: ReplaySpeed) => { if (replaySpeeds.includes(speed)) setPref(p => ({...p, speed})); },
  };
}
