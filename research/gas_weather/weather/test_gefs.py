#!/usr/bin/env python3
"""Unit tests for the GEFS extraction (research/gas_weather/weather/gefs.py).

Offline tests run with no network.  One integration test is opt-in:

    GEFS_NETWORK_TESTS=1 uv run --no-project --isolated --python 3.12 \
        --with eccodes --with pytest pytest test_gefs.py -v
"""

import datetime as dt
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gefs  # noqa: E402

SAMPLE_IDX = (
    "1:0:d=2022120112:HGT:10 mb:anl:ens mean\n"
    "2:220102:d=2022120112:TMP:10 mb:anl:ens mean\n"
    "63:10015153:d=2022120112:TMP:2 m above ground:24 hour fcst:ens mean\n"
    "64:12482431:d=2022120112:TMP:2 m above ground:anl:ens mean\n"
    "65:12731312:d=2022120112:RH:2 m above ground:anl:ens mean\n"
)


# --------------------------------------------------------------------------
# .idx parsing -- the byte offset is FIELD 2
# --------------------------------------------------------------------------

def test_parse_idx_offset_is_field_two():
    recs = gefs.parse_idx(SAMPLE_IDX)
    assert recs[0].rec == 1 and recs[0].offset == 0
    # line is recno:offset:... -> offset comes from parts[1], NOT parts[0]
    tmp = [r for r in recs if r.var == "TMP" and r.level == "2 m above ground"][0]
    assert tmp.rec == 63
    assert tmp.offset == 10015153
    assert tmp.offset != tmp.rec  # would fail if field 1 were used


def test_find_message_bounded_by_next_offset():
    recs = gefs.parse_idx(SAMPLE_IDX)
    rng = gefs.find_message(recs, "TMP", "2 m above ground")
    # first TMP:2m message is record 63 at offset 10015153; next (64) starts
    # at 12482431, so the inclusive end is 12482431 - 1.
    assert rng == (10015153, 12482431 - 1)


def test_find_message_missing_variable_returns_none():
    recs = gefs.parse_idx(
        "1:0:d=2022120112:RH:2 m above ground:anl:ens mean\n"
    )
    assert gefs.find_message(recs, "TMP", "2 m above ground") is None


def test_parse_idx_ignores_non_data_lines():
    recs = gefs.parse_idx("garbage\n\n1:0:d=2022120112:HGT:10 mb:anl:ens mean\n")
    assert len(recs) == 1


# --------------------------------------------------------------------------
# Lead / time mapping
# --------------------------------------------------------------------------

def test_lead_hours_per_day_and_count():
    assert gefs.lead_hours_for_day(1) == [12, 18, 24, 30]
    assert gefs.lead_hours_for_day(7) == [156, 162, 168, 174]
    leads = gefs.all_leads()
    assert len(leads) == 28
    assert leads == sorted(leads)
    assert len(set(leads)) == 28


def test_synoptic_hours_from_12z_cycle():
    assert gefs.synoptic_utc_hour(12) == 0
    assert gefs.synoptic_utc_hour(18) == 6
    assert gefs.synoptic_utc_hour(24) == 12
    assert gefs.synoptic_utc_hour(30) == 18


def test_valid_date_maps_to_target_us_day():
    c = dt.date(2022, 12, 1)
    assert gefs.valid_date(c, 12) == dt.date(2022, 12, 2)
    assert gefs.valid_date(c, 18) == dt.date(2022, 12, 2)
    assert gefs.valid_date(c, 24) == dt.date(2022, 12, 2)
    assert gefs.valid_date(c, 30) == dt.date(2022, 12, 2)
    assert gefs.valid_date(c, 174) == dt.date(2022, 12, 8)


def test_object_key_format():
    k = gefs.object_key(dt.date(2022, 12, 1), 24)
    assert k == "gefs.20221201/12/atmos/pgrb2ap5/geavg.t12z.pgrb2a.0p50.f024"
    assert gefs.object_key(dt.date(2020, 12, 1), 174).endswith("f174")


