"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { createRequestGate } from "@/lib/latest-request";
import { commandRun, compareRun, dateUTC, decisionPeriodError, decisionTimeframeLabel, getCatalogue, getDetail,
  formatReplayCash, getJournal, getRun, getRuns, launchRun, localBacktestModel, localScraperGoldModel, presetDates, previewBudgetText, previewRun,
  type Catalogue, type Form, type JournalRow, type Performance, type Preview, type Run, type Segment, scraperGoldSymbols, scraperClones, isLocalScraperModel } from "@/lib/backtest";
import { Ph, PhIcon, Sym } from "./ui";
import { BacktestReplay } from "./BacktestReplay";

const storage = "calibrain.backtest.run";
const msg = (e: unknown) => e instanceof Error ? e.message.replaceAll("_", " ") : "Request failed";
const stamp = (n: number | null | undefined) => n == null ? "—" : new Date(n).toISOString().slice(0, 19).replace("T", " ") + " UTC";
const usd = (n: number | null) => n == null ? "Price unavailable" : `$${(n / 1e6).toFixed(6)}`;
const fmtR = (n: number | null | undefined) => n == null ? "—" : `${n > 0 ? "+" : ""}${n.toFixed(2)} R`;
const usdMicros = (text: string) => /^\d{1,6}(?:\.\d{1,6})?$/.test(text) ? Math.round(Number(text) * 1e6) : 0;
const titles: Record<string, string> = { original:"Original strategy", positive_explore:"Positive Explore", reference:"Historical reference" };
const active = (r?: Run | null) => r?.status === "running" || r?.status === "stopping";

function Panel({ title, code, children, wide = false }: {title: string; code: string; children: ReactNode; wide?: boolean}) {
  return <section className={`pnl${wide ? " span2" : ""}`}><Ph code={code}>{title}</Ph><div className="pb bt-body">{children}</div></section>;
}

export function ResultNet({net, partial}: {net?: number | null; partial?: boolean}) {
  return <><span className={net == null ? "muted" : net > 0 ? "up" : net < 0 ? "dn" : ""}>{fmtR(net)}</span>
    {partial && <> <span className="bt-warn">Partial</span></>}</>;
}

export function ForecastSummary({ forecast }: {forecast: Segment["forecast"]}) {
  return <><p>Forecast at decision price vs reference: {forecast.verdict.replaceAll("_", " ")}
    {" · "}{forecast.skill == null ? "—" : forecast.skill.toFixed(3)}
    {" · 90% interval "}{forecast.interval.map((v) => v == null ? "—" : v.toFixed(3)).join(" to ")}</p>
    <p className="muted">Forecast scores use the price shown to the model. Simulated trades use executable quotes after the response.</p></>;
}

function Curve({ data }: { data: Performance }) {
  const values = data.curve;
  if (!values.length) return <div className="empty">No simulated closes</div>;
  const lo = Math.min(0, ...values.map((p) => p[1])), hi = Math.max(0, ...values.map((p) => p[1]));
  const y = (v: number) => 105 - ((v - lo) / (hi - lo || 1)) * 90;
  const first = values[0][0], span = Math.max(1, values[values.length-1][0] - first);
  const x = (t: number) => 16 + (t - first) / span * 464;
  return <svg viewBox="0 0 500 125" role="img" aria-label="Original strategy cumulative simulated result in R at each close, dashed zero reference">
    <line x1="16" y1={y(0)} x2="480" y2={y(0)} stroke="var(--muted)" strokeDasharray="4 4"/>
    <polyline points={values.map(([t, v]) => `${x(t)},${y(v)}`).join(" ")} fill="none" stroke="var(--accent)" strokeWidth="2"/>
    {values.length === 1 && <circle cx={x(first)} cy={y(values[0][1])} r="3" fill="var(--accent)"/>}
  </svg>;
}

