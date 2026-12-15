"use client";
// Live trade tracking card, port of EXUNU signal-card.js `ee`/`et` (l.4496-4935).
import { useEffect, useRef, useState } from "react";
import { FLAT, pipResult, progress, ratchet, sameLevel, tradeStage, type PlanState } from "@/lib/smc";

const GREEN = "#03f59f", RED = "#fb2a3a", GOLD = "#fdd543", AMBER = "#f59e0b", ENTRY = "#cfcfd2";
const TONE = { up: GREEN, down: RED, flat: GOLD };

const STAGES: Record<string, { head: string; badge?: string; note?: string }> = {
  pending: { head: "Awaiting entry" },
  running: { head: "Tracking" },
  tp1: { head: "Tracking", badge: "TP1 Reached", note: "Running to TP2" },
  tp2: { head: "Target Complete", badge: "Both targets reached", note: "Trade complete" },
  stopped: { head: "Stopped Out", badge: "Stop loss hit", note: "Trade closed" },
};

/** EXUNU `D`: eased (cubic out) counter towards `target`. */
function useCounter(target: number, ms = 900, from = 0) {
  const [v, setV] = useState(from);
  const cur = useRef(from);
  useEffect(() => {
    const span = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? 0 : ms;
    const t0 = performance.now(), start = cur.current;
    let raf = 0;
    const step = (now: number) => {
      const k = span > 0 ? Math.min(1, Math.max(0, (now - t0) / span)) : 1;
      cur.current = start + (target - start) * (1 - Math.pow(1 - k, 3));
      setV(cur.current);
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target, ms]);
  return v;
}

function useClock(ms: number) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const id = setInterval(() => setNow(Date.now()), ms); return () => clearInterval(id); }, [ms]);
  return now;
}

/** EXUNU `Q`. */
function elapsed(ms: number): string | null {
  if (!Number.isFinite(ms) || ms < 0) return null;
  const m = Math.floor(ms / 60000);
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  return h < 24 ? `${h}h ${String(m % 60).padStart(2, "0")}m` : `${Math.floor(h / 24)}d ${h % 24}h`;
}

const alpha = (hex: string, a: number) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};
const fmt = (p: number, d: number) => p.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const signed = (v: number) => `${Math.abs(v) < FLAT ? "" : v > 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}`;

type Row = { key: string; name: string; price: number; color: string };
/** EXUNU `X`: the rail stops. */
function rows(p: PlanState, merged: boolean, be: boolean): Row[] {
  return [
    ...(be ? [{ key: "be", name: "Breakeven", price: p.entry, color: AMBER }]
      : [{ key: "sl", name: "Stop", price: p.stopLoss, color: RED }, { key: "entry", name: "Entry", price: p.entry, color: "#c2c2c6" }]),
    { key: "tp1", name: merged ? "TP" : "TP1", price: p.takeProfit1, color: GREEN },
    ...(merged ? [] : [{ key: "tp2", name: "TP2", price: p.takeProfit2, color: GREEN }]),
  ];
}

