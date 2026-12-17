# EXP-0044 implementation repair

Date: 2026-12-17

## Failed attempt

- Workflow: EXP-0044 October first-passage replay
- Failed run: [50095039986](https://github.com/teddyjeremy/btc-okx-market/actions/runs/50095039986)
- The Q3 source artifact downloaded successfully and dependencies installed successfully.
- The replay stopped before processing any events with:
  `ModuleNotFoundError: No module named 'scripts'`
- No first-passage result artifact was produced. This failed run contains no strategy evidence and must not be counted as a negative or positive test result.

## Root cause and repair

The workflow executes `python scripts/run_exp0044_first_passage.py`. In that execution mode, Python places the `scripts/` directory itself on the import path, not the repository root as a package parent. The EXP-0044 script incorrectly imported its sibling as `scripts.build_exp0043_opportunity_catalogue`.

Commit `84ced5da22030ada3dcf6b400b56c560f130d8a9` changes this to a sibling import:
`from build_exp0043_opportunity_catalogue import load_panel, build_events`.

This is a narrow import-path repair. It does not change the experiment's candidate definitions, entry timing, barrier levels, horizons, or outcome classification.

## Next verification

Rerun the manual workflow after this repair. Confirm that the replay completes and uploads:
- `first_passage_events.csv`
- `first_passage_events.parquet`
- `first_passage_summary.csv`
- `daily_first_passage_counts.csv`
- `coverage_and_method.json`

Only after the artifact is inspected should first-passage outcomes be interpreted. Results remain one-second midpoint threshold ordering, not executable fills; same-second target/stop hits remain ambiguous.
