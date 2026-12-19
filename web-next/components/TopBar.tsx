"use client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  ArrowLeftRight, ChartNoAxesCombined, FlaskConical, KeyRound, LayoutGrid, Newspaper, OctagonX, ScrollText, Search, ShieldCheck, SlidersHorizontal, Workflow,
} from "lucide-react";
import { post, RESEARCH_LAB_HREF } from "@/lib/api";
import { loadOverview, requestStopAll, selectSymbol, selectTf } from "@/lib/data";
import { getState, setState, useStore, venueOf } from "@/lib/store";
import { age, quoteStatus, short } from "@/lib/format";
import { CoinLogo, ModelLogo, Seg, Switch, VenueLogo } from "./ui";
import { TradeSoundControl } from "./TradeSoundControl";

const CITIES: [string, string][] = [["New York", "America/New_York"], ["London", "Europe/London"], ["Dubai", "Asia/Dubai"], ["Mumbai", "Asia/Kolkata"],
  ["Singapore", "Asia/Singapore"], ["Hong Kong", "Asia/Hong_Kong"], ["Tokyo", "Asia/Tokyo"], ["Sydney", "Australia/Sydney"], ["UTC", "UTC"]];

export function useNow(ms = 1000) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), ms);
    return () => clearInterval(id);
  }, [ms]);
  return now;
}

/** The Calibrain Harness mark (same geometry as docs/brand): a flat-capped C and the one calibrated point that closes it. */
function BrandMark() {
  return (
    <svg className="brand-svg" viewBox="0 0 64 64" width="24" height="24" aria-hidden="true">
      <path d="M 46.849 17.151 A 21 21 0 1 0 46.849 46.849" fill="none" stroke="#FFFFFF" strokeWidth="8" strokeLinecap="butt" />
      <rect x="49" y="28" width="8" height="8" fill="#FF8A1F" />
    </svg>
  );
}

const PLACEHOLDER = "Broker symbol or command (EURUSD.pro, ASK, EVAL)";

const VIEWS = [
  ["mon", "F1", "Monitor", LayoutGrid], ["eval", "F2", "Evaluate", ChartNoAxesCombined], ["valid", "F6", "Validation", ShieldCheck],
  ["backtest", "F7", "Backtest", ChartNoAxesCombined],
  ["xasset", "XASSET", "XASSET", Workflow],
  ["trades", "F3", "Trades", ArrowLeftRight], ["news", "F4", "News", Newspaper], ["log", "F5", "Log", ScrollText],
] as const;

