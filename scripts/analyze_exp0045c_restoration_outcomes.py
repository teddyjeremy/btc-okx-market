#!/usr/bin/env python3
"""Join EXP-0045C pre-signal restoration features to frozen EXP-0044 barriers."""
import argparse, io, zipfile
from pathlib import Path
import pandas as pd
import numpy as np

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--episodes",required=True,help="presignal_replenishment_episodes.csv.gz")
    ap.add_argument("--first-passage-zip",required=True,help="EXP-0044 first-passage artifact ZIP")
    ap.add_argument("--out",required=True)
    args=ap.parse_args()
    episodes=pd.read_csv(args.episodes)
    with zipfile.ZipFile(args.first_passage_zip) as z:
        outcomes=pd.read_csv(io.BytesIO(z.read("first_passage_events.csv")))
    samples=episodes[episodes.role.eq("event")][["sample_id","event_sec","family","direction","side"]].drop_duplicates()
    metrics=episodes[episodes.role.eq("event")].groupby(
        ["sample_id","event_sec","family","direction","side"]).agg(
        restore5=("restored_5s","mean"),near5=("near_touch_restored_5s","mean"),
        restore1=("restored_1s","mean"),near1=("near_touch_restored_1s","mean"),
        episodes=("ts_ms","size")).reset_index()
    metrics=metrics.merge(samples[["sample_id","event_sec","family","direction"]].drop_duplicates(),
                          on=["sample_id","event_sec","family","direction"],how="inner")
    metrics["directional_side"]=np.where(metrics.family.eq("12bar_high_rejection"),"bid","ask")
    metrics=metrics[metrics.side.eq(metrics.directional_side)].copy()
    fp=outcomes[(outcomes.target_R.eq(2.0))&(outcomes.stop_R.eq(2.0))&
                outcomes.horizon.isin(["30m","60m","120m","180m"])].copy()
    joined=metrics.merge(fp,left_on=["event_sec","family"],right_on=["entry_sec","family"],
                         how="inner",validate="one_to_many",suffixes=("_feature","_outcome"))
    rows=[]
    for family in joined.family.unique():
        base=metrics[metrics.family.eq(family)]
        for feature in ("restore5","near5"):
            threshold=base[feature].median()
            x=joined[joined.family.eq(family)].copy()
            x["refill_group"]=np.where(x[feature]<=threshold,"low","high")
            for horizon in ("30m","60m","120m","180m"):
                h=x[x.horizon.eq(horizon)]
                for group in ("low","high"):
                    g=h[h.refill_group.eq(group)]
                    resolved=g[g.outcome.isin(["target_first","stop_first"])]
                    rows.append({"family":family,"feature":feature,"median_threshold":threshold,
                        "horizon":horizon,"refill_group":group,"events":len(g),
                        "target_first":int(g.outcome.eq("target_first").sum()),
                        "stop_first":int(g.outcome.eq("stop_first").sum()),
                        "neither":int(g.outcome.eq("neither").sum()),
                        "resolved_n":len(resolved),
                        "target_first_share_resolved":(resolved.outcome.eq("target_first").mean()
                                                       if len(resolved) else np.nan)})
    result=pd.DataFrame(rows)
    result.to_csv(args.out,index=False)
    print(f"Joined {metrics.sample_id.nunique()} event samples to {len(joined)} first-passage rows")
    print(result.to_string(index=False))

if __name__=="__main__":
    main()
