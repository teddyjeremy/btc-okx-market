#!/usr/bin/env python3
"""Targeted 5000-level order-book parser for frozen Candidate A event windows.

Streams one daily TAR.GZ archive, counts all snapshots, but JSON-decodes only
snapshots in windows around the selected trade events. Quantities remain in
native exchange book units (contracts are not converted to BTC here).
"""
from __future__ import annotations
import argparse, csv, io, json, re, tarfile
from pathlib import Path
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
TS_RE = re.compile(rb'"ts"\s*:\s*"?([0-9]{13})"?')
ACTION_RE = re.compile(rb'"action"\s*:\s*"([^"]+)"')
LEVELS = [10, 25, 50, 100, 200, 400, 1000, 2000, 5000]
BANDS_BPS = [1, 2, 5, 10, 25, 50, 100]
ORDER_SIZES = [1, 5, 10, 25, 50, 100, 250, 500, 1000]
OFFSETS = [-60, -10, -1, 1, 5, 30, 60, 300]

def depth_features(book: dict, event_id: int, entry_ms: int, target_ms: int, offset: int):
    asks = [(float(x[0]), float(x[1])) for x in book.get("asks", [])]
    bids = [(float(x[0]), float(x[1])) for x in book.get("bids", [])]
    if not asks or not bids:
        return None
    mid = (asks[0][0] + bids[0][0]) / 2.0
    row = {"event_id": event_id, "entry_ms": entry_ms, "snapshot_ms": int(book["ts"]),
           "action": book.get("action", "missing"),
           "action": book.get("action", "missing"),
           "target_offset_seconds": offset, "snapshot_offset_seconds": (int(book["ts"])-entry_ms)/1000,
           "mid": mid, "spread_bps": (asks[0][0]-bids[0][0])/mid*10000,
           "ask_levels": len(asks), "bid_levels": len(bids)}
    for side, levels in (("ask", asks), ("bid", bids)):
        for n in LEVELS:
            row[f"{side}_depth_levels_{n}"] = sum(q for _,q in levels[:n])
        for band in BANDS_BPS:
            if side == "ask":
                q = sum(q for p,q in levels if (p/mid-1)*10000 <= band)
            else:
                q = sum(q for p,q in levels if (1-p/mid)*10000 <= band)
            row[f"{side}_depth_bps_{band}"] = q
        # Sweep estimates for a marketable order, without contract-to-BTC conversion.
        for size in ORDER_SIZES:
            remain, notional, filled = float(size), 0.0, 0.0
            for price, qty in levels:
                take = min(remain, qty)
                notional += take*price
                filled += take
                remain -= take
                if remain <= 1e-12:
                    break
            if remain <= 1e-12 and filled > 0:
                avg = notional/filled
                impact = ((avg/mid)-1)*10000 if side == "ask" else ((mid/avg)-1)*10000
                row[f"{side}_sweep_{size}_contracts_impact_bps"] = impact
            else:
                row[f"{side}_sweep_{size}_contracts_impact_bps"] = np.nan
    for n in LEVELS:
        a = row[f"ask_depth_levels_{n}"]; b = row[f"bid_depth_levels_{n}"]
        row[f"imbalance_levels_{n}"] = (b-a)/(b+a) if b+a else np.nan
    row["ask_depth_5000_over_50"] = row["ask_depth_levels_5000"]/row["ask_depth_levels_50"] if row["ask_depth_levels_50"] else np.nan
    row["bid_depth_5000_over_50"] = row["bid_depth_levels_5000"]/row["bid_depth_levels_50"] if row["bid_depth_levels_50"] else np.nan
    return row

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--events",required=True)
    ap.add_argument("--date",required=True,help="UTC date YYYY-MM-DD")
    ap.add_argument("--output",default="research-output/exp0010")
    args=ap.parse_args()
    events=pd.read_csv(args.events)
    events["entry_utc"]=pd.to_datetime(events["entry_sec"],unit="s",utc=True)
    events=events[events.entry_utc.dt.strftime("%Y-%m-%d")==args.date].copy()
    if events.empty:
        raise ValueError(f"No frozen Candidate A events on {args.date}")
    events=events.reset_index(drop=True)
    event_times=events.entry_sec.astype("int64").to_numpy()*1000
    windows=[(int(t)-120000,int(t)+300000) for t in event_times]
    rel=f"raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP-L2orderbook-5000lv-{args.date}.tar.gz"
    local=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,token=None)
    snapshots=[]; total=0; ts_seen=[]; matched_lines=0; action_counts={}; sample_actions=[]; action_counts={}; sample_actions=[]
    with tarfile.open(local,mode="r|gz") as archive:
        for member in archive:
            if not member.isfile() or not member.name.endswith(".data"):
                continue
            stream=archive.extractfile(member)
            if stream is None: continue
            for line in stream:
                if not line.strip(): continue
                m=TS_RE.search(line)
                if not m: continue
                ts=int(m.group(1)); total+=1
                am=ACTION_RE.search(line)
                action=am.group(1).decode("utf-8",errors="replace") if am else "missing"
                action_counts[action]=action_counts.get(action,0)+1
                if len(sample_actions)<20: sample_actions.append({"ts":ts,"action":action})
                am=ACTION_RE.search(line)
                action=am.group(1).decode("utf-8",errors="replace") if am else "missing"
                action_counts[action]=action_counts.get(action,0)+1
                if len(sample_actions)<20: sample_actions.append({"ts":ts,"action":action})
                if total==1: first_ts=ts
                last_ts=ts
                if len(ts_seen)<200000: ts_seen.append(ts)
                if not any(lo<=ts<=hi for lo,hi in windows):
                    continue
                matched_lines+=1
                try:
                    obj=json.loads(line)
                    obj["ts"]=ts
                    obj["action"]=action
                    snapshots.append(obj)
                except Exception:
                    continue
    rows=[]
    for i,entry_ms in enumerate(event_times):
        available=[s for s in snapshots if entry_ms-120000<=int(s["ts"])<=entry_ms+300000]
        for off in OFFSETS:
            target=entry_ms+off*1000
            prior=[s for s in available if int(s["ts"])<=target]
            if not prior: continue
            snap=max(prior,key=lambda x:int(x["ts"]))
            r=depth_features(snap,i,int(entry_ms),target,off)
            if r: rows.append(r)
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame(rows)
    frame.to_csv(out/f"depth5000_event_snapshots_{args.date}.csv",index=False)
    intervals=np.diff(np.array(ts_seen,dtype=np.int64))/1000 if len(ts_seen)>1 else np.array([])
    meta={
      "date":args.date,"archive":rel,"archive_compressed_bytes":Path(local).stat().st_size,
      "candidate_events":len(events),"event_entry_utc":events.entry_utc.astype(str).tolist(),
      "snapshot_lines_counted":total,"first_snapshot_ms":int(first_ts) if total else None,
      "last_snapshot_ms":int(last_ts) if total else None,"lines_json_decoded_in_event_windows":matched_lines,
      "decoded_snapshot_objects":len(snapshots),"event_snapshot_rows_written":len(frame),
      "action_counts_all_records":action_counts,"sample_actions":sample_actions,
      "action_counts_all_records":action_counts,"sample_actions":sample_actions,
      "snapshot_interval_sample_seconds":{"median":float(np.median(intervals)) if len(intervals) else None,
        "p95":float(np.quantile(intervals,.95)) if len(intervals) else None,
        "max":float(np.max(intervals)) if len(intervals) else None},
      "features":"Depth by level count and distance band; imbalance; sweep VWAP impact estimates for 1-1000 native book quantity units.",
      "unit_warning":"Book size remains in exchange-native units. Do not label it BTC or USD until OKX BTC-USDT-SWAP contract size conversion is validated.",
      "limitations":["This is a targeted one-day parser pilot, not a full October event study.",
        "Snapshots are sampled at available archive cadence; target offsets use the last snapshot at or before each target.",
        "The event context must use the -1 second or earlier snapshot. Positive offsets are post-entry diagnostics only.",
        "Displayed depth is not guaranteed executable liquidity; sweep impact assumes static book and no queue, latency or replenishment."]}
    (out/f"metadata_{args.date}.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2))
    if frame.empty: raise SystemExit("No event snapshots were extracted")

if __name__=="__main__":
    main()