/** Header: brand, the symbol / command field, the screens, and the switches that change what the bot does. */
export function AppHeader() {
  const symbol = useStore((s) => s.symbol);
  const ov = useStore((s) => s.ov);
  const view = useStore((s) => s.view);
  const hint = useStore((s) => s.cmdHint);
  const input = useRef<HTMLInputElement>(null);

  const flash = (txt: string) => {
    setState({ cmdHint: txt });
    setTimeout(() => setState({ cmdHint: null }), 2500);
  };

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const raw = (input.current?.value || "").trim().toUpperCase();
    if (input.current) input.current.value = "";
    if (!raw) return;
    const syms: string[] = ov?.settings.symbols || [];
    const sym = syms.find((s) => s.toUpperCase() === raw);
    const tfm = ({ "1M": "1", "5M": "5", "15M": "15", "1H": "60", "4H": "240" } as Record<string, string>)[raw];
    const pc = raw.match(/^(?:POS|MAXPOS)\s+(\d+)$/);
    const ttf = raw.match(/^(?:TF|TRADE)\s+(1M|5M|15M|1H)$/);
    const views: Record<string, any> = { MON: "mon", EVAL: "eval", VALID: "valid", VAL: "valid", BACKTEST: "backtest", XASSET: "xasset", TRD: "trades", TRADES: "trades", NEWS: "news", N: "news", LOG: "log" };
    if (pc) return setPosCap(Number(pc[1]));
    if (ttf) return setState({ modal: { kind: "tf", data: ({ "1M": "1", "5M": "5", "15M": "15", "1H": "60" } as any)[ttf[1]] } });
    if (sym) return selectSymbol(sym);
    if (tfm) return selectTf(tfm);
    if (views[raw]) return setState({ view: views[raw] });
    if (raw === "ASK" || raw === "PRB") return ask(raw === "PRB");
    if (raw === "KEYS") return setState({ modal: { kind: "keys" } });
    if (raw === "STRAT" || raw === "STRATEGY") return setState({ modal: { kind: "strategy" } });
    if (["CONFIG", "CFG", "SET", "SETTINGS", "PREFS", "VENUE"].includes(raw)) return setState({ modal: { kind: "config" } });
    if (raw === "UNIV" || raw === "SYMBOLS" || raw === "SYM") return setState({ modal: { kind: "universe" } });
    if (raw === "HELP" || raw === "?") return setState({ modal: { kind: "help" } });
    flash(`Unknown command "${raw}". Type HELP for the list.`);
  };


  return (
    <header className="app-header">
      <div className="brand" title="Calibrain Harness: forward-testing harness for classification models">
        <BrandMark />
        <span className="brand-name">Calibrain <i>Harness</i></span>
        <span className="brand-tag">beta</span>
      </div>
      <form className="cmd" autoComplete="off" onSubmit={onSubmit} role="search">
        <Search className="search-ic" size={15} strokeWidth={1.6} aria-hidden="true" />
        {symbol && <span className="cmd-sec"><CoinLogo symbol={symbol} size={16} />{short(symbol)}</span>}
        <input id="cmd" ref={input} spellCheck={false} placeholder={hint ?? PLACEHOLDER} aria-label="Symbol or command" />
        <span className="kbd" aria-hidden="true">/</span>
        <button className="go" type="submit">Go</button>
      </form>
      <nav className="nav-tabs" aria-label="Screens">
        {VIEWS.map(([v, k, l, Icon]) => (
          <button key={v} type="button" className={`tab${view === v ? " on" : ""}`} aria-current={view === v ? "page" : undefined}
            onClick={() => setState({ view: v })} data-tip={`${l} (${k})`}>
            <Icon size={15} strokeWidth={1.6} aria-hidden="true" />{l}
          </button>
        ))}
        <a className="tab" href={RESEARCH_LAB_HREF} data-tip="Read-only research results">
          <FlaskConical size={15} strokeWidth={1.6} aria-hidden="true" />Research Lab
        </a>
      </nav>
      <div className="cmd-right">
        <TradeSoundControl />
        <button className="iconbtn" type="button" onClick={() => setState({ modal: { kind: "keys" } })} aria-label="API keys" data-tip="API keys">
          <KeyRound size={16} strokeWidth={1.6} />
        </button>
        <button className="btn danger" type="button" onClick={onKill} data-tip="Stop Auto-trade and close tracked bot positions only. Manual positions and broker pending orders are not changed.">
          <OctagonX size={15} strokeWidth={1.7} aria-hidden="true" />Stop all
        </button>
      </div>
    </header>
  );
}

async function onTrading(on: boolean) {
  const ov = getState().ov;
  if (on && !confirm(`Turn on auto-trade: the bot will place orders on your ${venueOf(ov?.settings).label} account (demo funds) when ${ov?.kairos?.label || "model"} signals pass all gates.`)) return;
  try {
    await post("/api/trading", { enabled: on });
  } catch (err: any) {
    alert(err.message);
  }
  loadOverview();
}
async function onExplore(on: boolean) {
  const ov = getState().ov;
  if (on && !confirm(`Explore mode: trade the model's preferred side even when the strict gates say the edge is unproven.\n\nRisk per exploration trade: ${ov?.settings.explore_risk_pct ?? 0.1}% of equity. Safety gates still apply. Orders are only placed while auto-trade is also on.`)) return;
  try { await post("/api/settings", { exploration_mode: on }); } catch (err: any) { alert(err.message); }
  loadOverview();
}
async function onKill() {
  const ov = getState().ov;
  if (confirm(`Stop Auto-trade and close tracked bot positions on ${venueOf(ov?.settings).name}?\nManual positions and broker pending orders are not changed.`)) {
    const result = await requestStopAll();
    if (result.result && !result.result.ok) alert("Trading stopped. Some positions could not be closed; check the MT5 terminal.");
    loadOverview();
  }
}

