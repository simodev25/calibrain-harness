import { api, API_BASE, post } from './api';

const root = '/api/qlib-backtests';
export type Dataset = { id: string; start: string; end: string; bars: number };
export type Catalog = { ready: boolean; reason: string | null; dataset: Dataset | null; engine: string };
export type Draft = { dataset_id: string; start: string; end: string; cost_bps: number };
export type Preview = { id: string; train_count: number; test_count: number; test_start: number; excluded: number };
export type Point = { at: number; net: number; gross: number };
export type Fill = { at: number; side: 'buy' | 'sell'; price: number; amount: number; fee: number };
export type Report = Omit<Preview, 'id'> & {
  source: string; model: string; start: string; end: string; cost_bps: number;
  curve: Point[]; fills: Fill[]; net_return_pct: number; gross_return_pct: number;
  max_drawdown_pct: number; trades: number; cost_points: number;
};
export type Run = { id: string; status: 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled';
  created: number; start: string; end: string; cost_bps: number; error?: string; report?: Report };

export const active = (run: Run) => run.status === 'queued' || run.status === 'running';
export const mergeRuns = (current: Run[], incoming: Run[]) => [
  ...current, ...incoming.filter(run => !current.some(saved => saved.id === run.id)),
];
export const backtestShortcut = (key: string, tag: string, dialog: boolean, editable: boolean) =>
  key === 'F7' && !dialog && !editable && !/^(INPUT|SELECT|TEXTAREA)$/.test(tag);
export const catalog = () => api<Catalog>(`${root}/catalog`);
export const list = () => api<Run[]>(`${root}/runs`);
export const detail = (id: string) => api<Run>(`${root}/runs/${encodeURIComponent(id)}`);
export const check = (draft: Draft) => post<Preview>(`${root}/preview`, draft);
export const launch = (id: string) => post<Run>(`${root}/runs`, { preview_id: id });
export const cancel = (id: string) => post<Run>(`${root}/runs/${encodeURIComponent(id)}/cancel`);
export const csv = (id: string) => `${API_BASE}${root}/runs/${encodeURIComponent(id)}/trades.csv`;
