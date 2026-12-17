import numpy as np
import pandas as pd
from scripts.build_exp0043_opportunity_catalogue import load_panel

def _write_seconds(path, bar_ids):
    rows=[]
    for k in bar_ids:
        px=100.0+k
        for j in range(300):
            rows.append({"sec":k*300+j,"mid":px,"spread_bps":1.0,
                         "signed_flow":1.0,"total_flow":2.0,"trade_count":1})
    pd.DataFrame(rows).to_parquet(path,index=False)

def test_prior_range_excludes_current_bar(tmp_path):
    p=tmp_path/"source.parquet"
    _write_seconds(p,list(range(16)))
    _,bars=load_panel(p)
    r=bars.loc[bars.bar_start.eq(12*300)].iloc[0]
    assert r.prior_12_high == 111.0
    assert r.prior_12_low == 100.0

def test_rolling_reference_resets_after_missing_bar(tmp_path):
    p=tmp_path/"source.parquet"
    _write_seconds(p,list(range(13))+list(range(14,28)))
    _,bars=load_panel(p)
    after_gap=bars.loc[bars.bar_start.eq(14*300)].iloc[0]
    # The missing 5m interval starts a new segment; no stale range crosses it.
    assert np.isnan(after_gap.prior_12_high)