export async function ask(probe: boolean) {
  const sym = getState().symbol;
  if (!sym) return;
  setState({ cmdHint: `Asking the model about ${short(sym)}${probe ? " with probes" : ""}…` });
  try {
    const result = await post("/api/decide", { symbol: sym, probe });
    if (result.skipped) {
      setState({ cmdHint: result.message ?? "Analysis skipped: check the Log for freshness, bar-close or budget limits. No order sent." });
      return;
    }
    setState({ cmdHint: "Analysis complete. No order sent (manual analysis only)." });
  } catch (e: any) {
    alert(e.message);
    setState({ cmdHint: null });
  }
}

export async function setPosCap(v?: number) {
  const st = getState().ov?.settings;
  if (!st) return;
  let n = v;
  if (n == null) {
    const r = prompt(`Max open positions (1–50). Now ${st.max_positions}.\nOnly affects new entries; open positions stay as they are.\nOne position per symbol, so with ${st.symbols.length} symbols at most ${st.symbols.length} can be open.`, String(st.max_positions));
    if (r == null) return;
    n = Number(r);
  }
  try {
    await post("/api/settings", { max_positions: n });
    await loadOverview();
  } catch (e: any) {
    alert(e.message);
  }
}

/** Second row: what the bot trades on and with (timeframe, model, strategy, venue). */
export function ControlBar() {
  const st = useStore((s) => s.ov?.settings);
  if (!st) return null;
  const v = venueOf(st);
  const explore = !!st.exploration_mode, trading = !!st.trading_enabled;
  const hold = st.horizon_minutes >= 60 ? `${st.horizon_minutes / 60}h` : `${st.horizon_minutes}m`;
  return (
    <div className="ctlbar">
      <span className="ctl" data-tip="How often the model is asked and trades are decided. The chart buttons only change the view.">
        <span className="ctl-l">Trade every</span>
        <Seg label="Trading timeframe" value={st.decision_tf as string} onChange={(tf) => tf !== st.decision_tf && setState({ modal: { kind: "tf", data: tf } })}
          options={Object.entries<any>(st.tf_profiles).map(([tf, p]) => ({ v: tf, label: p.label.toLowerCase(),
            tip: `${p.label}: decide every ${p.label} close, hold up to ${p.horizon_minutes}m, stop from ${p.atr_tf}m ATR, ~${p.required_rph} model requests/h` }))} />
        <span className="ctl-h">hold ≤ {hold}, stop from {st.atr_tf}m ATR</span>
      </span>
      <ModelSwitch />
      <span className="grow" />
      <label className={`toggle-field${explore ? " on-accent" : ""}`} data-tip="Exploration: trade the model's preferred side even when strict quality gates block it, at reduced risk. Safety gates still apply.">
        Explore
        <Switch checked={explore} onChange={onExplore} label="Explore mode" tone="accent" size="sm" />
      </label>
      <label className={`toggle-field${trading ? " on-ok" : ""}`} data-tip={`Allow the bot to place orders on your ${venueOf(st).label} account`}>
        Auto-trade
        <Switch checked={trading} onChange={onTrading} label="Auto-trade" tone="ok" size="sm" />
      </label>

      <button className="btn sm" type="button" onClick={() => setState({ modal: { kind: "strategy" } })}
        data-tip="Brackets, entries, mirror averaging, trade trigger, filters, sizing, drift action">
        <Workflow size={14} strokeWidth={1.6} aria-hidden="true" />Strategy
      </button>
      <button className="btn sm" type="button" onClick={() => setState({ modal: { kind: "config" } })}
        data-tip="MT5 broker costs, risk, signal gates and model budget">
        <SlidersHorizontal size={14} strokeWidth={1.6} aria-hidden="true" />Settings
      </button>
      <button type="button" className="venue-chip" onClick={() => setState({ modal: { kind: "config" } })}
        data-tip={`Market data and protected orders use MT5 MCP. Model ${st.model_id}. Read-only by default.`}>
        <VenueLogo size={20} />MT5 Demo
      </button>
    </div>
  );
}

