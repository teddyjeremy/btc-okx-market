#!/usr/bin/env python3
"""EXP-0056 Stage 4C: frozen full-book event/control eligibility and matching.

Builds per-second primary-band covariates from the complete 50-level book,
joins the causal source-0 flow feature, applies the preregistered same-date /
same-6h greedy match, and audits globally disjoint 60-minute windows.
No forward outcomes are calculated in this stage.
This script is syntax-checked by the lightweight Stage 4C validation workflow.
"""
from __future__ import annotations
import csv, gzip, json, os, shutil, tempfile
from pathlib import Path
import duckdb
import pandas as pd
import numpy as np
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
EVENTS=Path("research-output/exp0056-wall-events/wall_episodes.csv")
COVERAGE=Path("research-output/exp0056-stage4-coverage/event_window_coverage.csv")
SELECTED=Path("research-output/exp0056-stage4-coverage/selected_nonoverlap_events.csv")
FLOW=Path("research-output/exp0056-stage4b-flow/source0_flow_1s.parquet")
OUT=Path("research-output/exp0056-stage4c-matching")
START=1790812800
SECONDS=31*86400
LEVELS=50
BANDS=(("0_1",0.0,1.0),("1_2",1.0,2.0))
PRIMARY={f"{s}:{b}" for s in ("bid","ask") for b,_lo,_hi in BANDS}
WINDOW=3600
CALIPER=2.5
FEATURES=["distance_bps","size_depth_ratio","spread_bps","rv5m_bps","source0_imbalance_prev300"]

def metrics(side,band,lo,hi):
    mid="((bid_1_px+ask_1_px)/2.0)"
    qtys=[]
    for i in range(1,LEVELS+1):
        px=f"{side}_{i}_px"; q=f"{side}_{i}_qty"
        dist=f"(({mid}-{px})/NULLIF({mid},0)*10000.0)" if side=="bid" else f"(({px}-{mid})/NULLIF({mid},0)*10000.0)"
        qtys.append(f"CASE WHEN {dist}>={lo} AND {dist}<{hi} AND {q}>0 THEN {q} END")
    mx=f"greatest({','.join(qtys)})"
    depth="+".join(f"coalesce({q},0)" for q in qtys)
    pxcase=" ".join(f"WHEN {qtys[i-1]}={mx} THEN {side}_{i}_px" for i in range(1,LEVELS+1))
    return f"{mx} AS max_qty, CASE {pxcase} ELSE NULL END AS max_px, ({depth}) AS band_depth"

