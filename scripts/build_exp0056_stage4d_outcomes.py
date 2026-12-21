#!/usr/bin/env python3
"""EXP-0056 Stage 4D: frozen exact-price wall touch and midpoint path outcomes."""
from __future__ import annotations
import csv, gzip, json, os, shutil, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
from huggingface_hub import hf_hub_download

REPO="ndeda/btc-okx-market-data"
MATCH=Path("research-output/exp0056-stage4c-matching/matched_pairs.csv")
OUT=Path("research-output/exp0056-stage4d-outcomes")
WINDOW=3600
LEVELS=50

def first_at_or_after(a, sec):
    i=np.searchsorted(a,sec,side="left")
    return i if i<len(a) else None

def analyse(g, start, px, side):
    g=g.sort_values("sec").drop_duplicates("sec",keep="last")
    sec=g.sec.to_numpy(dtype="int64"); mid=g.mid.to_numpy(dtype=float)
    vis=g.visible.to_numpy(dtype=bool); qty=g.level_qty.to_numpy(dtype=float)
    result={"start_mid":float(mid[0]),"start_visible":bool(vis[0]),"start_level_qty":float(qty[0])}
    # Touch is first observed midpoint at/through exact displayed price.
    touched=np.where((mid<=px) if side=="bid" else (mid>=px))[0]
    touch_i=int(touched[0]) if len(touched) else None
    before_end=touch_i if touch_i is not None else len(g)
    invisible=np.where(~vis[:before_end])[0]
    result["not_visible_before_touch"]=bool(len(invisible)>0)
    result["first_invisible_sec"]=int(sec[invisible[0]]) if len(invisible) else None
    result["touch"]=touch_i is not None
    result["touch_sec"]=int(sec[touch_i]) if touch_i is not None else None
    result["seconds_to_touch"]=int(sec[touch_i]-start) if touch_i is not None else None
    result["touch_level_visible"]=bool(vis[touch_i]) if touch_i is not None else None
    result["touch_level_qty"]=float(qty[touch_i]) if touch_i is not None else None
    # Barrier distances are measured from the exact level, in the direction away/through.
    if touch_i is None:
        result["first_passage"]="no_touch_60m"
    else:
        post=np.arange(touch_i,len(sec))
        if side=="bid":
            rejection=mid>=px*(1+1e-4); traversal=mid<=px*(1-1e-4)
        else:
            rejection=mid<=px*(1-1e-4); traversal=mid>=px*(1+1e-4)
        ri=next((int(i) for i in post if rejection[i]),None)
        ti=next((int(i) for i in post if traversal[i]),None)
        if ri is not None and ti is not None and sec[ri]==sec[ti]:
            outcome="ambiguous"
        elif ri is None and ti is None: outcome="neither"
        elif ti is None or (ri is not None and ri<ti): outcome="rejection"
        else: outcome="traversal"
        result["first_passage"]=outcome
        result["rejection_sec"]=int(sec[ri]) if ri is not None else None
        result["traversal_sec"]=int(sec[ti]) if ti is not None else None
    # Price path returns from start and touch at exact elapsed horizons; no interpolation.
    for origin_name, origin_i in (("start",0),("touch",touch_i)):
        for mins in (5,15,30,60):
            key=f"{origin_name}_ret_{mins}m_bps"
            if origin_i is None: result[key]=None; continue
            target=int(sec[origin_i]+mins*60); j=first_at_or_after(sec,target)
            result[key]=float((mid[j]/mid[origin_i]-1)*10000) if j is not None and sec[j]<=target+2 else None
    if touch_i is not None:
        p=mid[touch_i:]
        result["post_touch_mfe_bps"]=float((p.max()/mid[touch_i]-1)*10000)
        result["post_touch_mae_bps"]=float((p.min()/mid[touch_i]-1)*10000)
        result["post_touch_min_level_qty"]=float(qty[touch_i:].min())
        result["post_touch_max_level_qty"]=float(qty[touch_i:].max())
    else:
        result.update(post_touch_mfe_bps=None,post_touch_mae_bps=None,
                      post_touch_min_level_qty=None,post_touch_max_level_qty=None)
    result["level_visible_fraction"]=float(vis.mean())
    result["level_qty_min_when_visible"]=float(qty[vis].min()) if vis.any() else None
    result["level_qty_max_when_visible"]=float(qty[vis].max()) if vis.any() else None
    return result

