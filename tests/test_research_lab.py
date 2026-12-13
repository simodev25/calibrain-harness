import pytest


def test_boundary_selector_does_not_jump_past_ambiguous_quote():
    from research.lab.market import boundary

    ticks = [[999, 1., 1.1], [1000, 1., 1.1], [1001, 1.1, 1.2]]
    assert boundary(ticks, 1000, before=True) == ticks[0]
    assert boundary(ticks, 1000) == ticks[1]
    assert boundary(ticks + [[1000, 1.01, 1.1]], 1000) is None
    assert boundary([[11001, 1., 1.1]], 1000) is None
    assert boundary([[1000, 1.2, 1.1], [1001, 1., 1.1]], 1000) is None


def test_path_requires_exact_bars_and_independent_h1():
    from research.lab.market import path_features
    from research.lab.strategies import residence

    start = 1000
    bars = [[start + i * 900000, 1., 1.002, 1., 1.001] for i in range(16)]
    h1 = [start + 12 * 900000, 1., 1.002, 1., 1.001]
    assert residence(path_features(bars, h1, start), 11) == 1
    assert path_features(bars[1:], h1, start) is None
    assert path_features(bars, [*h1[:-1], 1.0005], start) is None


def test_triangle_requires_synchronized_executable_bands():
    from research.lab.strategies import triangle

    quotes = [[9000, 1., 1.0001], [9000, 101., 101.01], [9000, 100., 100.01]]
    assert triangle(quotes, 10000, .1) == 1
    assert triangle([quotes[0], [9000, 99., 99.01], quotes[2]], 10000, .1) == -1
    assert triangle([quotes[0], [9000, 100., 100.02], quotes[2]], 10000, .1) == 0
    assert triangle([quotes[0], [10000, 101., 101.01], quotes[2]], 10000, .1) is None
    assert triangle([quotes[0], [5500, 101., 101.01], quotes[2]], 10000, .1) is None


def test_both_sides_pay_spread_and_missing_exit_is_unknown():
    from research.lab.market import settle

    entry = [1000, 1., 1.0001]
    exit = [2000, 1., 1.0001]
    for side in [-1, 1]:
        assert settle(side, entry, exit, 10000, 30, slip_bp=0, fee_bp=0)[0] == pytest.approx(-1.)
        assert settle(side, entry, exit, 10000, 30, slip_bp=.5, fee_bp=.5)[0] == pytest.approx(-2.50016, abs=.0002)
        assert settle(side, entry, None, 10000, 30, slip_bp=0, fee_bp=0)[0] is None
    assert settle(0, None, None, 10000, 30, slip_bp=0, fee_bp=0) == (0., 0., 'flat')


def test_demo_identity_spec_and_frozen_calendar():
    from research.lab.capture import manifest_account
    from research.lab.market import opportunity_days, position_units

    account = dict(mode='demo', server='OANDATMS-MT5', account_id='private', read_only=True,
                   leverage=100, time_basis={'timezone': 'Europe/Warsaw', 'server': 'OANDATMS-MT5'})
    assert 'private' not in str(manifest_account(account))
    with pytest.raises(ValueError, match='demo'):
        manifest_account({**account, 'mode': 'real'})
    spec = dict(currency_base='EUR', currency_profit='USD', trade_mode=4, chart_mode=0, trade_calc_mode=0,
                trade_contract_size=100000, margin_initial=0, volume_min=.01, volume_max=10, volume_step=.01)
    assert position_units(spec, 100) == (10000, 30)
    assert position_units({**spec, 'chart_mode': 1}, 100) == (10000, 30)
    with pytest.raises(ValueError, match='volume'):
        position_units({**spec, 'volume_min': .2}, 100)
    days = opportunity_days()
    assert days[0] == '2024-01-02' and days[-1] == '2025-12-31'
    assert '2025-04-18' not in days


def test_runner_refuses_holdout_and_tampered_boundaries():
    from research.lab.market import at, opportunity_days
    from research.lab.runner import validate_rows

    rows = [dict(day=day, m15=[None]*16, h1=None, signal=[None]*3, entry=[None]*2, exit=[None]*2)
            for day in opportunity_days()]
    validate_rows(rows)
    rows[0]['entry'][0] = [at(rows[0]['day'], 13) + 999, 1., 1.001]
    with pytest.raises(ValueError, match='entry'):
        validate_rows(rows)
    rows[0]['entry'][0] = None
    rows[0]['day'] = '2026-12-07'
    with pytest.raises(ValueError, match='frozen calendar'):
        validate_rows(rows)


def test_publication_is_idempotent_and_does_not_replace_other_run(tmp_path):
    from research.lab.runner import publish

    result = {'run_id': 'a', 'schema': 1, 'generation': 'G01'}
    assert publish(tmp_path, result, {'replay': []}) is True
    before = (tmp_path / 'latest.json').read_bytes()
    assert publish(tmp_path, result, {'replay': []}) is False
    with pytest.raises(ValueError, match='already scored'):
        publish(tmp_path, {**result, 'run_id': 'b'}, {'replay': []})
    assert (tmp_path / 'latest.json').read_bytes() == before


def test_unregistered_dataset_is_denied_before_read(tmp_path):
    from research.lab.runner import input_snapshot

    with pytest.raises(ValueError, match='registered discovery snapshot'):
        input_snapshot(tmp_path / 'never-open-this-holdout.json')


def test_absolute_registry_entry_cannot_redirect_data_read(tmp_path, monkeypatch):
    import json
    from research.lab import runner

    stem = tmp_path / 'unregistered-holdout'
    (tmp_path / 'G01_DATASET.json').write_text(json.dumps({'sha256': str(stem)}))
    monkeypatch.setattr(runner, 'HERE', tmp_path)
    with pytest.raises(ValueError, match='registered discovery snapshot'):
        runner.input_snapshot(stem.with_suffix('.json'))


def test_open_price_does_not_change_close_to_close_volatility():
    from research.lab.runner import volatility

    assert volatility((1., 1.1, 1.12, 1.3)) == volatility((1.2, 1.1, 1.12, 1.3))


def test_signal_reads_never_request_post_decision_ticks():
    from research.lab.capture import signal_quote, execution_quotes

    def signal_reader(lo, hi):
        assert (lo, hi) == (5000, 9999)
        return [[9000, 1., 1.01]]

    def execution_reader(lo, hi):
        assert (lo, hi) == (11000, 22000)
        return [[11000, 1.02, 1.03]]  # stress is missing, base remains known

    assert signal_quote(signal_reader, 10000) == [9000, 1., 1.01]
    assert execution_quotes(execution_reader, 10000) == [[11000, 1.02, 1.03], None]
