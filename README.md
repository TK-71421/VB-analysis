# VB-analysis
A (Bayesian) analysis of my performance from my personal volleyball film

## Data pipeline

```
pip install -r requirements.txt
python -m vb.ingest      # data/raw/*.xlsx -> data/tidy/*.csv
python -m pytest tests   # checks the tidy tables against hand-verified totals
```

New tournament: put the workbook in `data/raw/` and add one line to `TOURNAMENTS`
in `vb/config.py`. Ingestion stops on unregistered files, unknown player names,
unknown sheet names, or changed column headers. Each run copies the previous
`data/tidy/` to `data/snapshots/<timestamp>/` first.

Tidy tables (analysis reads only these):

| File | One row per |
| --- | --- |
| `players.csv` | tournament, match, set, player, metric (long format; `set` is blank for spring 2026, which was charted per match) |
| `sideout.csv` | tournament, match, set, rotation: points won/lost on serve and on receive |
| `sets.csv` | set: score, rallies vs charted serves/receptions, earned points vs implied opponent errors |
| `notes.csv` | free-text charter notes |
| `validation.csv` | data-quality warnings (incomplete scores, rotation-flow breaks, count mismatches, exclusions) |
