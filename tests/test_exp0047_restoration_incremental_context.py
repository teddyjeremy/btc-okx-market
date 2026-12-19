import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.analyze_exp0047_restoration_incremental_context import bh_adjust, date_folds, add_frozen_event_geometry

def test_date_folds_keep_test_dates_out_of_train_and_purge_adjacent_days():
    dates=np.array(pd.date_range("2026-10-01",periods=31).strftime("%Y-%m-%d"))
    folds=date_folds(dates,n_folds=5,purge_days=1)
    assert len(folds)==5
    for train,test,block in folds:
        assert len(test)>0
        assert not set(train).intersection(set(test))
        test_dates=pd.to_datetime(dates[test])
        train_dates=pd.to_datetime(dates[train])
        if len(train_dates):
            assert train_dates.max()<test_dates.min()-pd.Timedelta(days=1)

def test_bh_adjust_monotonic_and_bounded():
    q=bh_adjust(np.array([.01,.04,.03,.5]))
    assert np.all((q>=0)&(q<=1))
    assert q[0] <= q[2] <= q[1] <= q[3]

def test_bh_adjust_handles_nan():
    q=bh_adjust(np.array([.01,np.nan,.2]))
    assert q[1]==1.0
    assert q[0]<=q[2]


def test_resolution_uses_neither_rows_but_conditional_target_first_does_not():
    from scripts.analyze_exp0047_restoration_incremental_context import classification_sample
    frame=pd.DataFrame({"outcome":["target_first","stop_first","neither","censored"]})
    zr,yr=classification_sample(frame,"resolution")
    zt,yt=classification_sample(frame,"target_first_resolved")
    assert zr.outcome.tolist()==["target_first","stop_first","neither"]
    assert yr.tolist()==[1,1,0]
    assert zt.outcome.tolist()==["target_first","stop_first"]
    assert yt.tolist()==[1,0]



def test_event_geometry_uses_prior_context_and_directional_edge():
    frame=pd.DataFrame({
        "family":["12bar_high_rejection","12bar_low_rejection"],
        "5m_range_position_12":[0.8,0.2],
        "5m_atr_14_bps":[10.0,10.0],
        "5m_range_width_12_bps":[50.0,50.0],
        "5m_ret_1_bps":[2.0,-3.0],
        "5m_ret_6_bars_bps":[4.0,-5.0],
        "5m_ret_12_bars_bps":[6.0,-7.0],
    })
    z=add_frozen_event_geometry(frame)
    assert np.allclose(z.geometry_dist_prior_high_bps,[10.0,40.0])
    assert np.allclose(z.geometry_dist_prior_low_bps,[40.0,10.0])
    assert np.allclose(z.geometry_distance_event_edge_bps,[10.0,10.0])
    assert np.allclose(z.geometry_prior_return_1_aligned,[-2.0,-3.0])
    assert np.allclose(z.geometry_prior_return_6_aligned,[-4.0,-5.0])
    assert np.allclose(z.geometry_prior_return_12_aligned,[-6.0,-7.0])


def test_event_geometry_keeps_missing_context_missing():
    frame=pd.DataFrame({
        "family":["12bar_high_rejection"],
        "5m_range_position_12":[np.nan],
        "5m_atr_14_bps":[10.0],
        "5m_range_width_12_bps":[50.0],
        "5m_ret_1_bps":[np.nan],
        "5m_ret_6_bars_bps":[np.nan],
        "5m_ret_12_bars_bps":[np.nan],
    })
    z=add_frozen_event_geometry(frame)
    assert pd.isna(z.geometry_distance_event_edge_bps.iloc[0])
    assert pd.isna(z.geometry_prior_return_1_aligned.iloc[0])
