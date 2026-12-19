"use client";
import { useEffect, useState } from "react";
import { connectSocket, loadDecisions, loadMarket, loadMonitor, loadNews, loadOverview, loadPerf } from "@/lib/data";
import { getState, setState, useStore } from "@/lib/store";
import { Alerts, AppHeader, ControlBar, StatusLine } from "./TopBar";
import { MonitorView } from "./Monitor";
import { EvalView, LogView, NewsView, TradesView } from "./Views";
import { Modals } from "./Modals";
import { ValidationView } from "./Validation";
import { Tip } from "./Tip";
import { setExpanded } from "./ui";
import { QlibBacktest } from "./QlibBacktest";
import { XAssetView } from "./XAsset";
import { XAssetReplay } from "./XAssetReplay";
import { backtestShortcut } from "@/lib/qlib-backtest";

/** Polls only what has no push channel; everything that moves arrives over /ws. */
function every(ms: number, fn: () => Promise<unknown>) {
  const id = setInterval(() => {
    if (!document.hidden) fn().catch(() => {});
  }, ms);
  return () => clearInterval(id);
}

export default function Terminal() {
  const view = useStore((s) => s.view);
  const ready = useStore((s) => !!s.ov);
  const researchOnly = useStore((s) => ["xasset_archive_preview", "xasset_demo_pilot"].includes(s.ov?.session_mode));
  const archivePreview = useStore((s) => s.ov?.session_mode === "xasset_archive_preview");
  const [connectionError, setConnectionError] = useState(false);
  const [replay, setReplay] = useState(false);

  useEffect(() => {
    let stop: (() => void)[] = [];
    let active = true;
    let retry: ReturnType<typeof setTimeout> | undefined;
    const bootstrap = async () => {
      try { await loadOverview({ signal: AbortSignal.timeout(5000) }); }
      catch {
        if (active) { setConnectionError(true); retry = setTimeout(bootstrap, 5000); }
        return;
      }
      if (!active || ["xasset_archive_preview", "xasset_demo_pilot"].includes(getState().ov?.session_mode)) return;
      await Promise.all([loadMonitor(), loadMarket(), loadDecisions(), loadPerf(), loadNews()].map((p) => p.catch(() => {})));
      if (!active) return;
      stop = [
        connectSocket(),
        every(10_000, loadOverview), // settings, budgets, labelled count (account itself is pushed)
        every(5_000, loadMonitor), // universe map, macro, tape, headlines, sparklines (ticks are pushed)
        every(10_000, loadMarket), // state preview + market snapshot; candles also arrive over the socket
        every(30_000, loadPerf),
        every(60_000, loadNews),
        every(60_000, loadDecisions), // labels land in the background
      ];
    };
    void bootstrap();
    const onKey = (e: KeyboardEvent) => {
      const focused = document.activeElement as HTMLElement | null;
      if (backtestShortcut(e.key, focused?.tagName || "", !!document.querySelector("dialog[open]"), !!focused?.isContentEditable)) {
        e.preventDefault();
        setState({ view: "backtest" });
        return;
      }
      if (e.key === "Escape" && document.querySelector(".pnl.expanded") && !document.querySelector("dialog[open]")) {
        setExpanded(null);
        return;
      }
      const fk = ({ F1: "mon", F2: "eval", F3: "trades", F4: "news", F5: "log", F6: "valid" } as const)[e.key as "F1"];
      if (fk) {
        e.preventDefault();
        setState({ view: fk });
        return;
      }
      const tag = (document.activeElement as HTMLElement | null)?.tagName || "";
      if ((e.key === "/" || e.key === "`") && !/INPUT|SELECT|TEXTAREA/.test(tag) && !document.querySelector("dialog[open]")) {
        e.preventDefault();
        (document.getElementById("cmd") as HTMLInputElement | null)?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      active = false;
      clearTimeout(retry);
      stop.forEach((f) => f());
      document.removeEventListener("keydown", onKey);
    };
  }, []);

  if (researchOnly) return <><Alerts />
    {archivePreview && <nav className="xa-preview-nav" aria-label="Vues XASSET">
      <button type="button" className="btn sm" aria-pressed={!replay} onClick={() => setReplay(false)}>Observations</button>
      <button type="button" className="btn sm" aria-pressed={replay} onClick={() => setReplay(true)}>Replay XASSET</button>
    </nav>}
    {archivePreview && replay ? <XAssetReplay /> : <XAssetView />}
    <Tip />
  </>;
  if (!ready) return <div className="empty" role="status">
    {connectionError ? "Harness unavailable. Retrying connection…" : "Connecting to the harness engine…"}
  </div>;

  return (
    <>
      <AppHeader />
      {view !== "backtest" && <ControlBar />}
      <Alerts research={view === "backtest"} />
      <MonitorView hidden={view !== "mon"} />
      {view === "eval" && <EvalView />}
      {view === "valid" && <ValidationView />}
      {view === "backtest" && <QlibBacktest />}
      {view === "xasset" && <XAssetView />}
      {view === "trades" && <TradesView />}
      {view === "news" && <NewsView />}
      {view === "log" && <LogView />}
      <div className="expand-backdrop" onClick={() => setExpanded(null)} aria-hidden="true" />
      <StatusLine />
      <Modals />
      <Tip />
    </>
  );
}
