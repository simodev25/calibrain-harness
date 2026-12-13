from datetime import datetime, timezone

import pytest

from ctb.cross_asset.treasury import parse_curve


def xml(rows):
    return ('<feed xmlns="http://www.w3.org/2005/Atom" '
            'xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata" '
            'xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">' + ''.join(
        f'<entry><content><m:properties><d:NEW_DATE>{day}T00:00:00</d:NEW_DATE>'
        f'<d:BC_2YEAR>{a}</d:BC_2YEAR><d:BC_10YEAR>{b}</d:BC_10YEAR><d:BC_30YEAR>{c}</d:BC_30YEAR>'
        '</m:properties></content></entry>' for day, a, b, c in rows) + '</feed>').encode()


def test_treasury_context_is_observed_at_retrieval_not_backdated_to_midnight():
    seen = int(datetime(2026, 12, 12, 10, tzinfo=timezone.utc).timestamp())
    report = parse_curve(xml([("2026-12-11", 4.74, 4.88, 5.26)]), seen)
    assert report["effective_date"] == "2026-12-11"
    assert report["available_at"] == seen and report["published_at"] is None
    assert report["frequency"] == "D1" and report["scope"] == "OBSERVATION_ONLY"
    assert report["curve_2s10s_bp"] == pytest.approx(14.)


def test_treasury_refuses_future_rows_and_conflicting_revisions_in_same_document():
    seen = int(datetime(2026, 12, 12, 10, tzinfo=timezone.utc).timestamp())
    data = xml([("2026-12-14", 1, 2, 3), ("2026-12-11", 4, 5, 6)])
    assert parse_curve(data, seen)["effective_date"] == "2026-12-11"
    with pytest.raises(ValueError, match="Conflicting"):
        parse_curve(xml([("2026-12-11", 4, 5, 6), ("2026-12-11", 4, 5, 7)]), seen)
