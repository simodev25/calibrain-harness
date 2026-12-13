"""Boundary cases that can change the sign of a tick-based comparison."""
from decimal import Decimal
import json
import unittest
from unittest.mock import MagicMock
from replay import side_run, select, output
from prepare import OUT
from causal import PIN, ceil_ms, apply
from scope_pin import check_capture

def sim(side, qs, *, h=1, stop=1, target=1, covered=True):
    row=dict(id=1,trigger=100_000,h=h,stop_pct=stop,target_pct=target)
    block=dict(lo=100_000,hi=100_000+h*60_000+60_001,ticks=qs,covered=covered,error=None)
    return side_run(row,side,[block],[block['lo']],Decimal('.01'))

class CausalBoundary(unittest.TestCase):
    def test_exact_binary64_after_apparent_integer_millisecond(self):
        self.assertEqual(1796290202.002*1000,1796290202002)
        self.assertEqual(ceil_ms(1796290202.002),1796290202003)
        self.assertEqual(ceil_ms(8.125),8125)

    def test_early_tick_not_used_and_native_tie_order_preserved(self):
        r=dict(id=1,trigger=100_001,h=1,stop_pct=1,target_pct=1)
        block=dict(lo=100_000,hi=200_000,covered=True,ticks=[(100_000,85,87),(100_001,99,101),(100_001,105,107)])
        x=side_run(r,'long',[block],[100_000],Decimal('.01'));self.assertEqual((x['entry_ms'],x['entry']),(100_001,101))

    def test_reject_postdecision_response_and_predecision_real_deal(self):
        p=json.loads((OUT/'opportunities.json').read_bytes());e=json.loads(PIN.read_bytes());q=e['rows'][0];r=next(x for x in p if x['id']==q['id']);self.assertTrue(r['entered'])
        r['trigger']=q['event_ceil_ms']-1
        with self.assertRaises(AssertionError):apply(p,e)
        r['trigger']=q['event_ceil_ms'];q['roles']['mirror']['response']['ts']=q['model_decision']['ts']+.01
        with self.assertRaises(AssertionError):apply(p,e)

    def test_refuse_other_account_server_zone_and_live_capture(self):
        cap=json.loads((OUT/'capture.json').read_bytes());check_capture(cap)
        for k,v in [('scope','another demo'),('server','other'),('timezone','UTC'),('demo',False),('read_only',False)]:
            with self.subTest(k=k),self.assertRaises(ValueError):check_capture({**cap,k:v})

    def test_mismatch_detected_without_overwrite_and_existing_target_refused(self):
        ref=MagicMock();p=ref.__truediv__.return_value;p.read_bytes.return_value=b'original evidence'
        with self.assertRaises(ValueError):output({'frozen.csv':b'wrong'},ref)
        p.write_bytes.assert_not_called();p.open.assert_not_called()
        with self.assertRaises(FileExistsError):output({},OUT,OUT)

class NativeQuotes(unittest.TestCase):
    def test_widening_ask_triggers_short_stop_gap_not_bid(self):
        s=sim('short',[(100_000,99.9,100.1),(102_000,99.5,102.1)])
        self.assertEqual((s['reason'],s['entry'],s['exit']),('stop',99.9,102.1))
        self.assertAlmostEqual(s['r'],-2.2);self.assertAlmostEqual(s['stop_gap_r'],1.2)

    def test_gap_at_limit_has_no_price_improvement(self):
        q=[(100_000,99.9,100.1),(101_000,102,102.4)]
        s=sim('long',q);self.assertAlmostEqual(s['r'],1); self.assertAlmostEqual(s['target_cap_r'],.9)
        self.assertAlmostEqual(s['r'],s['mid_r']-s['spread_r']-s['target_cap_r'])
        self.assertAlmostEqual(s['r']-s['severe_r'],2*(s['r']-s['moderate_r']))

    def test_flat_market_both_lose_spread_not_negated_pnl(self):
        q=[(100_000,99.9,100.1),(160_000,99.9,100.1)]
        for s in ('long','short'):
            z=sim(s,q);self.assertEqual(z['reason'],'time');self.assertAlmostEqual(z['r'],-.2)

    def test_same_timestamp_order_and_immediate_stop(self):
        q=[(100_000,99.9,100.1),(100_000,103,103.2),(100_000,97,97.2)]
        self.assertEqual(sim('long',q)['reason'],'target');self.assertEqual(sim('short',q)['reason'],'stop')
        self.assertEqual(sim('long',q,stop=.1)['exit_ms'],100_000)

    def test_late_entry_or_exit_uncovered_and_gap_are_unknown(self):
        self.assertFalse(sim('long',[(130_001,99,99.01)])['known'])
        self.assertFalse(sim('long',[(100_000,99,99.01),(190_001,103,104)])['known'])
        self.assertFalse(sim('long',[(100_000,99,99.01),(221_000,90,90.01)],h=4)['known'])
        self.assertFalse(sim('long',[],covered=False)['known'])

    def test_reserve_full_window_even_for_an_eventual_missing_trade(self):
        r=[dict(id=i,trigger=t,h=1,symbol='FX') for i,t in enumerate([0,89_999,90_000])]
        self.assertEqual([x['id'] for x in select(r,lambda x:x['symbol'])],[0,2])

if __name__=='__main__':unittest.main()
