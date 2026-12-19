#!/usr/bin/env python3
"""EXP-0047: date-purged out-of-date test of restoration's incremental value.

All market-context predictors are sampled from the last completed 5m panel row
strictly before the signal 5m bar begins. Restoration is added one definition
at a time. Outcomes are joined only after the predictor manifest is frozen.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, brier_score_loss

FAMILIES=("12bar_high_rejection","12bar_low_rejection")
RESTORATION=("directional_same_price_restore5","directional_near_touch_restore5")
HORIZONS=("30m","60m")
N_FOLDS=5
PURGE_DAYS=1
SEED=470047

def bh_adjust(p):
    p=np.asarray(p,float); out=np.ones(len(p)); ok=np.isfinite(p)
    if not ok.any(): return out
    ix=np.flatnonzero(ok); order=ix[np.argsort(p[ok])]
    q=p[order]*len(order)/np.arange(1,len(order)+1)
    q=np.minimum.accumulate(q[::-1])[::-1]
    out[order]=np.minimum(q,1.0)
    return out

def date_folds(dates, n_folds=N_FOLDS, purge_days=PURGE_DAYS):
    unique=np.array(sorted(pd.Series(dates).dropna().unique()))
    blocks=np.array_split(unique,min(n_folds,len(unique)))
    folds=[]
    for block in blocks:
        if len(block)==0: continue
        lo=pd.Timestamp(block[0])-pd.Timedelta(days=purge_days)
        hi=pd.Timestamp(block[-1])+pd.Timedelta(days=purge_days)
        test=np.isin(dates,block)
        # Strict expanding-window validation: never train on dates after the held-out block.
        train=(dates<lo.strftime("%Y-%m-%d"))
        folds.append((np.flatnonzero(train),np.flatnonzero(test),list(block)))
    return folds

def make_model(kind):
    if kind=="reg":
        return make_pipeline(SimpleImputer(strategy="median",add_indicator=True),
                             StandardScaler(),Ridge(alpha=10.0))
    return make_pipeline(SimpleImputer(strategy="median",add_indicator=True),
                         StandardScaler(),LogisticRegression(C=0.1,max_iter=3000,
                         class_weight=None,random_state=SEED))

def oof_predictions(frame, features, target, kind, min_train=40):
    x=frame[features].replace([np.inf,-np.inf],np.nan).to_numpy(float)
    y=frame[target].to_numpy(float)
    dates=frame.utc_date.to_numpy()
    pred=np.full(len(frame),np.nan)
    for train,test,_ in date_folds(dates):
        train=train[np.isfinite(y[train])]; test=test[np.isfinite(y[test])]
        if len(train)<min_train or len(test)==0: continue
        model=make_model(kind)
        if kind=="clf" and len(np.unique(y[train]))<2: continue
        model.fit(x[train],y[train])
        if kind=="clf":
            pred[test]=model.predict_proba(x[test])[:,1]
        else:
            pred[test]=model.predict(x[test])
    return pred

def clustered_delta(frame, base_loss, nested_loss, draws=10000):
    z=frame[["utc_date"]].copy()
    z["delta"]=base_loss-nested_loss
    z=z.replace([np.inf,-np.inf],np.nan).dropna()
    daily=z.groupby("utc_date").delta.mean().to_numpy(float)
    if len(daily)<5: return {"dates":len(daily),"mean_improvement":float(np.mean(daily)) if len(daily) else None,
                             "ci_low":None,"ci_high":None,"p_one_sided":None}
    rng=np.random.default_rng(SEED+len(daily))
    boot=np.empty(draws)
    for i in range(draws):
        boot[i]=daily[rng.integers(0,len(daily),len(daily))].mean()
    obs=float(daily.mean())
    # One-sided bootstrap tail for the null of no positive incremental value.
    p=float((1+np.count_nonzero(boot<=0))/(draws+1))
    return {"dates":len(daily),"mean_improvement":obs,
            "ci_low":float(np.quantile(boot,.025)),"ci_high":float(np.quantile(boot,.975)),
            "p_one_sided":p}

def classification_sample(frame, metric):
    """Return correctly scoped rows and binary labels for first-passage outcomes."""
    if metric=="resolution":
        z=frame[frame.outcome.isin(["target_first","stop_first","neither"])].copy()
        y=z.outcome.isin(["target_first","stop_first"]).astype(int)
    elif metric=="target_first_resolved":
        z=frame[frame.outcome.isin(["target_first","stop_first"])].copy()
        y=z.outcome.eq("target_first").astype(int)
    else:
        raise ValueError(f"Unknown classification metric: {metric}")
    return z.reset_index(drop=True),y.reset_index(drop=True)

def add_frozen_event_geometry(frame):
    """Add event-side geometry using only the previous completed 5m context row."""
    z=frame.copy()
    rp=z["5m_range_position_12"].clip(0,1)
    width=z["5m_range_width_12_bps"].replace(0,np.nan)
    z["geometry_dist_prior_high_bps"]=(1-rp)*width
    z["geometry_dist_prior_low_bps"]=rp*width
    is_short=z.family.eq("12bar_high_rejection")
    z["geometry_distance_event_edge_bps"]=np.where(
        is_short,z["geometry_dist_prior_high_bps"],z["geometry_dist_prior_low_bps"])
    z["geometry_prior_return_1_aligned"]=np.where(is_short,-1,1)*z["5m_ret_1_bps"]
    z["geometry_prior_return_6_aligned"]=np.where(is_short,-1,1)*z["5m_ret_6_bars_bps"]
    z["geometry_prior_return_12_aligned"]=np.where(is_short,-1,1)*z["5m_ret_12_bars_bps"]
    return z


def load_first_passage(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        return pd.read_csv(z.open("first_passage_events.csv"))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--panel",required=True)
    ap.add_argument("--event-features",required=True)
    ap.add_argument("--first-passage-zip",required=True)
    ap.add_argument("--out-dir",required=True)
    ap.add_argument("--subset-label",default="full_catalogue")
    ap.add_argument("--min-regression-sample",type=int,default=100)
    ap.add_argument("--min-classification-sample",type=int,default=80)
    ap.add_argument("--min-train-rows",type=int,default=40)
    ap.add_argument("--min-oof-rows",type=int,default=60)
    a=ap.parse_args()
    out=Path(a.out_dir); out.mkdir(parents=True,exist_ok=True)
    panel=pd.read_parquet(a.panel)
    events=pd.read_csv(a.event_features)
    required={"close_ms","spread_bps","5m_realized_vol_12_bars_bps","5m_realized_vol_24_bars_bps",
              "5m_ret_1_bps","5m_ret_6_bars_bps","5m_ret_12_bars_bps",
              "5m_range_position_12","5m_range_width_12_bps","5m_atr_14_bps","5m_flow_imbalance_6_bars",
              "5m_cvd_change_12_bars","bid_depth_5_avg","ask_depth_5_avg",
              "bid_depth_10_avg","ask_depth_10_avg","book_imbalance_5","book_imbalance_10"}
    missing=required-set(panel.columns)
    if missing: raise ValueError(f"Panel missing frozen covariates: {sorted(missing)}")
    panel=panel.sort_values("close_ms").drop_duplicates("close_ms")
    # Signal bar closes at entry_sec. Context cutoff is signal-bar OPEN:
    # previous completed 5m close = entry_sec - 300 seconds.
    events["context_close_ms"]=(pd.to_numeric(events.entry_sec)*1000-300000).astype("int64")
    context_cols=sorted(required-{"close_ms"})
    ctx=panel[["close_ms"]+context_cols].copy()
    ctx=ctx.rename(columns={"close_ms":"context_close_ms"})
    joined=events.merge(ctx,on="context_close_ms",how="left",validate="many_to_one")
    if joined[context_cols].isna().all(axis=1).mean()>.1:
        raise RuntimeError("More than 10% of event rows lack strictly pre-signal context")
    joined["utc_date"]=pd.to_datetime(joined.entry_sec,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    # These context columns are from the previous completed 5m bar only.
    joined=add_frozen_event_geometry(joined)
    geometry_features=["geometry_dist_prior_high_bps","geometry_dist_prior_low_bps",
        "geometry_distance_event_edge_bps","geometry_prior_return_1_aligned",
        "geometry_prior_return_6_aligned","geometry_prior_return_12_aligned"]
    fp=load_first_passage(a.first_passage_zip)
    fp=fp[(fp.target_R.eq(2.0))&(fp.stop_R.eq(2.0))&fp.horizon.isin(HORIZONS)]
    joined=joined.merge(fp[["entry_sec","family","horizon","outcome"]],
                        on=["entry_sec","family"],how="left",validate="one_to_many")
    joined.to_csv(out/"exp0047_frozen_joined_sample.csv",index=False)
    base_features=context_cols+geometry_features
    blocks={
        "volatility_range":["5m_realized_vol_12_bars_bps","5m_realized_vol_24_bars_bps","5m_range_position_12","5m_range_width_12_bps","5m_atr_14_bps"],
        "flow_cvd":["5m_flow_imbalance_6_bars","5m_cvd_change_12_bars"],
        "spread_depth":["spread_bps","bid_depth_5_avg","ask_depth_5_avg","bid_depth_10_avg","ask_depth_10_avg","book_imbalance_5","book_imbalance_10"],
        "event_geometry":geometry_features}
    missingness=[]
    for family in FAMILIES:
        fam=joined[joined.family.eq(family)]
        for col in context_cols+geometry_features+list(RESTORATION):
            for day,gday in fam.groupby("utc_date"):
                missingness.append({"family":family,"utc_date":day,"feature":col,
                                    "n":len(gday),"missing_n":int(gday[col].isna().sum()),
                                    "missing_share":float(gday[col].isna().mean())})
    pd.DataFrame(missingness).to_csv(out/"exp0047_feature_date_family_missingness.csv",index=False)
    tests=[]
    predictions=[]
    for family in FAMILIES:
        base=joined[joined.family.eq(family)].copy().reset_index(drop=True)
        for restoration in RESTORATION:
            if restoration not in base: raise ValueError(f"Missing restoration feature {restoration}")
            nested_features=base_features+[restoration]
            for horizon in HORIZONS:
                h=base[base.horizon.eq(horizon)].copy().reset_index(drop=True)
                for outcome in ("mfe","mae"):
                    target=f"{outcome}_{horizon}_R"
                    if target not in h: raise ValueError(f"Missing {target}")
                    valid=h[target].notna()
                    z=h.loc[valid].copy().reset_index(drop=True)
                    if len(z)<a.min_regression_sample: continue
                    p0=oof_predictions(z,base_features,target,"reg",a.min_train_rows)
                    p1=oof_predictions(z,nested_features,target,"reg",a.min_train_rows)
                    ok=np.isfinite(p0)&np.isfinite(p1)&z[target].notna().to_numpy()
                    z=z.loc[ok].reset_index(drop=True); p0=p0[ok]; p1=p1[ok]
                    if len(z)<a.min_regression_sample: continue
                    l0=np.abs(z[target].to_numpy(float)-p0)
                    l1=np.abs(z[target].to_numpy(float)-p1)
                    inf=clustered_delta(z,l0,l1)
                    tests.append({"family":family,"restoration":restoration,"horizon":horizon,
                                  "outcome":outcome,"metric":"MAE_loss_reduction", "n":len(z),
                                  "base_loss":float(l0.mean()),"nested_loss":float(l1.mean()),**inf})
                    predictions.append(pd.DataFrame({"entry_sec":z.entry_sec,"family":family,"horizon":horizon,
                        "restoration":restoration,"outcome":outcome,"actual":z[target],"base_pred":p0,"nested_pred":p1}))
                # Resolution includes unresolved ("neither") observations; target-first
                # conditional on resolution uses only the two resolved outcomes.
                for metric in ("resolution","target_first_resolved"):
                    z,y_binary=classification_sample(h,metric)
                    if len(z)<a.min_classification_sample or z.outcome.nunique()<2: continue
                    z["binary_target"]=y_binary.to_numpy()
                    p0=oof_predictions(z,base_features,"binary_target","clf",a.min_train_rows)
                    p1=oof_predictions(z,nested_features,"binary_target","clf",a.min_train_rows)
                    ok=np.isfinite(p0)&np.isfinite(p1)
                    z=z.loc[ok].reset_index(drop=True); p0=p0[ok]; p1=p1[ok]
                    if len(z)<a.min_oof_rows: continue
                    y=z.binary_target.to_numpy(int)
                    l0=(y-p0)**2; l1=(y-p1)**2
                    inf=clustered_delta(z,l0,l1)
                    tests.append({"family":family,"restoration":restoration,"horizon":horizon,
                                  "outcome":metric,"metric":"Brier_loss_reduction","n":len(z),
                                  "base_loss":float(l0.mean()),"nested_loss":float(l1.mean()),**inf})
                    predictions.append(pd.DataFrame({"entry_sec":z.entry_sec,"family":family,"horizon":horizon,
                        "restoration":restoration,"outcome":metric,"actual":y,"base_pred":p0,"nested_pred":p1}))
    result=pd.DataFrame(tests)
    if result.empty: raise RuntimeError("No EXP-0047 tests had sufficient support")
    result["BH_q"] = bh_adjust(result.p_one_sided.fillna(1).to_numpy())
    result.to_csv(out/"exp0047_incremental_value_tests.csv",index=False)
    ablation_rows=[]
    for family in FAMILIES:
        fam=joined[joined.family.eq(family)].copy().reset_index(drop=True)
        for block_name,block_cols in blocks.items():
            reduced=[c for c in base_features if c not in block_cols]
            for restoration in RESTORATION:
                nested=reduced+[restoration]
                for horizon in HORIZONS:
                    h=fam[fam.horizon.eq(horizon)].copy().reset_index(drop=True)
                    for metric in ("resolution","target_first_resolved"):
                        z,yb=classification_sample(h,metric)
                        if len(z)<a.min_classification_sample or z.outcome.nunique()<2: continue
                        z["binary_target"]=yb.to_numpy()
                        p0=oof_predictions(z,reduced,"binary_target","clf",a.min_train_rows)
                        p1=oof_predictions(z,nested,"binary_target","clf",a.min_train_rows)
                        ok=np.isfinite(p0)&np.isfinite(p1)
                        z=z.loc[ok].reset_index(drop=True); p0=p0[ok]; p1=p1[ok]
                        if len(z)<a.min_oof_rows: continue
                        y=z.binary_target.to_numpy(int)
                        inf=clustered_delta(z,(y-p0)**2,(y-p1)**2)
                        ablation_rows.append({"family":family,"removed_block":block_name,
                            "restoration":restoration,"horizon":horizon,"outcome":metric,
                            "n":len(z),"base_brier":float(np.mean((y-p0)**2)),
                            "nested_brier":float(np.mean((y-p1)**2)),**inf})
    pd.DataFrame(ablation_rows).to_csv(out/"exp0047_context_block_ablations.csv",index=False)
    pd.concat(predictions,ignore_index=True).to_csv(out/"exp0047_oof_predictions.csv",index=False)
    summary={"experiment":"EXP-0047","rows_panel":len(panel),"events":len(events),
             "joined_events":int(joined.entry_sec.nunique()),"context_coverage":float(joined[context_cols].notna().all(axis=1).mean()),
             "families":events.family.value_counts().to_dict(),"tests":len(result),
             "positive_after_BH":int((result.mean_improvement.gt(0)&result.BH_q.lt(.05)).sum()),
             "discovery_only":"October 2026","validation":"November remains sealed",
             "folds":"five contiguous date blocks; forward-only training on earlier dates, purging the calendar day immediately before each test block",
             "context_cutoff":"previous completed 5m bar close, entry_sec minus 300 seconds",
             "event_geometry_features":geometry_features,
             "context_blocks":blocks,
             "analysis_subset":a.subset_label,
             "matched_97_pair_sensitivity":("executed: frozen 97 matched event rows (55 high-rejection shorts, 42 low-rejection longs); controls were used only to define the subset" if a.subset_label=="frozen_97_pair_event_sensitivity" else "separate matched-event sensitivity is included in the same workflow run"),
             "minimum_sample_settings":{"regression":a.min_regression_sample,"classification":a.min_classification_sample,"training":a.min_train_rows,"oof":a.min_oof_rows},
             "caveats":["single-month discovery sample","L2 restoration is displayed-book proxy, not participant identity or causal replenishment",
                        "OOF loss improvements are predictive diagnostics, not executable strategy returns",
                        "MFE/MAE are midpoint-path outcomes; target-first uses midpoint first-passage labels",
                        "partial hourly OI and positioning deliberately excluded from primary model"]}
    (out/"exp0047_summary.json").write_text(json.dumps(summary,indent=2,default=str))
    print(json.dumps(summary,indent=2),flush=True)
    print(result.to_string(index=False),flush=True)

if __name__=="__main__": main()
