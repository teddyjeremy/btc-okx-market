#!/usr/bin/env python3
"""EXP-0056 Stage 4A: audit full 60-minute quote-path coverage for frozen wall episodes.

This is a source-eligibility audit only. It deliberately does not calculate
rejection/traversal outcomes or change the preregistered event definition.
"""
from __future__ import annotations
import csv, gzip, json, os, shutil, tempfile
from pathlib import Path
import duckdb
import pandas as pd
from huggingface_hub import hf_hub_download

REPO = "ndeda/btc-okx-market-data"
EVENTS = Path("research-output/exp0056-wall-events/wall_episodes.csv")
OUT = Path("research-output/exp0056-stage4-coverage")
LEVELS = 50
WINDOW = 3600
PRIMARY = {"bid:0_1", "ask:0_1", "bid:1_2", "ask:1_2"}
FIRST_SEC = 1790812800
LAST_SEC = FIRST_SEC + 31 * 86400 - 1

def choose_nonoverlap(events):
    rows = events[events.side_band.isin(PRIMARY)].copy()
    rows = rows.sort_values(["episode_start_sec", "side_band", "max_px"])
    keep, last_end = [], -1
    for r in rows.itertuples(index=False):
        start = int(r.episode_start_sec)
        if start >= last_end:
            keep.append({"event_id": len(keep), "side_band": r.side_band,
                         "max_px": float(r.max_px), "start_sec": start,
                         "end_sec": start + WINDOW, "date_start_utc": r.date_start_utc})
            last_end = start + WINDOW + 1
    return pd.DataFrame(keep)

