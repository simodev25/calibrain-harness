import asyncio
import json
from types import SimpleNamespace

import pytest
from aiohttp.test_utils import make_mocked_request

from ctb.server import make_app


@pytest.fixture
def dashboard(tmp_path):
    db_path = tmp_path / "custom-data" / "live.db"
    latest = db_path.parent / "research-lab" / "latest.json"
    latest.parent.mkdir(parents=True)
    app = make_app(SimpleNamespace(s=SimpleNamespace(db_path=db_path)))

    def get(path="/research-lab"):
        async def handle():
            request = make_mocked_request("GET", path, app=app)
            match = await app.router.resolve(request)
            assert match.http_exception is None
            return await match.handler(request)

        return asyncio.run(handle())

    return latest, get


def report(*experiments):
    return {"schema": 1, "generation": "G01", "hypotheses_count": 12,
            "resources": {"sdk_requests": 17, "paid_cost_usd": 0},
            "holdout_status": "SEALED", "run_id": "synthetic-fixture",
            "experiments": list(experiments),
            "next_generation": [{"id": "future-fixture", "prerequisites": ["quote-depth"]}]}


def experiment(id, net, trades, *, role="candidate"):
    return {"id": id, "family": "synthetic-family", "role": role, "status": "rejected",
            "reason_codes": ["coverage_gate"],
            "metrics": {"net_usd": net, "mean_usd": None, "coverage": 0.64, "trades": trades,
                        "expectancy_usd": 0.12, "profit_factor": None, "max_drawdown": 0.02},
            "stress": {"net_usd": -12.34, "trades": trades},
            "folds": {"2025-Q1": {"net_usd": 3.21}}, "regimes": {"high-vol": {"net_usd": -4.32}},
            "curve": [["2025-01-06", 100000, 0], ["2025-01-07", 99999, 0.00001]]}


def test_only_explicit_latest_artifact_is_read(dashboard):
    latest, get = dashboard
    (latest.parent / "archived.json").write_text(json.dumps(report()))
    empty = get("/research-lab?file=archived.json")
    assert empty.status == 200
    assert "No published report" in empty.text
    assert "synthetic-fixture" not in empty.text
    assert 'href="/"' in empty.text

    # A new atomic publication is visible on the next request, not cached in the app.
    replacement = latest.with_suffix(".tmp")
    replacement.write_text(json.dumps(report()))
    replacement.replace(latest)
    published = get()
    assert "synthetic-fixture" in published.text
    assert published.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("data", [
    b"{", b"\xff", b"[]", b'{"schema":true,"experiments":[]}',
    b'{"schema":2,"experiments":[]}', b'{"schema":1,"experiments":{}}',
    b'{"schema":1,"experiments":[],"resources":[]}',
    b'{"schema":1,"experiments":[],"resources":{"n":NaN}}',
    b'{"schema":1,"experiments":[],"resources":{"nested":' + b"[" * 2000 + b"0" + b"]" * 2000 + b"}}",
], ids=[
    "broken-json", "bad-encoding", "not-object", "boolean-schema", "unknown-schema", "bad-experiments",
    "bad-resources", "nan", "too-deep",
])
def test_malformed_or_unsupported_report_does_not_render_results(dashboard, data):
    latest, get = dashboard
    latest.write_bytes(data)
    page = get()
    assert page.status == 200
    assert "Report unavailable" in page.text
    assert "Outcome ranking" not in page.text


def test_oversized_report_does_not_render_results(dashboard):
    latest, get = dashboard
    # Valid JSON with only trailing whitespace beyond the accepted artifact size.
    latest.write_bytes(json.dumps(report()).encode() + b" " * (4 * 1024 * 1024))
    page = get().text
    assert "size limit" in page
    assert "synthetic-fixture" not in page


def test_latest_symlink_is_not_followed(dashboard):
    latest, get = dashboard
    other = latest.parent.parent / "not-a-report.json"
    other.write_text(json.dumps(report()))
    latest.symlink_to(other)
    assert "synthetic-fixture" not in get().text


def test_execution_costs_are_labeled_as_assumptions_not_broker_tariffs(dashboard):
    latest, get = dashboard
    value = report()
    value["execution_model"] = {"scenarios": [{"fee_bp": 0.5}, {"fee_bp": 1.5}]}
    latest.write_text(json.dumps(value))
    _, heading, detail = get().text.partition("Execution assumptions")
    assert heading
    assumptions = detail.split("</details>", 1)[0]
    assert "not historical broker tariffs" in assumptions
    assert "fee_bp" in assumptions and "0.5" in assumptions and "1.5" in assumptions


