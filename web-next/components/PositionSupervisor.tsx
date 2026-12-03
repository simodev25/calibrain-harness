"use client";

import { useEffect, useRef, useState } from "react";
import { createRequestGate } from "@/lib/latest-request";
import { getState, useStore } from "@/lib/store";
import {
  fetchSupervisorHistory, fetchSupervisorStatus, saveSupervisorSettings,
  type SupervisorAnalysis, type SupervisorHistory, type SupervisorPosition,
  type SupervisorSettingsData, type SupervisorStatus,
} from "@/lib/position-supervisor";

const labels = { hold: "Keep position", adjust: "Adjust SL/TP", close: "Recommend full close", abstain: "Abstained" };
const fmt = (n: number | null | undefined) => n == null || !Number.isFinite(n) ? "—" : String(n);

export function SupervisorSettings({ status, draft, busy, onChange, onSave }: {
  status: SupervisorStatus; draft: SupervisorSettingsData; busy: boolean;
  onChange: (value: SupervisorSettingsData) => void; onSave: () => void;
}) {
  const canEnable = status.configured && status.models.some(m => m.id === draft.model_id);
  const dirty = draft.enabled !== status.enabled || draft.model_id !== status.model_id;
  return <>
    <p className="muted">Observation — not executed. Analysis may incur OpenRouter charges.</p>
    <form className="toolbar" onSubmit={event => { event.preventDefault(); onSave(); }}>
      <label>Supervisor model{" "}
        <select value={draft.model_id ?? ""} disabled={busy || !status.models.length}
          onChange={e => onChange({ ...draft, model_id: e.target.value || null, enabled: !!e.target.value && draft.enabled })}>
          <option value="">Select a model</option>
          {status.models.map(m => <option key={m.id} value={m.id}>{m.label}</option>)}
        </select>
      </label>
      <label><input type="checkbox" checked={draft.enabled} disabled={busy || (!canEnable && !draft.enabled)}
        onChange={e => onChange({ ...draft, enabled: e.target.checked })} /> Enable observation</label>
      <button className="btn sm" type="submit" disabled={!dirty || busy || (draft.enabled && !canEnable)}>
        Save supervisor settings
      </button>
    </form>
    <p className="muted">
      {!status.models.length ? "No qualified supervisor models. Evaluation is pending." :
        !status.configured ? "Configure the OpenRouter key to enable observation." :
          `${status.enabled ? "On" : "Off"} · ${status.analyses_last_hour}/${status.hourly_limit} analyses in the last hour`}
    </p>
  </>;
}

export function SupervisorRecommendation({ row, history = false, allowCurrent = true }: {
  row: SupervisorAnalysis; history?: boolean; allowCurrent?: boolean;
}) {
  const [, refresh] = useState(0);
  const expiresAt = row.expires_at != null && Number.isFinite(row.expires_at) ? row.expires_at * 1000 : 0;
  const current = allowCurrent && !!row.current && Date.now() < expiresAt;
  useEffect(() => {
    if (history || !current) return;
    const delay = Math.ceil(expiresAt - Date.now());
    if (delay <= 0) {
      refresh(n => n + 1); // It expired after this render but before the effect ran.
      return;
    }
    const timer = setTimeout(() => refresh(n => n + 1), delay);
    return () => clearTimeout(timer);
  }, [current, expiresAt, history]);
  const show = history || current;
  const label = row.status === "accepted"
    ? show ? labels[row.proposal?.action ?? "hold"] : "No longer current"
    : ({ pending: "Analysis pending", abstain: "Abstained", stale: "No longer current", invalid: "Invalid proposal",
         error: "Analysis error", cancelled: "Cancelled" })[row.status];
  const showLevels = show && row.proposal?.action === "adjust";
  return <div>
    <strong>{label}</strong> <span className="muted">{row.model_id}</span>
    {row.finished_at != null && <> <time dateTime={new Date(row.finished_at*1000).toISOString()}>
      {new Date(row.finished_at*1000).toLocaleString()}
    </time></>}
    {row.minutes_remaining_at_capture != null && <div className="muted">{row.minutes_remaining_at_capture} min until time-stop at review</div>}
    {row.reason && (show || row.status !== "accepted") && <div>{row.reason}</div>}
    {showLevels && <div>
      {row.proposal?.sl != null && <span>SL {fmt(row.position_before?.sl)} → {fmt(row.proposal.sl)}. </span>}
      {row.proposal?.tp != null && <span>TP {fmt(row.position_before?.tp)} → {fmt(row.proposal.tp)}. </span>}
      <span className="muted">Projected P&amp;L unavailable.</span>
    </div>}
  </div>;
}

export function SupervisorPositionRow({ position, onHistory, allowCurrent }: {
  position: SupervisorPosition; onHistory: (id: number) => void; allowCurrent: boolean;
}) {
  return <li className="supervisor-position">
    <div><strong>{position.symbol}</strong> <span className="muted">#{position.ticket}</span>
      <div>Current broker P&amp;L: {position.upnl == null || !position.currency ? "Unavailable" :
        `${fmt(position.upnl)} ${position.currency}`}</div>
      {position.minutes_remaining != null && <div>{position.minutes_remaining} min until time-stop</div>}
    </div>
    {position.latest ? <SupervisorRecommendation row={position.latest} allowCurrent={allowCurrent} /> :
      <div className="muted">No review yet</div>}
    <button type="button" className="btn sm" onClick={() => onHistory(position.trade_id)}>History</button>
  </li>;
}

