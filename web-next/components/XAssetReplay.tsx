"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "@/lib/api";

const BASE = "/api/cross-asset/v1/replay";
const STEP = 300;
const dateInput = (t: number) => new Date(t * 1000).toISOString().slice(0, 16);
const utc = (t: number) => dateInput(t).replace("T", " ") + " UTC";
const simulatedTime = (t: number) => new Date(t * 1000).toISOString().slice(0, 19).replace("T", " ") + " UTC";
const percent = (n: number | null) => n == null ? "—" : `${n > 0 ? "+" : ""}${n.toFixed(3)} %`;

type Range = { id: string; symbol: string; first: number; last: number };
type Snapshot = { symbol: string; at: number; as_of: number; bars: Candle[]; facts: Fact[] };
type Candle = { end: number; open: number; high: number; low: number; close: number };
type Fact = { id: string; symbol: string; status: "NO_BAR" | "INSUFFICIENT_HISTORY" | "OBSERVED" | "SHOCK";
  change_pct: number | null; score: number | null };
type Comment = { symbol: string; at: number; status: string; text?: string; cost_usd?: number | null };
type Cursor = { symbol: string; at: number; last: number };

export function replayStart(value: string): number | null {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value)) return null;
  const instant = Date.parse(value + ":00Z");
  if (!Number.isFinite(instant) || dateInput(instant / 1000) !== value) return null;
  return Math.ceil(instant / 1000 / STEP) * STEP;
}

const observationCopy = {
  NO_BAR: "Aucune bougie disponible à cet instant. Cela ne prouve pas que le marché était fermé.",
  INSUFFICIENT_HISTORY: "Bougie disponible, mais l’historique récent ne permet pas de mesurer si le mouvement est inhabituel.",
  OBSERVED: "Aucun mouvement inhabituel selon le seuil de XASSET.",
  SHOCK: "Mouvement inhabituel détecté par rapport aux bougies précédentes.",
};

const commentCopy: Record<string, string> = {
  PENDING: "DeepSeek prépare le commentaire…",
  UNAVAILABLE: "DeepSeek n’a pas fourni de commentaire. Les observations de XASSET restent disponibles.",
  NOT_CONFIGURED: "DeepSeek est indisponible pour ce replay.",
  LIMIT_REACHED: "Limite d’appels DeepSeek pour les dernières 24 h atteinte.",
  NO_BAR: "Pas de bougie à commenter à cet instant.",
};

export function ReplayObservation({ step, comment, onExplain }: {
  step: Snapshot; comment?: Comment; onExplain: () => void;
}) {
  const current = comment?.at === step.at && comment.symbol === step.symbol ? comment : undefined;
  const chosen = step.facts.find(fact => fact.id === step.symbol);
  if (!chosen) return null;
  return <section className="pnl xasset-panel xa-replay-observation" aria-label="Réaction XASSET">
    <h2>Ce que XASSET voit</h2>
    <p><strong>{chosen.symbol}</strong> · {observationCopy[chosen.status]}</p>
    <div className="xasset-scroll"><table className="t">
      <thead><tr><th>Paire</th><th>Variation M5</th><th>Observation</th></tr></thead>
      <tbody>{step.facts.map(fact => <tr key={fact.id}>
        <td>{fact.symbol}</td><td>{percent(fact.change_pct)}</td>
        <td>{({ NO_BAR: "Donnée absente", INSUFFICIENT_HISTORY: "Historique insuffisant", OBSERVED: "Pas de choc", SHOCK: "Mouvement inhabituel" })[fact.status]}</td>
      </tr>)}</tbody>
    </table></div>
    <h3>Ce qu’il en fait</h3>
    <p>{chosen.status === "SHOCK" ? "XASSET relève le mouvement, sans en déduire la suite du marché." :
      chosen.status === "OBSERVED" ? "XASSET observe la bougie sans relever de choc sur cette paire." :
      "XASSET s’abstient de conclure sur cette paire."} Mode recherche : ni prévision ni ordre.</p>
    <div className="xa-replay-model">
      <button type="button" className="btn sm" disabled={chosen.status === "NO_BAR" || current?.status === "REQUESTING"}
        onClick={onExplain}>{current?.status === "REQUESTING" ? "DeepSeek en cours…" : "Expliquer avec DeepSeek"}</button>
      {current && current.status !== "REQUESTING" && <div role="status">
        {current.status === "EXPLAINED" ? <><strong>Commentaire DeepSeek</strong><p>{current.text}</p>
          {current.cost_usd != null && <small className="muted">Coût de la requête : {current.cost_usd} USD</small>}</> :
          <p>{commentCopy[current.status] ?? commentCopy.UNAVAILABLE}</p>}
      </div>}
    </div>
  </section>;
}

