#!/usr/bin/env python3
"""EXP-0029A: matched-control study of quiet high-effort / low-impact episodes."""
from pathlib import Path
import json, duckdb, numpy as np, pandas as pd
BOOK=Path("input/q3_joined.parquet"); AGG=Path("input/minute_price_source_aggregates.parquet")
OUT=Path("research-output/exp0029a-quiet-position-building")
H=(5,15,30,60,180); MF=["rv60","spread_bps","depth10","prev5ret","prev5range"]
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 con=duckdb.connect(); con.execute("SET memory_limit='6GB'"); con.execute("SET threads=2")
 b=con.execute(f"""SELECT CAST(FLOOR(sec/60.0) AS BIGINT)*60 minute_sec,COUNT(*) book_n,MIN(sec) first_sec,MAX(sec) last_sec,FIRST(mid ORDER BY sec) open_mid,MAX(mid) high_mid,MIN(mid) low_mid,LAST(mid ORDER BY sec) close_mid,AVG(spread_bps) spread_bps,AVG(bid_depth_10) bid10,AVG(ask_depth_10) ask10 FROM read_parquet('{BOOK}') GROUP BY 1 ORDER BY 1""").fetchdf()
 f=con.execute(f"""SELECT CAST(FLOOR(minute_ms/60000.0) AS BIGINT)*60 minute_sec,source,SUM(buy_qty_native) buy,SUM(sell_qty_native) sell,SUM(qty_native) qty FROM read_parquet('{AGG}') WHERE source IN ('0','1') GROUP BY 1,2""").fetchdf(); con.close()
 f["source"]=f.source.astype(str); w=f.pivot(index="minute_sec",columns="source",values=["buy","sell","qty"]); w.columns=[m+("_normal" if s=="0" else "_rpi") for m,s in w.columns]
 d=b.merge(w.reset_index(),on="minute_sec",how="left",validate="one_to_one")
 for c in ["buy_normal","sell_normal","qty_normal","buy_rpi","sell_rpi","qty_rpi"]: d[c]=d[c].fillna(0)
 d=d.sort_values("minute_sec").reset_index(drop=True); d["dt"]=pd.to_datetime(d.minute_sec+60,unit="s",utc=True)
 d["valid"]=(d.book_n>=50)&((d.last_sec-d.first_sec)>=49)
 d["sell5"]=d.sell_normal.rolling(5,min_periods=5).sum(); d["buy5"]=d.buy_normal.rolling(5,min_periods=5).sum()
 ret=(d.close_mid/d.open_mid.shift(4)-1)*10000
 d["sellimpact"]=(-ret).clip(lower=0)/d.sell5.replace(0,np.nan)*1000
 d["buyimpact"]=ret.clip(lower=0)/d.buy5.replace(0,np.nan)*1000
 d["depth10"]=(d.bid10+d.ask10)/2
 d["range5"]=(d.high_mid.rolling(5).max()/d.low_mid.rolling(5).min()-1)*10000
 d["prev5ret"]=d.close_mid.pct_change(5)*10000; d["prev5range"]=d.range5.shift(5)
 d["rv60"]=d.close_mid.pct_change().rolling(60,min_periods=50).std()*10000*np.sqrt(60)
 d["bidchg"]=(d.bid10.rolling(5).mean()/d.bid10.shift(5).rolling(5).mean()-1)*100
 d["askchg"]=(d.ask10.rolling(5).mean()/d.ask10.shift(5).rolling(5).mean()-1)*100
 ix=d.set_index("dt")
 for col,q,quant in [("sell5","sq90",.9),("buy5","bq90",.9),("sellimpact","siq25",.25),("buyimpact","biq25",.25)]:
  d[q]=ix[col].rolling("6h",closed="left",min_periods=180).quantile(quant).to_numpy()
 cont=(d.minute_sec-d.minute_sec.shift(4)==240)&(d.valid.rolling(5,min_periods=5).sum()==5)
 d["long_event"]=cont&d.valid&d.sell5.ge(d.sq90)&d.sellimpact.le(d.siq25)&d.bidchg.ge(0)
 d["short_event"]=cont&d.valid&d.buy5.ge(d.bq90)&d.buyimpact.le(d.biq25)&d.askchg.ge(0)
 ev=[]
 for flag,di,eff,imp in [("long_event","long","sell5","sellimpact"),("short_event","short","buy5","buyimpact")]:
  last=-10**18
  for i in np.flatnonzero(d[flag].fillna(False).to_numpy()):
   t=int(d.minute_sec.iloc[i])
   if t-last<300: continue
   r=d.iloc[i]; ev.append(dict(event_id=f"{di}_{t}",i=int(i),minute_sec=t,direction=di,effort=float(r[eff]),impact=float(r[imp]),split="dev_oct01_20" if r["dt"]<pd.Timestamp("2026-10-21",tz="UTC") else "later_previously_inspected_oct21_31")); last=t
 ev=pd.DataFrame(ev); blocked=set()
 for t in ev.minute_sec.astype(int) if len(ev) else []: blocked.update(range(t-240,t+241,60))
 d["event_free"]=~d.minute_sec.isin(blocked)
 matches=[]
 for e in ev.itertuples():
  r=d.loc[e.i]; date=r["dt"].date(); bucket=r["dt"].hour*2+r["dt"].minute//30
  c=d[(d.dt.dt.date==date)&((d.dt.dt.hour*2+d.dt.dt.minute//30)==bucket)&d.event_free&d.valid].copy()
  c=c.dropna(subset=MF)
  if len(c)<3: continue
  # Force homogeneous numeric arrays; mixed Arrow/pandas dtypes can produce object arrays.
  for col in MF:
   c[col]=pd.to_numeric(c[col],errors="coerce")
  rv=pd.to_numeric(r[MF],errors="coerce").astype("float64")
  c=c.dropna(subset=MF)
  if rv.isna().any() or len(c)<3: continue
  x=c[MF].to_numpy(dtype="float64",na_value=np.nan)
  center=c[MF].quantile(.75)-c[MF].quantile(.25)
  fallback=c[MF].std()
  scale=center.where(center.ne(0)&center.notna(),fallback).replace(0,np.nan).fillna(1).to_numpy(dtype="float64")
  delta=(x-rv.to_numpy(dtype="float64"))/scale
  dist=pd.Series(np.sqrt(np.mean(np.square(delta),axis=1)),index=c.index)
  for rank,j in enumerate(dist.nsmallest(3).index,1):
   matches.append(dict(event_id=e.event_id,event_minute_sec=e.minute_sec,direction=e.direction,control_minute_sec=int(d.minute_sec[j]),rank=rank,distance=float(dist[j]),split=e.split))
 ma=pd.DataFrame(matches); lookup={int(x):i for i,x in enumerate(d.minute_sec)}
 def calc(i,di,h):
  end=i+h
  if end>=len(d): return None
  p=d.iloc[i+1:end+1]
  if len(p)!=h or not (np.diff(p.minute_sec.to_numpy())==60).all(): return None
  s=1 if di=="long" else -1; ent=float(d.close_mid.iloc[i]); ex=float(d.close_mid.iloc[end])
  gross=s*np.log(ex/ent)*10000; cost=(float(d.spread_bps.iloc[i])+float(d.spread_bps.iloc[end]))/2+2
  return gross-cost
 oo=[]
 for e in ev.itertuples():
  for h in H:
   v=calc(e.i,e.direction,h)
   if v is not None: oo.append(dict(event_id=e.event_id,direction=e.direction,split=e.split,horizon_min=h,event_net_bps=v))
 co=[]
 for m in ma.itertuples():
  i=lookup.get(int(m.control_minute_sec))
  if i is None: continue
  for h in H:
   v=calc(i,m.direction,h)
   if v is not None: co.append(dict(event_id=m.event_id,direction=m.direction,split=m.split,horizon_min=h,rank=m.rank,control_net_bps=v))
 o=pd.DataFrame(oo); c=pd.DataFrame(co)
 cm=c.groupby(["event_id","horizon_min"]).control_net_bps.mean().rename("control_mean_bps").reset_index() if len(c) else pd.DataFrame(columns=["event_id","horizon_min","control_mean_bps"])
 pair=o.merge(cm,on=["event_id","horizon_min"],how="left"); pair["event_minus_control_bps"]=pair.event_net_bps-pair.control_mean_bps
 if len(pair):
  pair["date"]=pd.to_datetime(pair.event_id.str.split("_").str[-1].astype("int64"),unit="s",utc=True).dt.date.astype(str)
  s=pair.groupby(["direction","split","horizon_min"]).agg(events=("event_id","nunique"),dates=("date","nunique"),event_mean=("event_net_bps","mean"),event_median=("event_net_bps","median"),control_mean=("control_mean_bps","mean"),mean_difference=("event_minus_control_bps","mean"),median_difference=("event_minus_control_bps","median"),p10_difference=("event_minus_control_bps",lambda x:x.quantile(.1))).reset_index()
 else: s=pd.DataFrame()
 ev.to_csv(OUT/"events.csv",index=False); ma.to_csv(OUT/"matched_controls.csv",index=False); o.to_csv(OUT/"event_outcomes.csv",index=False); c.to_csv(OUT/"control_outcomes.csv",index=False); pair.to_csv(OUT/"paired_outcomes.csv",index=False); s.to_csv(OUT/"summary.csv",index=False)
 meta={"study":"EXP-0029A matched-control quiet high-effort / low-impact episodes","long_event":"Trailing 6h q90 normal-source sell effort over five completed minutes, trailing 6h q25 downside price progress per 1000 native units, non-decreasing bid depth.","short_event":"Mirrored normal-source buy effort, low upside progress, non-decreasing ask depth.","matching":"Up to 3 controls same UTC date and 30m time bucket; match realised volatility, spread, average top10 depth, previous 5m return and range. Exclude controls within 4 minutes of events.","outcomes":"5/15/30/60/180m midpoint returns from next completed minute; spread crossing plus 2bps stress only, not fill simulation.","limitations":["Observable footprint is not proof of institutional accumulation or identity.","OI and positioning are hourly/daily; not used for minute-level claims.","Native contract units retained; RPI separate.","Matched observational controls cannot remove unobserved confounding.","Oct21-31 previously inspected, not holdout; new dates required."]}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps({"minutes":len(d),"events":len(ev),"matches":len(ma),"event_outcomes":len(o),"control_outcomes":len(c),"summary":s.to_dict("records")},default=str),flush=True)
if __name__=="__main__": main()
