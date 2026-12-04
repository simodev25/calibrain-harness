import { api, post } from "./api";

export type DecisionTimeframe = "1" | "5" | "15" | "60";
export type CalendarMode = "strict" | "disabled";
export type Form = { symbol: string; start: string; end: string; timeframe: DecisionTimeframe; control: string;
  calendar_mode: CalendarMode };
export type Catalogue = {
  symbols: string[];
  timeframes: DecisionTimeframe[];
  max_days_by_timeframe?: Partial<Record<DecisionTimeframe, number>>;
  horizon_minutes_by_timeframe?: Partial<Record<DecisionTimeframe, number>>;
};
export type Preview = {
  id: string; expires_at: number; launchable: boolean; blockers: string[]; calls: number;
  start_ms: number; end_ms: number; coverage_from_ms: number | null; coverage_to_ms: number | null;
  warmup_start_ms: number; tail_end_ms: number; unknown_ranges: [number, number][]; warnings: string[];
  calendar_mode?: CalendarMode;
  calendar_coverage?: {clear: number; blocked: number; unknown: number} | null;
  calendar_sources?: string[];
  estimate_max_microusd: number | null; max_calls: number; max_cost_microusd: number;
};
export type Performance = {
  net_r: number | null; drawdown_r: number | null; closed: number; win_rate: number | null;
  indeterminate: number; partial: boolean; curve: [number, number][];
};
export type Segment = {
  processed?: number; total?: number;
  forecast: { windows: number; skill: number | null; interval: (number | null)[]; verdict: string };
  scenarios: Record<string, Performance>;
};
export type Run = {
  id: string; status: string; symbol: string; start_ms: number; end_ms: number; timeframe: string | null;
  archive_missing?: boolean;
  manifest: { model?: string; context?: string[]; control_ms?: number; calendar_mode?: CalendarMode };
  last_at_ms: number | null; processed: number; total: number;
  usage: { attempts: number; succeeded: number; errors: number; confirmed_microusd: number; uncertain_microusd: number };
  report: { partial: boolean; model_errors: number; skipped_context: number; segments: Record<string, Segment> } | null;
};
export type JournalRow = { ordinal: number; at_ms: number; model_status: string; action: string | null; reason?: string;
  outcomes?: Record<string, { status: string; reason?: string; net_r?: number; cost_r?: number; price?: number;
    entry?: {price?: number; at_ms?: number} }> };

export type ReplayEvent = { at_ms: number; ordinal: number } & (
  | { kind: "decision"; action: string | null; model_status: string | null; reason: string | null }
  | { kind: "entry"; action: "long" | "short"; price: number; sl: number | null; tp: number | null }
  | { kind: "exit"; price: number | null; net_r: number | null; reason: string | null }
  | { kind: "execution_status"; status: "expired" | "indeterminate"; reason: string | null }
);
export type ReplayFrame = { at_ms: number; candle?: [number, number, number, number, number, number]; events: ReplayEvent[] };
export type ReplayPage = {
  start_ms: number; end_ms: number; available_to_ms: number; price_available: boolean;
  digits: number | null; next_after_ms: number | null; frames: ReplayFrame[];
};
export type ReplaySource = { kind: "preview" | "run"; id: string; active?: boolean; revision?: string };

const root = "/api/backtests";
export const getCatalogue = () => api<Catalogue>(`${root}/catalog`);
export const previewRun = (form: Form) => post<Preview>(`${root}/preview`, form);
export const getRuns = () => api<Run[]>(`${root}/runs`);
export const getRun = (id: string) => api<Run>(`${root}/runs/${encodeURIComponent(id)}`);
export const getJournal = (id: string, cursor: number) =>
  api<{rows: JournalRow[]; next_cursor: number | null}>(`${root}/runs/${encodeURIComponent(id)}/journal?cursor=${cursor}`);
export const getDetail = (id: string, n: number) => api<{request: {input?: unknown; outcome?: unknown} | null}>(
  `${root}/runs/${encodeURIComponent(id)}/journal/${n}`);
export const launchRun = (p: Preview, key: string, calls: number, cost: number) =>
  post<Run>(`${root}/runs`, {preview_id: p.id, idempotency_key: key, max_calls: calls, max_cost_microusd: cost});
export const commandRun = (id: string, command: "stop" | "resume") => post<Run>(`${root}/runs/${encodeURIComponent(id)}/${command}`);
export const compareRun = (id: string) => post<{note: string}>(`${root}/runs/${encodeURIComponent(id)}/compare`, {variant:"positive_explore"});
export const getReplay = (kind: ReplaySource["kind"], id: string, after: number | null, signal?: AbortSignal) =>
  api<ReplayPage>(`${root}/${kind === "run" ? "runs" : "previews"}/${encodeURIComponent(id)}/replay${after == null ? "" : `?after_ms=${after}`}`,
    { signal });

const day = 86_400_000;
export const dateUTC = (stamp: number) => new Date(stamp).toISOString().slice(0, 10);
export const decisionTimeframeLabel = (tf: string) => tf === "60" ? "H1" : `M${tf}`;
export function decisionPeriodError(start: string, end: string, maxDays: number) {
  if (!start || !end) return "";
  const days = (Date.parse(end) - Date.parse(start)) / day + 1;
  if (days < 1) return "End date must be on or after the start date.";
  if (days > maxDays) return `Choose at most ${maxDays} UTC days.`;
  return "";
}
export function previewBudgetText({calls, max_calls}: Pick<Preview, "calls" | "max_calls">) {
  return calls > max_calls ? `${calls} candidate instants · up to ${max_calls} calls allowed` : `${calls} possible Jev calls`;
}

export function presetDates(preset: "week" | "month", now = new Date()) {
  const end = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const y = now.getUTCFullYear(), m = now.getUTCMonth();
  const prev = Date.UTC(y, m - 1, Math.min(now.getUTCDate(), new Date(Date.UTC(y, m, 0)).getUTCDate()));
  return { start: dateUTC(preset === "week" ? end - 7 * day : prev), end: dateUTC(end - day) };
}
export const backtestShortcut = (key: string, tag: string, dialog: boolean, editable: boolean) =>
  key === "F7" && !dialog && !editable && !/^(INPUT|SELECT|TEXTAREA)$/.test(tag);
