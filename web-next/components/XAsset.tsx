"use client";

import { useEffect, useRef, useState, useSyncExternalStore, type FormEvent } from "react";
import { api, post } from "@/lib/api";

const BASE = "/api/cross-asset/v1";
const frame = (n: number) => n % 60 === 0 ? `H${n / 60}` : `M${n}`;
const utc = (n?: number | null) => n == null ? "—" : new Date(n * 1000).toISOString().replace("T", " ").slice(0, 16);
const signed = (n?: number | null, digits = 2) => n == null ? "—" : `${n > 0 ? "+" : ""}${n.toFixed(digits)}`;
type Items<T> = { items: T[] };
type Overview = { mode: string; market?: string; controls: boolean; minutes?: number; active_relationships: number;
  archive_research?: { first_start: number; last_close: number; full_available: boolean } | null;
  pilot_feed?: { status: string; fresh: number; stale: number; expires_at?: number | null };
  collection_provenance?: string;
  calendar_status?: string;
  market_policy_status?: string;
  default_research_model?: string; research_model?: string | null; research_model_status?: string;
  automatic_research?: { status: string; start?: number; stop?: number };
  signal_status: string; collection?: { status?: string; broker_timezone?: string;
    instruments?: Record<string, { status: string; warnings?: string[] }> } };
type Quality = { instrument_id: string; asset_class: string; market_type: string; provider_symbol: string; state: string;
  bars_in_window: number; unobserved_intervals: number; latest_close_epoch?: number; age_s?: number; latest_return?: number;
  regime: { trend: string; vol: string } };
type Correlation = { source: string; target: string; correlation: number | null; n: number };
type Timing = Correlation & { reaction_bars: number };
type Edge = { source: string; target: string; id: string; lag_bars: number; state: string };
type Shock = { id: string; symbol: string; bar_end: number; observed_at: number; robust_z: number; return: number };
type Break = { source: string; target: string; minutes: number; reference_r: number; recent_r: number;
  reference_n: number; recent_n: number; delta_ci95: [number, number]; recent_end: number; observed_at: number };
type Run = { id: string; status: string; stage: string; protocol: { start: number; stop: number; minutes: number; budget: number };
  summary: { attempted?: number; rejected?: number; reason: string } | null;
  manifest?: { data_sha256: string; code_sha256: string; screen_trials: number;
    screen_results: (Correlation & { lag_bars: number; horizon_bars: number })[] } | null };
type Hypothesis = { signature: string; origin: string; controls: string[]; control_basis?: string; control_rationale?: string | null;
  discovery_coverage?: { nonoverlapping_n: number; min_scored: number };
  prior_development?: { count: number; last_decision: string; last_run: string; last_stop: number } | null;
  rule: { sources: string[]; target: string; minutes: number; lag_bars: number; horizon_bars: number;
    conditions: { symbol: string; feature: string; operator: string; value: number }[] } };
type Experiment = Hypothesis & { decision: string; reused_from?: { run:string; trial:string }; evidence: { n: number; folds_scored: number; mse_skill?: number;
  improvement_ci95?: [number, number]; comparison?: string; challenge: string[] } };
type Relationship = { id: string; version: number; state: string; rule: Hypothesis["rule"]; expires: number | null;
  evidence: { n: number; skill: number | null; q_by: number; evidence_id: string } };
type Detail = { run: Run; hypotheses: Hypothesis[]; experiments: Experiment[];
  audit: { stamp: number; state: string; action: string }[] };
type Prediction = { id: string; target: string; version: number; issued: number; entry: number; exit: number;
  forecast_return: number; baseline_return: number; actual_return: number | null; status: string;
  empirical_return_interval?: [number, number] | null; residual_n?: number | null };
type ShadowPerformance = { rule: string; target: string; evidence: string; version: number; issued: number;
  scored: number; missing: number; mse_skill: number | null; degraded: boolean };
type ShadowData<T> = Items<T> & { status: string };
type Macro = { status: string; item: null | { source: string; effective_date: string; available_at: number;
  years_2: number; years_10: number; years_30: number; curve_2s10s_bp: number } };
type Ablation = { status: string; blockers?: string[] };

export function experimentVerdict(experiment?: Pick<Experiment, "decision" | "evidence"> | null) {
  if (!experiment) return "PENDING";
  if (experiment.decision === "REJECTED" && experiment.evidence.challenge?.includes("INSUFFICIENT_OBSERVATIONS")) {
    return "INSUFFICIENT_DATA";
  }
  return experiment.decision;
}

