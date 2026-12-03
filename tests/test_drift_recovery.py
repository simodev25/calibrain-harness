"""Drift describes an active episode, not just an old crossing in the replay."""
import asyncio

from ctb.config import Settings
from ctb.engine import Engine
from ctb.evaluation.validation import page_hinkley


# Brier(model) - Brier(base): level 0, then a loss large enough to trip PH.
SHOCK = [0.] * 40 + [2.]


def test_recovery_requires_30_quiet_windows_after_the_last_breach_and_can_rearm():
    # 29 strongly favourable observations are insufficient. Another breach
    # restarts the count within the same episode.
    # PH is cumulative: after the second shock at 71 its statistic is still
    # 1.528 (>1.5) at 72. Quiet observations begin at 73, not at 72.
    interrupted = SHOCK + [-2.] * 29 + [2., -2.]
    assert page_hinkley(interrupted)['last_breach_at_window'] == 72
    assert page_hinkley(interrupted + [-2.] * 29)['alarm']
    ready = interrupted + [-2.] * 30
    recovered = page_hinkley(ready)
    assert not recovered['alarm']
    assert recovered['alarm_at_window'] == 41
    assert recovered['episodes'] == [{'start': 41, 'end': 102}]
    later = page_hinkley(ready + [2.])
    assert later['alarm'] and later['alarm_at_window'] == 41
    assert later['episodes'] == [{'start': 41, 'end': 102}, {'start': 103, 'end': None}]


def test_positive_but_inconclusive_recovery_does_not_clear_the_alarm():
    # A single win followed by ties has a positive mean advantage, but the
    # 90% interval includes zero. A perfect/tied recent benchmark cannot clear it either.
    for quiet in ([-2.] + [0.] * 29, [-2.] + [0.] * 60):
        res = page_hinkley(SHOCK + quiet)
        assert res['ph'] < res['threshold'] and res['alarm']
        assert res['episodes'] == [{'start': 41, 'end': None}]


def test_confirmed_recovery_allows_an_occasional_loss_and_stays_clear_without_a_new_breach():
    recovered = SHOCK + [-2.] + [-.1] * 28 + [.1]
    result = page_hinkley(recovered)
    assert not result['alarm'] and result['episodes'] == [{'start': 41, 'end': 71}]
    # More winning observations are not required to keep an already closed episode closed.
    # Tie scores can eventually raise PH versus a strong past average; here they don't breach it.
    assert page_hinkley(recovered + [0.] * 4)['episodes'] == result['episodes']


def test_recovery_releases_only_confirmed_questions_in_live_calibration(tmp_path):
    e = Engine(Settings(db_path=tmp_path / 'local.db', market_id='mt5:test', decision_tf='15', drift_action='base'))
    def add(i, bracket_gap, direction_gap):
        # Both bracket sides describe ONE independent price window. The
        # losing forecast's Brier is 2 and the correct forecast's is 0.
        parsed = {'direction': {'p': float(direction_gap <= 0)}}
        base = {'price_higher_at_horizon': float(direction_gap >= 0)}
        label = {'return_pct': 1.}
        for side, outcome in [('long', 'target_first'), ('short', 'stop_first')]:
            other = 'stop_first' if side == 'long' else 'target_first'
            good = {outcome: 1., other: 0., 'neither': 0.}
            bad = {outcome: 0., other: 1., 'neither': 0.}
            parsed[side + '_bracket'] = {'probs': bad if bracket_gap > 0 else good}
            base[side + '_bracket'] = bad if bracket_gap < 0 else good
            label[side] = {'outcome': outcome}
        e.db.insert('decisions', {'symbol': 'X', 'market_id': e.s.market_id, 'model_id': e.s.model_id,
            'model_provider': e.s.model_provider, 'decision_tf': '15', 'qset_version': 'perp-v2.0',
            'ts': i*3600, 'horizon_min': 1, 'labeled_at': i*3600+60, 'label_json': label,
            'parsed_json': parsed, 'decision_json': {'meta': {'base_rates': base}}})

    try:
        for i, gap in enumerate(SHOCK, 1):
            add(i, gap, gap)
        for i in range(42, 71):
            add(i, -2., 0.)
        asyncio.run(e._refresh_validation())
        assert set(e.calibrator.overrides) == {'long_bracket', 'short_bracket', 'direction'}
        add(71, -2., 0.)
        asyncio.run(e._refresh_validation())
        assert e.drift_state == {'alarm': True, 'questions': ['direction']}
        assert e.calibrator.overrides == {'direction': 'drift'}
        assert e.calibrator.weights['long_bracket']['model'] > 0
        assert e.calibrator.weights['direction']['model'] == 0
        asyncio.run(e._refresh_validation())  # the same labels are not new evidence or new events
        logged = e.db.query("SELECT message FROM events WHERE kind='model_drift_recovered'")
        assert len(logged) == 1 and 'long_bracket' in logged[0]['message']
    finally:
        e.db.conn.close()
