export type FeedHealth = { state: string; reason?: string; failed?: string[]; stale?: string[] };
export type NewsData = { headlines: any[]; forecasts: any[]; mode?: 'legacy' | 'shadow' | 'world_intel';
  watchlist?: string[]; health?: Record<string, FeedHealth>; unavailable?: boolean };

export function filterHeadlines<T extends {symbols: string[]}>(rows: T[], scope: string) {
  if (scope === 'all') return rows;
  return rows.filter(r => scope === 'watchlist' ? r.symbols.length > 0 : r.symbols.includes(scope));
}

export function newsEmptyText(n: NewsData) {
  if (n.unavailable) return 'Actualités indisponibles.';
  const states = Object.values(n.health ?? {});
  if (states.length && states.every(h=>h.state==='healthy')) return 'Aucun titre pertinent reçu.';
  return 'Couverture incomplète : aucun titre disponible pour cette sélection.';
}
