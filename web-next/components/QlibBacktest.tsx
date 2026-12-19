'use client';

import { useEffect, useState } from 'react';
import { Activity, ArrowDownToLine, ArrowUpRight, Database, FlaskConical, History, Play } from 'lucide-react';
import { active, cancel, catalog, check, csv, detail, launch, list, mergeRuns, type Catalog, type Point,
  type Preview, type Report, type Run } from '../lib/qlib-backtest';
import styles from './QlibBacktest.module.css';

const num = new Intl.NumberFormat('fr-FR');
const dec = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2, minimumFractionDigits: 2 });
const price = new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 5, maximumFractionDigits: 5 });
const utc = (seconds: number) => Number.isFinite(seconds) ? new Date(seconds * 1000).toISOString().slice(0, 16).replace('T', ' ') : '—';
const signed = (value: number) => `${value > 0 ? '+' : ''}${dec.format(value)} %`;
const labels = { queued: 'En attente', running: 'Calcul en cours', succeeded: 'Terminé', failed: 'Échec', cancelled: 'Annulé' };

function Equity({ points }: { points: Point[] }) {
  const lo = Math.min(100, ...points.flatMap(p => [p.net, p.gross]));
  const hi = Math.max(100, ...points.flatMap(p => [p.net, p.gross]));
  const padding = Math.max((hi - lo) * .09, .025);
  const x = (at: number) => 64 + 805 * ((at - points[0].at) / (points.at(-1)!.at - points[0].at || 1));
  const y = (value: number) => 218 - 202 * (value - lo + padding) / (hi - lo + 2 * padding);
  const make = (key: 'net' | 'gross') => points.map((p, i) => `${i ? 'L' : 'M'}${x(p.at).toFixed(2)} ${y(p[key]).toFixed(2)}`).join(' ');
  const end = points.at(-1)!;
  const netPath = make('net');
  return <figure className={styles.chart}>
    <svg viewBox="0 0 892 253" role="img" aria-label={`Indice du portefeuille en UTC : brut ${dec.format(end.gross)}, net ${dec.format(end.net)}`}>
      <defs><linearGradient id="qlib-equity" x1="0" y1="0" x2="0" y2="1"><stop stopColor="#5acfc0" stopOpacity=".24"/><stop offset="1" stopColor="#5acfc0" stopOpacity="0"/></linearGradient></defs>
      {[0, .25, .5, .75, 1].map(t => {
        const value = lo - padding + t * (hi - lo + 2 * padding);
        return <g key={t}><path d={`M64 ${y(value)}H869`} stroke="currentColor" opacity=".17"/><text x="56" y={y(value) + 4} textAnchor="end">{dec.format(value)}</text></g>;
      })}
      <path d={`M64 ${y(100)}H869`} stroke="#9caeb3" strokeDasharray="3 7" opacity=".6"/>
      <path d={`${netPath} L${x(end.at)} 218 L64 218 Z`} fill="url(#qlib-equity)"/>
      <path d={make('gross')} fill="none" stroke="#e4ad6f" strokeWidth="1.9" strokeDasharray="5 5"/>
      <path d={netPath} fill="none" stroke="#5acfc0" strokeWidth="2.2"/>
      <text x="64" y="242">{utc(points[0].at).slice(0, 10)}</text>
      <text x="869" y="242" textAnchor="end">{utc(end.at).slice(0, 10)} UTC</text>
    </svg>
    <figcaption><span className={styles.netKey}>Indice net</span><span className={styles.grossKey}>Indice brut</span><span>Base 100</span></figcaption>
  </figure>;
}

