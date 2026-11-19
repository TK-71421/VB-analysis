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
| `sets.csv` | set: setter, charted vs final score, rallies vs charted serves/receptions, earned points vs implied opponent errors |
| `notes.csv` | free-text charter notes |
| `validation.csv` | data-quality warnings (incomplete scores, rotation-flow breaks, count mismatches, exclusions) |

Fixes from re-watching film go in `data/corrections/`, never in the raw workbooks:

| File | Use |
| --- | --- |
| `rallies.csv` | add `delta` to one sideout cell (set, rotation, column); `source` is `film` or `inferred` |
| `scores.csv` | true final score of a set whose charted rallies don't add up |
| `setters.csv` | who set each fall set; `other_setter` + note when someone set part of it |

`build(corrections_dir=None)` gives the tables exactly as charted (the baseline the tests pin).