function ReplayChart({ bars, at, symbol }: { bars: Candle[]; at: number; symbol: string }) {
  if (!bars.length) return <p>Aucun prix disponible dans cette fenêtre.</p>;
  const low = Math.min(...bars.map(b => b.low));
  const high = Math.max(...bars.map(b => b.high));
  const width = 760, chartWidth = 690, first = bars[0].end;
  const last = bars[bars.length - 1];
  const dx = Math.max(12 * STEP, at - first);
  const x = (t: number) => 15 + (t - first) * chartWidth / dx;
  const y = (price: number) => high === low ? 85 : 14 + (high - price) / (high - low) * 142;
  const price = (n: number) => n.toLocaleString("fr-FR", { maximumFractionDigits: 5 });
  const body = Math.min(8, (STEP * chartWidth / dx) * .65);
  return <figure className="xa-replay-chart">
    <svg viewBox={`0 0 ${width} 181`} role="img" aria-label={`Bougies déjà disponibles : ${symbol}, M5`}>
      {[high, (low + high) / 2, low].filter((v, i, a) => a.indexOf(v) === i).map(v => <g key={v}>
        <path d={`M12 ${y(v)} H714`} stroke="var(--line-hi)" strokeDasharray="3 5"/>
        <text x="721" y={y(v) + 4} fill="currentColor" fontSize="10">{price(v)}</text>
      </g>)}
      <path d={`M${x(at)} 8 V161`} stroke="var(--accent)" strokeDasharray="3 5"/>
      {bars.map(b => <g key={b.end} data-close={b.end}>
        <title>{utc(b.end)} · O {price(b.open)} · H {price(b.high)} · B {price(b.low)} · C {price(b.close)}</title>
        <path d={`M${x(b.end)} ${y(b.high)} V${y(b.low)}`} stroke={b.close >= b.open ? "var(--up)" : "var(--down)"}/>
        <rect x={x(b.end) - body/2} y={Math.min(y(b.open), y(b.close))} width={body}
          height={Math.max(1, Math.abs(y(b.open) - y(b.close)))} fill={b.close >= b.open ? "var(--up)" : "var(--down)"}/>
      </g>)}
      <text x="15" y="175" fontSize="10" fill="currentColor">{utc(first)}</text>
      <text x="705" y="175" textAnchor="end" fontSize="10" fill="currentColor">{utc(at)}</text>
    </svg>
    <figcaption className="muted">Dernière clôture visible : {utc(last.end)} · {price(last.close)}. Les espaces vides ne sont pas remplis.</figcaption>
  </figure>;
}