export function QlibResults({ report, id }: { report: Report; id: string }) {
  const stats = [
    ['Rendement net', signed(report.net_return_pct), `${signed(report.gross_return_pct)} hors frais`],
    ['Baisse maximale', signed(report.max_drawdown_pct), 'Pic à creux · indice net'],
    ['Transactions', num.format(report.trades), 'Allers-retours simulés'],
    ['Frais simulés', `${dec.format(report.cost_points)} pts`, `${report.cost_bps ?? '—'} pb par côté`],
  ];
  const recent = report.fills.slice(-12).reverse();
  return <>
    <div className={styles.metrics}>{stats.map(([title, value, hint], i) => <article key={title} className={i === 0 ? styles.primaryMetric : ''}>
      <div>{title}</div><strong>{value}</strong><small>{hint}</small>
    </article>)}</div>
    <section className={styles.card} aria-label="Courbe de portefeuille">
      <div className={styles.sectionHead}><div><div className={styles.kicker}>HORS ÉCHANTILLON</div><h2>Courbe de portefeuille</h2></div><Activity size={20} aria-hidden="true"/></div>
      {report.curve.length > 0 && <Equity points={report.curve}/>}
      {report.trades === 0 && <p className={styles.help}>Aucune transaction : le portefeuille simulé est resté en cash.</p>}
      {Number.isFinite(report.test_start) && <p className={styles.help}>{utc(report.test_start)} UTC · {num.format(report.train_count)} observations d’entraînement / {num.format(report.test_count)} de test</p>}
    </section>
    <section className={styles.card}>
      <div className={styles.sectionHead}><div><div className={styles.kicker}>EXÉCUTIONS SIMULÉES</div><h2>Journal des transactions</h2></div>
        <a className={styles.secondary} href={csv(id)} download><ArrowDownToLine size={15} aria-hidden="true"/> CSV</a></div>
      {recent.length > 0 ? <div className={styles.tableWrap}><table><thead><tr><th>Heure UTC</th><th>Sens</th><th>Prix</th><th>Quantité</th><th>Frais</th></tr></thead>
        <tbody>{recent.map((r, i) => <tr key={`${r.at}-${i}`}><td>{utc(r.at)}</td><td>{r.side === 'buy' ? 'Achat' : 'Vente'}</td>
          <td>{price.format(r.price)}</td><td>{dec.format(r.amount)}</td><td>{dec.format(r.fee)}</td></tr>)}</tbody></table></div> : <p className={styles.help}>Aucune exécution à afficher.</p>}
      {report.fills.length > recent.length && <p className={styles.help}>Les 12 dernières exécutions sont affichées ; le CSV contient le journal complet.</p>}
    </section>
  </>;
}

