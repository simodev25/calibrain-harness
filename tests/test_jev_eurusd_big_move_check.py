import pytest

from scripts.jev_eurusd_big_move_check import forecast_comparison


@pytest.mark.parametrize("high,low", [(0.2, -0.05), (0.03, -0.2)])
def test_either_direction_counts_and_mirror_is_averaged_without_sign_flip(high, low):
    observed, base, half = forecast_comparison(
        {"max_up_pct": high, "max_down_pct": low}, 20, .2, .6, .8)
    assert observed
    assert (base, half) == pytest.approx((.64, .3025))


def test_move_below_stop_does_not_count_and_invalid_answer_is_not_filled():
    label = {"max_up_pct": .1999, "max_down_pct": -.1999}
    assert forecast_comparison(label, 20, .2, .6, None) is None
    observed, base, half = forecast_comparison(label, 20, .2, .6, .8)
    assert not observed
    assert (base, half) == pytest.approx((.04, .2025))