export function XAssetReplay() {
  const [ranges, setRanges] = useState<Range[] | null>(null);
  const [symbol, setSymbol] = useState("");
  const [start, setStart] = useState("");
  const [cursor, setCursor] = useState<Cursor | null>(null);
  const [step, setStep] = useState<Snapshot | null>(null);
  const [playing, setPlaying] = useState(false);
  const [comments, setComments] = useState<Record<string, Comment>>({});
  const [error, setError] = useState("");
  const modelBusy = useRef(new Set<string>());
  const range = ranges?.find(item => item.id === symbol);
  const visible = step?.at === cursor?.at && step?.symbol === cursor?.symbol ? step : null;

  useEffect(() => {
    const ac = new AbortController();
    api<{ symbols: Range[] }>(BASE, { signal: AbortSignal.any([ac.signal, AbortSignal.timeout(8000)]) }).then(data => {
      if (ac.signal.aborted) return;
      setRanges(data.symbols);
      const first = data.symbols[0];
      if (first) {
        setSymbol(first.id);
        // Start near the most recent archived session while allowing any archived date.
        setStart(current => current || dateInput(Math.max(first.first, first.last - 12 * 3600)));
      }
    }).catch(() => { if (!ac.signal.aborted) setError("Impossible de lire les dates disponibles."); });
    return () => ac.abort();
  }, []);

  useEffect(() => {
    if (!cursor) return;
    const ac = new AbortController();
    const query = new URLSearchParams({ symbol: cursor.symbol, at: String(cursor.at) });
    api<Snapshot>(`${BASE}/step?${query}`, { signal: AbortSignal.any([ac.signal, AbortSignal.timeout(8000)]) })
      .then(data => { if (!ac.signal.aborted) setStep(data); })
      .catch(() => { if (!ac.signal.aborted) { setError("Impossible de charger cette étape."); setPlaying(false); } });
    return () => ac.abort();
  }, [cursor]);

  useEffect(() => {
    if (!playing || !visible || !cursor) return;
    if (cursor.at >= cursor.last) { setPlaying(false); return; }
    const timer = setTimeout(() => setCursor({ ...cursor, at: Math.min(cursor.last, cursor.at + STEP) }), 550);
    return () => clearTimeout(timer);
  }, [playing, visible, cursor]);

  function begin(event: FormEvent) {
    event.preventDefault();
    setError("");
    setPlaying(false);
    const at = replayStart(start);
    if (!range || at == null || at < range.first || at > range.last) {
      setError("Choisis une date UTC dans la plage d’archives de cette paire.");
      return;
    }
    setStep(null);
    setCursor({ symbol: range.id, at, last: range.last });
  }

  async function explain(frame: Snapshot) {
    const key = `${frame.symbol}:${frame.at}`;
    if (modelBusy.current.has(key)) return;
    modelBusy.current.add(key);
    setPlaying(false);
    const target = { symbol: frame.symbol, at: frame.at };
    const remember = (value: Omit<Comment, "symbol" | "at">) => setComments(old => ({ ...old, [key]: { ...target, ...value } }));
    remember({ status: "REQUESTING" });
    try {
      remember(await api<Omit<Comment, "symbol" | "at">>(`${BASE}/explain`, { method: "POST",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(target), signal: AbortSignal.timeout(42_000) }));
    } catch {
      remember({ status: "UNAVAILABLE" });
    } finally {
      modelBusy.current.delete(key);
    }
  }

  const canAdvance = cursor && visible && cursor.at < cursor.last;
  return <main className="xasset" lang="fr">
    <section className="pnl xasset-panel">
      <h2>Replay explicatif XASSET <span className="xasset-tag">ARCHIVES MT5 · M5</span></h2>
      <p>Rejoue le marché sans voir la suite : chaque étape montre seulement les bougies disponibles à cet instant simulé.</p>
      <form className="xasset-controls" onSubmit={begin}>
        <label>Paire <select value={symbol} onChange={e => {
          setPlaying(false);
          setCursor(null);
          setStep(null);
          setError("");
          setSymbol(e.target.value);
          const item = ranges?.find(entry => entry.id === e.target.value);
          const requested = replayStart(start);
          if (item && (requested == null || requested < item.first || requested > item.last)) {
            setStart(dateInput(Math.max(item.first, item.last - 12 * 3600)));
          }
        }}>{ranges?.map(item => <option key={item.id} value={item.id}>{item.symbol}</option>)}</select></label>
        <label>Date de départ (UTC) <input type="datetime-local" value={start} onChange={e => setStart(e.target.value)}
          min={range ? dateInput(range.first) : undefined} max={range ? dateInput(range.last) : undefined} required/></label>
        <button type="submit" className="btn sm" disabled={!range}>Charger le replay</button>
      </form>
      {range && <p className="muted">Archives disponibles : {utc(range.first)} → {utc(range.last)}. Départ à la prochaine clôture M5 si nécessaire.</p>}
      {ranges?.length === 0 && <p>Aucune archive M5 disponible.</p>}
      {error && <p role="alert">{error}</p>}
    </section>
    {cursor && <section className="pnl xasset-panel">
      <h2>Marché à cet instant</h2>
      <div className="xasset-controls">
        <button type="button" className="btn sm" disabled={!canAdvance && !playing} onClick={() => setPlaying(p => !p)}>
          {playing ? "Pause" : "Lecture"}</button>
        <button type="button" className="btn sm" disabled={!canAdvance} onClick={() => {
          setPlaying(false);
          if (canAdvance) setCursor({ ...cursor, at: Math.min(cursor.last, cursor.at + STEP) });
        }}>+1 bougie</button>
        <span>Clôture : {utc(cursor.at)}</span>
        {visible && <strong aria-label="Horloge du replay">{simulatedTime(visible.as_of)}</strong>}
        {cursor.at === cursor.last && <span className="muted">Fin des archives pour cette paire.</span>}
      </div>
      {visible ? <><p className="muted">Horloge simulée : disponibilité estimée cinq secondes après la clôture, pas l’heure de réception réelle.</p>
        <ReplayChart bars={visible.bars} at={visible.at} symbol={visible.facts.find(f => f.id === visible.symbol)?.symbol ?? visible.symbol}/></> :
        <p role="status">{error ? "Étape indisponible." : "Chargement de la bougie…"}</p>}
    </section>}
    {visible && <ReplayObservation step={visible} comment={comments[`${visible.symbol}:${visible.at}`]} onExplain={() => void explain(visible)}/>}
  </main>;
}