export function QlibBacktest() {
  const [source, setSource] = useState<Catalog | null>(null);
  const [runs, setRuns] = useState<Run[]>([]);
  const [result, setResult] = useState<Run | null>(null);
  const [working, setWorking] = useState<Run | null>(null);
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [cost, setCost] = useState('1');
  const [preview, setPreview] = useState<Preview | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let live = true;
    catalog().then(data => {
      if (!live) return;
      setSource(data);
      setStart(data.dataset?.start ?? '');
      setEnd(data.dataset?.end ?? '');
    }).catch(() => { if (live) setError('Impossible de joindre le service de recherche.'); });
    list().then(async items => {
      if (!live) return;
      setRuns(previous => mergeRuns(previous, items));
      setWorking(previous => previous ?? items.find(active) ?? null);
      const last = items.find(r => r.status === 'succeeded');
      if (last) {
        const run = await detail(last.id);
        if (live) setResult(previous => previous ?? run);
      }
    }).catch(() => { if (live) setError('Historique Qlib indisponible.'); });
    return () => { live = false; };
  }, []);

  const activeId = working && active(working) ? working.id : null;
  useEffect(() => {
    if (!activeId) return;
    let live = true;
    let next: ReturnType<typeof setTimeout>;
    async function refresh(id: string) {
      try {
        const run = await detail(id);
        if (!live) return;
        setWorking(run);
        setRuns(prev => [run, ...prev.filter(r => r.id !== id)]);
        if (run.status === 'succeeded') setResult(run);
        if (active(run)) next = setTimeout(() => { void refresh(id); }, 1400);
      } catch {
        if (live) {
          setError('Le suivi du run est indisponible. Nouvelle tentative en cours.');
          next = setTimeout(() => { void refresh(id); }, 2800);
        }
      }
    }
    void refresh(activeId);
    return () => { live = false; clearTimeout(next); };
  }, [activeId]);

  async function action(task: () => Promise<void>) {
    if (pending) return;
    setPending(true); setError('');
    try { await task(); }
    catch (e) { setError(e instanceof Error ? e.message : 'Une erreur est survenue.'); }
    finally { setPending(false); }
  }

  const dataset = source?.dataset;
  return <main className={styles.lab}>
    <header className={styles.hero}>
      <div><div className={styles.kicker}><FlaskConical size={16} aria-hidden="true"/> CALIBRAIN / RECHERCHE QUANTITATIVE</div>
        <h1>Backtest <span>Qlib</span></h1><p>Évaluer une stratégie sur des bougies OANDA, sans intervenir sur le compte de trading.</p></div>
      <div className={styles.heroMeta}><span>Simulation hors ligne</span><small>Microsoft Qlib 0.9.8 <ArrowUpRight size={13} aria-hidden="true"/></small></div>
    </header>
    <div className={styles.layout}>
      <aside className={styles.sidebar} aria-label="Configuration et historique">
        <section className={styles.card}>
          <div className={styles.sectionHead}><div><div className={styles.kicker}>01 / CONFIGURATION</div><h2>Nouvelle simulation</h2></div><Database size={17} aria-hidden="true"/></div>
          <div className={styles.tags}><span>EURUSD.pro</span><span>M15</span><span>LightGBM</span></div>
          <p className={styles.help}>{dataset ? `${num.format(dataset.bars)} bougies · ${dataset.start} → ${dataset.end} UTC` : source?.reason ?? 'Vérification de la source OANDA…'}</p>
          <form className={styles.form} onSubmit={e => {
            e.preventDefault(); if (!dataset) return;
            void action(async () => { setPreview(null); setPreview(await check({dataset_id: dataset.id, start, end, cost_bps: Number(cost)})); });
          }}>
            <label>Du (UTC)<input type="date" required disabled={pending} value={start} min={dataset?.start} max={end || dataset?.end} onChange={e => { setStart(e.target.value); setPreview(null); }}/></label>
            <label>Au (UTC, inclus)<input type="date" required disabled={pending} value={end} min={start || dataset?.start} max={dataset?.end} onChange={e => { setEnd(e.target.value); setPreview(null); }}/></label>
            <label>Frais hypothétiques (pb par côté)<input type="number" min="0" max="50" step="0.1" required disabled={pending} value={cost} onChange={e => { setCost(e.target.value); setPreview(null); }}/></label>
            <button className={styles.secondary} disabled={!source?.ready || pending || !!activeId}>Vérifier les données</button>
          </form>
          {preview && <p className={styles.preview} role="status">Entraînement : {num.format(preview.train_count)} · Test : {num.format(preview.test_count)}<br/>
            Début du test : {utc(preview.test_start)} UTC<br/>{num.format(preview.excluded)} observations exclues</p>}
          <button className={styles.launch} disabled={!preview || pending || !!activeId} onClick={() => {
            if (preview) void action(async () => {
              const run = await launch(preview.id);
              setWorking(run); setRuns(previous => mergeRuns([run], previous)); setPreview(null);
            });
          }}><Play size={15} aria-hidden="true"/> Lancer le backtest</button>
          {activeId && <button className={styles.secondary} disabled={pending} onClick={() => {
            void action(async () => {
              const run = await cancel(activeId);
              setWorking(run); setRuns(prev => [run, ...prev.filter(r => r.id !== run.id)]);
            });
          }}>Annuler le calcul</button>}
          {working && <p className={styles.help} role="status">{labels[working.status]}{working.error ? ` · ${working.error}` : ''}</p>}
          {error && <p className={styles.error} role="alert">{error}</p>}
        </section>
        <section className={styles.card}>
          <div className={styles.sectionHead}><div><div className={styles.kicker}>02 / JOURNAL</div><h2>Historique</h2></div><History size={17} aria-hidden="true"/></div>
          {runs.length === 0 ? <p className={styles.help}>Aucun run enregistré.</p> : <ul className={styles.history}>
            {runs.map(run => <li key={run.id}><button type="button" aria-pressed={result?.id === run.id} disabled={pending} onClick={() => {
              void action(async () => { setResult(await detail(run.id)); });
            }}><span>{utc(run.created)} UTC</span><small>{labels[run.status]}</small></button></li>)}
          </ul>}
        </section>
      </aside>
      <div className={styles.results}>
        {result?.report ? <QlibResults report={result.report} id={result.id}/> : <section className={`${styles.card} ${styles.empty}`}>
          <div className={styles.emptyIcon}><Activity size={27} aria-hidden="true"/></div><div className={styles.kicker}>RÉSULTATS QLIB</div>
          <h2>{result ? labels[result.status] : 'Aucun résultat affiché'}</h2>
          <p>{result?.error ?? 'Vérifiez la couverture, lancez une simulation, puis retrouvez ici les courbes et les exécutions.'}</p>
        </section>}
        <p className={styles.note}>Recherche sur bougies · Positions longues ou cash, sans levier. Les prix et frais simulés ne modélisent ni les lots, ni la marge, ni le slippage MT5. Aucun ordre envoyé.</p>
      </div>
    </div>
  </main>;
}
