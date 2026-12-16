from __future__ import annotations
import json, time
from datetime import date, datetime, time as dt_time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import requests

BASE="https://www.okx.com/api/v5/public/market-data-history"
FAMILY="BTC-USDT"
MODULES={
  1:("trades","monthly","Asia/Shanghai"),
  2:("candles_1m","monthly","Asia/Shanghai"),
  3:("funding","monthly","Asia/Shanghai"),
  4:("orderbook_400","daily","UTC"),
  5:("orderbook_5000","daily","UTC"),
  6:("orderbook_50","daily","UTC"),
  11:("borrowing_rate","daily","Asia/Shanghai"),
}
S=requests.Session()
S.headers["User-Agent"]="btc-okx-market-archive-audit/1.0"
START=date(2026,11,1); END=date(2026,12,15)

def chunks(start,end,agg):
    cur=start
    while cur<=end:
        if agg=="daily": stop=min(end,cur+timedelta(days=9))
        else:
            mi=cur.year*12+cur.month-1+9
            last=date(mi//12,mi%12+1,1)
            nxt=date(last.year+(last.month==12),1 if last.month==12 else last.month+1,1)
            stop=min(end,nxt-timedelta(days=1))
        yield cur,stop
        cur=stop+timedelta(days=1)

def bounds(a,b,tzname):
    tz=timezone.utc if tzname=="UTC" else ZoneInfo(tzname)
    lo=datetime.combine(a,dt_time.min,tzinfo=tz)
    hi=datetime.combine(b,dt_time.max,tzinfo=tz)
    return str(int(lo.timestamp()*1000)),str(int(hi.timestamp()*1000))

def find_records(node,out):
    if isinstance(node,dict):
        keys=("fileHref","fileUrl","downloadUrl","download_url","file_url","href","url")
        if any(node.get(k) for k in keys): out.append(node)
        for v in node.values(): find_records(v,out)
    elif isinstance(node,list):
        for v in node: find_records(v,out)
    elif isinstance(node,str) and node.strip().startswith(("{","[")):
        try: find_records(json.loads(node),out)
        except Exception: pass

def main():
    out={"instrument":"BTC-USDT-SWAP","requested_utc":{"start":"2026-11-01","end":"2026-12-15"},"source":"OKX public market-data-history archive listing","modules":[],"errors":[]}
    for module,(label,agg,tzname) in MODULES.items():
        for a,b in chunks(START,END,agg):
            begin,end=bounds(a,b,tzname)
            params={"module":str(module),"instType":"SPOT" if module==11 else "SWAP","dateAggrType":agg,"begin":begin,"end":end}
            if module==11: params["instIdList"]="ANY"
            else: params["instFamilyList"]=FAMILY
            try:
                r=S.get(BASE,params=params,timeout=(20,90)); r.raise_for_status()
                p=r.json()
                if p.get("code")!="0": raise RuntimeError(f"OKX {p.get('code')}: {p.get('msg')}")
                rec=[]; find_records(p.get("data",[]),rec)
                seen=set(); files=[]
                for x in rec:
                    url=next((x.get(k) for k in ("fileHref","fileUrl","downloadUrl","download_url","file_url","href","url") if x.get(k)),None)
                    name=x.get("fileName") or x.get("filename") or x.get("name")
                    key=(str(name),str(x.get("dateTs") or x.get("dataTs") or ""))
                    if url and key not in seen:
                        seen.add(key)
                        date_raw=x.get("date") or x.get("dateTs") or x.get("dataTs") or ""
                        files.append({"name":str(name) if name else None,"date_raw":str(date_raw),"date_utc":datetime.fromtimestamp(int(date_raw)/1000,timezone.utc).isoformat() if str(date_raw).isdigit() else None,"size":x.get("fileSize") or x.get("size"),"download_url":url})
                out["modules"].append({"module":module,"dataset":label,"aggregation":agg,"requested_chunk":[str(a),str(b)],"listed_archive_count":len(files),"archives":files})
                print(f"MODULE={module} {label} {a}..{b}: {len(files)} archive(s)",flush=True)
            except Exception as e:
                out["errors"].append({"module":module,"dataset":label,"chunk":[str(a),str(b)],"error":str(e)})
                print(f"ERROR module={module} {a}..{b}: {e}",flush=True)
            time.sleep(.55)
    path=Path("work/archive-audit-nov01-dec15-2026.json")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(out,indent=2),encoding="utf-8")
    print(f"AUDIT_FILE={path} errors={len(out['errors'])}",flush=True)
    if out["errors"]: raise SystemExit(1)
if __name__=="__main__": main()