/** Which classification model makes the decisions. Switching is only allowed while flat and starts a new run. */
function ModelSwitch() {
  const st = useStore((s) => s.ov?.settings);
  if (!st?.models) return null;
  const pick = async (model_id: string) => {
    if (model_id === st.model_id) return;
    const m = st.models[model_id];
    if (!m.configured) {
      alert("Add your OpenRouter API key under Keys first.");
      setState({ modal: { kind: "keys" } });
      return;
    }
    if (!confirm(`Switch to ${m.label} via OpenRouter (${m.model_id})?\n\nThe current run ends and a new run starts. Calibration uses this model's own history (0.5 prior if none). Wait for open bot trades and in-flight requests to finish first.`)) return;
    try {
      await post("/api/model", { model_id });
    } catch (e: any) {
      alert(e.message);
    }
    loadOverview();
  };
  return (
    <span className="ctl" data-tip="Classification model that answers the questions. Switching starts a new run.">
      <span className="ctl-l">OpenRouter</span>
      <Seg label="Model" value={st.model_id as string} onChange={pick}
        options={Object.entries<any>(st.models).map(([p, m]) => ({ v: p, label: <><ModelLogo provider="jev" size={15} />{m.label}</>,
          tip: `${m.label}, ${m.vendor}, ${m.model_id}${m.configured ? "" : ", no key yet"}` }))} />
    </span>
  );
}

export function Alerts({ research = false }: { research?: boolean }) {
  const ov = useStore((s) => s.ov);
  const sock = useStore((s) => s.socket.connected);
  if (!ov) return null;
  if (ov.session_mode === "xasset_archive_preview") return <div className="alerts"><div className="alert">
    <b>XASSET archive preview.</b> Using archived MT5 demo data, not a live feed. Jev and order execution are off.
  </div></div>;
  if (ov.session_mode === "xasset_demo_pilot") return <div className="alerts"><div className="alert">
    <b>XASSET isolated demo research.</b> MT5 is read-only. See quote freshness below. Jev and order execution are off.
  </div></div>;
  const a: React.ReactNode[] = [];
  const keys = (e: React.MouseEvent) => { e.preventDefault(); setState({ modal: { kind: "keys" } }); };
  if (ov.model_recovery) a.push(<div key="recovery" className="alert"><b>Historical positions block new decisions.</b> Only bot-owned positions on this MT5 account can be managed here; resolve foreign-venue positions externally.</div>);
  if (!research && !ov.kairos.configured) a.push(<div key="k" className="alert"><b>OpenRouter key not set.</b> Jev decisions are unavailable.<a href="#" onClick={keys}>Add key</a></div>);
  if (ov.kairos.last_error) a.push(<div key="ke" className="alert crit"><b>{ov.kairos.label || "Model"} error.</b> {ov.kairos.last_error}</div>);
  if (ov.account?.halted_reason) a.push(<div key="h" className="alert crit"><b>Trading halted.</b> {ov.account.halted_reason}</div>);
  if (ov.executor_error) a.push(<div key="x" className="alert crit"><b>MT5 MCP.</b> {ov.executor_error}<a href="#" onClick={keys}>Connection</a></div>);
  if (!sock) a.push(<div key="s" className="alert"><b>Live stream reconnecting.</b> Prices and the account update again as soon as the socket is back.</div>);
  return a.length ? <div className="alerts">{a}</div> : null;
}

