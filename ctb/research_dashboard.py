"""Read-only view of the research runner's atomically published summary."""

from __future__ import annotations

import asyncio
import json
import math
import os
import stat
from datetime import date
from html import escape
from itertools import groupby, islice
from pathlib import Path

from aiohttp import web

MAX_REPORT_BYTES = 2 * 1024 * 1024
MAX_REPORT_DEPTH = 32
MAX_EXPERIMENTS = 64
MAX_CURVE_DAYS = 1500
UNAVAILABLE = "Unavailable"

METRICS = {
    "net_usd": "Net P&L (USD)", "mean_usd": "Mean P&L (USD)", "net_return": "Net return",
    "trades": "Closed trades", "expectancy_usd": "Historical expectancy (USD)",
    "profit_factor": "Profit factor", "sharpe": "Sharpe", "sortino": "Sortino", "calmar": "Calmar",
    "max_drawdown": "Max closed-equity drawdown", "active_weeks": "Active weeks",
    "observations": "Observations", "coverage": "Coverage", "turnover": "Turnover",
}


def register_research_dashboard(routes: web.RouteTableDef, data_dir: Path) -> None:
    latest = data_dir / "research-lab" / "latest.json"

    @routes.get("/research-lab")
    async def research_lab(_: web.Request) -> web.Response:
        # Keep file IO, parsing and rendering off the terminal's event loop.
        body = await asyncio.to_thread(_render_latest, latest)
        return web.Response(body=body.encode("utf-8", "replace"), content_type="text/html", charset="utf-8", headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; "
                                       "form-action 'none'; frame-ancestors 'none'",
            "X-Content-Type-Options": "nosniff",
        })


def _invalid_constant(value: str) -> None:
    raise ValueError(f"Non-JSON number: {value}")


def _within_depth(value, remaining=MAX_REPORT_DEPTH) -> bool:
    if isinstance(value, dict):
        return remaining > 0 and all(_within_depth(item, remaining - 1) for item in value.values())
    if isinstance(value, list):
        return remaining > 0 and all(_within_depth(item, remaining - 1) for item in value)
    return True


def _render_latest(latest: Path) -> str:
    try:
        # The runner replaces a regular file, never a symlink or a stream.
        if latest.parent.is_symlink() or not stat.S_ISREG(latest.lstat().st_mode):
            return _page("<p>Report unavailable: expected a regular published file.</p>")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(latest, flags), "rb") as file:
            if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
                return _page("<p>Report unavailable: expected a regular published file.</p>")
            raw = file.read(MAX_REPORT_BYTES + 1)
    except FileNotFoundError:
        return _page("<p>No published report. The Research Lab will show results after a run publishes its summary.</p>")
    except OSError:
        return _page("<p>Report unavailable: the published summary could not be read.</p>")
    if len(raw) > MAX_REPORT_BYTES:
        return _page("<p>Report unavailable: the published summary exceeds the size limit.</p>")
    try:
        report = json.loads(raw.decode("utf-8"), parse_constant=_invalid_constant)
    except (ValueError, RecursionError):
        return _page("<p>Report unavailable: the published summary is not valid JSON.</p>")
    if (not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1
            or any(report.get(key) is not None and not isinstance(report[key], kind)
                   for key, kind in (("experiments", list), ("resources", dict)))
            or not _within_depth(report)):
        return _page("<p>Report unavailable: the published summary has an unsupported format.</p>")
    return _page(_render_report(report))


def _text(value) -> str:
    if not isinstance(value, str) or not value.strip():
        return UNAVAILABLE
    return escape(value[:240] + ("…" if len(value) > 240 else ""))


def _number(value) -> float | None:
    if type(value) not in (int, float):
        return None
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def _count(value) -> str:
    return f"{value:,}" if type(value) is int and value >= 0 and _number(value) is not None else UNAVAILABLE


def _mapping(value) -> dict:
    return value if isinstance(value, dict) else {}


def _percent(raw) -> str:
    value = _number(raw)
    if value is None or not math.isfinite(percent := value * 100):
        return UNAVAILABLE
    return f"{percent:.3g}%" if 0 < abs(percent) < 0.01 or abs(percent) >= 1e6 else f"{percent:.2f}%"


