"use client";
// Agent cursor gliding to each drawing while the analysis is revealed, port of EXUNU's `ry({...})` HUD (signals-page.js l.5420-5515).
import { useEffect, useState } from "react";

export type CursorStage = { x: number; y: number; doing: string; flip: boolean; at: number };
export const CURSOR_NAME = "SMC Analyst";
const HIDE_MS = 1200;

export function AgentCursor({ stage }: { stage: CursorStage | null }) {
  const [hiddenAt, setHiddenAt] = useState<number | null>(null);
  useEffect(() => {
    if (!stage) return;
    const id = setTimeout(() => setHiddenAt(stage.at), HIDE_MS);
    return () => clearTimeout(id);
  }, [stage]);
  if (!stage) return null;
  const visible = hiddenAt !== stage.at;
  return (
    <div className={`smc-cursor${visible ? " on" : ""}`} aria-hidden="true" style={{ transform: `translate(${stage.x}px, ${stage.y}px)` }}>
      <span className="smc-cursor-orb" />
      <span className={`smc-cursor-hud${stage.flip ? " flip" : ""}`}>
        <span className="smc-cursor-name">{CURSOR_NAME}</span>
        {stage.doing && <span className="smc-cursor-doing">{stage.doing}…</span>}
      </span>
    </div>
  );
}
