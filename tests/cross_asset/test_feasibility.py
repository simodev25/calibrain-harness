import pytest

from ctb.cross_asset.feasibility import cohort_budget


def test_ninety_three_day_limit_accepts_clock_capacity_not_false_power():
    result=cohort_budget(required_blocks=2048,step_seconds=60,block_bars=64,decisions_per_block=8)
    assert result["minimum_seconds"]==7_864_320
    assert result["nominal_decisions_full_occupancy"]==16_384
    assert "minimum_decisions" not in result
    assert result["fits_calendar_cap"] is True
    assert result["power_qualified"] is False


def test_cohort_larger_than_policy_cap_is_explicitly_unfeasible():
    result=cohort_budget(required_blocks=3072,step_seconds=60,block_bars=64,decisions_per_block=8)
    assert result["maximum_clock_blocks"]==2092
    assert result["fits_calendar_cap"] is False
    assert result["status"]=="EXCEEDS_HOLDOUT_CAP"


@pytest.mark.parametrize("count",[0,False,-4])
def test_invalid_size_is_not_a_valid_empty_cohort(count):
    with pytest.raises(ValueError):
        cohort_budget(required_blocks=count,step_seconds=60,block_bars=64,decisions_per_block=8)
