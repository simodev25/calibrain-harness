"use client";

import { useSyncExternalStore } from "react";
import { Volume2, VolumeX } from "lucide-react";
import { tradeSound } from "@/lib/trade-sound";

export function TradeSoundControl() {
  const status = useSyncExternalStore(tradeSound.subscribe, tradeSound.getSnapshot, tradeSound.getServerSnapshot);
  const on = status === "on", pending = status === "enabling";
  const label = {
    off: "Sound OFF", locked: "Activate sound", enabling: "Cancel sound",
    on: "Sound ON", blocked: "Retry sound", unavailable: "Sound unavailable",
  }[status];
  const tip = status === "blocked" ? "Audio could not start. Check browser audio permissions and retry."
    : status === "locked" ? "Click to activate audio in this window. Past entries will not be replayed."
    : "Short beep for new bot entries and confirmed EXUNU LIMIT orders while this app is open. Test never places an order.";
  const Icon = on ? Volume2 : VolumeX;
  return (
    <span className="trade-sound" role="group" aria-label="Trade entry sound" title={tip}>
      <button className="btn sm" type="button" aria-pressed={on} disabled={status === "unavailable"}
        onClick={() => on || pending ? tradeSound.mute() : void tradeSound.activate()}>
        <Icon size={14} strokeWidth={1.6} aria-hidden="true" />{label}
      </button>
      <button className="btn sm" type="button" disabled={!on} aria-label="Test trade entry sound"
        onClick={tradeSound.test}>Test</button>
    </span>
  );
}
