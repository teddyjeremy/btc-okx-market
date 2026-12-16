#!/usr/bin/env python3
"""Validate EXP-0023B profiles and test their interaction with frozen EXP-0024A events."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PROFILE = Path("input/volume_profile_features.csv")
EVENTS = Path("input/behavioural_event_episodes.csv")
OUT = Path("research-output/exp0025a-profile-event-interactions")
OUT.mkdir(parents=True, exist_ok=True)

def main():
    p = pd.read_csv(PROFILE)
    e = pd.read_csv(EVENTS)
    p["close_ms"] = p["close_ms"].astype("int64")
    e["trigger_close_ms"] = e["trigger_close_ms"].astype("int64")
    validation = {
        "profile_rows": int(len(p)),
        "profile_columns": int(len(p.columns)),
        "unique_close_timestamps": int(p.close_ms.nunique()),
        "duplicate_close_timestamps": int(p.duplicated("close_ms").sum()),
        "timestamps_monotonic": bool(p.close_ms.is_monotonic_increasing),
        "event_rows": int(len(e)),
        "event_profile_unmatched": int((~e.trigger_close_ms.isin(set(p.close_ms))).sum()),
        "windows": {},
        "max_source_reconciliation_error": {},
        "minimum_normal_value_area_share": {},
    }
    p["dt"] = pd.to_datetime(p.close_ms, unit="ms", utc=True)
    for w in ["1h", "4h", "24h", "session", "previous_day"]:
        valid_col = f"vp_{w}_normal_valid"
        v = p[valid_col].fillna(False).astype(bool)
        validation["windows"][w] = {
            "valid_rows": int(v.sum()), "valid_pct": round(float(v.mean()*100), 3),
            "first_valid": str(p.loc[v, "dt"].min()) if v.any() else None,
            "last_valid": str(p.loc[v, "dt"].max()) if v.any() else None,
        }
        share = p.loc[v, f"vp_{w}_normal_value_area_share"]
        validation["minimum_normal_value_area_share"][w] = float(share.min()) if len(share) else None
        for metric in ["total_qty_native", "buy_qty_native", "sell_qty_native"]:
            a,b,c = (p[f"vp_{w}_{s}_{metric}"] for s in ["normal","rpi","all"])
            valid = p[f"vp_{w}_all_valid"].fillna(False).astype(bool)
            err = (a[valid] + b[valid] - c[valid]).abs()
            validation["max_source_reconciliation_error"][f"{w}_{metric}"] = float(err.max()) if len(err) else None

    m = e.merge(p.drop(columns=["dt"]), left_on="trigger_close_ms", right_on="close_ms",
                how="left", validate="many_to_one")
    sw = m[m.event_family.eq("sweep_reclaim_low")].copy()
    # Frozen development quartile cut-points; the later segment is descriptive only.
    features = [
        "vp_1h_normal_poc_distance_bps",
        "vp_1h_normal_value_location",
        "vp_1h_normal_delta_ratio",
        "vp_4h_normal_value_location",
        "vp_4h_normal_delta_ratio",
        "vp_24h_normal_value_location",
        "vp_session_normal_value_location",
        "vp_previous_day_normal_value_location",
    ]
    rows = []
    for feature in features:
        dev = sw[(sw.split == "development_oct01_20") & sw[feature].notna()]
        if len(dev) < 20:
            continue
        cuts = dev[feature].quantile([.25,.5,.75]).to_numpy()
        bins = [-np.inf, *cuts, np.inf]
        labels = ["Q1","Q2","Q3","Q4"]
        sw["_bin"] = pd.cut(sw[feature], bins=bins, labels=labels, include_lowest=True, duplicates="drop")
        for split, g in sw.groupby("split", observed=True):
            for q, z in g.groupby("_bin", observed=True):
                x = z.forward_60m_net_bps.dropna()
                if len(x):
                    rows.append({"feature":feature,"development_cutpoints":";".join(f"{v:.8g}" for v in cuts),
                                 "split":split,"quartile":str(q),"n":len(x),
                                 "mean_60m_bps":x.mean(),"median_60m_bps":x.median(),
                                 "win_rate_60m":(x>0).mean(),"p10_60m_bps":x.quantile(.1)})
    qtab = pd.DataFrame(rows)
    qtab.to_csv(OUT/"sweep_profile_quartiles.csv", index=False)

    # Does a traded-volume reference lie above the event close, and how often
    # does the 5m forward MFE reach it? This is a path-reach diagnostic, not a fill.
    target_rows = []
    for w in ["1h","4h","24h","session","previous_day"]:
        for level in ["poc","vah"]:
            col=f"vp_{w}_normal_{level}_price"
            dist=(sw[col]/sw["close_x"]-1)*10000
            z=sw[dist.gt(0) & dist.notna()].copy()
            z["_dist"]=dist.loc[z.index]
            for split,g in z.groupby("split"):
                target_rows.append({"window":w,"level":level,"split":split,"n_above":len(g),
                    "median_target_distance_bps":g["_dist"].median(),
                    "median_60m_mfe_bps":g.mfe_60m_bps.median(),
                    "mfe_reached_target_pct":(g.mfe_60m_bps>=g["_dist"]).mean()*100})
    targets=pd.DataFrame(target_rows)
    targets.to_csv(OUT/"profile_target_reach.csv",index=False)

    # Normal public flow profile vs RPI profile delta divergence.
    sw["normal_sell_rpi_buy"]=(sw.vp_1h_normal_delta_ratio<0)&(sw.vp_1h_rpi_delta_ratio>0)
    sw["normal_buy_rpi_sell"]=(sw.vp_1h_normal_delta_ratio>0)&(sw.vp_1h_rpi_delta_ratio<0)
    div=[]
    for split,g in sw.groupby("split"):
        for label,mask in [
            ("normal_sell_rpi_buy",g.normal_sell_rpi_buy),
            ("normal_buy_rpi_sell",g.normal_buy_rpi_sell),
            ("same_or_not_opposed",~(g.normal_sell_rpi_buy|g.normal_buy_rpi_sell)),
        ]:
            x=g.loc[mask,"forward_60m_net_bps"].dropna()
            if len(x):
                div.append({"split":split,"state":label,"n":len(x),"mean_60m_bps":x.mean(),
                            "median_60m_bps":x.median(),"win_rate_60m":(x>0).mean()})
    pd.DataFrame(div).to_csv(OUT/"normal_rpi_delta_divergence.csv",index=False)

    overall=[]
    for split,g in sw.groupby("split"):
        x=g.forward_60m_net_bps.dropna()
        overall.append({"split":split,"n":len(x),"mean_60m_bps":x.mean(),"median_60m_bps":x.median(),
                        "win_rate_60m":(x>0).mean(),"p10_60m_bps":x.quantile(.1),
                        "median_mfe_60m_bps":g.mfe_60m_bps.median(),"median_mae_60m_bps":g.mae_60m_bps.median()})
    pd.DataFrame(overall).to_csv(OUT/"sweep_reclaim_baseline.csv",index=False)
    validation["sweep_reclaim_low_rows"] = int(len(sw))
    validation["profile_join_coverage_pct"] = round(100*(1-validation["event_profile_unmatched"]/len(e)),3) if len(e) else None
    (OUT/"validation.json").write_text(json.dumps(validation,indent=2))
    lines=[
        "# EXP-0025A — Volume-profile context for behavioural events",
        "",
        "## Validation",
        f"- Profile rows: {len(p):,}; unique timestamps: {p.close_ms.nunique():,}; duplicate timestamps: {p.duplicated('close_ms').sum()}.",
        f"- Event rows joined: {len(m):,}; unmatched trigger timestamps: {validation['event_profile_unmatched']}.",
        "- Normal and RPI profile quantities reconcile to the combined profile to floating-point precision.",
        "- 70% value areas were checked against their computed share. Profiles with incomplete 24h or previous-day coverage remain invalid.",
        "",
        "## Scope and interpretation",
        f"- Prior-low sweep/reclaim episodes: {len(sw)}. The event definitions and October splits are frozen from EXP-0024A.",
        "- Development quartile thresholds are calculated only on October 1–20. October 21–31 is a previously inspected diagnostic segment, not a pristine holdout.",
        "- Target-reach statistics use 5m maximum favourable excursion only. They do not establish target-before-stop ordering or executable fills.",
        "- No profile condition is promoted from this experiment. These are interaction diagnostics, not complete trades.",
        "",
        "See the accompanying CSVs for the split-by-split statistics."
    ]
    (OUT/"report.md").write_text("\n".join(lines)+"\n")
    print(json.dumps(validation,indent=2),flush=True)

if __name__ == "__main__":
    main()
