#!/usr/bin/env python3
"""EXP-0026B: compare confirmed absorption episodes with unconfirmed setup controls."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

FEATURES=Path("input/one_minute_absorption_features.csv")
OUT=Path("research-output/exp0026b-absorption-confirmation-control")
OUT.mkdir(parents=True,exist_ok=True)
HORIZONS=(5,15,30,60,180)
SEED=20261216

def main():
    d=pd.read_csv(FEATURES).sort_values("minute_sec").reset_index(drop=True)
    d["minute_sec"]=d.minute_sec.astype("int64")
    raw=[]
    for i in range(len(d)-1):
        setup=d.iloc[i]; nxt=d.iloc[i+1]
        if int(nxt.minute_sec)-int(setup.minute_sec)!=60 or not bool(nxt.valid_minute):
            continue
        if bool(setup.sell_absorption_setup):
            direction="long"; confirmed=bool(nxt.confirm_long)
        elif bool(setup.buy_absorption_setup):
            direction="short"; confirmed=bool(nxt.confirm_short)
        else:
            continue
        raw.append({"setup_idx":i,"trigger_idx":i+1,"setup_minute_sec":int(setup.minute_sec),
            "trigger_minute_sec":int(nxt.minute_sec),"direction":direction,
            "cohort":"confirmed" if confirmed else "setup_without_confirmation",
            "split":"development_oct01_20" if int(nxt.minute_close_ms)<pd.Timestamp("2026-10-21",tz="UTC").value//1_000_000
                    else "later_period_previously_inspected_oct21_31"})
    raw=pd.DataFrame(raw)
    # Strict episode deduplication occurs BEFORE deciding whether the setup confirmed.
    # Thus a later confirmation within the same five-minute setup episode cannot
    # be counted separately from an earlier unconfirmed setup.
    kept=[]
    for direction,g in raw.groupby("direction"):
        last=-10**18
        for r in g.sort_values("trigger_minute_sec").to_dict("records"):
            if r["trigger_minute_sec"]-last<300: continue
            kept.append(r); last=r["trigger_minute_sec"]
    episodes=pd.DataFrame(kept)
    rows=[]
    for r in episodes.itertuples(index=False):
        idx=int(r.trigger_idx); entry=float(d.iloc[idx].close_mid)
        spread0=float(d.iloc[idx].spread_bps); sign=1 if r.direction=="long" else -1
        for h in HORIZONS:
            fut=d.iloc[idx+1:idx+h+1]
            if len(fut)!=h or not (np.diff(fut.minute_sec.to_numpy(dtype=np.int64))==60).all():
                continue
            exitp=float(fut.iloc[-1].close_mid)
            gross=sign*np.log(exitp/entry)*10000
            spread_cost=(spread0+float(fut.iloc[-1].spread_bps))/2
            net=gross-spread_cost-2.0
            if sign>0:
                mfe=(float(fut.high_mid.max())/entry-1)*10000
                mae=(float(fut.low_mid.min())/entry-1)*10000
            else:
                mfe=(entry/float(fut.low_mid.min())-1)*10000
                mae=(entry/float(fut.high_mid.max())-1)*10000
            rows.append({"direction":r.direction,"cohort":r.cohort,"split":r.split,
                "setup_minute_sec":r.setup_minute_sec,"trigger_minute_sec":r.trigger_minute_sec,
                "utc_date":pd.to_datetime(int(d.iloc[idx].minute_close_ms),unit="ms",utc=True).date().isoformat(),
                "horizon_min":h,"net_after_spread_plus2bps":net,"mfe_mid_bps":mfe,"mae_mid_bps":mae})
    out=pd.DataFrame(rows)
    out.to_csv(OUT/"matched_setup_control_outcomes.csv",index=False)
    episodes.to_csv(OUT/"deduplicated_setup_episodes.csv",index=False)
    summary=out.groupby(["direction","cohort","split","horizon_min"]).agg(
        episodes=("trigger_minute_sec","size"),active_dates=("utc_date","nunique"),
        mean_net_bps=("net_after_spread_plus2bps","mean"),
        median_net_bps=("net_after_spread_plus2bps","median"),
        win_rate_pct=("net_after_spread_plus2bps",lambda x:(x>0).mean()*100),
        p10_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.1)),
        p90_net_bps=("net_after_spread_plus2bps",lambda x:x.quantile(.9)),
        median_mfe_bps=("mfe_mid_bps","median"),median_mae_bps=("mae_mid_bps","median")
    ).reset_index()
    summary.to_csv(OUT/"matched_control_summary.csv",index=False)
    daily=out.groupby(["direction","cohort","split","horizon_min","utc_date"]).net_after_spread_plus2bps.mean().reset_index()
    daily.to_csv(OUT/"daily_cohort_means.csv",index=False)
    paired=[]
    rng=np.random.default_rng(SEED)
    for (direction,split,h),g in daily.groupby(["direction","split","horizon_min"]):
        p=g.pivot(index="utc_date",columns="cohort",values="net_after_spread_plus2bps")
        if "confirmed" not in p or "setup_without_confirmation" not in p: continue
        p=p.dropna(subset=["confirmed","setup_without_confirmation"])
        dif=(p.confirmed-p.setup_without_confirmation).to_numpy()
        if len(dif)<5: continue
        boot=np.array([rng.choice(dif,size=len(dif),replace=True).mean() for _ in range(10000)])
        paired.append({"direction":direction,"split":split,"horizon_min":h,"paired_days":len(dif),
            "mean_daily_confirmed_minus_control_bps":float(dif.mean()),
            "ci95_low":float(np.quantile(boot,.025)),"ci95_high":float(np.quantile(boot,.975)),
            "positive_difference_days":int((dif>0).sum())})
    pd.DataFrame(paired).to_csv(OUT/"paired_daily_bootstrap.csv",index=False)
    counts=episodes.groupby(["direction","cohort","split"]).size().rename("episodes").reset_index()
    counts.to_csv(OUT/"episode_counts.csv",index=False)
    meta={
      "experiment":"EXP-0026B setup-versus-confirmation matched control",
      "input":"EXP-0026A one-minute absorption feature panel",
      "control_definition":"A qualifying high-effort/weak-progress/depth-supported setup whose immediately following completed minute did not confirm a break of the setup extreme with opposite-side normal flow.",
      "confirmed_definition":"Same setup whose immediately following completed minute broke the setup extreme and normal public flow turned in the opposing direction.",
      "deduplication":"Same-direction setup episodes are deduplicated BEFORE cohort assignment; triggers within five minutes retain the first setup, avoiding double-counting a later confirmation in the same episode.",
      "outcomes":"From the next completed minute close after setup to 5/15/30/60/180m; 1m sampled midpoint OHLC; observed spread crossing plus 2bps round-trip stress.",
      "bootstrap":"Paired UTC-day means for confirmed minus unconfirmed setup; resample days with replacement, 10,000 replicates; descriptive stability interval, not IID event CI.",
      "limitations":["Forward horizons overlap and are not executable trades.",
        "October 21-31 was previously inspected, not pristine validation.",
        "1m OHLC derives from sampled one-second midpoint; no intraminute ordering or guaranteed fill.",
        "Controls are unconfirmed absorption setups, not a random non-event population.",
        "One venue, one month; new dates required."]
    }
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps({"raw_setups":len(raw),"deduplicated_setup_episodes":len(episodes),
      "counts":counts.to_dict(orient="records"),"outcome_rows":len(out),
      "paired_rows":len(paired)},indent=2),flush=True)

if __name__=="__main__":main()