export function StatusLine() {
  const ov = useStore((s) => s.ov);
  const sock = useStore((s) => s.socket);
  const symbol = useStore((s) => s.symbol);
  const mon = useStore((s) => s.mon);
  const now = useNow();
  const [fmt] = useState(() => Object.fromEntries(CITIES.map(([, tz]) =>
    [tz, new Intl.DateTimeFormat("en-GB", { timeZone: tz, hour: "2-digit", minute: "2-digit", hourCycle: "h23" })])));
  const [local, setLocal] = useState("");
  useEffect(() => setLocal(Intl.DateTimeFormat().resolvedOptions().timeZone), []);
  if (!ov) return <footer className="statusline" />;
  const d = ov.data, k = ov.kairos, a = ov.account, st = ov.settings;
  const row = mon?.rows.find((r: any) => r.symbol === symbol);
  const quote = quoteStatus(row, now);
  const Dot = ({ c }: { c: string }) => <span className={`dot ${c}`} />;
  const stale = sock.lastMsg ? (now - sock.lastMsg) / 1000 : null;
  const world = CITIES.map(([c, tz]) => `${c} ${local ? fmt[tz].format(now) : "--:--"}${tz === local ? " (local)" : ""}`).join("\n");
  return (
    <footer className="statusline">
      <span><Dot c={d.ws_connected ? "ok" : "bad"} />MT5 MCP <b>{d.ws_connected ? "polling" : "down"}</b> {Number(d.ws_messages).toLocaleString()} quotes</span>
      <span data-tip="Browser ⇄ harness WebSocket. Latency = server push time to screen.">
        <Dot c={sock.connected && stale !== null && stale < 3 ? "ok" : sock.connected ? "warn" : "bad"} />Stream <b>{sock.connected ? "live" : "down"}</b>
        {sock.latencyMs !== null && <> <b>{sock.latencyMs.toFixed(0)}</b> ms</>}
      </span>
      <span><Dot c={!k.configured ? "warn" : k.last_error ? "bad" : "ok"} />{k.label || "Model"} <b>{k.configured ? (k.last_error ? "error" : "ready") : "no key"}</b> {k.requests_last_hour}/{k.budget_per_hour} req/h</span>
      <span><Dot c={ov.executor_error ? "bad" : a?.private_stream ? "ok" : "warn"} />{venueOf(st).demo ? "Demo" : "Testnet"} <b>{ov.executor_error ? "offline" : a?.private_stream ? "streaming" : "polling"}</b>{a?.last_sync ? ` sync ${age(now / 1000 - a.last_sync)}` : ""}</span>
      {ov.run && <span data-tip={ov.run.name}>Run <b>{ov.run.id}</b></span>}
      <span>Mode <b className={a?.trading_enabled ? "up" : ""}>{a?.trading_enabled ? "auto-trade" : "watching"}</b>{st.exploration_mode && <b style={{ color: "var(--accent)" }}>+ explore</b>}</span>
      <span>Labelled <b>{ov.labelled_total}</b></span>
       <span>{short(symbol || "")} quote <b>{!row ? "unavailable" : quote.stale ? "stale / closed" : age(quote.age_s)}</b></span>
      <span className="clocks-mini" data-tip={world} suppressHydrationWarning>
        <span>NY <b>{local ? fmt["America/New_York"].format(now) : "--:--"}</b></span>
        <span>LDN <b>{local ? fmt["Europe/London"].format(now) : "--:--"}</b></span>
        <span>UTC <b>{new Date(now).toISOString().slice(11, 19)}</b></span>
      </span>
    </footer>
  );
}
