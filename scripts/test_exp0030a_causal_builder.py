import unittest
import numpy as np
import pandas as pd
from build_exp0030a_reference_events import contiguous_segments, confirmed_pivots, price_event_flags, add_causal_references

class TestCausalBuilder(unittest.TestCase):
    def test_pivot_visible_only_after_right_bars(self):
        ph,pl=confirmed_pivots([1,2,5,3,2,1,2,3],[3,2,0,2,3,4,5,6],2,3)
        self.assertTrue(np.isnan(ph[4]))
        self.assertEqual(ph[5],5)
        self.assertEqual(pl[5],0)\n        self.assertEqual(ph[6],5)\n        self.assertEqual(pl[6],0)
    def test_gap_starts_new_segment(self):
        ts=pd.Series([300000,600000,900000,1500000])
        self.assertEqual(list(contiguous_segments(ts)),[0,0,0,1])
    def test_failed_break_is_not_close_through(self):
        f=price_event_flags(99,101,98,99.8,100,.1)
        self.assertTrue(f["failed_up"])
        self.assertFalse(f["cross_up"])
    def test_previous_day_level_requires_full_288_bars(self):
        start=pd.Timestamp("2026-10-01T00:05:00Z").value//1_000_000
        ts=[start+i*300000 for i in range(288)]
        ts.append(pd.Timestamp("2026-10-02T00:05:00Z").value//1_000_000)
        c=np.full(len(ts),100.0)
        h=np.full(len(ts),101.0); h[:288]=110.0
        d=pd.DataFrame({"close_ms":ts,"open":c,"high":h,"low":c-1,"close":c})
        x=add_causal_references(d)
        self.assertTrue(pd.isna(x.loc[0,"prev_day_high"]))
        self.assertEqual(x.loc[288,"prev_day_high"],110.0)
    def test_rolling_indicators_restart_after_gap(self):
        ts=[i*300000 for i in range(45)]+[60*300000+i*300000 for i in range(45)]
        c=np.arange(len(ts),dtype=float)+100
        d=pd.DataFrame({"close_ms":ts,"open":c,"high":c+1,"low":c-1,"close":c})
        x=add_causal_references(d)
        self.assertTrue(pd.isna(x.loc[45,"ema20"]))
        self.assertTrue(pd.isna(x.loc[63,"ema20"]))
        self.assertTrue(pd.notna(x.loc[64,"ema20"]))

if __name__=="__main__": unittest.main(verbosity=2)