def _metric(metrics, key) -> str:
    raw = _mapping(metrics).get(key)
    if key in ("trades", "active_weeks", "observations"):
        return _count(raw)
    if key in ("net_return", "max_drawdown", "coverage"):
        return _percent(raw)
    value = _number(raw)
    if value is None:
        return UNAVAILABLE
    return f"{value:,.2f}" if abs(value) < 1e12 else f"{value:.6g}"


def _metadata(value, depth=0) -> str:
    """Render bounded plain-text metadata from the resource or planning sections."""
    if isinstance(value, dict) and value and depth < 4:
        pairs = "".join(f"<dt>{_text(key)}</dt><dd>{_metadata(item, depth + 1)}</dd>"
                        for key, item in islice(value.items(), 24))
        return f"<dl>{pairs}</dl>" + ("<p>Additional entries omitted.</p>" if len(value) > 24 else "")
    if isinstance(value, list) and value and depth < 4:
        items = "".join(f"<li>{_metadata(item, depth + 1)}</li>" for item in value[:24])
        return f"<ul>{items}</ul>" + ("<p>Additional entries omitted.</p>" if len(value) > 24 else "")
    if type(value) is bool:
        return "Yes" if value else "No"
    if (number := _number(value)) is not None:
        return f"{number:.8g}"
    return _text(value)


def _rank_score(arm: dict) -> float | None:
    metrics = _mapping(arm.get("metrics"))
    trades = metrics.get("trades")
    if (arm.get("role") in ("candidate", "sensitivity", "variant") and type(trades) is int
            and trades > 0 and _number(trades) is not None):
        return _number(metrics.get("net_usd"))
    return None


def _table(headings, rows) -> str:
    head = "".join(f'<th scope="col">{label}</th>' for label in headings)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="table-scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _render_report(report: dict) -> str:
    values = report.get("experiments") or []
    scored = [(arm, _rank_score(arm)) for arm in values[:MAX_EXPERIMENTS]
              if isinstance(arm, dict) and isinstance(arm.get("id"), str) and arm["id"].strip()]
    scored.sort(key=lambda item: (item[1] is None, -(item[1] or 0)))
    rows, cards = [], []
    for index, (arm, score) in enumerate(scored, 1):
        name = _text(arm["id"])
        metrics, stress = arm.get("metrics"), arm.get("stress")
        reasons = arm.get("reason_codes")
        reason_text = (", ".join(_text(code) for code in reasons[:24]) or "None reported"
                       if isinstance(reasons, list) else UNAVAILABLE)
        rows.append((str(index) if score is not None else "Unranked", f'<a href="#experiment-{index}">{name}</a>',
                     _text(arm.get("family")), _text(arm.get("role")), _text(arm.get("status")),
                     *(_metric(metrics, key) for key in ("net_usd", "trades", "coverage", "max_drawdown")),
                     _metric(stress, "net_usd"), reason_text))
        cards.append(_experiment(index, name, arm))

    heading = ("Rank", "Experiment", "Family", "Role", "Outcome", escape(METRICS["net_usd"]), METRICS["trades"],
               "Known-outcome coverage", METRICS["max_drawdown"], "Stress net (USD)", "Reason codes")
    ranking = _table(heading, rows) if rows else "<p>Experiment outcomes unavailable.</p>"
    omitted = len(values) - len(scored)
    if omitted:
        ranking += f"<p>{omitted} entries are malformed or beyond the display limit; rankings cover displayed rows only.</p>"
    resources = _metadata(report.get("resources"))
    assumptions = _metadata(report.get("execution_model"))
    queue = report.get("next_generation")
    planned = "<p>No plans reported.</p>" if queue == [] else _metadata(queue)
    def status_count(states, *, candidates=False):
        if omitted or report.get("experiments") is None:
            return UNAVAILABLE
        return _count(sum(isinstance(arm.get("status"), str) and arm["status"].upper() in states and
                          (not candidates or arm.get("role") == "candidate") for arm, _ in scored))

    return f"""<dl class="facts"><div><dt>Generation</dt><dd>{_text(report.get('generation'))}</dd></div>
 <div><dt>Run ID</dt><dd>{_text(report.get('run_id'))}</dd></div>
 <div><dt>Hypotheses</dt><dd>{_count(report.get('hypotheses_count'))}</dd></div>
 <div><dt>Holdout status</dt><dd>{_text(report.get('holdout_status'))}</dd></div>
 <div><dt>Active in this snapshot</dt><dd>{status_count(('BACKTESTING', 'ROBUSTNESS_TESTING'))}</dd></div>
 <div><dt>Rejected candidates</dt><dd>{status_count(('FAILED', 'REJECTED'), candidates=True)}</dd></div>
 <div><dt>Validated candidates</dt><dd>{status_count(('OUT_OF_SAMPLE_VALIDATED', 'PAPER_TRADING', 'DEMO_VALIDATED'), candidates=True)}</dd></div>
 {_capacity(report.get('capacity_bound'))}</dl>
<section><h2>Outcome ranking</h2><p>Candidates and sensitivity variants with closed trades are ranked by known net P&amp;L.
Controls are references, not ranked. The ordering is not a robustness decision; see outcomes and reason codes.</p>{ranking}</section>
<div class="grid"><section><h2>Resources</h2>{resources}
<details><summary>Execution assumptions</summary><p>Modeled costs, not historical broker tariffs.</p>{assumptions}</details></section>
<section><h2>Next generation · planned</h2><p>Plans and prerequisites, not measured results.</p>{planned}</section></div>
{''.join(cards)}"""