function DecisionDetail({ id, row }: {id: string; row: JournalRow}) {
  const [detail, setDetail] = useState<Awaited<ReturnType<typeof getDetail>> | null>(null);
  const [error, setError] = useState("");
  return <details onToggle={(e) => {
    if (e.currentTarget.open && !detail) getDetail(id, row.ordinal).then(setDetail, (err) => setError(msg(err)));
  }}><summary>Details</summary>
    <p>{row.reason || "No decision emitted."}</p>
    <b>Known at decision</b><pre>{detail?.request?.input ? JSON.stringify(detail.request.input, null, 2) : error || "—"}</pre>
    <b>Model response</b><pre>{detail?.request?.outcome ? JSON.stringify(detail.request.outcome, null, 2) : "—"}</pre>
    <b>Later simulated outcome</b><pre>{row.outcomes ? JSON.stringify(row.outcomes, null, 2) : "—"}</pre>
  </details>;
}

export function BacktestView() {
  const [form, setForm] = useState<Form>(() => ({
    symbol:"", timeframe:"5", control:"", calendar_mode:"strict", model:"jev", ...presetDates("week"),
  }));
  const [preset, setPreset] = useState<"week" | "month" | "custom">("week");
  const [catalogue, setCatalogue] = useState<Catalogue>({symbols: [], timeframes: ["5", "15"]});
  const [preview, setPreview] = useState<Preview | null>(null);
  const [showPreview, setShowPreview] = useState(false);
  const [pending, setPending] = useState(""), [error, setError] = useState(""), [note, setNote] = useState("");
  const [calls, setCalls] = useState(""), [cost, setCost] = useState("");
  const [runs, setRuns] = useState<Run[]>([]), [id, setId] = useState(""), [run, setRun] = useState<Run | null>(null);
  const [rows, setRows] = useState<JournalRow[]>([]), [cursor, setCursor] = useState(-1);
  const [next, setNext] = useState<number | null>(null), [segment, setSegment] = useState("");
  const [clock, setClock] = useState(() => Date.now());
  const previews = useRef(createRequestGate()), commands = useRef(createRequestGate());
  const requestKey = useRef(""), paying = useRef(false);
  const refresh = () => getRuns().then(setRuns, (e) => setError(msg(e)));
  function chooseRun(nextId: string) {
    setShowPreview(false);
    if (nextId === id) return;
    commands.current.cancel();
    if (!paying.current) setPending("");
    setId(nextId); setRun(null); setRows([]); setCursor(-1); setNext(null); setSegment(""); setNote("");
    try { localStorage.setItem(storage, nextId); } catch { /* optional persistence */ }
  }
  useEffect(() => {
    const gate = createRequestGate(); const current = gate.start();
    getCatalogue().then((r) => { if (current()) setCatalogue(r); }, (e) => { if (current()) setError(msg(e)); });
    getRuns().then((rr) => {
      if (!current()) return;
      setRuns(rr);
      let saved = "";
      try { saved = localStorage.getItem(storage) || ""; } catch { /* optional persistence */ }
      setId(rr.find((r) => r.id === saved)?.id || rr.find(active)?.id || "");
    }, (e) => { if (current()) setError(msg(e)); });
    const timer = setInterval(() => setClock(Date.now()), 1000);
    const previewGate = previews.current, commandGate = commands.current;
    return () => { gate.cancel(); previewGate.cancel(); commandGate.cancel(); clearInterval(timer); };
  }, []);
  useEffect(() => {
    if (!id) return;
    const gate = createRequestGate();
    const poll = () => {
      const current = gate.start();
      getRun(id).then((r) => { if (current()) {
        setRun(r); setRuns((prev) => [r, ...prev.filter((v) => v.id !== r.id)]);
      } }, (e) => { if (current()) setError(msg(e)); });
      getJournal(id, cursor).then((r) => { if (current()) { setRows(r.rows); setNext(r.next_cursor); } },
        (e) => { if (current()) setError(msg(e)); });
    };
    poll();
    const timer = setInterval(() => { if (!document.hidden) poll(); }, 3000);
    return () => { gate.cancel(); clearInterval(timer); };
  }, [id, cursor]);
  function change(patch: Partial<Form>) {
    previews.current.cancel(); setForm((v) => ({...v, ...patch})); setPreview(null); setPending(""); setError("");
  }
  async function estimate() {
    if (periodError || modelScopeError || !symbolOk()) return;
    const current = previews.current.start();
    setPending("preview"); setPreview(null); setError("");
    try {
      const result = await previewRun(form);
      if (!current()) return;
      if (form.model === "laya-classic" && result.model !== localBacktestModel) throw new Error("Server did not confirm Laya classic for this preview.");
      if (isLocalScraperModel(form.model) && result.model !== form.model) throw new Error("Server did not confirm the Scraper model for this preview.");
      requestKey.current = crypto.randomUUID();
      setPreview(result); setShowPreview(true); setCalls(String(Math.min(result.calls, result.max_calls))); setCost("");
    } catch (e) { if (current()) setError(msg(e)); }
    finally { if (current()) setPending(""); }
  }
  const isExpired = preview ? clock >= preview.expires_at * 1000 : false;
  const scraperPreview = isLocalScraperModel(preview?.model);
  const localPreview = preview?.model === localBacktestModel || scraperPreview;
  const budgetOk = preview && (scraperPreview || (/^\d+$/.test(calls) && Number(calls) > 0 && Number(calls) <= preview.max_calls &&
    (localPreview || (usdMicros(cost) > 0 && usdMicros(cost) <= preview.max_cost_microusd))));
  async function launch() {
    if (!preview?.launchable || !budgetOk || isExpired || paying.current || pending || runs.some(active)) return;
    paying.current = true; setPending("launch"); setError("");
    try { const r = await launchRun(preview, requestKey.current, scraperPreview ? 1 : Number(calls), localPreview ? 0 : usdMicros(cost)); chooseRun(r.id); await refresh(); }
    catch (e) { setError(msg(e)); }
    finally { paying.current = false; setPending(""); }
  }
  async function command(action: "stop" | "resume" | "compare") {
    if (!id || pending) return;
    const current = commands.current.start();
    setPending(action); setError("");
    try {
      if (action === "compare") {
        const result = await compareRun(id);
        if (current()) setNote(result.note);
      } else {
        const result = await commandRun(id, action);
        if (current()) setRun(result);
      }
    } catch (e) { if (current()) setError(msg(e)); }
    finally { if (current()) setPending(""); }
  }
  const report = run?.report;
  const shown = report?.segments[segment] || report?.segments.control || report?.segments.all;
  const original = shown?.scenarios.original;
  const locked = pending === "launch";
  const periodError = decisionPeriodError(form.start, form.end,
    catalogue.max_days_by_timeframe?.[form.timeframe] ?? (form.timeframe === "1" ? 7 : 93));
  const defaultHorizon = catalogue.horizon_minutes_by_timeframe?.[form.timeframe];
  const cloneSymbol = scraperClones[form.model];
  const modelScopeError = form.model === "laya-classic" ? (form.symbol !== "EURUSD.pro" || form.timeframe !== "15")
    : form.model === "scraper-gold" ? (!scraperGoldSymbols.includes(form.symbol) || form.timeframe !== "15")
    : cloneSymbol ? (form.symbol !== cloneSymbol || form.timeframe !== "15") : false;
  const symbolOk = () => catalogue.symbols.includes(form.symbol) ||
    (form.model === "scraper-gold" && scraperGoldSymbols.includes(form.symbol)) ||
    (!!cloneSymbol && form.symbol === cloneSymbol);
  const localReplay = form.model === "scraper-gold" || !!cloneSymbol;
  const previewing = !!preview && (showPreview || !run && !id);
  const replayRun = run ?? runs.find(r => r.id === id);
  const eventRun = run?.manifest.replay_mode === "events";
  return <main className="view on backtest">
    <form className="toolbar bt-toolbar" onSubmit={(e) => {e.preventDefault(); if (!pending) void estimate();}}>
      <b><PhIcon code="BT" size={18}/>Backtest</b><span className="vchip">Simulation</span>
      <label>Backtest model<select aria-label="Backtest model" value={form.model} disabled={locked}
        onChange={e => {
          const model = e.target.value as Form["model"];
          change(model === "scraper-gold" ? {model, symbol: "GOLD.pro", timeframe: "15"}
            : scraperClones[model] ? {model, symbol: scraperClones[model], timeframe: "15"} : {model});
        }}>
        <option value="jev">Jev · OpenRouter</option><option value="laya-classic">Laya classic · local</option>
        <option value="scraper-gold">Scraper Gold · local replay</option>
        {Object.keys(scraperClones).map((m) => <option key={m} value={m}>{`Scraper ${scraperClones[m]} · local replay`}</option>)}
      </select></label>
      <label>Symbol<select aria-label="Symbol" value={form.symbol} onChange={(e) => change({symbol:e.target.value})}
        required disabled={locked || (!catalogue.symbols.length && !localReplay)}>
        <option value="" disabled>Select symbol</option>
        {(localReplay ? Array.from(new Set([...catalogue.symbols, ...scraperGoldSymbols])) : catalogue.symbols)
          .map((s) => <option value={s} key={s}>{s}</option>)}
      </select></label>
      <label>Period<select value={preset} disabled={locked} onChange={(e) => {
        const p = e.target.value as typeof preset; setPreset(p); if (p !== "custom") change(presetDates(p));
      }}><option value="week">1 week</option><option value="month">1 month</option><option value="custom">Custom</option></select></label>
      <label>From (UTC)<input className="field bt-date" type="date" value={form.start} required disabled={locked} aria-describedby={periodError ? "bt-date-error" : undefined}
        onChange={(e) => {setPreset("custom"); change({start:e.target.value});}}/></label>
      <label>To (UTC, inclusive)<input className="field bt-date" type="date" value={form.end} required disabled={locked} aria-describedby={periodError ? "bt-date-error" : undefined}
        onChange={(e) => {setPreset("custom"); change({end:e.target.value});}}/></label>
      <label>Timeframe<select aria-label="Timeframe" value={form.timeframe} disabled={locked} onChange={(e) => change({timeframe:e.target.value as Form["timeframe"]})}>
        {catalogue.timeframes.map(tf => <option key={tf} value={tf}>{decisionTimeframeLabel(tf)}</option>)}</select></label>
      <label>Calendar filter<select aria-label="Calendar filter" value={localReplay ? "disabled" : form.calendar_mode} disabled={locked || localReplay}
        onChange={(e) => change({calendar_mode:e.target.value as Form["calendar_mode"]})}>
        <option value="strict">Strict</option>
        <option value="disabled">No calendar filter (simulation only)</option>
      </select></label>
      <label>Control starts (UTC)<input className="field bt-date" type="date" value={form.control} disabled={locked} onChange={(e) => change({control:e.target.value})}/></label>
      <button className="btn" disabled={!!pending || !!periodError || modelScopeError || !symbolOk()}>Preview</button>
    </form>
    {!localReplay && defaultHorizon != null && <p className="muted">Default hold: {defaultHorizon >= 60 ? `${defaultHorizon / 60} h` : `${defaultHorizon} min`}</p>}
    {periodError && <p id="bt-date-error" className="bt-warn" role="status">{periodError}</p>}
    {modelScopeError && <p className="bt-warn" role="status">Choose {form.model === "scraper-gold" ? `${scraperGoldSymbols.join(", ")} and M15 for Scraper Gold`
      : cloneSymbol ? `${cloneSymbol} and M15 for ${form.model}` : "EURUSD.pro and M15 for Laya classic"}.</p>}
    {error && <div role="alert" className="empty bt-warn">{error}</div>}
    {preview && replayRun && <div className="toolbar">
      <button type="button" className="btn sm" aria-pressed={previewing} onClick={() => setShowPreview(true)}>Price preview</button>
      <button type="button" className="btn sm" aria-pressed={!previewing} onClick={() => setShowPreview(false)}>Run replay</button>
    </div>}
    {previewing && preview ? <BacktestReplay key={`preview:${preview.id}`} symbol={form.symbol} timeframe={form.timeframe}
      source={{kind: "preview", id: preview.id}}/>
      : replayRun ? <BacktestReplay key={`run:${replayRun.id}`} symbol={replayRun.symbol} timeframe={replayRun.timeframe} recordedModel={replayRun.manifest.model}
        cashReplay={replayRun.manifest.replay_mode === "events"}
        source={{kind: "run", id: replayRun.id, active: active(replayRun), revision: `${replayRun.status}:${replayRun.processed}`}}/>
      : <section className="pnl" aria-label="Price replay"><Ph code="BT">Price replay</Ph>
        <div className="empty">Preview a period or select a run to see its historical chart.</div></section>}
    <div className="grid-eval">
      <Panel code="DATA" title="Data &amp; estimate" wide>
        {!preview ? <p className="muted" role="status">{pending === "preview" ? "Checking historical coverage…" : "Preview checks historical coverage without calling a model."}</p> : <>
          <p><b>{scraperPreview ? "Historical simulation" : previewBudgetText(preview)}</b> · {localPreview ? <span>{scraperPreview
            ? `${preview.model} · local deterministic replay · $0 API cost`
            : "Laya classic · local inference · $0 API cost"}</span> :
            <>{preview.model || "Jev"} · API maximum {usd(preview.estimate_max_microusd)} · no calls charged for preview</>}</p>
          {preview.calendar_mode === "disabled" ? <CalendarDisabledNotice/> : preview.calendar_coverage &&
            <p>Historical calendar · {preview.calendar_coverage.clear} clear · {preview.calendar_coverage.blocked} blocked
              {" · "}{preview.calendar_coverage.unknown} uncovered</p>}
          {!scraperPreview && preview.calls > preview.max_calls && <p className="bt-warn">The call limit does not cover the whole period.</p>}
          {preview.warnings.filter(w => /veto|commission unknown/i.test(w)).map(w => <p key={w} className="bt-warn">{w}</p>)}
          <details><summary>Budget &amp; data details{preview.unknown_ranges.length
            ? ` · ${preview.unknown_ranges.length} price history gap${preview.unknown_ranges.length === 1 ? "" : "s"}` : ""}</summary>
            <p>Requested {dateUTC(preview.start_ms)} through {dateUTC(preview.end_ms - 1)} UTC · decision cadence {decisionTimeframeLabel(form.timeframe)}</p>
            <p>Candidate coverage: {stamp(preview.coverage_from_ms)} — {stamp(preview.coverage_to_ms)}</p>
            <p className="muted">Requested warmup from {stamp(preview.warmup_start_ms)} · exit history requested up to {stamp(preview.tail_end_ms)}</p>
            {preview.scraper_m1_coverage && <p>Verified against broker candles: {preview.scraper_m1_coverage.minutes} M1 bars
              {" · "}{stamp(preview.scraper_m1_coverage.from_ms)} — {stamp(preview.scraper_m1_coverage.to_ms)}</p>}
            {!!preview.calendar_sources?.length && <p>Calendar source: {preview.calendar_sources.join(", ")}</p>}
            {form.control && <p>Tuning before {form.control} · control from {form.control} (UTC)</p>}
            {!!preview.unknown_ranges.length && <ul>{preview.unknown_ranges.slice(0, 50).map(([a,b]) => <li key={a}>{stamp(a)} — {stamp(b)}</li>)}</ul>}
            {preview.warnings.filter(w => !/veto|commission unknown/i.test(w)).map(w => <p key={w} className="bt-warn">{w}</p>)}
          </details>
          {preview.blockers.map((b) => <p className="bt-warn" key={b}>{b === "price_unavailable" ? "Verified SystemOne price not configured. Paid launch is disabled." : b.replaceAll("_", " ")}</p>)}
          {isExpired && <p className="bt-warn">Estimate expired. Preview again.</p>}
          <div className="toolbar bt-toolbar">
            {!scraperPreview && <label>Max calls<input type="number" min="1" max={preview.max_calls} value={calls} disabled={locked}
              onChange={(e) => {requestKey.current = crypto.randomUUID(); setCalls(e.target.value);}}/></label>}
            {!localPreview && <label>Max API cost (USD)<input inputMode="decimal" value={cost} disabled={locked}
              onChange={(e) => {requestKey.current = crypto.randomUUID(); setCost(e.target.value);}}/></label>}
            <button type="button" className="btn primary" disabled={!preview.launchable || !budgetOk || !!pending || isExpired || runs.some(active)}
              onClick={() => void launch()}>Run backtest</button>
          </div>
        </>}
      </Panel>
      {run && <Panel code="RUNS" title={`Run #${run.id.slice(0,8)}`} wide>
        <p role="status"><Sym symbol={run.symbol} full/>{run.timeframe ? ` · ${decisionTimeframeLabel(run.timeframe)}` : ""} · {run.manifest.model || "Jev"} · <b>{run.status.replaceAll("_", " ")}</b></p>
        {run.manifest.calendar_mode === "disabled" && <CalendarDisabledNotice/>}
        <p>{run.archive_missing ? "Original archive unavailable" : `${dateUTC(run.start_ms)} — ${dateUTC(run.end_ms - 1)} UTC · ${eventRun ? `${run.processed} replay events` : `${run.processed}/${run.total} instants`}`} · {stamp(run.last_at_ms)}</p>
        {eventRun ? <p>Historical simulation · No model calls · $0 API cost{report?.pnl_basis === "gold_equivalent" &&
          " · Synthetic M1 fills · Chart and event P&L in gold equivalent"}</p> :
          <p>{run.usage.succeeded} replies · {run.usage.errors} errors · API billed {usd(run.usage.confirmed_microusd)}
            {run.usage.uncertain_microusd > 0 && <> · unconfirmed ≤ {usd(run.usage.uncertain_microusd)}</>}</p>}
        {eventRun && report?.error === "insufficient_history" &&
          <p role="alert" className="bt-warn">The local {run.symbol} tester history does not cover these dates. Choose another historical period.</p>}
        {eventRun && report?.error === "historical_price_mismatch" &&
          <p role="alert" className="bt-warn">The local {run.symbol} tester prices differ from the chart archive. Choose another historical period.</p>}
        {eventRun && report?.error && !["insufficient_history", "historical_price_mismatch"].includes(report.error) &&
          <p role="alert" className="bt-warn">{report.error.replaceAll("_", " ")}. Create a new preview to verify coverage.</p>}
        {report?.instrument_cash && (report.instrument_cash.gross == null ?
          <p>Instrument cash estimate unavailable: missing or unsupported contract terms.</p> :
          <p>Instrument estimate (closed synthetic trades) · Gross {report.instrument_cash.gross.toFixed(2)} {report.instrument_cash.currency}
            {" · Net "}{report.instrument_cash.net == null ? "unavailable (fees, funding or lot limits)" :
              `${report.instrument_cash.net.toFixed(2)} ${report.instrument_cash.currency}`}
            {" · Uses current contract terms, not historical execution or account FX."}</p>)}
        {isLocalScraperModel(run.manifest.model) && !eventRun &&
          <p className="bt-warn">Run this period again to see the original stops, targets and realized P&amp;L.</p>}
        {run.status === "running" && <button className="btn" disabled={!!pending} onClick={() => void command("stop")}>Stop run</button>}
        {["interrupted","stopped"].includes(run.status) && <button className="btn" disabled={!!pending} onClick={() => void command("resume")}>Resume run</button>}
        <details><summary>Simulation assumptions</summary><ul>{run.manifest.context?.map((t) => <li key={t}>{t}</li>)}</ul></details>
      </Panel>}
    </div>
    {run && original && shown && <details className="pnl bt-full-report" key={`report:${run.id}`}><summary className="ph">Full run report</summary>
      <div className="strip">
        <div className="cell"><div className="l">{eventRun ? "Simulated net" : "Simulated executable net"}</div><div className="n"><ResultNet net={original.net_r} partial={original.partial}/></div></div>
        <div className="cell"><div className="l">Drawdown</div><div className="n">{fmtR(original.drawdown_r)}</div></div>
        <div className="cell"><div className="l">Closed trades</div><div className="n">{original.closed}</div></div>
        {!eventRun && <div className="cell"><div className="l">Scored windows</div><div className="n">{shown.forecast.windows}</div></div>}
        {!eventRun && <div className="cell"><div className="l">Coverage</div><div className="n">{shown.processed ?? run.processed}/{shown.total ?? run.total}</div></div>}
        <div className="cell"><div className="l">API cost</div><div className="n">{usd(run.usage.confirmed_microusd)}</div></div>
      </div>
      <div className="grid-eval">
        <Panel code="EVAL" title="Cumulative simulated result"><Curve data={original}/></Panel>
        <Panel code="VALID" title={eventRun ? (run?.manifest.model || "Scraper") : "Strategy comparison"}>
          {report?.segments.control && <label>Report period <select value={segment || "control"} onChange={(e) => setSegment(e.target.value)}>
            <option value="control">Control</option><option value="tuning">Tuning</option></select></label>}
          {!eventRun && <ForecastSummary forecast={shown.forecast}/>}
          <div className="bt-scroll"><table className="t"><thead><tr><th>Strategy</th><th className="r">Net</th><th className="r">Closed</th><th className="r">Win %</th></tr></thead>
            <tbody>{Object.entries(shown.scenarios).map(([k,p]) => <tr key={k}><td>{titles[k] || k}</td>
              <td className="r"><ResultNet net={p.net_r} partial={p.partial}/></td><td className="r">{p.closed}</td>
              <td className="r">{p.win_rate == null ? "—" : (100*p.win_rate).toFixed(0)}</td></tr>)}</tbody></table></div>
          {!eventRun && <button className="btn" disabled={!!pending} onClick={() => void command("compare")}>Compare rules</button>}
          {note && <p role="status">{note}</p>}
        </Panel>
      </div>
    </details>}
    <div className="grid-eval">
      {run && <Panel code="DEC" title={eventRun ? "Event log" : "Decision log"} wide>
        <details key={`journal:${run.id}`}><summary>{eventRun ? "Full event journal · includes later outcomes" : "Full decision journal · includes later outcomes"}</summary>
        {rows.length ? <div className="bt-scroll"><table className="t"><thead><tr><th>Time</th><th>{eventRun ? "Event" : "Decision"}</th><th>Reason</th>
          <th className="r">Entry / exit</th>{!eventRun && <th className="r">Cost</th>}<th className="r">{eventRun ? "Realized P&L" : "Net"}</th>{!eventRun && <th>Details</th>}</tr></thead>
          <tbody>{rows.map((r) => {const o = r.outcomes?.original; return <tr key={`${id}:${r.ordinal}`}>
            <td>{stamp(r.at_ms)}</td><td>{r.action || r.model_status.replaceAll("_", " ")}</td><td className="wrap">{r.reason || "—"}</td>
            <td className="r">{o?.entry?.price?.toPrecision(7) || "—"} / {o?.price?.toPrecision(7) || "—"}</td>
            {!eventRun && <td className="r">{fmtR(o?.cost_r)}</td>}<td className="r">{eventRun ? formatReplayCash(o?.pnl_cents) : fmtR(o?.net_r)}</td>
            {!eventRun && <td><DecisionDetail row={r} id={id}/></td>}</tr>;})}</tbody>
        </table></div> : <div className="empty">No processed decisions yet</div>}
        <button className="btn" disabled={cursor < 0} onClick={() => setCursor(-1)}>First page</button>{" "}
        <button className="btn" disabled={next == null} onClick={() => {if (next != null) setCursor(next);}}>Next page</button>
        </details>
      </Panel>}
      <Panel code="RUNS" title="Run history" wide>
        {!runs.length ? <div className="empty">No backtest runs</div> : <div className="bt-scroll"><table className="t">
          <thead><tr><th>Run</th><th>Model</th><th>Symbol</th><th>Period (UTC)</th><th>Cadence</th><th>Status</th></tr></thead>
          <tbody>{runs.map((r) => <tr key={r.id}><td><button className="btn sm" aria-current={id === r.id ? "true" : undefined}
            onClick={() => chooseRun(r.id)}>#{r.id.slice(0,8)}</button></td><td>{r.manifest.model || "—"}</td><td><Sym symbol={r.symbol} full/></td>
            <td>{r.archive_missing ? "—" : `${dateUTC(r.start_ms)} — ${dateUTC(r.end_ms - 1)}`}</td>
            <td>{r.timeframe ? decisionTimeframeLabel(r.timeframe) : "—"}</td><td>{r.status.replaceAll("_", " ")}</td></tr>)}</tbody>
        </table></div>}
      </Panel>
    </div>
  </main>;
}

function CalendarDisabledNotice() {
  return <p className="bt-warn">Calendar filter disabled — simulation only</p>;
}
