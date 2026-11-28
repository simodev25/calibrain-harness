/** Display-only broker catalogue filters; never changes watchlist/trading state. */
export type AssetCategory = "forex" | "crypto" | "indices" | "metals" | "energy" | "commodities" | "stocks" | "etfs" | "other";
export type SymbolFilter = AssetCategory | "all" | "selected";
type BrokerSymbol = { symbol: string; path?: string; asset_type?: string };

export const SYMBOL_FILTER_OPTIONS: readonly { value: SymbolFilter; label: string }[] = [
  { value: "all", label: "All" }, { value: "forex", label: "Forex" },
  { value: "crypto", label: "Crypto" }, { value: "indices", label: "Indices" },
  { value: "metals", label: "Metals" }, { value: "energy", label: "Energy" },
  { value: "commodities", label: "Commodities" }, { value: "stocks", label: "Stocks" },
  { value: "etfs", label: "ETFs" }, { value: "other", label: "Other" },
  { value: "selected", label: "Selected" },
];

export function brokerSymbolCategory(candidate: { path?: string; asset_type?: string }): AssetCategory {
  const path = candidate.path?.trim() || candidate.asset_type?.trim() || "";
  const [root, group] = path.toLowerCase().split(/[\\/]/).map((part) => part.trim()).filter(Boolean);
  if (root === "crypto") return "crypto";
  if (root === "forex") return "forex";
  if (root === "equities_cfd") return "stocks";
  if (root === "etf_cfd") return "etfs";
  if (root === "pro") {
    const groups: Record<string, AssetCategory> = {
      fx: "forex", indices: "indices", noble: "metals", energy: "energy", commodities: "commodities",
    };
    return Object.hasOwn(groups, group) ? groups[group] : "other";
  }
  return "other";
}

export function filterBrokerSymbols<T extends BrokerSymbol>(
  candidates: readonly T[], category: SymbolFilter, query: string, selected: readonly string[],
): T[] {
  const typed = query.trim().toUpperCase();
  const draft = new Set(selected);
  return candidates.filter((candidate) =>
    (!typed || candidate.symbol.toUpperCase().includes(typed)) &&
    (category === "all" || (category === "selected" ? draft.has(candidate.symbol) : brokerSymbolCategory(candidate) === category)),
  );
}