def _capacity(value) -> str:
    bound = _mapping(value)
    base, stress = _number(bound.get("base_usd")), _number(bound.get("stress_usd"))
    if base is None and stress is None:
        return ""
    return (f"<div><dt>Opportunity ceiling · not tradable</dt>"
            f"<dd>base {_metric({'net_usd': base}, 'net_usd')} · stress {_metric({'net_usd': stress}, 'net_usd')}</dd></div>")


def _experiment(index: int, name: str, arm: dict) -> str:
    curve = _curve(arm.get("curve"))
    equity = _chart(curve, 1, "Closed equity (USD)", "net_usd", "#68d8bf")
    drawdown = _chart(curve, 2, "Closed-equity drawdown (%)", "max_drawdown", "#ff9a65")
    metrics, stress = arm.get("metrics"), arm.get("stress")
    sections = [("Base scenario", metrics), ("Stress scenario", stress)]
    if "development" in arm:
        sections.append(("Development sample", arm["development"]))
    for key, label in (("folds", "Quarter"), ("regimes", "Regime")):
        slices = _mapping(arm.get(key))
        sections.extend((f"{label} · {_text(name)}", values) for name, values in islice(slices.items(), 24))
        if not slices:
            sections.append((f"{label} breakdown", None))
    rows = ((name, *(_metric(metrics, key) for key in METRICS)) for name, metrics in sections)
    details = _table(("Sample", *(escape(label) for label in METRICS.values())), rows)
    coverage = (f"<p>Feature coverage: {_percent(arm.get('feature_coverage'))} · "
                f"Executable coverage: {_percent(arm.get('executable_coverage'))}</p>")
    statuses = "".join(f"<p>{title}</p>{_metadata(arm[key])}" for key, title in (
        ("observed_statuses", "Base opportunity outcomes"), ("stress_statuses", "Stress opportunity outcomes"),
    ) if key in arm)
    diagnostics = _metadata({
        "Deflated Sharpe": arm.get("dsr"), "Backtest overfitting (PBO)": arm.get("pbo"),
        "Paired comparisons (Holm-adjusted p-values)": arm.get("comparisons"),
    })
    return f"""<section id="experiment-{index}"><h2>{name}</h2><div class="grid">{equity}{drawdown}</div>
 {coverage}<details><summary>Base, stress, quarterly and regime metrics</summary>{details}{statuses}</details>
 <details><summary>Statistical diagnostics</summary>{diagnostics}</details></section>"""


def _curve(raw) -> list[tuple[int, float | None, float | None] | None]:
    if not isinstance(raw, list) or len(raw) > MAX_CURVE_DAYS:
        return []
    rows, previous = [], 0
    for row in raw:
        if not isinstance(row, list) or len(row) != 3 or not isinstance(row[0], str) or len(row[0]) != 10:
            rows.append(None)
            continue
        try:
            day = date.fromisoformat(row[0]).toordinal()
        except ValueError:
            rows.append(None)
            continue
        if day <= previous:
            rows.append(None)
            continue
        rows.append((day, _number(row[1]), _number(row[2])))
        previous = day
    return rows