export function TradeTrack({ plan, price, pip, decimals }: { plan: PlanState; price: number | null; pip: number; decimals: number }) {
  const now = useClock(30000);
  const live = price != null && Number.isFinite(price) ? price : NaN;
  // best price reached since the plan was issued (EXUNU `qe` ratchet), adjusted during render
  const [track, setTrack] = useState({ key: plan.issuedAt, best: live });
  const best = track.key === plan.issuedAt ? ratchet(plan.direction, track.best, live) : live;
  if (track.key !== plan.issuedAt || !Object.is(best, track.best)) setTrack({ key: plan.issuedAt, best });
  const r = pipResult(plan, live, pip);
  const pips = r?.pips ?? 0;
  const shown = useCounter(pips);
  const toneColor = TONE[shown > FLAT ? "up" : shown < -FLAT ? "down" : "flat"];
  const be = Math.abs(plan.stopLoss - plan.entry) <= 1e-9 * Math.max(1, Math.abs(plan.entry));
  const merged = sameLevel(plan.takeProfit1, plan.takeProfit2, decimals);
  const pending = plan.state === "pending" && !plan.entryReached;
  const server = plan.state === "tp1" || plan.state === "tp2" || plan.state === "stopped" ? plan.state : null;
  const reached = tradeStage(plan, Number.isFinite(best) ? best : live) ?? "running";
  const R = server ?? (tradeStage(plan, live) === "stopped" ? "stopped" : reached);
  const st = pending ? STAGES.pending : R === "stopped" && be
    ? { head: "Breakeven", badge: "Stopped at entry", note: "Trade closed" }
    : merged && (R === "tp1" || R === "tp2") ? { head: "Target Complete", badge: "Target reached", note: "Trade complete" } : STAGES[R];
  const hitTp = R === "tp1" || R === "tp2";
  const beStop = R === "stopped" && be;
  const H = beStop ? AMBER : R === "stopped" ? RED : hitTp ? GREEN : toneColor;
  const target = R === "running" ? plan.takeProfit1 : R === "tp1" && !merged ? plan.takeProfit2 : null;
  const left = target != null && pip > 0 && Number.isFinite(live)
    ? { pips: Math.max(0, ((target - live) * (plan.direction === "SELL" ? -1 : 1)) / pip), name: R === "running" ? (merged ? "TP" : "TP1") : "TP2" }
    : null;
  const q = rows(plan, merged, be), z = q.length - 1;
  let V = 0;
  for (let e = 0; e < z; e++) {
    const t = progress(q[e].price, q[e + 1].price, live) ?? 1;
    if (t <= 0) break;
    V = e + t;
    if (t < 1) break;
  }
  const B = be ? 0 : 1;
  const W = useCounter(V, 900, B);
  const J = (e: number) => ((e + 0.5) / q.length) * 100;
  const goal = R === "running" ? B + 1 : R === "tp1" && !merged ? B + 2 : null;
  const since = elapsed(now - plan.issuedAt * (plan.issuedAt < 1e12 ? 1000 : 1));
  const filled = (k: string) => k === "be" || (k === "tp1" && reached !== "running") || (k === "tp2" && reached === "tp2") || (k === "sl" && R === "stopped");

  if (!Number.isFinite(live))
    return <div className="smc-track" role="status" aria-busy="true" aria-label="Tracking starts with the first live price">
      <div className="smc-track-head"><span className="smc-track-title"><span className="smc-bone">Tracking</span></span></div>
      <div className="smc-track-note muted">Tracking starts with the first live price</div>
    </div>;

  return (
    <div className="smc-track" data-signal-part="tracking">
      <div className="smc-track-head">
        <span className="smc-track-title">
          <span className="smc-dot">{R === "running" && !pending && <i className="smc-ping" style={{ background: H }} />}<i style={{ background: H }} /></span>
          <span style={{ color: R === "tp2" || R === "stopped" ? H : undefined }}>{st.head}</span>
          {since && <span className="smc-track-open">· Open {since}</span>}
        </span>
        <span className="smc-track-pips" aria-label={`Open result ${signed(pips)} pips`} style={{ color: toneColor, background: alpha(toneColor, 0.12) }}>
          {signed(shown)}<small>pips</small>
        </span>
      </div>
      {st.badge && (
        <div className="smc-track-badge" style={{ background: beStop ? "rgba(245,158,11,0.10)" : R === "stopped" ? alpha(RED, 0.1) : alpha(GREEN, 0.08) }}>
          <b style={{ color: H }}>{st.badge}</b>
          {st.note && <span className="muted">{st.note}</span>}
        </div>
      )}
      <div className="smc-rail">
        <span className="smc-rail-base" style={{ left: `${J(0)}%`, right: `${100 - J(z)}%` }} />
        {goal != null && W >= B && (
          <span className="smc-rail-goal" style={{ left: `${J(W)}%`, width: `${Math.max(0, J(goal) - J(W))}%`, backgroundImage: `linear-gradient(90deg, ${alpha(GREEN, 0.42)}, ${alpha(GREEN, 0.06)})` }} />
        )}
        <span className="smc-rail-fill" style={{ left: `${J(Math.min(B, W))}%`, width: `${Math.abs(J(W) - J(B))}%`, backgroundImage: `linear-gradient(${W >= B ? 90 : 270}deg, ${alpha(H, 0.55)}, ${H})` }} />
        {q.map((e, i) => (
          <span key={e.key} className="smc-rail-stop" style={{ left: `${J(i)}%`, borderColor: e.key === "entry" ? ENTRY : e.color, background: e.key === "entry" ? ENTRY : filled(e.key) ? e.color : "#0b0d0c" }} />
        ))}
        <span className="smc-rail-now" style={{ left: `${J(W)}%` }}>{R === "running" && <i className="smc-ping" />}<i /></span>
      </div>
      <div className="smc-track-rows" style={{ gridTemplateColumns: `repeat(${q.length}, minmax(0, 1fr))` }}>
        {q.map((e) => (
          <div key={e.key}><div style={{ color: e.color }}>{e.name}</div><b>{fmt(e.price, decimals)}</b></div>
        ))}
      </div>
      {left && <div className="smc-track-left"><b>{left.pips.toFixed(1)} pips</b> <span>to {left.name}</span></div>}
    </div>
  );
}
