#!/usr/bin/env python3
"""Audit the compact EXP-0040 gross L2 accounting CSV from its October artifact."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path

EXPECTED_BANDS = {1, 2, 5, 10, 25, 50}
EXPECTED_SIDES = {"bid", "ask"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="artifact/gross_add_reduce_by_day_and_band.csv")
    ap.add_argument("--out", default="research-output/exp0040-accounting")
    args = ap.parse_args()
    src = Path(args.csv)
    if not src.exists():
        raise FileNotFoundError(f"Missing EXP-0040 accounting CSV: {src}")
    with src.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    required = {"period","band_bps","side","gross_displayed_qty_added_native",
                "gross_displayed_qty_reduced_native","net_displayed_qty_change_native",
                "reduction_to_addition_ratio","seconds_with_additions","seconds_with_reductions"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"CSV schema mismatch; found columns: {list(rows[0]) if rows else []}")
    for r in rows:
        r["band_bps"] = int(r["band_bps"])
        for k in ("gross_displayed_qty_added_native","gross_displayed_qty_reduced_native","net_displayed_qty_change_native"):
            r[k] = float(r[k])
        for k in ("seconds_with_additions","seconds_with_reductions"):
            r[k] = int(r[k])
        r["reduction_to_addition_ratio"] = float(r["reduction_to_addition_ratio"]) if r["reduction_to_addition_ratio"] else None
        if r["side"] not in EXPECTED_SIDES or r["band_bps"] not in EXPECTED_BANDS:
            raise ValueError(f"Unexpected side/band: {r}")
    monthly = [r for r in rows if r["period"] == "October"]
    daily = [r for r in rows if r["period"] != "October"]
    if len(monthly) != 12 or len(daily) != 31*12:
        raise ValueError(f"Expected 12 monthly + 372 daily rows; got {len(monthly)} + {len(daily)}")
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    for name, subset in (("audited_monthly.csv", monthly), ("audited_daily.csv", daily)):
        with (out/name).open("w", newline="", encoding="utf-8") as f:
            w=csv.DictWriter(f, fieldnames=list(subset[0])); w.writeheader(); w.writerows(subset)
    lines = [
      "# EXP-0040 accounting audit", "",
      "Source: compact gross_add_reduce_by_day_and_band.csv from workflow run 49865725608.",
      "Scope: October 1–31, 2026; quantities remain in the source native contract units.", "",
      "| Distance band | Side | Gross added | Gross reduced | Net change | Reduction/addition | Active add seconds | Active reduce seconds |",
      "|---:|---|---:|---:|---:|---:|---:|---:|"
    ]
    for r in sorted(monthly, key=lambda x:(x["band_bps"],x["side"])):
        ratio = "n/a" if r["reduction_to_addition_ratio"] is None else f'{r["reduction_to_addition_ratio"]:.4f}'
        lines.append(f'| {r["band_bps"]} bps | {r["side"]} | {r["gross_displayed_qty_added_native"]:.8g} | {r["gross_displayed_qty_reduced_native"]:.8g} | {r["net_displayed_qty_change_native"]:.8g} | {ratio} | {r["seconds_with_additions"]} | {r["seconds_with_reductions"]} |')
    lines += ["", "## Daily consistency checks", ""]
    for band in sorted(EXPECTED_BANDS):
        for side in sorted(EXPECTED_SIDES):
            subset=[r for r in daily if r["band_bps"]==band and r["side"]==side]
            sums={k:sum(r[k] for r in subset) for k in ("gross_displayed_qty_added_native","gross_displayed_qty_reduced_native","net_displayed_qty_change_native")}
            month=next(r for r in monthly if r["band_bps"]==band and r["side"]==side)
            ok=all(abs(sums[k]-month[k]) <= max(1e-7,abs(month[k])*1e-9) for k in sums)
            lines.append(f'- {band} bps {side}: daily sums reconcile to monthly row = **{ok}**.')
            if not ok: raise ValueError(f"Daily/monthly reconciliation failed for {band} bps {side}")
    (out/"EXP-0040-accounting-audit.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print("\n".join(lines), flush=True)
    print(json.dumps({"rows":len(rows),"monthly_rows":len(monthly),"daily_rows":len(daily),"daily_monthly_reconciliation":"passed"}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
