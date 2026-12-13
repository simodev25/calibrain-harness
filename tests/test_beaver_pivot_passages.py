from collections import Counter
from decimal import Decimal as D

import pytest

from research.ea_analysis.beaver.passages import Ledger
from research.ea_analysis.beaver.passage_twins import lookup, seek
from research.ea_analysis.beaver.pivot_retries import episode
from research.ea_analysis.beaver.pivot_leg_clock import interval
from research.ea_analysis.beaver.placement_latch import latched
from research.ea_analysis.beaver.pivot_first import earliest, compare


def test_snapshot_excludes_same_second_admissions_and_then_restores_room():
    o=dict(id=1,t=100,done=140,s=1,vol=D('.12'),px=400000,sl=399810,tp=401500)
    ledger=Ledger([o],{});key=(1,190,1500)
    ledger.advance(100);before=ledger.snapshot(100,399990,400000,key)
    assert before['concurrent'] and before['clear']
    ledger.advance(140);before_cancel=ledger.snapshot(140,399990,400000,key)
    assert before_cancel['pending'] and not before_cancel['clear']
    ledger.advance(141);assert ledger.snapshot(141,399990,400000,key)['room']==before['room']


def test_same_side_unpriced_messages_do_not_establish_a_level_or_signature():
    key=(-1,210,1300);table=lookup([(300,key,403226,'refused_volume'),(300,(-1,180,1600),403226,'placed')])
    assert not list(seek(table,key,280,299,403226,0))
    assert not list(seek(table,key,300,300,403228,0))
    assert list(seek(table,key,300,300,403228,5))==[(300,403226,'refused_volume')]


def test_refusal_is_not_an_order_and_touch_ends_probe_without_looking_beyond():
    # Distance at refusal was already in band; return only after leaving it.
    ticks=[(0,9799,9800),(20,9299,9300),(40,9499,9500),(59,9999,10000),(60,9499,9500)]
    rows=episode([t for t,*_ in ticks],ticks,0,1,10000,{40:{'refused_volume'},60:{'placed'}})
    assert [(t,observed,p['cross']) for t,_,observed,p in rows]==[(20,False,False),(40,True,True)]


def test_twin_inference_cannot_read_future_higher_twin():
    key=(-1,180,1600);first={(key,403268):320}
    assert interval(key,403266,300,first,True)==300
    assert interval(key,403266,320,first,True)==900
    assert interval(key,403268,320,first,True)==300


def test_candle_boundary_and_rolling_five_minutes_are_not_equivalent():
    assert not latched(280,300,'bar') and latched(280,300,'delay')
    with pytest.raises(ValueError):latched(300,300,'bar')


def test_first_price_time_counts_early_model_as_a_miss_even_if_later_it_repeats():
    key=(-1,210,1300);model=earliest([(60,key,123),(120,key,123)]);native=earliest([(120,key,123)])
    v=compare(model,native);assert v['level_in_both']==v['early']==1 and v['first_second_exact']==0
