import pytest

from ctb.cross_asset.research import Journal
from ctb.cross_asset.runtime import Runtime


@pytest.mark.parametrize("market",["mt5:0123456789abcdefabcd",None])
def test_operator_status_reports_policy_block_separate_from_missing_data(tmp_path,market):
    runtime=Runtime(Journal(tmp_path/"quality.sqlite3"),(),mode="SHADOW")
    runtime.market=market
    overview=runtime.overview()
    assert overview["market_policy_status"]=="NOT_QUALIFIED"
    assert overview["signal_status"] in ("INSUFFICIENT_EVIDENCE","DATA_STALE")
