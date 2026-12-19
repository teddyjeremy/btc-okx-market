from pathlib import Path
import json, os, shutil, tempfile, zipfile
import numpy as np
import pandas as pd
import duckdb
from huggingface_hub import hf_hub_download

OUT=Path("research-output/exp0049-transition"); OUT.mkdir(parents=True,exist_ok=True)
def one(root,pat):
 x=list(Path(root).rglob(pat))
 if len(x)!=1: raise RuntimeError(f"{pat}: expected one, got {len(x)}")
 return x[0]
def main():
 q=one("q3-source","q3_joined.parquet"); ep=one("events-source","opportunity_catalogue.csv")
 cache=Path(tempfile.mkdtemp())
 try:
  zpath=hf_hub_download(repo_id="ndeda/btc-okx-market-data",repo_type="dataset",filename="raw/okx/trades/2026/10/BTC-USDT-SWAP-trades-2026-10.zip",cache_dir=str(cache),token=os.getenv("HF_TOKEN") or None)
  csv=OUT/"trades.csv"
  with zipfile.ZipFile(zpath) as z:
   names=[n for n in z.namelist() if n.lower().endswith(".csv")]
   if len(names)!=1: raise RuntimeError(f"trade members {names}")
   with z.open(names[0]) as src,csv.open("wb") as dst: shutil.copyfileobj(src,dst,8*1024*1024)
  con=duckdb.connect(); con.execute("SET memory_limit='5GB'"); con.execute("SET threads=2")
  cp=str(csv.resolve()).replace("'","''")
  flow=OUT/"source0.parquet"
  con.execute(f"""COPY (SELECT CAST(FLOOR(created_time/1000.0) AS BIGINT) sec,
    SUM(CASE WHEN lower(side)='buy' THEN size ELSE 0 END) buy0,
    SUM(CASE WHEN lower(side)='sell' THEN size ELSE 0 END) sell0,
    COUNT(*) n0 FROM read_csv('{cp}',header=true,auto_detect=false,
    columns={{'instrument_name':'VARCHAR','trade_id':'VARCHAR','side':'VARCHAR','price':'DOUBLE','size':'DOUBLE','created_time':'BIGINT','source':'VARCHAR'}},
    delim=',',quote='"',escape='"',nullstr='')
    WHERE created_time>=1790812800000 AND created_time<1793491200000 AND trim(source)='0'
    GROUP BY 1) TO '{flow.resolve()}' (FORMAT PARQUET)""")
  csv.unlink(missing_ok=True); shutil.rmtree(cache,ignore_errors=True)
  qp=str(q.resolve()).replace("'","''"); fp=str(flow.resolve()).replace("'","''")
  df=con.execute(f"""SELECT b.sec::BIGINT sec,b.mid::DOUBLE mid,b.spread_bps::DOUBLE spread,
    b.bid_depth_10::DOUBLE bid10,b.ask_depth_10::DOUBLE ask10,
    b.book_imbalance_10::DOUBLE imb,coalesce(t.buy0,0)-coalesce(t.sell0,0) f0
    FROM read_parquet('{qp}') b LEFT JOIN read_parquet('{fp}') t USING(sec)
    WHERE b.mid>0 ORDER BY b.sec""").fetchdf()
  con.close()
  df=df.drop_duplicates("sec").sort_values("sec").reset_index(drop=True)
  sec=df.sec.to_numpy(); mid=df.mid.to_numpy(); f=df.f0.to_numpy()
  ev=pd.read_csv(ep); ev=ev[ev.family.isin(["12bar_range_breakout","12bar_range_breakdown","12bar_high_rejection","12bar_low_rejection"])].copy()
  rows=[]
  for e in ev.itertuples():
   i=int(np.searchsorted(sec,e.signal_close_sec))
   if i<301 or i+10801>=len(df) or sec[i]-e.signal_close_sec>2: continue
   s=1 if e.direction=="long" else -1
   pre=float(f[i-30:i].sum()); post=float(f[i+1:i+31].sum())
   rpre=float(np.log(mid[i-1]/mid[i-31])*1e4*s); rpost=float(np.log(mid[i+30]/mid[i])*1e4*s)
   op0=float(df.ask10.iloc[i-1] if s>0 else df.bid10.iloc[i-1]); op1=float(df.ask10.iloc[i+30] if s>0 else df.bid10.iloc[i+30])
   risk=float(e.initial_risk_bps)
   if not np.isfinite(risk) or risk<=0: continue
   path=mid[i:i+3601]; signed=(path/path[0]-1)*1e4*s
   t=np.flatnonzero(signed>=risk); st=np.flatnonzero(signed<=-risk)
   first="neither_60m"
   if len(t) and (not len(st) or t[0]<st[0]): first="target_first"
   elif len(st) and (not len(t) or st[0]<t[0]): first="stop_first"
   elif len(t) and len(st): first="same_second"
   rows.append(dict(id=f"{e.signal_bar_start}-{e.family}",family=e.family,direction=e.direction,sec=int(sec[i]),risk_bps=risk,spread_pre_bps=float(df.spread.iloc[i-1]),
    pre30_flow_dir=pre*s,post30_flow_dir=post*s,pre30_return_dir_bps=rpre,post30_return_dir_bps=rpost,
    flow_flip=pre*post<0,opposing_depth_change30=(op1/op0-1 if op0>0 else np.nan),
    ref_dist_pre_bps=np.log(mid[i-1]/e.reference_level)*1e4*s,
    ref_dist_post30_bps=np.log(mid[i+30]/e.reference_level)*1e4*s,
    first_passage_1R_60m=first,mfe_60m_R=float(np.max(signed)/risk),mae_60m_R=float(np.min(signed)/risk),
    net60_mid_fee_slip_bps=float(np.log(mid[i+3600]/mid[i])*1e4*s-(df.spread.iloc[i-1]+df.spread.iloc[i+3600])/2-4)))
  out=pd.DataFrame(rows); out.to_csv(OUT/"event_ledger.csv",index=False)
  # Candidate controls: same date/direction, +/-2h, same vol quintile; keep 60m separation.
  out["date"]=pd.to_datetime(out.sec,unit="s",utc=True).dt.strftime("%Y-%m-%d")
  out["tod"]=pd.to_datetime(out.sec,unit="s",utc=True).dt.hour*60+pd.to_datetime(out.sec,unit="s",utc=True).dt.minute
  candidates=[]
  for t in range(((int(sec[0])+299)//300)*300,int(sec[-1])-11000,300):
   i=int(np.searchsorted(sec,t))
   if i<301 or i+3601>=len(sec) or sec[i]-t>2: continue
   if np.min(np.abs(out.sec.to_numpy()-t))<1800: continue
   for d,s in [("long",1),("short",-1)]:
    candidates.append((t,i,d,s,float(f[i-30:i].sum()*s),float(np.log(mid[i-1]/mid[i-31])*1e4*s),float(df.spread.iloc[i-1]),float(np.std(np.diff(np.log(mid[i-300:i])))*1e4)))
  c=pd.DataFrame(candidates,columns=["sec","i","direction","s","preflow","preret","spread","vol"])
  c["date"]=pd.to_datetime(c.sec,unit="s",utc=True).dt.strftime("%Y-%m-%d"); c["tod"]=pd.to_datetime(c.sec,unit="s",utc=True).dt.hour*60+pd.to_datetime(c.sec,unit="s",utc=True).dt.minute
  # exclude controls within 30m of any event; event windows are not reused.
  all_ev=out.sec.to_numpy(); c=c[c.sec.map(lambda x:len(all_ev)==0 or np.min(np.abs(all_ev-x))>=1800)]
  used=[]; pairs=[]
  for e in out.itertuples():
   pool=c[(c.date==e.date)&(c.direction==e.direction)&((c.tod-e.tod).abs()<=120)].copy()
   pool=pool[~pool.sec.map(lambda x:any(abs(int(x)-u)<3600 for u in used))]
   if pool.empty: continue
   dist=((pool.preflow-e.pre30_flow_dir)/max(out.pre30_flow_dir.std(),1e-6))**2+((pool.preret-e.pre30_return_dir_bps)/max(out.pre30_return_dir_bps.std(),1e-6))**2+((pool.spread-e.spread_pre_bps if hasattr(e,'spread_pre_bps') else pool.spread)/max(c.spread.std(),1e-6))**2
   pool["dist"]=dist; chosen=pool.nsmallest(2,"dist")
   for x in chosen.itertuples():
    used.append(int(x.sec)); i=int(x.i); s=int(x.s); risk=float(e.risk_bps); path=mid[i:i+3601]; signed=(path/path[0]-1)*1e4*s
    t=np.flatnonzero(signed>=risk); st=np.flatnonzero(signed<=-risk)
    first="neither_60m"
    if len(t) and (not len(st) or t[0]<st[0]): first="target_first"
    elif len(st) and (not len(t) or st[0]<t[0]): first="stop_first"
    elif len(t) and len(st): first="same_second"
    pairs.append(dict(event_id=e.id,control_sec=int(x.sec),family=e.family,direction=e.direction,match_distance=float(x.dist),
      control_first_passage=first,control_mfe60_R=float(np.max(signed)/risk),control_mae60_R=float(np.min(signed)/risk),
      control_net60_bps=float(np.log(mid[i+3600]/mid[i])*1e4*s-(df.spread.iloc[i]+df.spread.iloc[i+3600])/2-4)))
  pd.DataFrame(pairs).to_csv(OUT/"matched_controls.csv",index=False)
  summary=out.groupby(["family","direction"]).agg(n=("id","size"),target_first=("first_passage_1R_60m",lambda x:(x=="target_first").mean()),stop_first=("first_passage_1R_60m",lambda x:(x=="stop_first").mean()),median_flow_flip=("flow_flip","mean"),median_pre_flow=("pre30_flow_dir","median"),median_post_flow=("post30_flow_dir","median"),median_post_return=("post30_return_dir_bps","median"),median_depth_change=("opposing_depth_change30","median"),median_net60=("net60_mid_fee_slip_bps","median")).reset_index()
  summary.to_csv(OUT/"family_summary.csv",index=False)
  meta=dict(experiment="EXP-0049",panel_seconds=len(df),source0_trade_seconds=int(len(pd.read_parquet(flow))),events=len(out),matched_controls=len(pairs),
   limitations=["book panel is aggregate 50-level depth; no order identity/cancellation","aggressor flow independently rebuilt from source 0 only","controls same date/direction and nearby time, selected on pre-event flow/return; not causal counterfactuals","target/stop barriers are midpoint first-passage, not fills","net terminal return approximates spread crossing plus 1bp/side fee and 1bp/side slippage","hourly OI/positioning not joined in this first pass"])
  (OUT/"coverage_and_method.json").write_text(json.dumps(meta,indent=2))
  print(json.dumps(meta,indent=2)); print(summary.to_string(index=False))
  finally:
   shutil.rmtree(cache,ignore_errors=True)
if __name__=="__main__": main()
