"use client";
// Live trade tracking card, port of EXUNU signal-card.js `ee`/`et` (l.4496-4935).
import { useEffect, useRef, useState } from "react";
import { FLAT, pipResult, progress, sameLevel, type PlanState, type SmcExecution } from "@/lib/smc";

const GREEN = "#03f59f", RED = "#fb2a3a", GOLD = "#fdd543", AMBER = "#f59e0b", ENTRY = "#cfcfd2";
const TONE = { up: GREEN, down: RED, flat: GOLD };

const STAGES: Record<string, { head: string; badge?: string; note?: string }> = {
  pending: { head: "Awaiting entry" },
  running: { head: "Entry level reached" },
  tp1: { head: "Plan tracking", badge: "TP1 Reached", note: "Tracking TP2" },
  tp2: { head: "Target Complete", badge: "Both targets reached", note: "Plan complete" },
  stopped: { head: "Stop level reached", badge: "Stop loss hit", note: "Plan complete" },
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

function BrokerStatus({ execution }: { execution?: SmcExecution | null }) {
  const ticket = execution?.ticket;
  const hasTicket = typeof ticket === "number" && Number.isSafeInteger(ticket) && ticket > 0;
  let label: string;
  switch (execution?.status) {
    case "not_submitted": label = "No MT5 order sent"; break;
    case "filled": label = hasTicket ? "MT5 position open" : "MT5 execution unconfirmed"; break;
    case "submitted": label = "MT5 order submitted"; break;
    case "reserved": label = "Awaiting MT5 acknowledgement"; break;
    case "uncertain": label = "MT5 execution unconfirmed"; break;
    case "cancelled": label = "MT5 order cancelled"; break;
    case "expired": label = "MT5 order expired"; break;
    case "closed": label = "MT5 position closed"; break;
    default: label = "No MT5 order recorded";
  }
  return <div className="smc-track-note" role="status">
    <b>{label}{hasTicket ? ` · #${ticket}` : ""}</b>
    {execution?.reason && <span className="muted"> — {execution.reason}</span>}
  </div>;
}

export function ProjectedEntry({ execution }: { execution: SmcExecution }) {
  return <div className="smc-track" data-signal-part="projected-order">
    <div className="smc-track-title">Awaiting retrace</div>
    <BrokerStatus execution={execution} />
  </div>;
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

export function TradeTrack({ plan, price, pip, decimals, execution }: {
  plan: PlanState; price: number | null; pip: number; decimals: number; execution?: SmcExecution | null;
}) {
  const closed = plan.state === "tp2" || plan.state === "stopped";
  const pending = plan.state === "pending";
  const live = (closed ? plan.hitPrice : price) ?? NaN;
  const delta = pipResult(plan, live, pip)?.pips ?? 0;
  const pips = closed ? plan.pips : pending ? Math.abs(delta) : delta;
  const counter = useCounter(pips);
  const shown = closed ? pips : counter;
  const toneColor = TONE[shown > FLAT ? "up" : shown < -FLAT ? "down" : "flat"];
  const be = Math.abs(plan.stopLoss - plan.entry) <= 1e-9 * Math.max(1, Math.abs(plan.entry));
  const merged = sameLevel(plan.takeProfit1, plan.takeProfit2, decimals);
  // Only the server observes entry, target and stop transitions. Ticks move the rail.
  const R = plan.state === "cancelled" || plan.state === "withdrawn" ? "pending" : plan.state;
  const st = pending ? STAGES.pending : R === "stopped" && be
    ? { head: "Breakeven", badge: "Stopped at entry", note: "Plan complete" }
    : merged && (R === "tp1" || R === "tp2") ? { head: "Target Complete", badge: "Target reached", note: "Plan complete" } : STAGES[R];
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
  const progressCounter = useCounter(V, 900, B);
  const W = closed ? V : progressCounter;
  const J = (e: number) => ((e + 0.5) / q.length) * 100;
  const goal = R === "running" ? B + 1 : R === "tp1" && !merged ? B + 2 : null;
  const filled = (k: string) => k === "be" || (k === "tp1" && (hitTp || plan.partialThenStopped)) || (k === "tp2" && R === "tp2") || (k === "sl" && R === "stopped");

  if (plan.state === "withdrawn" || plan.state === "cancelled") return execution ? (
    <div className="smc-track">
      <div className="smc-track-title">{plan.state === "withdrawn" ? "Plan withdrawn" : "Plan cancelled"}</div>
      <BrokerStatus execution={execution} />
    </div>
  ) : null;
  if (!Number.isFinite(live))
    return <div className="smc-track">
      <div className="smc-track-title">{st.head}</div>
      <BrokerStatus execution={execution} />
      <div className="smc-track-note muted">Waiting for a fresh quote to update the plan.</div>
    </div>;

  return (
    <div className="smc-track" data-signal-part="tracking">
      <div className="smc-track-head">
        <span className="smc-track-title">
          <span className="smc-dot">{R === "running" && !pending && <i className="smc-ping" style={{ background: H }} />}<i style={{ background: H }} /></span>
          <span style={{ color: R === "tp2" || R === "stopped" ? H : undefined }}>{st.head}</span>
        </span>
        <span className="smc-track-pips" aria-label={pending ? `${pips.toFixed(1)} pips to entry` : `${closed ? "Closed" : "Current"} plan result ${signed(pips)} pips`}
          style={{ color: pending ? GOLD : toneColor, background: alpha(pending ? GOLD : toneColor, 0.12) }}>
          {pending ? Math.abs(shown).toFixed(1) : signed(shown)}<small>{pending ? "pips to entry" : "plan pips"}</small>
        </span>
      </div>
      <BrokerStatus execution={execution} />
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
