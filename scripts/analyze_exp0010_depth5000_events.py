#!/usr/bin/env python3
"""Reconstruct 5000-level L2 books around frozen Candidate A events.

The archive contains periodic full snapshots plus incremental updates. This
script replays every record in the daily archive in timestamp order and emits
book features only at predeclared event offsets. It never treats an update
message as a complete book.
"""
from __future__ import annotations
import argparse, json, tarfile
from pathlib import Path
import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
LEVELS = [1, 5, 10, 20, 25, 50, 100, 200, 400, 1000, 2000, 5000]
BANDS_BPS = [1, 2, 5, 10, 25, 50, 100]
ORDER_SIZES = [1, 5, 10, 25, 50, 100, 250, 500, 1000]
OFFSETS = [-60, -10, -1, 1, 5, 30, 60, 300]

def apply_levels(book: dict[float, float], levels: list) -> None:
    for item in levels:
        if len(item) < 2:
            continue
        price, size = float(item[0]), float(item[1])
        if size <= 0:
            book.pop(price, None)
        else:
            book[price] = size

def make_features(event_id: int, entry_ms: int, target_ms: int,
                  state_ms: int, action: str, asks_dict: dict, bids_dict: dict):
    asks = sorted(asks_dict.items())[:5000]
    bids = sorted(bids_dict.items(), reverse=True)[:5000]
    if not asks or not bids:
        return None
    mid = (asks[0][0] + bids[0][0]) / 2.0
    row = {
        "event_id": event_id, "entry_ms": entry_ms, "target_ms": target_ms,
        "state_ms": state_ms, "state_age_seconds": (target_ms-state_ms)/1000,
        "target_offset_seconds": int((target_ms-entry_ms)/1000),
        "action_at_state": action, "mid": mid,
        "spread_bps": (asks[0][0]-bids[0][0])/mid*10000,
        "ask_levels_available": len(asks), "bid_levels_available": len(bids),
    }
    for side, levels in (("ask", asks), ("bid", bids)):
        for n in LEVELS:
            row[f"{side}_depth_levels_{n}"] = sum(q for _, q in levels[:n])
        for band in BANDS_BPS:
            if side == "ask":
                depth = sum(q for p,q in levels if (p/mid-1)*10000 <= band)
            else:
                depth = sum(q for p,q in levels if (1-p/mid)*10000 <= band)
            row[f"{side}_depth_bps_{band}"] = depth
        for size in ORDER_SIZES:
            remaining, notional, filled = float(size), 0.0, 0.0
            for price, qty in levels:
                take = min(remaining, qty)
                notional += take * price
                filled += take
                remaining -= take
                if remaining <= 1e-12:
                    break
            if remaining <= 1e-12 and filled > 0:
                avg = notional / filled
                impact = ((avg/mid)-1)*10000 if side == "ask" else ((mid/avg)-1)*10000
            else:
                impact = np.nan
            row[f"{side}_sweep_{size}_native_units_impact_bps"] = impact
    for n in LEVELS:
        ask = row[f"ask_depth_levels_{n}"]
        bid = row[f"bid_depth_levels_{n}"]
        row[f"imbalance_levels_{n}"] = (bid-ask)/(bid+ask) if bid+ask else np.nan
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
    events=events[events.entry_utc.dt.strftime("%Y-%m-%d")==args.date].copy().reset_index(drop=True)
    if events.empty:
        raise ValueError(f"No frozen Candidate A events on {args.date}")
    targets=[]
    for i,row in events.iterrows():
        entry_ms=int(row.entry_sec)*1000
        for offset in OFFSETS:
            targets.append((entry_ms+offset*1000,i,entry_ms,offset))
    targets.sort(key=lambda x:x[0])
    target_i=0
    rows=[]
    asks_dict: dict[float,float]={}
    bids_dict: dict[float,float]={}
    state_ms=None
    state_action="none"
    total=0
    action_counts={}
    snapshots=updates=0
    out_of_order=0
    previous_ts=None
    initial_snapshot_levels=None
    rel=f"raw/okx/orderbook_5000/2026/10/BTC-USDT-SWAP-L2orderbook-5000lv-{args.date}.tar.gz"
    local=hf_hub_download(repo_id=REPO,repo_type="dataset",filename=rel,token=None)

    def emit(target):
        target_ms,event_id,entry_ms,offset=target
        if state_ms is None:
            return
        feat=make_features(event_id,entry_ms,target_ms,state_ms,state_action,asks_dict,bids_dict)
        if feat is not None:
            rows.append(feat)

    with tarfile.open(local,mode="r|gz") as archive:
        for member in archive:
            if not member.isfile() or not member.name.endswith(".data"):
                continue
            stream=archive.extractfile(member)
            if stream is None:
                continue
            for raw_line in stream:
                if not raw_line.strip():
                    continue
                obj=json.loads(raw_line)
                ts=int(obj["ts"])
                action=str(obj.get("action","missing"))
                total+=1
                action_counts[action]=action_counts.get(action,0)+1
                if previous_ts is not None and ts<previous_ts:
                    out_of_order+=1
                # Any target strictly before this update uses the state from the previous record.
                while target_i<len(targets) and targets[target_i][0]<ts:
                    emit(targets[target_i])
                    target_i+=1
                if action=="snapshot":
                    asks_dict={}
                    bids_dict={}
                    apply_levels(asks_dict,obj.get("asks",[]))
                    apply_levels(bids_dict,obj.get("bids",[]))
                    snapshots+=1
                    if initial_snapshot_levels is None:
                        initial_snapshot_levels={"asks":len(asks_dict),"bids":len(bids_dict)}
                elif action=="update":
                    apply_levels(asks_dict,obj.get("asks",[]))
                    apply_levels(bids_dict,obj.get("bids",[]))
                    updates+=1
                else:
                    raise ValueError(f"Unexpected L2 action {action!r} at {ts}")
                state_ms=ts
                state_action=action
                while target_i<len(targets) and targets[target_i][0]<=ts:
                    emit(targets[target_i])
                    target_i+=1
                previous_ts=ts
    while target_i<len(targets):
        emit(targets[target_i])
        target_i+=1

    out=Path(args.output)
    out.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame(rows)
    frame.to_csv(out/f"depth5000_reconstructed_events_{args.date}.csv",index=False)
    meta={
      "date":args.date,"archive":rel,"archive_compressed_bytes":Path(local).stat().st_size,
      "candidate_events":len(events),"event_entry_utc":events.entry_utc.astype(str).tolist(),
      "records_replayed":total,"action_counts":action_counts,"full_snapshots":snapshots,
      "incremental_updates":updates,"initial_snapshot_level_counts":initial_snapshot_levels,
      "out_of_order_timestamps":out_of_order,"event_target_rows_requested":len(targets),
      "event_state_rows_written":len(frame),
      "features":"Reconstructed book depth by level count and distance band, imbalance, and static-book sweep impact for 1-1000 native quantity units.",
      "unit_warning":"Book size remains in native exchange units; do not label as BTC or USD until contract-size conversion is validated.",
      "limitations":["This is a targeted one-day parser pilot, not a full October event study.",
        "Every snapshot and update record is replayed in archive order; timestamps are checked for out-of-order records.",
        "Event context uses the reconstructed state at or before each target; -1s and earlier are pre-entry, positive offsets are post-entry diagnostics.",
        "Static-book sweep estimates omit queue priority, latency, market impact and book replenishment."]}
    (out/f"metadata_{args.date}.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2))
    if frame.empty:
        raise SystemExit("No reconstructed event snapshots were emitted")

if __name__=="__main__":
    main()
