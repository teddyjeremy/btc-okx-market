import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from scripts.analyze_exp0045c_full_rejection_restoration import corr_cluster_test


def test_date_cluster_association_test_detects_ordered_signal():
    frame = pd.DataFrame({
        "feature": list(range(50)),
        "outcome": list(range(50)),
        "utc_date": [f"2026-10-{i // 5 + 1:02d}" for i in range(50)],
    })
    result = corr_cluster_test(frame, "feature", "outcome",
                               permutations=200, bootstraps=100, seed=7)
    assert result["n"] == 50
    assert result["dates"] == 10
    assert result["rho"] > 0.99
    assert result["p_perm"] < 0.05