export function PositionSupervisorPanel({ marketId }: { marketId: string | null }) {
  const stop = useStore(s => s.stopAll);
  const stream = useStore(s => s.stopAllStream);
  // Remount on stop and account changes to discard both rendered and pending recommendations.
  return <SupervisorSession key={JSON.stringify([marketId, stop, stream])}
    marketId={marketId} stopped={stop.pending || stream.pending === true} allowCurrent={stream.pending === false} />;
}

function SupervisorSession({ marketId, stopped, allowCurrent }: {
  marketId: string | null; stopped: boolean; allowCurrent: boolean;
}) {
  const [status, setStatus] = useState<SupervisorStatus | null>(null);
  const [draft, setDraft] = useState<SupervisorSettingsData | null>(null);
  const [fault, setFault] = useState("");
  const [saveFault, setSaveFault] = useState("");
  const [busy, setBusy] = useState(false);
  const [historyId, setHistoryId] = useState<number | null>(null);
  const [history, setHistory] = useState<SupervisorHistory | null>(null);
  const [historyFault, setHistoryFault] = useState("");
  const [historyBusy, setHistoryBusy] = useState(false);
  const saving = useRef(false);
  const scope = () => {
    const { ov, stopAll, stopAllStream } = getState();
    return JSON.stringify([ov?.settings?.market_id, stopAll, stopAllStream]);
  };
  const settingsGate = useRef(createRequestGate(scope));
  const historyGate = useRef(createRequestGate(scope));

  useEffect(() => {
    if (!marketId || stopped) return;
    const gate = settingsGate.current;
    async function refresh() {
      if (saving.current) return;
      const current = gate.start();
      try {
        const view = await fetchSupervisorStatus();
        if (current()) { setStatus(view); setFault(""); }
      } catch {
        if (current()) { setStatus(null); setFault("Position supervisor unavailable."); }
      }
    }
    void refresh();
    const timer = setInterval(refresh, 5000);
    const h = historyGate.current;
    return () => { clearInterval(timer); gate.cancel(); h.cancel(); };
  }, [marketId, stopped]);

  async function save() {
    if (!status || !draft || saving.current) return;
    const current = settingsGate.current.start();
    saving.current = true;
    setBusy(true); setSaveFault("");
    try {
      const view = await saveSupervisorSettings(draft);
      if (current()) { setStatus(view); setDraft(null); }
    } catch {
      if (current()) setSaveFault("Could not save supervisor settings.");
    } finally {
      saving.current = false;
      if (current()) setBusy(false);
    }
  }

  async function openHistory(id: number, before: number | null = null) {
    const gate = historyGate.current;
    if (before === null) { setHistory(null); setHistoryId(id); }
    setHistoryBusy(true); setHistoryFault("");
    const result = fetchSupervisorHistory(gate, id, before);
    // History fetches must settle only for the selected request, including failures.
    try {
      const data = await result;
      if (data) {
        setHistory(prev => ({ ...data, items: before == null ? data.items : [...(prev?.items ?? []), ...data.items] }));
        setHistoryBusy(false);
      }
    } catch {
      setHistoryFault("Trade history unavailable for this account.");
      setHistoryBusy(false);
    }
  }

  return <section className="pnl supervisor-panel">
    <div className="ph"><span className="ph-title">Position supervisor</span></div>
    <div className="pb">
      {stopped ? <p className="muted">Stop all in progress. Reviews cleared.</p> :
      !marketId ? <p className="muted">Waiting for MT5 account.</p> : status ?
        <SupervisorSettings status={status} draft={draft ?? status} busy={busy} onChange={setDraft} onSave={save}/> :
        <p className="muted">{fault || "Loading supervisor…"}</p>}
      {saveFault && <p role="alert">{saveFault}</p>}
      {status && (status.positions.length ?
        <ul className="supervisor-positions">{status.positions.map(p =>
           <SupervisorPositionRow key={p.trade_id} position={p} onHistory={openHistory} allowCurrent={allowCurrent}/>)}</ul> :
        <p className="muted">No eligible open bot positions.</p>)}
      {historyId !== null && <section className="supervisor-history" aria-label="Supervisor history">
        <strong>History · trade #{historyId}</strong>{" "}
        <button type="button" className="btn sm" onClick={() => {
          historyGate.current.cancel(); setHistoryId(null); setHistory(null); setHistoryBusy(false);
        }}>Hide history</button>
        {historyFault && <p role="alert">{historyFault}</p>}
        {historyBusy && <p className="muted">Loading history…</p>}
        {history && (history.items.length ? <ul>{history.items.map(row =>
          <li key={row.id}><SupervisorRecommendation row={row} history/></li>)}</ul> : <p>No reviews recorded.</p>)}
        {history?.next_before_id != null && <button type="button" className="btn sm" disabled={historyBusy}
          onClick={() => openHistory(historyId, history.next_before_id)}>Older reviews</button>}
      </section>}
    </div>
  </section>;
}
