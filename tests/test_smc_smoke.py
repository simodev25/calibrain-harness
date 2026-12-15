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
