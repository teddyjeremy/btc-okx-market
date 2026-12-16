#!/usr/bin/env python3
"""EXP-0033B: structural/profile events against levels frozen before each 5m bar."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

PANEL=Path("input/btc_5m_full_market_time_panel.parquet")
PROFILES=Path("input/volume_profile_features.csv")
OUT=Path("research-output/exp0033b-frozen-reference-events")
REFS=["prev_day_high","prev_day_low","confirmed_pivot_high","confirmed_pivot_low",
 "vp_1h_normal_poc_price","vp_1h_normal_vah_price","vp_1h_normal_val_price",
 "vp_4h_normal_poc_price","vp_4h_normal_vah_price","vp_4h_normal_val_price",
 "vp_24h_normal_poc_price","vp_24h_normal_vah_price","vp_24h_normal_val_price"]

def segments(ts):
 return (ts.diff().fillna(300000)!=300000).cumsum()

def pivots(high,low,left=3,right=3):
 h=np.asarray(high,float);l=np.asarray(low,float)
 ph=np.full(len(h),np.nan);pl=np.full(len(l),np.nan)
 for i in range(left+right,len(h)):
  j=i-right;hw=h[j-left:j+right+1];lw=l[j-left:j+right+1]
  if np.isfinite(h[j]) and h[j]==np.nanmax(hw) and np.sum(hw==h[j])==1:ph[i]=h[j]
  if np.isfinite(l[j]) and l[j]==np.nanmin(lw) and np.sum(lw==l[j])==1:pl[i]=l[j]
 return pd.Series(ph).ffill().to_numpy(),pd.Series(pl).ffill().to_numpy()

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 x=pd.read_parquet(PANEL).sort_values("close_ms").reset_index(drop=True)
 if PROFILES.exists():
  p=pd.read_csv(PROFILES)
  x=x.merge(p,on="close_ms",how="left",validate="one_to_one",suffixes=("","_profile"))
 x["close_ms"]=pd.to_numeric(x.close_ms,errors="raise").astype("int64")
 x["segment"]=segments(x.close_ms)
 x["utc"]=pd.to_datetime(x.close_ms,unit="ms",utc=True)
 x["utc_date"]=pd.to_datetime(x.close_ms-300000,unit="ms",utc=True).dt.strftime("%Y-%m-%d")
 for _,idx in x.groupby("segment",sort=False).groups.items():
  g=x.loc[idx];ph,pl=pivots(g.high,g.low)
  x.loc[idx,"confirmed_pivot_high"]=ph;x.loc[idx,"confirmed_pivot_low"]=pl
 daily=x.groupby("utc_date").agg(day_high=("high","max"),day_low=("low","min"),n=("close_ms","size"))
 daily["prev_day_high"]=daily.day_high.shift(1).where(daily.n.shift(1)==288)
 daily["prev_day_low"]=daily.day_low.shift(1).where(daily.n.shift(1)==288)
 x=x.join(daily[["prev_day_high","prev_day_low"]],on="utc_date",rsuffix="_day")
 spread=pd.to_numeric(x.spread_bps,errors="coerce").fillna(0)
 tr=pd.concat([x.high-x.low,(x.high-x.close.shift()).abs(),(x.low-x.close.shift()).abs()],axis=1).max(axis=1)
 atr=tr.groupby(x.segment).transform(lambda s:s.rolling(14,min_periods=14).mean())
 tol=np.maximum(atr*.10,x.close.astype(float)*spread/20000)
 rows=[]
 distance_rows=[]
 for ref in REFS:
  if ref not in x: continue
  level_now=pd.to_numeric(x[ref],errors="coerce")
  level_prev=level_now.groupby(x.segment).shift(1)
  prev_close=x.close.groupby(x.segment).shift(1)
  for i in range(1,len(x)):
   if x.segment.iloc[i]!=x.segment.iloc[i-1]:continue
   level=level_prev.iloc[i]
   if not np.isfinite(level) or level<=0:continue
   pc=float(prev_close.iloc[i])
   distance_rows.append({"close_ms":int(x.close_ms.iloc[i]),"reference":ref,"pre_distance_bps":(pc/level-1)*10000})
   hi=float(x.high.iloc[i]);lo=float(x.low.iloc[i]);cl=float(x.close.iloc[i])
   t=float(tol.iloc[i-1]) if np.isfinite(tol.iloc[i-1]) else 0.
   flags={"touch":lo<=level+t and hi>=level-t,
    "cross_up":pc<=level and cl>level+t,
    "cross_down":pc>=level and cl<level-t,
    "failed_up":hi>level+t and cl<=level,
    "failed_down":lo<level-t and cl>=level}
   ref_type=("profile_vah" if "_vah_" in ref else "profile_val" if "_val_" in ref else
    "profile_poc" if "_poc_" in ref else "previous_day_extreme" if ref.startswith("prev_day") else "confirmed_swing")
   for event,direction in (("touch","long" if cl>=level else "short"),("cross_up","long"),("cross_down","short"),("failed_up","short"),("failed_down","long")):
    if not flags[event]:continue
    if ref_type=="profile_poc" and event!="touch":continue
    now=level_now.iloc[i]
    drift=((now/level)-1)*10000 if np.isfinite(now) and now>0 else np.nan
    rows.append({"close_ms":int(x.close_ms.iloc[i]),"reference":ref,"event":event,"direction":direction,
     "level":float(level),"level_current_close":float(now) if np.isfinite(now) else np.nan,
     "level_drift_bps":float(drift) if np.isfinite(drift) else np.nan,
     "distance_bps":(cl/level-1)*10000,"pre_distance_bps":(pc/level-1)*10000,
     "prior_touches_12":np.nan,"reference_type":ref_type})
 pd.DataFrame(distance_rows).to_csv(OUT/"reference_control_distances.csv",index=False)
 ev=pd.DataFrame(rows)
 if ev.empty:raise RuntimeError("No frozen reference events generated")
 # Same timestamp collision policy as primary EXP-0033, now applied to fixed levels.
 ev["family"]=np.select([ev.event.isin(["failed_up","failed_down"]),ev.event.isin(["cross_up","cross_down"])],
  ["failed_breakout","breakout_cross"],default="reference_touch")
 ev["priority"]=ev.family.map({"failed_breakout":0,"breakout_cross":1,"reference_touch":2})
 ev=ev.sort_values(["close_ms","priority","distance_bps"],key=lambda s:s.abs() if s.name=="distance_bps" else s)
 ev=ev.drop_duplicates("close_ms",keep="first").sort_values("close_ms")
 ev.to_csv(OUT/"reference_events.csv",index=False)
 meta={"panel_rows":len(x),"event_rows_before_timestamp_dedup":len(rows),"unique_event_timestamps":int(ev.close_ms.nunique()),"control_distance_rows":len(distance_rows),
  "frozen_level_rule":"Every event uses the reference value from the preceding completed 5m bar, fixed before the event bar begins. Current-bar profile value is retained only as a drift diagnostic.",
  "references": [r for r in REFS if r in x],
  "event_counts":ev.groupby(["reference","event","direction"]).size().reset_index(name="n").to_dict("records"),
  "limitations":["A candle-level event is confirmed only at bar close; no intrabar sequencing is inferred.",
   "Previous-day levels require a complete prior UTC day.",
   "Profile reference drift is recorded; rapidly moving levels need separate sensitivity checks.",
   "No participant identity or direct stop/liquidation feed."]}
 (OUT/"metadata.json").write_text(json.dumps(meta,indent=2,default=str))
 print(json.dumps(meta,indent=2,default=str),flush=True)

if __name__=="__main__":main()