# --------------------------------------------------------------------------
# Grid sampling -- nearest point, no interpolation
# --------------------------------------------------------------------------

def _synthetic_field():
    ni, nj = gefs.GRID_NI, gefs.GRID_NJ
    vals = [0.0] * (ni * nj)
    # nearest grid point to lat=40, lon=-100 (=260 in the 0..359.5 file) is
    # exactly on a 0.5deg node.
    j = int(round((gefs.GRID_LAT1 - 40.0) / gefs.GRID_INC))
    i = int(round((260.0 - gefs.GRID_LON1) / gefs.GRID_INC))
    vals[j * ni + i] = 300.0
    return gefs.DecodedField(ni, nj, 90.0, -90.0, 0.0, 359.5, 0.5,
                             "2t", 2, vals, 1)


def test_sample_points_shape_and_values():
    dec = _synthetic_field()
    pts = gefs.sample_points(dec)
    assert len(pts) == len(gefs.LATS) * len(gefs.LONS) == 11 * 25
    d = {(la, lo): tc for la, lo, tc in pts}
    assert d[(40.0, -100.0)] == round(300.0 - 273.15, 3)
    assert d[(25.0, -125.0)] == round(-273.15, 3)
    # negative longitude is mapped into the 0..359.5 file domain
    assert (40.0, -100.0) in d and d[(40.0, -100.0)] != d[(40.0, -125.0)]


# --------------------------------------------------------------------------
# Rewrite detection
# --------------------------------------------------------------------------

def test_is_rewritten_threshold():
    c = dt.date(2022, 12, 1)
    fresh = dt.datetime(2022, 12, 1, 16, 0, tzinfo=dt.timezone.utc)
    late = dt.datetime(2022, 12, 4, 0, 0, tzinfo=dt.timezone.utc)
    edge = dt.datetime(2022, 12, 3, 12, 0, tzinfo=dt.timezone.utc)  # exactly +48h
    assert not gefs.is_rewritten([fresh], c)
    assert gefs.is_rewritten([late], c)
    assert not gefs.is_rewritten([edge], c)  # strict >


# --------------------------------------------------------------------------
# Missing .idx / variable / object handling (monkeypatched transport)
# --------------------------------------------------------------------------

LM_HEADER = {"last-modified": "Thu, 01 Dec 2022 15:47:19 GMT"}


def test_fetch_lead_missing_idx(monkeypatch):
    monkeypatch.setattr(gefs, "head", lambda url, timeout=60: (200, LM_HEADER))
    monkeypatch.setattr(gefs, "fetch_text", lambda url, timeout=90: (404, ""))
    f = gefs.fetch_lead(dt.date(2022, 12, 1), 24, None)
    assert f.grib_bytes is None
    assert f.idx_status == 404
    assert f.error and ".idx status 404" in f.error


def test_fetch_lead_missing_variable(monkeypatch):
    monkeypatch.setattr(gefs, "head", lambda url, timeout=60: (200, LM_HEADER))
    monkeypatch.setattr(
        gefs, "fetch_text",
        lambda url, timeout=90: (200, "1:0:d=2022120112:RH:2 m above ground:anl\n"),
    )
    f = gefs.fetch_lead(dt.date(2022, 12, 1), 24, None)
    assert f.grib_bytes is None
    assert f.error and "absent from .idx" in f.error


def test_fetch_lead_missing_object(monkeypatch):
    monkeypatch.setattr(gefs, "head", lambda url, timeout=60: (404, {}))
    f = gefs.fetch_lead(dt.date(2022, 12, 1), 24, None)
    assert f.head_status == 404
    assert f.error and "HEAD status 404" in f.error


def _ok_lead(lead, lm):
    return gefs.LeadFetch(
        lead, 200, lm, 200,
        "63:10015153:d=2022120112:TMP:2 m above ground:24 hour fcst:ens mean\n",
        206, b"GRIB", None, 0,
    )