def main():
    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("Missing HF_TOKEN")
    if not EVENTS.exists():
        raise FileNotFoundError(f"Stage 3 event catalogue missing: {EVENTS}")
    OUT.mkdir(parents=True, exist_ok=True)
    episodes = pd.read_csv(EVENTS)
    selected = choose_nonoverlap(episodes)
    if selected.empty:
        raise RuntimeError("No primary-band episodes available")
    selected.to_csv(OUT / "selected_nonoverlap_events.csv", index=False)

    db = duckdb.connect()
    db.execute("SET memory_limit='5GB'")
    db.execute("SET threads=2")
    observed = []
    for day in range(1, 32):
        date = f"2026-10-{day:02d}"
        day_start = FIRST_SEC + (day - 1) * 86400
        day_end = day_start + 86399
        # Include events whose forward window intersects this UTC day.
        relevant = selected[(selected.start_sec <= day_end) &
                            (selected.end_sec >= day_start)]
        if relevant.empty:
            continue
        rel = f"raw/okx/orderbook_50/2026/10/BTC-USDT-SWAP.OK-{date}.csv.gz"
        cache = Path(tempfile.mkdtemp(prefix="exp0056-stage4-coverage-"))
        try:
            path = hf_hub_download(repo_id=REPO, repo_type="dataset", filename=rel,
                                   cache_dir=str(cache), token=token)
            with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
                header = next(csv.reader(f))
            required = {"exchTimeMs", "bid_1_px", "ask_1_px"}
            missing = sorted(required - set(header))
            if missing:
                raise RuntimeError(f"{date}: missing columns {missing}")
            cols = {c: ("BIGINT" if c in ("timeMs", "exchTimeMs") else
                        "DOUBLE" if c.endswith(("_px", "_qty")) else
                        "BIGINT" if c.endswith("_ordCnt") else "VARCHAR") for c in header}
            col_sql = "{" + ", ".join("'" + k + "': '" + v + "'" for k, v in cols.items()) + "}"
            csv_path = str(path).replace("'", "''")
            db.register("event_windows", relevant[["event_id", "start_sec", "end_sec"]])
            q = f"""
              WITH raw AS (
                SELECT CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT) sec,
                       exchTimeMs, (bid_1_px+ask_1_px)/2.0 mid,
                       (ask_1_px-bid_1_px)/NULLIF((bid_1_px+ask_1_px)/2.0,0)*10000.0 spread_bps
                FROM read_csv('{csv_path}', header=true, auto_detect=false,
                     columns={col_sql}, delim=',', quote='"', escape='"', nullstr='')
                WHERE CAST(FLOOR(exchTimeMs/1000.0) AS BIGINT)
                      BETWEEN {day_start} AND {day_end}
                  AND bid_1_px>0 AND ask_1_px>bid_1_px
              ), latest AS (
                SELECT sec, mid, spread_bps
                FROM raw
                QUALIFY row_number() OVER (PARTITION BY sec ORDER BY exchTimeMs DESC)=1
              ), joined AS (
                SELECT e.event_id, q.sec
                FROM event_windows e JOIN latest q
                  ON q.sec BETWEEN greatest(e.start_sec,{day_start})
                               AND least(e.end_sec,{day_end})
              ), gaps AS (
                SELECT event_id, sec,
                       sec-lag(sec) OVER (PARTITION BY event_id ORDER BY sec) gap_s
                FROM joined
              )
              SELECT event_id, count(*) n_valid_seconds, min(sec) first_valid_sec,
                     max(sec) last_valid_sec, coalesce(max(gap_s),0) max_gap_seconds,
                     sum(CASE WHEN gap_s>2 THEN 1 ELSE 0 END) gaps_over_2s
              FROM gaps GROUP BY event_id
            """
            rows = db.execute(q).fetchall()
            for event_id, n, first, last, max_gap, gaps2 in rows:
                observed.append({"event_id": int(event_id), "date_archive": date,
                                 "valid_seconds": int(n), "first_valid_sec": int(first),
                                 "last_valid_sec": int(last), "max_gap_seconds": int(max_gap),
                                 "gaps_over_2s": int(gaps2)})
            print(f"EXP0056_STAGE4_COVERAGE_DAY_DONE {date} events={len(relevant)}", flush=True)
            db.unregister("event_windows")
        finally:
            shutil.rmtree(cache, ignore_errors=True)
    parts = pd.DataFrame(observed)
    if parts.empty:
        raise RuntimeError("No valid quote observations intersect selected event windows")
    per_event = []
    for e in selected.itertuples(index=False):
        x = parts[parts.event_id == e.event_id]
        if x.empty:
            per_event.append({"event_id": e.event_id, "side_band": e.side_band,
                              "start_sec": e.start_sec, "valid_seconds": 0,
                              "first_valid_sec": None, "last_valid_sec": None,
                              "max_gap_seconds": None, "complete_window": False})
            continue
        n = int(x.valid_seconds.sum())
        first, last = int(x.first_valid_sec.min()), int(x.last_valid_sec.max())
        max_gap = int(x.max_gap_seconds.max())
        # Check the gap across UTC archive boundaries as well as within each file.
        ordered = x.sort_values("first_valid_sec")
        boundaries = ordered.first_valid_sec.to_numpy()[1:] - ordered.last_valid_sec.to_numpy()[:-1]
        if len(boundaries):
            max_gap = max(max_gap, int(boundaries.max()))
        # Both endpoints and no >2s gap are required; report actual observed seconds.
        complete = first == int(e.start_sec) and last == int(e.end_sec) and max_gap <= 2
        per_event.append({"event_id": int(e.event_id), "side_band": e.side_band,
                          "start_sec": int(e.start_sec), "valid_seconds": n,
                          "first_valid_sec": first, "last_valid_sec": last,
                          "max_gap_seconds": max_gap, "complete_window": complete})
    result = pd.DataFrame(per_event)
    result.to_csv(OUT / "event_window_coverage.csv", index=False)
    summary = {
      "experiment": "EXP-0056 Stage 4A quote-window coverage audit",
      "events_in_stage3_primary_catalogue": int(len(episodes[episodes.side_band.isin(PRIMARY)])),
      "selected_nonoverlap_events": int(len(selected)),
      "selected_active_dates": int(selected.date_start_utc.nunique()),
      "complete_60m_quote_windows": int(result.complete_window.sum()),
      "incomplete_60m_quote_windows": int((~result.complete_window).sum()),
      "coverage_rate_pct": round(100*float(result.complete_window.mean()), 3),
      "selection": "chronological greedy; start >= prior selected start + 3601 seconds",
      "window": "event start through event start + 3600 seconds inclusive",
      "valid_quote": "bid_1_px>0 and ask_1_px>bid_1_px; latest exchTimeMs row per UTC second",
      "eligibility": "both endpoints observed and no gap greater than 2 seconds; no interpolation",
      "outcomes_inspected": False,
      "limitations": ["This is source eligibility only, not a rejection/traversal result.",
        "It does not establish level cancellation, execution, ownership or intent.",
        "The final eight hours of October have known incomplete source coverage."]
    }
    (OUT / "metadata.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2), flush=True)
    if len(selected) != 689:
        raise RuntimeError(f"Selected event count changed from frozen audit: {len(selected)} != 689")

if __name__ == "__main__":
    main()
