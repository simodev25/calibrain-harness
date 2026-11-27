"use client";

import { useEffect } from "react";
import { loadBook } from "@/lib/data";
import { fx, hhmmss, isNum, quoteStatus } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useNow } from "./TopBar";
import { Ph } from "./ui";

export function BrokerBookPanel({ visible }: { visible: boolean }) {
  const book = useStore((s) => s.book);
  const market = useStore((s) => s.mkt);
  const symbol = useStore((s) => s.symbol);
  const marketId = useStore((s) => s.ov?.settings.market_id);
  const monitor = useStore((s) => s.mon?.rows);
  const now = useNow();
  useEffect(() => {
    if (!visible || !symbol || !marketId) return;
    const controller = new AbortController();
    let pending = false;
    const refresh = async () => {
      if (pending || document.hidden) return;
      pending = true;
      try { await loadBook(controller.signal); } finally { pending = false; }
    };
    void refresh();
    const id = setInterval(refresh, 2000);
    return () => { controller.abort(); clearInterval(id); };
  }, [visible, symbol, marketId]);

  const snapshot = market?.symbol === symbol ? market : null;
  const quote = monitor?.find((r: { symbol: string }) => r.symbol === symbol);
  const bid = quote?.bid ?? snapshot?.ticker?.bid1Price;
  const ask = quote?.ask ?? snapshot?.ticker?.ask1Price;
  const digits = snapshot?.instrument?.digits;
  const ageMs = book ? Math.max(0, now - book.ts) : Infinity;
  const b = book && book.symbol === symbol && book.market_id === marketId && book.available &&
    book.size_unit === "broker" && ageMs <= 6000 && book.bids.length && book.asks.length ? book : null;
  const precision = (value: unknown) => String(value ?? "").split(".")[1]?.length ?? 0;
  const d = Number.isInteger(digits) && digits >= 0 && digits <= 12 ? digits : Math.min(12,
    Math.max(precision(bid), precision(ask), precision(b?.bids[0][0]), precision(b?.asks[0][0])));
  const head = <Ph code="DOM">Order book</Ph>;
  if (!b) {
    const spread = isNum(bid) && isNum(ask) && Number(bid) > 0 && Number(ask) >= Number(bid) ? Number(ask) - Number(bid) : null;
    const stale = quoteStatus(quote ?? snapshot?.ticker, now).stale;
    return <>{head}<div className="pb tight scroll ladder">
      <div className="book-source">{symbol || "No symbol"} · Quotes only{stale ? " · stale quote" : ""}</div>
      <div className="kv"><div className="k">Bid</div><div className="v up">{fx(bid, d)}</div>
        <div className="k">Ask</div><div className="v dn">{fx(ask, d)}</div>
        <div className="k">Spread</div><div className="v">{fx(spread, d)}</div></div>
      <div className="empty">Broker depth unavailable. No sizes inferred.</div>
    </div></>;
  }
  const { bids, asks } = b;
  const spread = asks[0][0] - bids[0][0];
  const rows = (levels: [number, number][], side: "bid" | "ask") => levels.map(([price, size], i) => (
    <tr key={`${side}-${price}-${i}`} className={side}><td className={side === "bid" ? "up" : "dn"}>{side === "bid" ? "Bid" : "Ask"}</td>
      <td className="r">{fx(price, d)}</td><td className="r">{size.toLocaleString("en-US", { maximumFractionDigits: 8 })}</td></tr>
  ));
  return <>{head}<div className="pb tight scroll ladder">
    <div className="book-source" data-tip="Sample time does not indicate when the broker last updated its levels.">
      {symbol} · MT5 broker depth · {b.broker || "MT5"}<br />Sampled {b.sampled_at ? hhmmss(b.sampled_at) : "—"} · not a central exchange book
    </div>
    <table className="t">
      <thead><tr><th>Side</th><th className="r">Price</th><th className="r" data-tip="Quantity reported by the broker; not lots or currency notional.">Broker size</th></tr></thead>
      <tbody>
        {rows([...asks].reverse(), "ask")}
        <tr className="mid"><td colSpan={3}>Book spread {fx(spread, d)} ({fx(20000 * spread / (bids[0][0] + asks[0][0]), 2)} bp)</td></tr>
        {rows(bids, "bid")}
      </tbody>
    </table>
  </div></>;
}