def main():
    token=os.getenv("HF_TOKEN")
    if not token: raise RuntimeError("Missing HF_TOKEN")
    for p in (EVENTS,COVERAGE,SELECTED,FLOW):
        if not p.exists(): raise FileNotFoundError(p)
    OUT.mkdir(parents=True,exist_ok=True)
    eps=pd.read_csv(EVENTS)
    cov=pd.read_csv(COVERAGE)
    chosen=pd.read_csv(SELECTED)
    cov=cov[cov.complete_window.astype(bool)]
    selected=chosen.merge(cov[["event_id","complete_window"]],on="event_id",how="inner")
    selected=selected[selected.side_band.isin(PRIMARY)].copy()
    selected=selected.sort_values(["start_sec","side_band","max_px"])
    if len(selected)!=684: raise RuntimeError(f"Expected 684 complete event windows, got {len(selected)}")
    selected["event_id"]=range(len(selected))
    db=duckdb.connect()
    db.execute("SET memory_limit='5GB'")
    db.execute("SET threads=2")
    db.execute(f"CREATE VIEW flow AS SELECT * FROM read_parquet('{FLOW.as_posix()}')")
    pools=[]
    quote_sec_parts=[]
    for day in range(1,32):
        date=f"2026-10-{day:02d}"
        lo=START+(day-1)*86400; hi=lo+86399
        rel=f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-{date}.csv.gz"
        cache=Path(tempfile.mkdtemp(prefix="exp0056-stage4c-"))
        try:
            path=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,cache_dir=str(cache),token=token)
            with gzip.open(path,"rt",encoding="utf-8-sig",newline="") as f: header=next(csv.reader(f))
            required={"exchTimeMs","bid_1_px","ask_1_px"}
            for s in ("bid","ask"):
                for i in range(1,LEVELS+1): required|={f"{s}_{i}_px",f"{s}_{i}_qty"}
            missing=required-set(header)
            if missing: raise RuntimeError(f"{date}: missing columns {sorted(missing)[:10]}")
            cols={c:("BIGINT" if c in ("timeMs","exchTimeMs") else "DOUBLE" if c.endswith(("_px","_qty")) else "BIGINT" if c.endswith("_ordCnt") else "VARCHAR") for c in header}
            colsql="{"+", ".join("'"+k+"': '"+v+"'" for k,v in cols.items())+"}"
            csvpath=str(path).replace("'","''")
            metric_sql=[]
            win_sql=[]
            for s in ("bid","ask"):
                for b,a,z in BANDS:
                    key=f"{s}_{b}"
                    metric_sql.append(f"(SELECT 1) AS unused_{key}" if False else metrics(s,b,a,z))
            # Each band expression has the same aliases; project them through separate CTEs.
            bands_sql=[]
            for s in ("bid","ask"):
                for b,a,z in BANDS:
                    key=f"{s}_{b}"
                    bands_sql.append(f"""
                    SELECT sec,mid,spread_bps,'{s}:{b}' side_band,
                           max_qty,max_px,band_depth,q99,history_count,
                           rv5m_bps,source0_imbalance_prev300
                    FROM (
                      SELECT *, quantile_cont(max_qty,0.99) OVER
                        (ORDER BY sec RANGE BETWEEN 3600 PRECEDING AND 1 PRECEDING) q99,
                        count(max_qty) OVER
                        (ORDER BY sec RANGE BETWEEN 3600 PRECEDING AND 1 PRECEDING) history_count
                      FROM (
                        SELECT sec,mid,spread_bps,max_qty,max_px,band_depth,
                          stddev_samp(ret_bps) OVER (ORDER BY sec RANGE BETWEEN 300 PRECEDING AND 1 PRECEDING) rv5m_bps
                        FROM (
                          SELECT *, (mid/lag(mid) OVER (ORDER BY sec)-1)*10000.0 ret_bps
                          FROM (
                            SELECT sec,mid,spread_bps,{metrics(s,b,a,z)}
                            FROM latest
                          )
                        )
                      )
                    ) x
                    LEFT JOIN flow USING(sec)
                    """)
            q=f"""
            CREATE OR REPLACE TEMP VIEW latest AS
              SELECT * FROM (
                SELECT *, CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) sec,
                       (bid_1_px+ask_1_px)/2.0 mid,
                       (ask_1_px-bid_1_px)/NULLIF((bid_1_px+ask_1_px)/2.0,0)*10000.0 spread_bps
                FROM read_csv('{csvpath}',header=true,auto_detect=false,columns={colsql},
                  delim=',',quote='"',escape='"',nullstr='')
                WHERE CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) BETWEEN {lo} AND {hi}
                  AND bid_1_px>0 AND ask_1_px>bid_1_px
              ) raw
              QUALIFY row_number() OVER(PARTITION BY sec ORDER BY exchTimeMs DESC)=1
            """
            # Avoid alias collisions by compute each side-band in its own SELECT from latest.
            db.execute(q)
            quote_sec_parts.append(db.execute('SELECT sec FROM latest ORDER BY sec').df().sec.to_numpy(dtype='int64'))
            frames=[]
            for s in ("bid","ask"):
              for b,a,z in BANDS:
                key=f"{s}:{b}"
                expr=metrics(s,b,a,z)
                sub=f"""
                WITH x AS (
                  SELECT sec,mid,spread_bps,{expr}
                  FROM latest
                ), r AS (
                  SELECT *, quantile_cont(max_qty,0.99) OVER
                    (ORDER BY sec RANGE BETWEEN 3600 PRECEDING AND 1 PRECEDING) q99,
                    count(max_qty) OVER
                    (ORDER BY sec RANGE BETWEEN 3600 PRECEDING AND 1 PRECEDING) history_count,
                    (mid/lag(mid) OVER(ORDER BY sec)-1)*10000.0 ret_bps
                  FROM x
                ), f AS (
                  SELECT *, stddev_samp(ret_bps) OVER
                    (ORDER BY sec RANGE BETWEEN 300 PRECEDING AND 1 PRECEDING) rv5m_bps
                  FROM r
                )
                SELECT sec,mid,spread_bps,'{key}' side_band,max_qty,max_px,band_depth,
                       q99,history_count,rv5m_bps,source0_imbalance_prev300
                FROM f LEFT JOIN flow USING(sec)
                WHERE history_count>=1800 AND max_qty IS NOT NULL AND band_depth>0
                  AND max_qty/band_depth>=0.10 AND q99 IS NOT NULL
                """
                df=db.execute(sub).df()
                if not df.empty: frames.append(df)
            if frames: pools.append(pd.concat(frames,ignore_index=True))
            print(f"EXP0056_STAGE4C_POOL_DAY_DONE {date}",flush=True)
        finally: shutil.rmtree(cache,ignore_errors=True)
    pool=pd.concat(pools,ignore_index=True)
    pool["date"]=pd.to_datetime(pool.sec,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    pool["block6h"]=(pd.to_datetime(pool.sec,unit="s",utc=True).dt.hour//6).astype(int)
    pool["distance_bps"]=abs((pool.max_px-pool.mid)/pool.mid*10000.0)
    pool["size_depth_ratio"]=pool.max_qty/pool.band_depth
    pool=pool.replace([float("inf"),-float("inf")],pd.NA)
    event_keys=selected[["event_id","start_sec","side_band","max_px","date_start_utc"]].copy()
    event_rows=event_keys.merge(pool,left_on=["start_sec","side_band","max_px"],right_on=["sec","side_band","max_px"],how="left")
    event_rows=event_rows.rename(columns={"sec":"event_sec"})
    # Enforce the preregistered expected-side geometry at the event timestamp.
    geometry_ok=((event_rows.side_band.str.startswith("bid:"))&(event_rows.max_px<event_rows.mid))|((event_rows.side_band.str.startswith("ask:"))&(event_rows.max_px>event_rows.mid))
    event_rows["expected_side_geometry"]=geometry_ok.fillna(False)
    event_rows=event_rows[event_rows.expected_side_geometry].copy()
    event_rows["is_event"]=True
    event_rows["valid_covariates"]=event_rows[FEATURES].notna().all(axis=1)
    # Controls are ordinary material levels, not q99 crossings; all five covariates required.
    ordinary_material_pool=pool[pool.max_qty<pool.q99].copy()
    control_missing_covariates={feature:int(ordinary_material_pool[feature].isna().sum()) for feature in FEATURES}
    controls=ordinary_material_pool[ordinary_material_pool[FEATURES].notna().all(axis=1)].copy()
    controls["is_event"]=False
    # Exclude any Stage 3 episode timestamp from the ordinary-level control pool.
    wall_secs=set(eps.episode_start_sec.astype("int64").tolist())
    controls=controls[~controls.sec.astype("int64").isin(wall_secs)].copy()
    # Apply the exact full-window quote-coverage rule to controls. The full
    # month's observed valid quote seconds allow windows to cross UTC dates.
    all_quote_secs=np.sort(np.concatenate(quote_sec_parts))
    gaps=np.diff(all_quote_secs)
    bad_prefix=np.concatenate(([0],np.cumsum(gaps>2,dtype=np.int64)))
    csec=controls.sec.to_numpy(dtype="int64")
    ci=np.searchsorted(all_quote_secs,csec,side="left")
    cj=np.searchsorted(all_quote_secs,csec+WINDOW,side="left")
    in_bounds=(ci<len(all_quote_secs))&(cj<len(all_quote_secs))
    complete=np.zeros(len(controls),dtype=bool)
    good=np.where(in_bounds)[0]
    if len(good):
        ii=ci[good]; jj=cj[good]
        complete[good]=(all_quote_secs[ii]==csec[good])&(all_quote_secs[jj]==csec[good]+WINDOW)&((bad_prefix[jj]-bad_prefix[ii])==0)
    controls=controls.loc[complete].copy()
    # The preregistered scaling is calculated separately for each side-band.
    for sb in sorted(PRIMARY):
        ev_idx=event_rows.side_band.eq(sb)
        ct_idx=controls.side_band.eq(sb)
        dev=pd.concat([
            event_rows.loc[ev_idx & (event_rows.date_start_utc.astype(str)<="2026-10-20"),FEATURES],
            controls.loc[ct_idx & (controls.date<="2026-10-20"),FEATURES]
        ],ignore_index=True)
        means=dev.mean(); stds=dev.std(ddof=0)
        if any((~stds.notna())|(stds==0)):
            raise RuntimeError(f"Non-finite/zero development scaling for {sb}: {stds.to_dict()}")
        for feature in FEATURES:
            event_rows.loc[ev_idx,feature+"_z"]=(event_rows.loc[ev_idx,feature]-means[feature])/stds[feature]
            controls.loc[ct_idx,feature+"_z"]=(controls.loc[ct_idx,feature]-means[feature])/stds[feature]
    zcols=[c+"_z" for c in FEATURES]
    event_rows=event_rows[event_rows.valid_covariates].sort_values(["start_sec","side_band","max_px"])
    # Select matched event/control pairs jointly. Stage 4A guarantees the
    # candidate event windows are mutually disjoint, but an unmatched event
    # must not reserve a control window and unnecessarily eliminate otherwise
    # usable pairs. Each accepted control is checked against every event and
    # control window already selected; later events that conflict are skipped.
    eligible_events=event_rows[event_rows.valid_covariates].sort_values(["start_sec","side_band","max_px"]).copy()
    candidate_event_windows=[(int(x),int(x)+WINDOW) for x in eligible_events.start_sec]
    def overlaps(a,b,windows):
        return any(not (b < left or a > right) for left,right in windows)
    # Verify the complete candidate event set is internally non-overlapping.
    ordered_events=sorted(candidate_event_windows)
    for i,(a,b) in enumerate(ordered_events):
        if i and a <= ordered_events[i-1][1]:
            raise RuntimeError("Eligible event windows overlap; aborting frozen matching")
    selected_event_windows=[]
    selected_control_windows=[]
    matches=[]
    for e in eligible_events.itertuples(index=False):
        es=int(e.start_sec); ee=es+WINDOW
        if overlaps(es,ee,selected_control_windows):
            continue
        cand=controls[(controls.side_band==e.side_band)&(controls.date==str(e.date_start_utc))&
                      (controls.block6h==int(e.block6h))]
        if cand.empty: continue
        delta=cand[zcols].to_numpy()-pd.Series({c:getattr(e,c) for c in zcols}).to_numpy()
        distances=(delta**2).mean(axis=1)**0.5
        cand=cand.assign(match_distance=distances).sort_values(["match_distance","sec","max_px"])
        chosen=None
        for c in cand.itertuples(index=False):
            cs=int(c.sec); ce=cs+WINDOW
            if float(c.match_distance)>CALIPER: break
            if overlaps(cs,ce,selected_event_windows) or overlaps(cs,ce,selected_control_windows):
                continue
            if overlaps(cs,ce,[(es,ee)]):
                continue
            chosen=c; break
        if chosen is None: continue
        selected_event_windows.append((es,ee))
        selected_control_windows.append((int(chosen.sec),int(chosen.sec)+WINDOW))
        matches.append({"event_id":int(e.event_id),"side_band":e.side_band,"event_sec":es,
          "event_px":float(e.max_px),"control_sec":int(chosen.sec),"control_px":float(chosen.max_px),
          "match_distance":float(chosen.match_distance),
          **{f"event_{f}":float(getattr(e,f)) for f in FEATURES},
          **{f"control_{f}":float(getattr(chosen,f)) for f in FEATURES}})
    # Independent final audit: selected event-event, event-control and
    # control-control windows must be globally disjoint (inclusive endpoints).
    all_event_windows=sorted(selected_event_windows)
    all_control_windows=sorted(selected_control_windows)
    for windows,label in ((all_event_windows,"event-event"),(all_control_windows,"control-control")):
        for i,(a,b) in enumerate(windows):
            if i and a <= windows[i-1][1]:
                raise RuntimeError(f"Global {label} overlap detected")
    for a,b in all_control_windows:
        if overlaps(a,b,all_event_windows):
            raise RuntimeError("Global event-control overlap detected")
    match=pd.DataFrame(matches)
    balance={}
    if len(match):
        for feature in FEATURES:
            ev=match[f"event_{feature}"].astype(float)
            co=match[f"control_{feature}"].astype(float)
            pooled_sd=((ev.var(ddof=1)+co.var(ddof=1))/2.0)**0.5
            balance[feature]={"mean_paired_difference":float((ev-co).mean()),
                              "standardized_mean_difference":float((ev-co).mean()/pooled_sd) if pooled_sd>0 else None}
    pool.to_parquet(OUT/"fullbook_candidate_control_pool.parquet",index=False)
    event_rows.to_csv(OUT/"eligible_events.csv",index=False)
    match.to_csv(OUT/"matched_pairs.csv",index=False)
    summary={"experiment":"EXP-0056 Stage 4C full-book matching feasibility",
      "fullbook_pool_rows":int(len(pool)),"event_windows_complete_before_geometry":int(len(selected)),"event_windows_passing_expected_side_geometry":int(len(event_rows)),
      "event_covariate_complete":int(event_rows.valid_covariates.sum()),
      "ordinary_control_pool_after_covariates_and_full_window_coverage":int(len(controls)),"ordinary_material_pool_before_covariate_filter":int(len(ordinary_material_pool)),"missing_control_covariates_before_filter":control_missing_covariates,"missing_event_covariates":{feature:int(event_rows[feature].isna().sum()) for feature in FEATURES},"matched_pairs":int(len(match)),"paired_covariate_balance":balance,
      "matched_dates":int(match.event_sec.map(lambda x:pd.Timestamp(x,unit="s",tz="UTC").date()).nunique()) if len(match) else 0,
      "caliper":CALIPER,"distance":"RMS Euclidean across five development-standardised covariates",
      "window_seconds_inclusive":WINDOW+1,"event_control_windows_globally_disjoint":True,"global_window_overlap_audit":"passed: event-event, event-control and control-control intervals checked with inclusive endpoints","candidate_event_windows_checked":int(len(candidate_event_windows)),"selected_event_windows":int(len(selected_event_windows)),"selected_control_windows":int(len(selected_control_windows)),"control_quote_windows_complete":True,"controls_exclude_stage3_episode_timestamps":True,"scaling_by_side_band":True,
      "forward_outcomes_read":False,
      "limitations":["Matching-stage feasibility only; no forward labels/outcomes calculated.",
        "Control timestamps pass the same observed 60-minute endpoint and max-gap<=2s quote coverage rule; no interpolation is used.",
        "Displayed levels are anonymous aggregates; quantity changes do not identify cancellations, executions, owners or intent."]}
    (OUT/"metadata.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2),flush=True)
    if len(match)==0: raise RuntimeError("No matched pairs; inspect pool audit, do not relax frozen rules")

if __name__=="__main__": main()