const verdictLabel = (state: string) => state === "INSUFFICIENT_DATA" ? "Pas assez de données pour juger" : state;

export function DiscoveryCoverage({ coverage }: { coverage?: Hypothesis["discovery_coverage"] }) {
  if (!coverage) return null;
  return <p className="muted">
    {`Couverture indicative : ${coverage.nonoverlapping_n} cas sans chevauchement sur la première moitié.`}
    {coverage.nonoverlapping_n < coverage.min_scored && " Historique plus long recommandé ; le test continue."}
  </p>;
}

const uncheckedClock = () => "CHECKING";

function useQuoteFreshness(expires: number | null) {
  return useSyncExternalStore(onChange => {
    if (expires === null || !Number.isFinite(expires)) return () => {};
    const timer = setTimeout(onChange, Math.min(2 ** 31 - 1, Math.max(0, expires - Date.now())));
    document.addEventListener("visibilitychange", onChange);
    return () => { clearTimeout(timer); document.removeEventListener("visibilitychange", onChange); };
  }, () => expires !== null && expires > Date.now() ? "FRESH" : "EXPIRED", uncheckedClock);
}

export function XAssetStatus({ overview }: { overview: Overview }) {
  const feed = overview.pilot_feed;
  const expires = feed?.status === "FRESH_DEMO_QUOTES" ? (feed.expires_at ?? 0) * 1000 : null;
  const freshness = useQuoteFreshness(expires);
  const expired = expires !== null && freshness === "EXPIRED";
  const checking = expires !== null && freshness === "CHECKING";
  return <section className="pnl xasset-panel">
    <h2>XASSET <span className="xasset-tag">{overview.mode}</span></h2>
    <p>{overview.active_relationships} active relationships · {overview.signal_status}</p>
    <p className="muted">{overview.signal_status === "SHADOW_FORECAST" ? "Shadow forecasts are observation only." :
      "No validated predictions."} Observations and candidate experiments do not authorize trading.</p>
    {feed && <p role="status">
      {checking ? "Checking MT5 quote freshness" : expired ? "MT5 demo quote sample expired" :
        feed.status === "FRESH_DEMO_QUOTES" ? "Live MT5 demo quotes" :
        feed.status === "CONNECTED_QUOTES_STALE" ? "MT5 demo connected; no fresh quotes" :
        feed.status === "ACCOUNT_BLOCKED" ? "MT5 account changed; demo collection blocked" :
        "MT5 demo feed unavailable"}
      {!checking && !expired && ` · ${feed.fresh} fresh · ${feed.stale} stale`}{" · read-only"}
    </p>}
    {(overview.mode === "SHADOW" || overview.pilot_feed) && overview.market_policy_status === "NOT_QUALIFIED" && <p className="muted">
      Market validation policy not qualified. Market holdouts and new shadow signals are blocked.
    </p>}
    {overview.mode === "SHADOW" && overview.calendar_status && <p className="muted">
      {overview.calendar_status === "VALID_STRUCTURE_ORIGIN_NOT_ATTESTED" ? "Calendar format valid; broker origin not attested" :
        `Calendar: ${overview.calendar_status.replaceAll("_", " ").toLowerCase()}`}
    </p>}
    {overview.mode === "RESEARCH" && overview.default_research_model && <p className="muted">
      Research model: {overview.research_model ?? overview.default_research_model} · {overview.research_model_status ?? "UNKNOWN"}</p>}
    {overview.mode === "DISABLED" && <p>Enable <code>CTB_XASSET_MODE=RESEARCH</code> to connect this workspace.</p>}
    {overview.mode === "UNAVAILABLE" && <p role="alert">XASSET could not start or its scheduler stopped. Check the local configuration and System log.</p>}
  </section>;
}

export function Heatmap({ rows, names = {} }: { rows: Correlation[]; names?: Record<string, string> }) {
  const keys = [...new Set(rows.flatMap(r => [r.source, r.target]))].sort();
  const cells = new Map(rows.map(r => [`${r.source}/${r.target}`, r]));
  if (!keys.length) return <p className="muted">No synchronized return data for this window.</p>;
  return <div className="xasset-scroll"><table className="t xasset-heatmap">
    <caption className="muted">Simultaneous returns · not a predictive score</caption>
    <thead><tr><th>Instrument</th>{keys.map(k => <th key={k}>{names[k] ?? k}</th>)}</tr></thead>
    <tbody>{keys.map(a => <tr key={a}><th scope="row">{names[a] ?? a}</th>{keys.map(b => {
      const cell = cells.get(`${a}/${b}`);
      const value = cell?.correlation;
      return <td key={b} className={value == null ? "muted" : value > 0 ? "up" : value < 0 ? "dn" : undefined}
        style={value == null || value === 0 ? undefined : {
          backgroundColor: `color-mix(in srgb, var(${value > 0 ? "--up" : "--down"}) ${Math.abs(value) * 21}%, transparent)`,
        }}>
        <strong>{signed(value)}</strong><small>n={cell?.n ?? 0}</small>
      </td>;
    })}</tr>)}</tbody>
  </table></div>;
}

