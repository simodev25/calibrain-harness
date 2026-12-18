"use client";

// Notification only: this module never sends a request or influences execution.
const MAX_SEEN = 256, MAX_AGE_SECONDS = 30;
const PREFERENCE_KEY = "calibrain.tradeSound.enabled", SEEN_KEY = "calibrain.tradeSound.seen";
const positiveId = (v: unknown): v is number => typeof v === "number" && Number.isSafeInteger(v) && v > 0;
const timestamp = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v) && v > 0;

export function createTradeEntryGate(startedAt: number, seen: readonly string[] = []) {
  const keys = new Set<string>();
  for (const key of seen) {
    try {
      const pair = JSON.parse(key);
      if (Array.isArray(pair) && pair.length === 2 && typeof pair[0] === "string" && positiveId(pair[1]))
        keys.add(JSON.stringify(pair));
    } catch { /* ignore corrupt session storage */ }
  }
  const trim = () => { while (keys.size > MAX_SEEN) keys.delete(keys.values().next().value!); };
  trim();
  return {
    accept(event: unknown, marketId: string | null, now: number): boolean {
      if (!event || typeof event !== "object" || Array.isArray(event) || !marketId || !Number.isFinite(now)) return false;
      const e = event as Record<string, unknown>;
      if (e.market_id !== marketId || !positiveId(e.broker_ticket)
        || typeof e.symbol !== "string" || !e.symbol.trim() || !timestamp(e.confirmed_ts)
        || e.confirmed_ts < startedAt || Math.floor(e.confirmed_ts * 1000) > Math.floor(now * 1000)
        || now - e.confirmed_ts > MAX_AGE_SECONDS) return false;
      if (e.action === "opened") {
        if (!positiveId(e.id) || (e.side !== "long" && e.side !== "short")
          || !timestamp(e.opened_ts) || e.opened_ts > e.confirmed_ts) return false;
      } else if (e.action !== "exunu_order_submitted" || !marketId.startsWith("mt5:")) return false;
      const key = JSON.stringify([marketId, e.broker_ticket]);
      if (keys.has(key)) return false;
      keys.add(key); trim();
      return true;
    },
    seenKeys: () => [...keys],
  };
}

type SoundStatus = "off" | "locked" | "enabling" | "on" | "blocked" | "unavailable";
type SoundDependencies = {
  now: () => number;
  localStorage: () => Pick<Storage, "getItem" | "setItem">;
  sessionStorage: () => Pick<Storage, "getItem" | "setItem">;
  supported: () => boolean;
  createAudioContext: () => AudioContext;
};

export function createTradeSoundManager(deps: SoundDependencies) {
  const startedAt = deps.now(), listeners = new Set<() => void>();
  let gate = createTradeEntryGate(startedAt), initialized = false, enabled = false, generation = 0;
  let status: SoundStatus = "off", context: AudioContext | null = null;
  const active = new Set<() => void>();
  const stopActive = () => { for (const stop of [...active]) stop(); };
  const publish = (next: SoundStatus) => {
    if (next === status) return;
    status = next;
    for (const listener of listeners) { try { listener(); } catch { /* isolated observer */ } }
  };
  const preference = () => { try { deps.localStorage().setItem(PREFERENCE_KEY, String(enabled)); } catch { /* optional */ } };
  const initialize = () => {
    if (initialized) return;
    initialized = true;
    try {
      const stored = JSON.parse(deps.sessionStorage().getItem(SEEN_KEY) || "[]");
      if (Array.isArray(stored)) gate = createTradeEntryGate(startedAt, stored.slice(-MAX_SEEN));
    } catch { /* private mode/corrupt state: in-memory dedup still works */ }
    try { enabled = deps.localStorage().getItem(PREFERENCE_KEY) === "true"; } catch { /* default OFF */ }
    publish(!deps.supported() ? "unavailable" : enabled ? "locked" : "off");
  };
  const play = () => {
    if (!enabled || status !== "on" || !context || context.state !== "running") return;
    let cleanup = () => {};
    try {
      const ctx = context, oscillator = ctx.createOscillator(), gain = ctx.createGain();
      cleanup = () => {
        try { oscillator.disconnect(); gain.disconnect(); } catch { /* device disappeared */ }
        active.delete(stop);
      };
      const stop = () => { try { oscillator.stop(); } catch { /* already ended */ } cleanup(); };
      active.add(stop);
      oscillator.type = "sine";
      oscillator.frequency.setValueAtTime(880, ctx.currentTime);
      gain.gain.setValueAtTime(0.0001, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.08, ctx.currentTime + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.18);
      oscillator.connect(gain); gain.connect(ctx.destination);
      oscillator.onended = cleanup;
      oscillator.start(ctx.currentTime);
      oscillator.stop(ctx.currentTime + 0.18);
    } catch {
      cleanup();
      publish("blocked");
    }
  };
  return {
    initialize,
    subscribe(listener: () => void) { listeners.add(listener); initialize(); return () => { listeners.delete(listener); }; },
    getSnapshot: () => status,
    getServerSnapshot: (): SoundStatus => "off",
    async activate() {
      initialize();
      if (status === "unavailable" || status === "enabling") return;
      const attempt = ++generation;
      enabled = true; preference(); publish("enabling");
      stopActive(); // a suspended audio clock must not preserve a delayed old beep
      try {
        if (!context || context.state === "closed") {
          context = deps.createAudioContext();
          context.onstatechange = () => {
            if (context?.state !== "running") {
              stopActive();
              if (enabled && status === "on") publish("locked");
            }
          };
        }
        if (context.state !== "running") await context.resume();
        if (attempt !== generation || !enabled) return; // mute while resume was pending
        publish(context.state === "running" ? "on" : "blocked");
      } catch { if (attempt === generation && enabled) publish("blocked"); }
    },
    mute() {
      initialize(); ++generation; enabled = false; preference(); publish("off");
      stopActive();
    },
    test: play,
    handleTradeEntry(event: unknown, marketId: string | null) {
      try {
        initialize();
        if (!gate.accept(event, marketId, deps.now())) return;
        try { deps.sessionStorage().setItem(SEEN_KEY, JSON.stringify(gate.seenKeys())); } catch { /* optional */ }
        play(); // always consume the key, even if muted/locked; never queue
      } catch { /* notifications must not interrupt live socket processing */ }
    },
  };
}

// No browser resources are touched at import/SSR time. AudioContext is created only on click.
const audioClass = () => window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
export const tradeSound = createTradeSoundManager({
  now: () => Date.now() / 1000,
  localStorage: () => window.localStorage,
  sessionStorage: () => window.sessionStorage,
  supported: () => typeof window !== "undefined" && !!audioClass(),
  createAudioContext: () => { const Audio = audioClass(); if (!Audio) throw new Error("Audio unavailable"); return new Audio(); },
});
export const handleTradeEntry = tradeSound.handleTradeEntry;