def main():
    token=os.getenv("HF_TOKEN")
    if not token: raise RuntimeError("Missing HF_TOKEN")
    if not MATCH.exists(): raise FileNotFoundError(MATCH)
    OUT.mkdir(parents=True,exist_ok=True)
    m=pd.read_csv(MATCH)
    if len(m)!=250: raise RuntimeError(f"Frozen Stage4C expected 250 pairs, got {len(m)}")
    windows=[]
    for r in m.itertuples(index=False):
        side="bid" if str(r.side_band).startswith("bid:") else "ask"
        windows += [{"pair_id":int(r.event_id),"role":"event","sec":int(r.event_sec),"px":float(r.event_px),"side":side},
                    {"pair_id":int(r.event_id),"role":"control","sec":int(r.control_sec),"px":float(r.control_px),"side":side}]
    w=pd.DataFrame(windows); w["end_sec"]=w.sec+WINDOW
    db=duckdb.connect(); db.execute("SET memory_limit='5GB'"); db.execute("SET threads=2")
    observations=[]
    for day in range(1,32):
        date=f"2026-10-{day:02d}"; lo=1790812800+(day-1)*86400; hi=lo+86399
        rel=f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-{date}.csv.gz"
        relevant=w[(w.sec<=hi)&(w.end_sec>=lo)]
        if relevant.empty: continue
        cache=Path(tempfile.mkdtemp(prefix="exp0056-stage4d-"))
        try:
            path=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,cache_dir=str(cache),token=token)
            with gzip.open(path,"rt",encoding="utf-8-sig",newline="") as f: header=next(csv.reader(f))
            required={"exchTimeMs","bid_1_px","ask_1_px"}
            for s in ("bid","ask"):
                for i in range(1,LEVELS+1): required|={f"{s}_{i}_px",f"{s}_{i}_qty"}
            missing=required-set(header)
            if missing: raise RuntimeError(f"{date} missing columns {sorted(missing)[:8]}")
            cols={c:("BIGINT" if c in ("timeMs","exchTimeMs") else "DOUBLE" if c.endswith(("_px","_qty")) else "BIGINT" if c.endswith("_ordCnt") else "VARCHAR") for c in header}
            colsql="{"+", ".join("'"+k+"': '"+v+"'" for k,v in cols.items())+"}"
            csvpath=str(path).replace("'","''")
            db.register("win",relevant[["pair_id","role","sec","end_sec","px","side"]])
            for side in ("bid","ask"):
                terms=" OR ".join(f"{side}_{i}_px=w.px" for i in range(1,LEVELS+1))
                qty=" + ".join(f"CASE WHEN {side}_{i}_px=w.px THEN coalesce({side}_{i}_qty,0) ELSE 0 END" for i in range(1,LEVELS+1))
                q=f"""
                WITH raw AS (
                  SELECT CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) sec,exchTimeMs,
                         (bid_1_px+ask_1_px)/2.0 mid,
                         {", ".join(f"{side}_{i}_px,{side}_{i}_qty" for i in range(1,LEVELS+1))}
                  FROM read_csv('{csvpath}',header=true,auto_detect=false,columns={colsql},
                       delim=',',quote='"',escape='"',nullstr='')
                  WHERE CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) BETWEEN {lo} AND {hi}
                    AND bid_1_px>0 AND ask_1_px>bid_1_px
                ), latest AS (
                  SELECT * FROM raw QUALIFY row_number() OVER(PARTITION BY sec ORDER BY exchTimeMs DESC)=1
                )
                SELECT w.pair_id,w.role,w.sec start_sec,w.px,w.side,q.sec,q.mid,
                       ({'true' if side=='bid' else 'true'} AND ({terms})) visible,
                       ({qty}) level_qty
                FROM win w JOIN latest q ON q.sec BETWEEN greatest(w.sec,{lo}) AND least(w.end_sec,{hi})
                WHERE w.side='{side}'
                """
                rows=db.execute(q).df()
                if not rows.empty: observations.append(rows)
            db.unregister("win")
            print(f"EXP0056_STAGE4D_DAY_DONE {date} windows={len(relevant)}",flush=True)
        finally: shutil.rmtree(cache,ignore_errors=True)
    if not observations: raise RuntimeError("No Stage4D quote observations extracted")
    obs=pd.concat(observations,ignore_index=True)
    results=[]
    for x in w.itertuples(index=False):
        g=obs[(obs.pair_id==x.pair_id)&(obs.role==x.role)]
        if g.empty: raise RuntimeError(f"Missing quote path for pair {x.pair_id} {x.role}")
        a=analyse(g,int(x.sec),float(x.px),x.side)
        results.append({"pair_id":int(x.pair_id),"role":x.role,"side_band":str(m.loc[m.event_id==x.pair_id,"side_band"].iloc[0]),
                        "start_sec":int(x.sec),"level_px":float(x.px),**a})
    out=pd.DataFrame(results)
    out.to_csv(OUT/"event_control_outcomes.csv",index=False)
    paired=out.pivot(index="pair_id",columns="role",values="first_passage")
    summary={"experiment":"EXP-0056 Stage 4D frozen exact-price touch/path outcomes",
      "matched_pairs":int(len(m)),"event_control_paths":int(len(out)),
      "dates":int(pd.to_datetime(m.event_sec,unit="s",utc=True).dt.date.nunique()),
      "event_first_passage_counts":out[out.role=="event"].first_passage.value_counts(dropna=False).to_dict(),
      "control_first_passage_counts":out[out.role=="control"].first_passage.value_counts(dropna=False).to_dict(),
      "event_touch_count":int(out[(out.role=="event")].touch.sum()),
      "control_touch_count":int(out[(out.role=="control")].touch.sum()),
      "event_not_visible_before_touch":int(out[(out.role=="event")].not_visible_before_touch.sum()),
      "control_not_visible_before_touch":int(out[(out.role=="control")].not_visible_before_touch.sum()),
      "paired_first_passage_table":pd.crosstab(paired.event,paired.control).to_dict(),
      "development_dates":"2026-10-01 through 2026-10-20",
      "diagnostic_dates":"2026-10-21 through 2026-10-31; diagnostic only",
      "inference":"descriptive first pass; date-cluster bootstrap and BH/FDR are not yet applied",
      "limitations":["Midpoint outcomes are not executable fills or P&L.",
        "A level absent from the 50-level snapshot is only labelled not visible; not proof of cancellation/execution.",
        "Displayed quantity changes do not identify owner, intent, cancellations or executions.",
        "No interpolation; outcomes use observed quote seconds only."]}
    (OUT/"metadata.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2),flush=True)
if __name__=="__main__": main()
