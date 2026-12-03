import { api, post } from "./api";
import { createRequestGate } from "./latest-request";

export type SupervisorSettingsData = { enabled: boolean; model_id: string | null };
export type SupervisorAnalysis = {
  id: number;
  model_id: string;
  status: "pending" | "accepted" | "abstain" | "stale" | "invalid" | "error" | "cancelled";
  reason: string | null;
  current?: boolean;
  captured_at: number;
  minutes_remaining_at_capture?: number | null;
  finished_at: number | null;
  expires_at: number | null;
  position_before: { sl: number | null; tp: number | null } | null;
  proposal: { action: "hold" | "adjust" | "close" | "abstain"; sl: number | null; tp: number | null } | null;
  latency_ms: number | null;
  cost_usd: number | null;
};
export type SupervisorPosition = {
  trade_id: number; ticket: number; symbol: string; currency: string | null;
  upnl: number | null; latest: SupervisorAnalysis | null; minutes_remaining?: number | null;
};
export type SupervisorStatus = SupervisorSettingsData & {
  configured: boolean;
  models: { id: string; label: string }[];
  mode: "observation";
  analyses_last_hour: number;
  hourly_limit: number;
  positions: SupervisorPosition[];
};
export type SupervisorHistory = { items: SupervisorAnalysis[]; next_before_id: number | null };

export const fetchSupervisorStatus = () => api<SupervisorStatus>("/api/supervisor");
export const saveSupervisorSettings = ({ enabled, model_id }: SupervisorSettingsData) =>
  post<SupervisorStatus>("/api/supervisor/settings", { enabled, model_id });

export async function fetchSupervisorHistory(
  gate: ReturnType<typeof createRequestGate>, tradeId: number, before: number | null,
) {
  const current = gate.start();
  const params = new URLSearchParams({ trade_id: String(tradeId) });
  if (before !== null) params.set("before_id", String(before));
  try {
    const result = await api<SupervisorHistory>(`/api/supervisor/history?${params}`);
    return current() ? result : null;
  } catch (error) {
    if (current()) throw error;
    return null;
  }
}
