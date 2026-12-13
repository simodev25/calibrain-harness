import json
import math

import pytest


def test_features_do_not_read_future_and_require_unbroken_history():
    from ctb.forex_direction import QUARTER, features

    q = QUARTER
    prices = {i*q: math.exp(i*.0001) for i in range(24)}
    original = features(prices, 16*q)
    assert original[:4] == pytest.approx((1, 4, 16, 1))
    prices[17*q] = 100
    assert features(prices, 16*q) == original
    del prices[3*q]
    assert features(prices, 16*q) is None


def test_flat_outcome_is_not_up_and_gap_is_not_flat():
    from ctb.forex_direction import QUARTER, label

    prices = dict.fromkeys((i*QUARTER for i in range(5)), 1.2)
    prices[2*QUARTER] = 1.25
    assert label(prices, 0) == 0
    prices[4*QUARTER] = 1.21
    assert label(prices, 0) == 1
    del prices[QUARTER]
    assert label(prices, 0) is None


def test_samples_never_overlap_or_cross_reserved_end():
    from ctb.forex_direction import DAY, HOUR, QUARTER, samples

    prices = {t: 1.1 for t in range(0, 9*DAY, QUARTER)}
    rows = list(samples(prices, DAY, 8*DAY))
    assert len(rows) > 140
    assert {t % HOUR for t, _, _ in rows} == {0, QUARTER, 2*QUARTER, 3*QUARTER}
    assert all(DAY <= t < t+HOUR < 8*DAY for t, _, _ in rows)
    assert all(a[0]+HOUR <= b[0] for a,b in zip(rows, rows[1:]))


def test_logistic_fit_learns_direction_and_survives_json():
    from ctb.forex_direction import fit, probability

    low, high = (-1.,)*6, (1.,)*6
    rows = [(i, high if i%2 else low, i%2) for i in range(40)]
    artifact = json.loads(json.dumps(fit(rows)))
    assert probability(artifact, low) < .2 < .8 < probability(artifact, high)
    assert probability(artifact, high) + probability(artifact, low) == pytest.approx(1)
    with pytest.raises(ValueError):
        probability(artifact, (float('nan'),)*6)
