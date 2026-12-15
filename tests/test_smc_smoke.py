from scripts.smc_smoke import extract_paths, main, plan


def test_extracts_literals_and_normalises_templates():
    js = ['a("/api/overview");b(`/api/smc/${encodeURIComponent(e)}`);c(\'/api/news\')',
          'post("/api/kill");fetch("/api/decisions?"+q);x="/apiary"']
    assert extract_paths(js) == ["/api/decisions?", "/api/kill", "/api/news", "/api/overview", "/api/smc/{}"]


def test_plan_gets_only_allowlisted_read_paths():
    get, skipped = plan(["/api/overview", "/api/kill", "/api/trading", "/api/close", "/api/keys",
                         "/api/decide", "/api/runs/start", "/api/smc/{}", "/api/events", "/api/news"])
    assert get == ["/api/overview", "/api/news"]
    assert "/api/kill" in skipped and "/api/events" in skipped and "/api/runs/start" in skipped


def test_refuses_non_loopback_base():
    assert main(["--base", "http://example.com"]) == 2


def test_smoke_checks_the_smc_contract_even_if_bundle_does_not_contain_template(tmp_path, monkeypatch):
    import io
    import json
    from scripts import smc_smoke
    from urllib.error import HTTPError
    (tmp_path / "main.js").write_text('const path="/api/smc/" + sym')
    monkeypatch.setattr(smc_smoke, "CHUNKS", tmp_path)

    def respond(req, timeout):
        assert req.full_url.endswith("/api/smc/GOLD.pro") and req.get_method() == "GET"
        stream = io.BytesIO(json.dumps(body).encode())
        stream.status = status
        if status == 404:
            raise HTTPError(req.full_url, status, "Not Found", {}, stream)
        return stream

    monkeypatch.setattr(smc_smoke.urllib.request, "urlopen", respond)
    for status, body, expected in [(200, {"ok": True}, 1), (404, {}, 1), (404, {"error": "No analysis"}, 0)]:
        assert main(["--symbol", "GOLD.pro"]) == expected
