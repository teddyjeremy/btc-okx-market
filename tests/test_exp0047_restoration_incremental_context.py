import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.analyze_exp0047_restoration_incremental_context import bh_adjust, date_folds

def test_date_folds_keep_test_dates_out_of_train_and_purge_adjacent_days():
    dates=np.array(pd.date_range("2026-10-01",periods=31).strftime("%Y-%m-%d"))
    folds=date_folds(dates,n_folds=5,purge_days=1)
    assert len(folds)==5
    for train,test,block in folds:
        assert len(test)>0
        assert not set(train).intersection(set(test))
        test_dates=pd.to_datetime(dates[test])
        train_dates=pd.to_datetime(dates[train])
        assert (train_dates.max()<test_dates.min()-pd.Timedelta(days=1)
                or train_dates.min()>test_dates.max()+pd.Timedelta(days=1))

def test_bh_adjust_monotonic_and_bounded():
    q=bh_adjust(np.array([.01,.04,.03,.5]))
    assert np.all((q>=0)&(q<=1))
    assert q[0] <= q[2] <= q[1] <= q[3]

def test_bh_adjust_handles_nan():
    q=bh_adjust(np.array([.01,np.nan,.2]))
    assert q[1]==1.0
    assert q[0]<=q[2]
