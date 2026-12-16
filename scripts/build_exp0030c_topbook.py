import csv,gzip,json,os,shutil,tempfile
from pathlib import Path
import duckdb,pandas as pd
from huggingface_hub import hf_hub_download
REPO="ndeda/btc-okx-market-data"; ROOT=Path("research-output/exp0030c-topbook"); ROOT.mkdir(parents=True,exist_ok=True)
D=ROOT/"days"; D.mkdir(exist_ok=True); DB=duckdb.connect(str(ROOT/"topbook.duckdb"))
DB.execute("SET memory_limit='5GB'"); DB.execute("SET threads=2")
def main():
 token=os.getenv("HF_TOKEN")
 if not token: raise RuntimeError("Missing HF_TOKEN")
 for day in range(1,32):
  rel=f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-2026-10-{day:02d}.csv.gz"; cache=Path(tempfile.mkdtemp())
  try:
   p=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,cache_dir=str(cache),token=token)
   with gzip.open(p,"rt",encoding="utf-8-sig",newline="") as f: header=next(csv.reader(f))
   cols={c:("BIGINT" if c in ("timeMs","exchTimeMs") else "DOUBLE" if c.endswith(("_px","_qty")) else "BIGINT" if c.endswith("_ordCnt") else "VARCHAR") for c in header}
   req={"exchTimeMs","bid_1_px","ask_1_px","bid_1_qty","ask_1_qty"}
   if not req.issubset(cols): raise RuntimeError(f"Missing {req-set(cols)} in {rel}")
   cs="{"+", ".join("'"+k+"': '"+v+"'" for k,v in cols.items())+"}"
   def dep(side,n): return " + ".join(f"{side}_{i}_qty" for i in range(1,n+1))
   out=str((D/f"{day:02d}.parquet").resolve()).replace("'","''")
   DB.execute(f"""COPY (WITH x AS (SELECT CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) sec,exchTimeMs,bid_1_px,ask_1_px,bid_1_qty,ask_1_qty,((bid_1_px+ask_1_px)/2) mid,((ask_1_px-bid_1_px)/NULLIF((ask_1_px+bid_1_px)/2,0)*10000) spread_bps,((ask_1_px*bid_1_qty+bid_1_px*ask_1_qty)/NULLIF(bid_1_qty+ask_1_qty,0)) microprice,({dep('bid',5)}) bid_depth_5,({dep('ask',5)}) ask_depth_5,({dep('bid',10)}) bid_depth_10,({dep('ask',10)}) ask_depth_10 FROM read_csv('{str(p).replace("'","''")}',header=true,auto_detect=false,columns={cs},delim=',',quote='"',escape='"',nullstr='')) SELECT sec,arg_max(exchTimeMs,exchTimeMs) exchTimeMs,arg_max(bid_1_px,exchTimeMs) bid_1_px,arg_max(ask_1_px,exchTimeMs) ask_1_px,arg_max(bid_1_qty,exchTimeMs) bid_1_qty,arg_max(ask_1_qty,exchTimeMs) ask_1_qty,arg_max(mid,exchTimeMs) mid,arg_max(spread_bps,exchTimeMs) spread_bps,arg_max(microprice,exchTimeMs) microprice,arg_max(bid_depth_5,exchTimeMs) bid_depth_5,arg_max(ask_depth_5,exchTimeMs) ask_depth_5,arg_max(bid_depth_10,exchTimeMs) bid_depth_10,arg_max(ask_depth_10,exchTimeMs) ask_depth_10 FROM x WHERE mid>0 AND spread_bps>=0 GROUP BY sec ORDER BY sec) TO '{out}' (FORMAT PARQUET,COMPRESSION ZSTD)""")
   print("TOPBOOK_DAY_DONE",day,flush=True)
  finally: shutil.rmtree(cache,ignore_errors=True)
 glob=str((D/"*.parquet").resolve()).replace("'","''"); final=str((ROOT/"topbook_1s.parquet").resolve()).replace("'","''")
 DB.execute(f"COPY (SELECT * FROM read_parquet('{glob}') ORDER BY sec) TO '{final}' (FORMAT PARQUET,COMPRESSION ZSTD)")
 x=DB.execute(f"SELECT COUNT(*),MIN(sec),MAX(sec),SUM(CASE WHEN bid_1_px<=0 OR ask_1_px<=bid_1_px THEN 1 ELSE 0 END) FROM read_parquet('{final}')").fetchone()
 secs=DB.execute(f"SELECT sec FROM read_parquet('{final}') ORDER BY sec").fetchdf().sec; gaps=secs.diff().dropna()
 meta={"rows":int(x[0]),"first_utc":str(pd.to_datetime(x[1],unit="s",utc=True)),"last_utc":str(pd.to_datetime(x[2],unit="s",utc=True)),"invalid_quotes":int(x[3]),"gap_seconds":{"median":float(gaps.median()),"p95":float(gaps.quantile(.95)),"max":int(gaps.max()),"gt1s":int((gaps>1).sum()),"gt2s":int((gaps>2).sum())},"source":"OKX native 50-level archive; last exchange-time snapshot each UTC second","fields":["bid_1_px","ask_1_px","bid_1_qty","ask_1_qty","mid","spread_bps","microprice","bid_depth_5","ask_depth_5","bid_depth_10","ask_depth_10"],"caveat":"Observed quote, not guaranteed queue position, fill size or market impact."}
 (ROOT/"metadata.json").write_text(json.dumps(meta,indent=2)); print(json.dumps(meta,indent=2))
if __name__=="__main__": main()
