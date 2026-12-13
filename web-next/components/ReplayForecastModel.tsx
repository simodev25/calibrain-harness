"use client";

import { useEffect, useState } from "react";
import { readForecast, type ReplayForecast } from "@/lib/backtest";

const messages = {
  missing_input: "No saved input at this decision.", no_forecast: "No recorded bracket forecast.",
  unsupported_questions: "The saved questions do not include both supported brackets.",
  not_installed: "Laya classic is not installed on this server.",
  not_computed: "No local forecast yet for this decision.", busy: "Local model busy. Try again shortly.",
};

function Probabilities({runId, ordinal}: {runId:string; ordinal:number}) {
  const [result, setResult] = useState<ReplayForecast | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const request = new AbortController();
    readForecast(runId, ordinal, "recorded", request.signal).then(r => {
      if (!request.signal.aborted) setResult(r);
    }, () => { if (!request.signal.aborted) setError("Forecast unavailable."); });
    return () => request.abort();
  }, [runId, ordinal]);
  if (result?.status === "ready") return <>
    <table className="t"><caption className="muted">{result.model}</caption>
      <thead><tr><th>Side</th><th>Target first</th><th>Stop first</th><th>Neither</th></tr></thead>
      <tbody>{(["long_bracket", "short_bracket"] as const).map((side,i) => <tr key={side}>
        <th scope="row">{i === 0 ? "Long" : "Short"}</th>
        {(["target_first", "stop_first", "neither"] as const).map(k => <td key={k}>{(100*result.brackets[side][k]).toFixed(1)}%</td>)}
      </tr>)}</tbody>
    </table>
  </>;
  return <p className="muted" role="status">{error || (result ? messages[result.status] : "Loading forecast…")}</p>;
}

export function ReplayForecastModel({runId, ordinal, recorded}: {runId:string; ordinal?:number; recorded?:string}) {
  return <section className="pb bt-forecast-model" aria-label="Bracket forecast">
    <b>Recorded forecast · {recorded || "Jev"}</b>
    {ordinal == null ? <p className="muted">Move to a saved decision to see its probabilities.</p> :
      <Probabilities key={`${runId}:${ordinal}`} runId={runId} ordinal={ordinal}/>}
  </section>;
}
