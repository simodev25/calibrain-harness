export type EvaluationFilters = {
  symbol: string; tf: string; hours: string; qset: string; run: string; model: string;
};

/** Metrics and report downloads must select the same records, including historical runs. */
export function evaluationQuery(filters: EvaluationFilters, activeModel?: string): URLSearchParams {
  const query = new URLSearchParams();
  for (const key of ["symbol", "tf", "hours", "qset", "run"] as const) {
    if (filters[key]) query.set(key, filters[key]);
  }
  const model = filters.model || (!filters.run ? activeModel : undefined);
  if (model) query.set("model_id", model);
  return query;
}
