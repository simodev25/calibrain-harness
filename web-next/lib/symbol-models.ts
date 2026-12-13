export type SymbolModelOption = { id: string; label: string; symbol?: string; symbols?: string[]; timeframe?: string };
export type ModelOverrides = Record<string, string>;

export function symbolModelChoices(options: SymbolModelOption[], defaultId: string, symbol: string): SymbolModelOption[] {
  const defaultLabel = options.find((option) => option.id === defaultId)?.label ?? defaultId;
  return [
    { id: "", label: `Default (${defaultLabel})` },
    ...options.filter((option) => option.symbol ? option.symbol === symbol
      : option.symbols ? option.symbols.includes(symbol) : true),
  ];
}

export function overrideFor(overrides: ModelOverrides, symbol: string): string {
  return Object.prototype.hasOwnProperty.call(overrides, symbol) ? overrides[symbol] : "";
}

/** Every Scraper model (gold and the clones) is a local replay: no Jev, no OpenRouter cost. */
export const isScraperModel = (id?: string | null): boolean => !!id && id.startsWith("scraper-");

/** Display labels for the Scraper models, mirroring the server's routing catalogue. */
export const SCRAPER_LABELS: Record<string, string> = {
  "scraper-gold": "Scraper Gold", "scraper-eth": "Scraper ETH", "scraper-btc": "Scraper BTC",
  "scraper-sol": "Scraper SOL", "scraper-us100": "Scraper US100", "scraper-us500": "Scraper US500",
};
export const scraperModelLabel = (id?: string | null): string | null => (id && SCRAPER_LABELS[id]) || null;

/** Whether a watched symbol still spends Jev/OpenRouter requests under the current routing. */
export function needsJevRequests(overrides: ModelOverrides, symbol: string, defaultId: string): boolean {
  return !isScraperModel(overrideFor(overrides, symbol) || defaultId);
}

export function modelEdits(symbols: string[], saved: ModelOverrides, draft: ModelOverrides): Record<string, string | null> {
  return Object.fromEntries(symbols.flatMap((symbol) => {
    const value = overrideFor(draft, symbol);
    return value !== overrideFor(saved, symbol) ? [[symbol, value || null]] : [];
  }));
}