def _chart(rows, column: int, title: str, metric: str, color: str) -> str:
    heading = f"<figure><figcaption>{title}</figcaption>"
    observed = [row[column] for row in rows if row is not None and row[column] is not None]
    if not observed:
        return heading + f"<p>{UNAVAILABLE}</p></figure>"
    first = next(row[0] for row in rows if row is not None)
    last = next(row[0] for row in reversed(rows) if row is not None)
    low, high = min(observed), max(observed)
    if column == 2:
        low, high = min(low, 0), max(high, 0)
    # Scaling the difference prevents overflow for extreme but finite artifact numbers.
    scale = 0.5 if not math.isfinite(high - low) else 1
    span = high * scale - low * scale
    points = [None if row is None or row[column] is None else (
        10 + 460 * ((row[0] - first) / (last - first) if first != last else 0.5),
        10 + 100 * ((high * scale - row[column] * scale) / span if span else 0.5),
    ) for row in rows]
    marks = []
    for known, segment in groupby(points, key=lambda p: p is not None):
        if not known:
            continue
        line = list(segment)
        if len(line) == 1:
            x, y = line[0]
            marks.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="{color}"/>')
        else:
            coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in line)
            marks.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2"/>')
    return f"""{heading}<svg viewBox="0 0 480 120" role="img" aria-label="{title}">
<path d="M10 10H470 M10 60H470 M10 110H470" stroke="#303744"/>{''.join(marks)}</svg>
<small>{date.fromordinal(first)} — {date.fromordinal(last)} UTC · scale:
{_metric({metric: low}, metric)} to {_metric({metric: high}, metric)}</small></figure>"""


def _page(content: str) -> str:
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Research Lab · Calibrain Harness</title>
<style>
:root{color-scheme:dark;background:#101215;color:#f0f2f5;font:15px/1.55 system-ui,sans-serif}
body{margin:0}main{max-width:1280px;margin:auto;padding:clamp(16px,4vw,48px)}
a{color:#ffd2ac;text-underline-offset:4px}h1{font-size:clamp(2rem,5vw,3.5rem);margin:.2em 0;line-height:1.1}
h2{margin:0 0 .45em;font-size:1.23rem}p{margin:.4em 0 1em;color:#bac2cf}
header{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
.eyebrow{font:600 .77rem ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#ffae70}
.notice{border-left:3px solid #ff9a65;padding:.45rem 1rem;background:#201a18;margin:1rem 0 1.5rem}
.notice strong{color:#ffd2ac}section,.facts>div{border:1px solid #303744;border-radius:12px;background:#191d23;padding:16px;min-width:0}
section{margin:0 0 1rem}dl{margin:.2em 0 .8em}dt,small{color:#bac2cf}dd{margin:0 0 .5em;overflow-wrap:anywhere}
dd dl,dd ul{margin:.1em 0 .5em;padding-left:1em}ul{padding-left:1.3em}
.grid,.facts{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr))}
.facts{grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));margin-bottom:1rem}.facts dd{margin:0}
.table-scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{text-align:left;padding:.55rem .7rem;border-bottom:1px solid #303744;vertical-align:top;min-width:4rem}
th{color:#bac2cf;font-size:.8rem}section,td{overflow-wrap:anywhere}td{max-width:18rem}
figure{margin:0;padding:12px;background:#121519;border-radius:8px;min-width:0}figcaption{font-weight:600}
svg{display:block;width:100%;margin-top:.35em}summary{cursor:pointer;color:#ffd2ac}details{margin-top:.85rem}
</style>
<body><main><header><span class="eyebrow">Calibrain Harness / Read-only</span><a href="/">← Back to terminal</a></header>
<h1>Research Lab</h1><p class="notice"><strong>Known-only simulation.</strong> These historical modeled outcomes are not forecasts, live returns,
or evidence of a continuous executable portfolio. Historical expectancy describes the observed sample. Missing evidence is unavailable, never zero.
Curves show closed outcomes only, not intratrade equity. Gaps mark unavailable points in the published series.</p>
""" + content + "</main></body></html>"