def test_process_cycle_excludes_and_marks_missing(monkeypatch):
    c = dt.date(2022, 12, 1)
    lm = dt.datetime(2022, 12, 1, 15, 47, tzinfo=dt.timezone.utc)

    def fake(cycle_date, lead, cache_dir, cycle_hour=12):
        if lead == 174:
            return gefs.LeadFetch(lead, 200, lm, 200, None, 0, None,
                                  "TMP:2 m above ground absent from .idx", 0)
        return _ok_lead(lead, lm)

    monkeypatch.setattr(gefs, "fetch_lead", fake)
    res = gefs.process_cycle(c, cache_dir=None, workers=1, decode_ok=False)
    assert res.objects_missing == 1
    assert res.objects_found == 27
    assert not res.usable
    assert res.rows == []
    assert "missing required object" in res.reason


def test_process_cycle_excludes_when_rewritten(monkeypatch):
    c = dt.date(2022, 12, 1)
    late = dt.datetime(2022, 12, 6, 0, 0, tzinfo=dt.timezone.utc)  # > +48h

    monkeypatch.setattr(gefs, "fetch_lead",
                        lambda cycle_date, lead, cache_dir, cycle_hour=12: _ok_lead(lead, late))
    res = gefs.process_cycle(c, cache_dir=None, workers=1, decode_ok=False)
    assert res.objects_found == 28
    assert res.rewritten_flag
    assert not res.usable
    assert "rewritten" in res.reason


def test_process_cycle_usable_when_all_present(monkeypatch):
    c = dt.date(2022, 12, 1)
    lm = dt.datetime(2022, 12, 1, 15, 47, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(gefs, "fetch_lead",
                        lambda cycle_date, lead, cache_dir, cycle_hour=12: _ok_lead(lead, lm))
    res = gefs.process_cycle(c, cache_dir=None, workers=1, decode_ok=False)
    assert res.objects_found == 28 and res.objects_missing == 0
    assert res.all_head_ok and not res.rewritten_flag and res.usable
    assert res.release_utc == lm
    assert len(res.idx_manifest_sha256) == 64


# --------------------------------------------------------------------------
# Integration (opt-in): a real Range fetch returns exactly the message
# --------------------------------------------------------------------------

@pytest.mark.skipif(os.environ.get("GEFS_NETWORK_TESTS") != "1",
                    reason="set GEFS_NETWORK_TESTS=1 to run network test")
def test_range_fetch_returns_exactly_one_message():
    c = dt.date(2022, 12, 1)
    f = gefs.fetch_lead(c, 24, None)
    assert f.head_status == 200
    assert f.last_modified is not None
    assert f.grib_status in (200, 206)
    dec = gefs.decode_grib(f.grib_bytes)
    assert dec.message_count == 1
    assert (dec.ni, dec.nj) == (720, 361)
    assert abs(dec.lat1 - 90.0) < 1e-6 and abs(dec.lat2 + 90.0) < 1e-6
    assert abs(dec.lon1 - 0.0) < 1e-6
    assert dec.short_name in ("2t", "t")
    pts = gefs.sample_points(dec)
    assert len(pts) == 275
    temps = [t for _, _, t in pts]
    assert all(-60.0 < t < 60.0 for t in temps)


@pytest.mark.skipif(os.environ.get("GEFS_NETWORK_TESTS") != "1",
                    reason="set GEFS_NETWORK_TESTS=1 to run network test")
def test_real_last_modified_is_near_cycle():
    # Publication evidence must be plausibly point-in-time (~12Z + a few hours).
    status, headers = gefs.head(gefs.object_url(gefs.object_key(dt.date(2022, 12, 1), 24)))
    assert status == 200
    lm = gefs._parse_last_modified(headers)
    cycle = gefs.cycle_datetime(dt.date(2022, 12, 1))
    assert dt.timedelta(hours=0) < (lm - cycle) < dt.timedelta(hours=24)