export function TimingRadar({ rows, names = {} }: { rows: Timing[]; names?: Record<string,string> }) {
  const placebos = new Map(rows.filter(r => r.reaction_bars !== 1).map(r => [`${r.source}/${r.target}/${r.reaction_bars}`, r.correlation]));
  const immediate = rows.filter(r => r.reaction_bars === 1 && r.correlation != null)
    .sort((a,b) => Math.abs(b.correlation ?? 0) - Math.abs(a.correlation ?? 0)).slice(0,12);
  return <section className="pnl xasset-panel">
    <h2>One-bar reaction diagnostic</h2>
    <p className="muted">Not executable. Descriptive timing only: negative lag and simultaneous returns are comparison diagnostics.</p>
    {immediate.length ? <div className="xasset-scroll"><table className="t">
      <thead><tr>{["Source → target", "Next bar r", "Simultaneous r", "Reverse-time r", "Paired bars"].map(h => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{immediate.map(r => <tr key={`${r.source}/${r.target}`}>
        <td>{names[r.source] ?? r.source} → {names[r.target] ?? r.target}</td><td>{signed(r.correlation)}</td>
        <td>{signed(placebos.get(`${r.source}/${r.target}/0`))}</td><td>{signed(placebos.get(`${r.source}/${r.target}/-1`))}</td><td>{r.n}</td>
      </tr>)}</tbody>
    </table></div> : <p>No matched return pairs available for this window.</p>}
  </section>;
}

export function RelationshipGraph({ edges, names = {} }: { edges: Edge[]; names?: Record<string,string> }) {
  const grouped = new Map<string,{ sources: Set<string>; target: string; lag: number }>();
  for (const e of edges) {
    if (e.state !== "VALIDATED") continue;
    if (!grouped.has(e.id)) grouped.set(e.id,{ sources:new Set(),target:e.target,lag:e.lag_bars });
    grouped.get(e.id)?.sources.add(e.source);
  }
  const visible = [...grouped].slice(0,24);
  return <div>
    <h3>Validated information edges</h3>
    {visible.length ? <ul aria-label="Directed relationships">{visible.map(([id,e]) => <li key={id}>
      <strong>{[...e.sources].map(s => names[s] ?? s).join(" + ")}</strong> → <strong>{names[e.target] ?? e.target}</strong>
      {` · ${e.lag} bars${e.sources.size > 1 ? " · joint sources" : ""}`}
    </li>)}</ul> : <p className="muted">No validated edges to display.</p>}
  </div>;
}

export function ShadowPanel({ predictions, performance, status, names = {}, predictionState, performanceState }:
  { predictions: Prediction[]; performance: ShadowPerformance[]; status: string; names?: Record<string, string>;
    predictionState?: string; performanceState?: string }) {
  const pct = (value: number | null) => value == null ? "—" : `${signed(value * 100, 3)}%`;
  const empty = (state: string | undefined, noun: string, fallback: string) =>
    state === "UNAVAILABLE" ? `${noun} unavailable.` : state === "NOT_QUALIFIED" ?
      "Market forecasting policy is not qualified." : state === "DATA_STALE" ?
        `${noun} cannot be confirmed with stale or missing data.` : fallback;
  return <section className="pnl xasset-panel">
    <h2>Shadow forecasts <span className="xasset-tag">{status}</span></h2>
    <p className="muted">A log-return forecast is not a probability, an executable price or a trade.</p>
    {predictions.length ? <div className="xasset-scroll"><table className="t">
      <thead><tr>{["Target", "Issued (UTC)", "Entry → end (UTC)", "Forecast", "Baseline", "Realized", "Status"].map(t => <th key={t}>{t}</th>)}</tr></thead>
      <tbody>{predictions.map(p => <tr key={p.id}><td>{names[p.target] || p.target} · v{p.version}</td>
        <td>{utc(p.issued)}</td><td>{utc(p.entry)} → {utc(p.exit)}</td><td>{pct(p.forecast_return)}
          {p.empirical_return_interval && <div className="muted" title={`Empirical developmental residuals, n=${p.residual_n}; coverage not guaranteed`}>
            {p.empirical_return_interval.map(pct).join(" to ")}
          </div>}</td>
        <td>{pct(p.baseline_return)}</td><td>{pct(p.actual_return)}</td><td>{p.status}</td></tr>)}</tbody>
    </table></div> : <p>{empty(predictionState, "Forecast history", "No shadow forecast recorded for this selection.")}</p>}
    <h3>Measured shadow performance</h3>
    {performance.length ? <div className="xasset-scroll"><table className="t">
      <thead><tr>{["Target", "Issued", "Scored", "Missing", "MSE skill vs. frozen baseline", "Drift"].map(t => <th key={t}>{t}</th>)}</tr></thead>
      <tbody>{performance.map(p => <tr key={`${p.rule}/${p.evidence}`}><td>{names[p.target] || p.target} · v{p.version}</td>
        <td>{p.issued}</td><td>{p.scored}</td><td>{p.missing}</td><td>{pct(p.mse_skill)}</td>
        <td>{p.degraded ? "Suspended" : "No suspension"}</td></tr>)}</tbody>
    </table></div> : <p className="muted">{empty(performanceState, "Evaluation history", "No evaluation results for this selection.")}</p>}
  </section>;
}

export function BreakPanel({ events, names = {}, unavailable = false }:
  { events: Break[]; names?: Record<string, string>; unavailable?: boolean }) {
  return <section className="pnl xasset-panel">
    <h2>Correlation breaks</h2>
    <p className="muted">Exploratory changes in simultaneous correlation, not predictive. Intervals are not adjusted for multiple comparisons.</p>
    {events.length ? <div className="xasset-scroll"><table className="t">
      <thead><tr>{["Pair", "Frame", "Reference r", "Recent r", "Paired counts", "Difference interval", "Observed (UTC)"].map(t => <th key={t}>{t}</th>)}</tr></thead>
      <tbody>{events.map(e => <tr key={`${e.source}/${e.target}/${e.recent_end}`}>
        <td>{names[e.source] ?? e.source} / {names[e.target] ?? e.target}</td><td>{frame(e.minutes)}</td>
        <td>{signed(e.reference_r)}</td><td>{signed(e.recent_r)}</td><td>{e.reference_n} / {e.recent_n}</td>
        <td>{e.delta_ci95.map(x => signed(x)).join(" to ")}</td><td>{utc(e.observed_at)}</td></tr>)}</tbody>
    </table></div> : <p>{unavailable ? "Correlation break history unavailable." :
      "No correlation break recorded for this selection at the collector timeframe."}</p>}
  </section>;
}

export function XAssetView() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [quality, setQuality] = useState<Quality[]>([]);
  const [heatmap, setHeatmap] = useState<Correlation[]>([]);
  const [timing, setTiming] = useState<Timing[]>([]);
  const [edges,setEdges] = useState<Edge[]>([]);
  const [events, setEvents] = useState<Shock[]>([]);
  const [breaks, setBreaks] = useState<Break[]>([]);
  const [relationships, setRelationships] = useState<Relationship[]>([]);
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [performance, setPerformance] = useState<ShadowPerformance[]>([]);
  const [predictionState, setPredictionState] = useState<string>();
  const [performanceState, setPerformanceState] = useState<string>();
  const [panelFailures, setPanelFailures] = useState<string[]>([]);
  const [snapshotReady, setSnapshotReady] = useState(false);
  const [macro, setMacro] = useState<Macro | null>(null);
  const [ablation, setAblation] = useState<Ablation | null>(null);
  const [registryStatus, setRegistryStatus] = useState("");
  const [runs, setRuns] = useState<Run[]>([]);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [selected, setSelected] = useState("");
  const [method, setMethod] = useState("pearson");
  const [windowBars, setWindowBars] = useState("160");
  const [minutes, setMinutes] = useState("");
  const [assetClass, setAssetClass] = useState("");
  const [decision, setDecision] = useState("");
  const [error, setError] = useState("");
  const [overviewCurrent, setOverviewCurrent] = useState(false);
  const [notice, setNotice] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const idem = useRef<{ key: string; spec: string } | null>(null);
  useEffect(() => {
    let active = true;
    let inFlight: AbortController | null = null;
    const update = async () => {
      if (inFlight) return;
      const ac = new AbortController();
      inFlight = ac;
      const deadline = setTimeout(() => ac.abort(), 5000);
      const opt = { signal: ac.signal };
      try {
        const info = await api<Overview>(`${BASE}/overview`, opt);
        if (!active) return;
        setOverview(info);
        setOverviewCurrent(true);
        if (info.mode === "DISABLED" || info.mode === "UNAVAILABLE") {
          setError("");
          return;
        }
        const q = new URLSearchParams({ method, window: windowBars, minutes: minutes || String(info.minutes || 5) });
        const failures: string[] = [];
        const read = <T,>(name: string, path: string, fallback: T) => api<T>(`${BASE}/${path}`, opt).catch(() => {
          failures.push(name); return fallback;
        });
        const [data, matrix, shocks, queue, evidence, registry, shadow, shadowPerformance, context, breaks, comparison, radar, graph] = await Promise.all([
          read<Items<Quality>>("data quality", `data-quality?${q}`, { items: [] }),
          read<Items<Correlation>>("correlations", `correlations?${q}`, { items: [] }),
          read<Items<Shock>>("shocks", "events", { items: [] }),
          read<Items<Run>>("campaign list", "research/runs", { items: [] }),
          selected ? read<Detail | null>("campaign detail", `research/runs/${selected}`, null) : Promise.resolve(null),
          read<ShadowData<Relationship>>("registry", "relationships", { items: [], status: "REGISTRY_UNAVAILABLE" }),
          read<ShadowData<Prediction>>("predictions", "predictions", { items: [], status: "UNAVAILABLE" }),
          read<ShadowData<ShadowPerformance>>("performance", "performance", { items: [], status: "UNAVAILABLE" }),
          read<Macro>("macro", "macro", { status: "UNAVAILABLE", item: null }),
          read<Items<Break>>("correlation breaks", "breaks", { items: [] }),
          read<Ablation>("ablation", "ablation", { status: "UNAVAILABLE" }),
          read<Items<Timing>>("reaction diagnostic", `timing?${q}`, { items: [] }),
          read<Items<Edge>>("graph", "graph", { items: [] }),
        ]);
        if (!active) return;
        setOverview(info); setQuality(data.items); setHeatmap(matrix.items); setEvents(shocks.items);
        setRuns(queue.items); setDetail(evidence); setRelationships(registry.items); setRegistryStatus(registry.status);
        setError(failures.sort().join(", "));
        setPanelFailures(failures);
        setSnapshotReady(true);
        setPredictionState(shadow.status); setPerformanceState(shadowPerformance.status);
        setPredictions(shadow.items); setPerformance(shadowPerformance.items); setMacro(context); setBreaks(breaks.items);
        setAblation(comparison);
        setTiming(radar.items); setEdges(graph.items);
      } catch (e) {
        if (active) {
          setOverviewCurrent(false);
          setError(e instanceof Error ? e.message : "XASSET unavailable");
        }
      } finally {
        clearTimeout(deadline);
        inFlight = null;
      }
    };
    void update();
    const poll = setInterval(() => { if (!document.hidden) void update(); }, 6000);
    return () => { active = false; inFlight?.abort(); clearInterval(poll); };
  }, [selected, minutes, method, windowBars, refresh]);

  const controlsReady = overviewCurrent && !!overview?.controls && !submitting;
  const archiveMode = overview?.collection?.status === "ARCHIVE_ONLY";
  const archive = overview?.archive_research;

  async function launch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!controlsReady || !overview?.market || (archiveMode && !archive)) return;
    const values = new FormData(event.currentTarget, (event.nativeEvent as SubmitEvent).submitter);
    const entire = values.get("scope") === "archive";
    if (entire && !archive?.full_available) return;
    const budget = Number(values.get("budget"));
    const spec = entire ? { scope: "archive", budget } : { days: Number(values.get("days")), budget };
    const serialized = JSON.stringify(spec);
    if (idem.current?.spec !== serialized) idem.current = { key: crypto.randomUUID(), spec: serialized };
    setSubmitting(true); setNotice("");
    try {
      const result = await post<{ id: string }>(`${BASE}/research/runs`, { ...spec, request_key: idem.current.key });
      idem.current = null;
      setSelected(result.id); setRefresh(n => n + 1);
      setNotice(archiveMode ? "Campagne ouverte. Une recherche identique déjà enregistrée est réutilisée." :
        "Campaign submitted. Only available broker history is evaluated.");
    } catch (e) { setNotice(e instanceof Error ? e.message : "Campaign could not be submitted"); }
    finally { setSubmitting(false); }
  }

  async function control(id: string, action: string) {
    if (!controlsReady) return;
    setSubmitting(true); setNotice("");
    try { await post(`${BASE}/research/runs/${id}/${action}`); setRefresh(n => n + 1); }
    catch (e) { setNotice(e instanceof Error ? e.message : "Command refused"); }
    finally { setSubmitting(false); }
  }

  const names = Object.fromEntries(quality.map(x => [x.instrument_id, x.provider_symbol]));
  const visible = quality.filter(x => !assetClass || x.asset_class === assetClass);
  const filtered = new Set(visible.map(x => x.instrument_id));
  const visibleEvents = events.filter(x => !assetClass || filtered.has(x.symbol));
  const matchingEdges = new Set(edges.filter(e => filtered.has(e.source) || filtered.has(e.target)).map(e => e.id));
  const failed = (name: string) => panelFailures.includes(name);
  const d = detail?.run.id === selected ? detail : null;
  const recorded = new Map(d?.experiments.map(e => [e.signature, e]));
  if (!overview) return <div className="empty" role="status">{error || "Loading XASSET…"}</div>;
  return <main className="xasset">
    <XAssetStatus overview={overview} />
    {error && <p role="alert">Refresh unavailable: {error}. Last displayed snapshot may be stale.</p>}
    {["RESEARCH", "SHADOW"].includes(overview.mode) && !snapshotReady && <p role="status">Loading XASSET observations…</p>}
    {["RESEARCH", "SHADOW"].includes(overview.mode) && snapshotReady && <>
      <section className="pnl xasset-panel">
        <h2>Market overview <span className="xasset-tag">MT5 demo · read-only</span></h2>
        <div className="xasset-controls">
          <label>Timeframe <select value={minutes} onChange={e => setMinutes(e.target.value)}><option value="">Collector ({frame(overview.minutes || 5)})</option>
            {[1, 5, 15, 60, 240].map(n => <option value={n} key={n}>{frame(n)}</option>)}</select></label>
          <label>Asset class <select value={assetClass} onChange={e => setAssetClass(e.target.value)}><option value="">All</option>
            {[...new Set(quality.map(x => x.asset_class))].sort().map(x => <option key={x}>{x}</option>)}</select></label>
          <label>Correlation <select value={method} onChange={e => setMethod(e.target.value)}><option value="pearson">Pearson</option><option value="spearman">Spearman</option></select></label>
          <label>Window <select value={windowBars} onChange={e => setWindowBars(e.target.value)}>{[80, 160, 320, 1000].map(x => <option key={x} value={x}>{x} intervals</option>)}</select></label>
        </div>
        <p className="muted">Bar times in UTC. Broker clock: {overview.collection?.broker_timezone ?? "unavailable"}.
          Unobserved intervals include scheduled closures; they are not filled.</p>
        {overview.collection_provenance === "MT5_HISTORY_RPC_WITH_ACTUAL_RECEIPT_TIME" && <p className="muted">
          MT5 history requests retrieve closed bars. The journal records when each bar was first received, including backfill.
        </p>}
        {failed("data quality") ? <p>Data quality unavailable.</p> : !visible.length ?
          <p>No observed data for this selection.</p> : <div className="xasset-scroll"><table className="t">
          <thead><tr>{["Exact symbol", "Class / type", "State", "Latest close (UTC)", "Log return", "Bars / gaps", "Structure / volatility"].map(x => <th key={x}>{x}</th>)}</tr></thead>
          <tbody>{visible.map(x => <tr key={x.instrument_id}><td>{x.provider_symbol}</td><td>{x.asset_class} / {x.market_type}</td>
            <td>{x.state}{overview.minutes === Number(minutes || overview.minutes) && overview.collection?.instruments?.[x.instrument_id]?.status === "PARTIAL" ? " · partial collection" : ""}</td>
            <td>{utc(x.latest_close_epoch)}</td><td>{x.latest_return == null ? "—" : `${signed(x.latest_return * 100, 3)}%`}</td>
            <td>{x.bars_in_window} / {x.unobserved_intervals}</td><td>{x.regime.trend} / {x.regime.vol}</td></tr>)}</tbody>
        </table></div>}
      </section>
      <section className="pnl xasset-panel"><h2>Correlation heatmap</h2>
        {failed("correlations") ? <p>Correlations unavailable.</p> :
          <Heatmap rows={heatmap.filter(x => !assetClass || filtered.has(x.source) && filtered.has(x.target))} names={names} />}
      </section>
      <TimingRadar rows={timing.filter(x => !assetClass || filtered.has(x.source) && filtered.has(x.target))} names={names} />
      <BreakPanel events={breaks.filter(x => !assetClass || filtered.has(x.source) && filtered.has(x.target))}
        unavailable={failed("correlation breaks")} names={names} />
      {macro && macro.status !== "DISABLED" && <section className="pnl xasset-panel">
        <h2>U.S. Treasury curve <span className="xasset-tag">{macro.status}</span></h2>
        {macro.item ? <><p>2Y {macro.item.years_2.toFixed(2)}% · 10Y {macro.item.years_10.toFixed(2)}% ·
          30Y {macro.item.years_30.toFixed(2)}% · 2s10s {signed(macro.item.curve_2s10s_bp, 1)} bp</p>
          <p className="muted">{macro.item.source} · daily observation dated {macro.item.effective_date} ·
            retrieved {utc(macro.item.available_at)} UTC. No intraday or historical model input.</p></> :
           <p>{failed("macro") ? "Treasury feed unavailable." : "No Treasury observation available."}</p>}
      </section>}
      <section className="pnl xasset-panel"><h2>Market shocks</h2>
        {failed("shocks") ? <p>Shock history unavailable.</p> : visibleEvents.length ? <ul>{visibleEvents.map(x => <li key={x.id}>
          {names[x.symbol] ?? x.symbol} · {utc(x.bar_end)} UTC · return {signed(x.return * 100, 3)}% · robust z {signed(x.robust_z)} · observed {utc(x.observed_at)} UTC
        </li>)}</ul> : <p className="muted">No persisted shocks for this selection. A shock is not a forecast.</p>}
      </section>
      <section className="pnl xasset-panel"><h2>Independent relationship registry</h2>
        {failed("graph") ? <p>Relationship graph unavailable.</p> :
          <RelationshipGraph edges={edges.filter(e => !assetClass || matchingEdges.has(e.id))} names={names} />}
        {registryStatus === "REGISTRY_UNAVAILABLE" ? <p>Validation vault unavailable.</p> :
          registryStatus === "REGISTRY_NOT_CONFIGURED" ? <p>No validation vault is configured.</p> :
          registryStatus === "DEVELOPMENT_ONLY" ? <p>Holdout evidence is not exposed in research mode.</p> :
          !relationships.length ? <p className="muted">No prospective verdicts. Candidate experiments are shown below, not in this graph.</p> :
          <ul>{relationships.filter(r => !assetClass || filtered.has(r.rule.target) ||
            r.rule.sources.some(s => filtered.has(s))).map(r => <li key={r.id}>
            <details><summary>{r.rule.sources.map(s => names[s] ?? s).join(" + ")} → {names[r.rule.target] ?? r.rule.target}
              {" · "}{r.state} · v{r.version}</summary>
              <p>Delay {r.rule.minutes * r.rule.lag_bars}m · horizon {r.rule.minutes * r.rule.horizon_bars}m ·
                n={r.evidence.n} · BY q={r.evidence.q_by.toPrecision(3)} · expires {utc(r.expires)} UTC</p>
              <p>Evidence <code>{r.evidence.evidence_id}</code></p>
            </details>
          </li>)}</ul>}
      </section>
      <ShadowPanel predictions={predictions.filter(x => !assetClass || filtered.has(x.target))}
         performance={performance.filter(x => !assetClass || filtered.has(x.target))} status={overview.signal_status}
         predictionState={predictionState} performanceState={performanceState} names={names} />
      {ablation && <section className="pnl xasset-panel">
        <h2>Model comparison <span className="xasset-tag">{ablation.status}</span></h2>
        {!!ablation.blockers?.length && <ul>{ablation.blockers.map(b => <li key={b}>{b.replaceAll("_", " ").toLowerCase()}</li>)}</ul>}
      </section>}
      <section className="pnl xasset-panel">
        <h2>Research agent <span className="xasset-tag">developmental evidence only</span></h2>
        {overview.automatic_research && <p className="muted">Automatic scheduling: {overview.automatic_research.status}
          {overview.automatic_research.start != null && ` · ${utc(overview.automatic_research.start)} to ${utc(overview.automatic_research.stop)} UTC`}</p>}
        {archiveMode && (archive ? <p className="muted">Archive disponible : {utc(archive.first_start)} → {utc(archive.last_close)} UTC.
          La recherche en jours se termine à la dernière bougie disponible, pas aujourd’hui.
          {!archive.full_available && " L’archive entière dépasse les limites de recherche ou contient une période réservée."}</p> :
          <p>Aucune bougie d’archive disponible pour la recherche.</p>)}
        {overview.controls && <form className="xasset-controls" onSubmit={launch}>
          <label>{archiveMode ? "Jours d’archive" : "Completed UTC days"} <input name="days" type="number" min={1} max={Math.min(60, Math.floor(20000 * (overview.minutes || 5) / 1440))} defaultValue={3} required /></label>
          <label>Experiment budget <input name="budget" type="number" min={1} max={32} defaultValue={12} required /></label>
          <button type="submit" className="btn" disabled={!controlsReady || !overview.market || (archiveMode && !archive)}>Start research</button>
          {archiveMode && <button type="submit" name="scope" value="archive" formNoValidate className="btn"
            disabled={!controlsReady || !archive?.full_available}>Analyser toute l’archive</button>}
        </form>}
        {overview.controls && !overviewCurrent && <p>Research commands unavailable until the overview refreshes.</p>}
        {notice && <p role="status">{notice}</p>}
        <label>Campaign <select value={selected} onChange={e => setSelected(e.target.value)}><option value="">Select a campaign</option>
          {runs.map(r => <option key={r.id} value={r.id}>{utc(r.protocol.start)} · {frame(r.protocol.minutes)} · {r.status} · {r.id.slice(0, 8)}</option>)}</select></label>
        {d && <>
          <p>{d.run.status} · {d.run.stage} · {d.experiments.length}/{d.run.protocol.budget} attempted{d.run.summary ? ` · ${d.run.summary.reason}` : ""}</p>
          {overview.controls && ["RUNNING", "PAUSED"].includes(d.run.status) && <div className="xasset-controls">
            {(d.run.status === "RUNNING" ? ["pause", "cancel"] : ["resume", "cancel"]).map(a => <button key={a} type="button" className="btn"
              onClick={() => void control(d.run.id, a)} disabled={!controlsReady}>{a}</button>)}
          </div>}
          {d.run.manifest && <details><summary>Data and code manifest · {d.run.manifest.screen_trials} screening trials</summary>
            <p>Data <code>{d.run.manifest.data_sha256}</code></p><p>Code <code>{d.run.manifest.code_sha256}</code></p></details>}
          <h3>Experiment history / lead–lag radar</h3>
          <label>Decision <select value={decision} onChange={e => setDecision(e.target.value)}>
            <option value="">All</option><option>CANDIDATE</option><option>REJECTED</option>
            <option value="INSUFFICIENT_DATA">Pas assez de données pour juger</option><option>PENDING</option>
          </select></label>
          <div className="xasset-scroll"><table className="t">
            <thead><tr>{["Sources → target", "Delay / horizon", "Origin", "State", "OOS n", "MSE skill", "Challenge"].map(t => <th key={t}>{t}</th>)}</tr></thead>
            <tbody>{d.hypotheses.map(h => {
              const e = recorded.get(h.signature);
              const state = experimentVerdict(e);
              if (decision && state !== decision) return null;
              return <tr key={h.signature}><td><details><summary>{h.rule.sources.map(s => names[s] ?? s).join(" + ")} → {names[h.rule.target] ?? h.rule.target}</summary>
                <p>{h.rule.conditions.map(c => `${c.symbol} ${c.feature} ${c.operator} ${c.value}`).join(" AND ") || "No trigger condition"}</p>
                <p>Controls: {h.controls.join(", ") || "none"}</p>
                {h.control_basis && <p>Control selection: {h.control_basis}{h.control_rationale ? ` · ${h.control_rationale}` : ""}</p>}
                {h.prior_development && <p>Earlier, non-overlapping development: {h.prior_development.count} attempts · latest {h.prior_development.last_decision} · {utc(h.prior_development.last_stop)} UTC</p>}
                {e?.reused_from && <p>Exact trial reused without re-scoring · source run <code>{e.reused_from.run}</code></p>}
                {e?.evidence.improvement_ci95 && <p>95% paired MSE difference interval: {e.evidence.improvement_ci95.map(v => v.toExponential(3)).join(" to ")}</p>}
              </details><DiscoveryCoverage coverage={h.discovery_coverage} /></td>
              <td>{h.rule.minutes * h.rule.lag_bars}m / {h.rule.minutes * h.rule.horizon_bars}m</td>
              <td>{h.origin}</td><td>{verdictLabel(state)}</td><td>{e?.evidence.n ?? "—"}</td>
              <td>{e?.evidence.mse_skill == null ? "—" : `${signed(e.evidence.mse_skill * 100, 3)}%`}</td>
              <td>{e?.evidence.challenge.join(", ") || "—"}</td></tr>;
            })}</tbody>
          </table></div>
          <details><summary>Campaign journal</summary><ul>{d.audit.map((a, i) => <li key={i}>{utc(a.stamp)} UTC · {a.action} · {a.state}</li>)}</ul></details>
        </>}
      </section>
    </>}
  </main>;
}