def test_ranks_known_candidate_outcomes_without_ranking_controls_or_zero_trades(dashboard):
    latest, get = dashboard
    latest.write_text(json.dumps(report(
        experiment("candidate-low", -3, 2), experiment("candidate-high", 42.5, 5),
        experiment("cash-control", 0, 0, role="control"),
        experiment("endpoint-control", 999, 10, role="control"),
        experiment("no-fills", 999, 0),
    )))
    page = get().text
    ranking = page.split("Outcome ranking", 1)[1].split("</table>", 1)[0]
    assert ranking.index("candidate-high") < ranking.index("candidate-low") < ranking.index("endpoint-control")
    assert ranking.count("Unranked") == 3
    for text in ("Known-only simulation", "not forecasts", "42.50", "64.00%", "coverage_gate",
                 "Stress scenario", "-12.34", "2025-Q1", "3.21", "high-vol", "-4.32",
                 "Historical expectancy", "sdk_requests", "SEALED", "G01", "synthetic-fixture"):
        assert text in page
    assert "future-fixture" not in ranking
    assert "future-fixture" in page.split("Next generation", 1)[1]


def test_unavailable_fields_are_not_treated_as_zero_or_interpolated(dashboard):
    latest, get = dashboard
    arm = experiment("partial-fixture", None, 3)
    arm.update(stress=None, folds={"2025-Q2": None}, regimes={"low": []}, reason_codes=None,
               curve=[["2025-01-06", 100000, 0], ["2025-01-07", None, None],
                      ["2025-01-08", 99999, 0.001], ["2025-01-09", 99998, 0.002]])
    value = report(None, arm, {"id": "invalid-curve", "curve": [["not a date", 7, 0]]})
    value.update(resources=None, holdout_status=None, next_generation=None)
    latest.write_text(json.dumps(value))
    page = get().text
    assert "Unranked" in page and "Unavailable" in page
    assert "Closed equity" in page and "Closed-equity drawdown" in page
    assert "2025-01-06" in page and "2025-01-09" in page
    # Both series show one isolated observation and one line segment past the gap.
    assert page.count("<circle ") == 2
    assert page.count("<polyline ") == 2
    assert "not a date" not in page


def test_sensitivity_is_ranked_and_execution_coverage_is_distinct_from_known_outcomes(dashboard):
    latest, get = dashboard
    arm = experiment("sensitivity-fixture", -1, 1, role="sensitivity")
    arm.update(feature_coverage=0.88, executable_coverage=0.72,
               observed_statuses={"exit_unknown": 1})
    latest.write_text(json.dumps(report(arm)))
    page = get().text
    assert "Unranked" not in page
    assert "Feature coverage" in page and "88.00%" in page
    assert "Executable coverage" in page and "72.00%" in page
    assert "exit_unknown" in page
    assert "0.001%" in page  # A small observed drawdown is not displayed as zero.


def test_research_lifecycle_and_secondary_statistical_diagnostics(dashboard):
    latest, get = dashboard
    arm = experiment("tested", -10, 100)
    arm.update(status="REJECTED", dsr=0.067, pbo=None, comparisons={"cash": {"holm_p": 0.58}})
    latest.write_text(json.dumps(report(arm)))
    page = get().text
    assert "Rejected candidates" in page and "Validated candidates" in page
    assert "Deflated Sharpe" in page and "0.067" in page
    assert "Backtest overfitting (PBO)" in page and "Holm-adjusted" in page and "0.58" in page


def test_capacity_ceiling_is_surfaced_when_observed(dashboard):
    latest, get = dashboard
    value = report(experiment("candidate", 10, 5))
    value["capacity_bound"] = {"base_usd": 2218.23, "stress_usd": 1831.18, "base_usd_days": 128}
    latest.write_text(json.dumps(value))
    page = get().text
    assert "Opportunity ceiling" in page and "2,218.23" in page and "1,831.18" in page
    assert "not tradable" in page


def test_artifact_strings_are_rendered_as_text_never_markup(dashboard):
    latest, get = dashboard
    payload = '</script><img src=x onerror="oops">&\ud800'
    arm = experiment(payload, 1, 1)
    arm.update(family=payload, status=payload, reason_codes=[payload], folds={payload: {"net_usd": 2}})
    value = report(arm)
    value.update(run_id=payload, resources={payload: [payload]}, next_generation=[{"id": payload}])
    latest.write_text(json.dumps(value))
    response = get()
    assert response.content_type == "text/html"
    assert "<script" not in response.text and "<img" not in response.text
    assert "&lt;/script&gt;&lt;img src=x onerror=&quot;oops&quot;&gt;&amp;" in response.text
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]


def test_research_dashboard_does_not_register_mutation_methods(dashboard):
    # Resolving a POST must not reach a handler, even with an otherwise valid JSON request.
    latest, _ = dashboard
    app = make_app(SimpleNamespace(s=SimpleNamespace(db_path=latest.parent.parent / "live.db")))

    async def resolve():
        request = make_mocked_request("POST", "/research-lab", headers={"Content-Type": "application/json"}, app=app)
        match = await app.router.resolve(request)
        return match.http_exception.status

    assert asyncio.run(resolve()) == 405
