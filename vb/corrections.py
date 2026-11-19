"""Hand-entered fixes from re-watching film, kept apart from data/raw/ so the
source workbooks stay untouched and every change is traceable.

data/corrections/
  rallies.csv  add `delta` to one sideout cell (tournament, match, set, rotation, column)
  scores.csv   true final score of a set, when the charted rallies don't add up to it
  setters.csv  who set each set (`other_setter` + note when someone else set part of it)

Every row must point at a set that exists; anything else stops the ingest.
"""
import pandas as pd

from . import config as C
from .readers import IngestError

SIDEOUT_COLUMNS = ['won_serve', 'won_receive', 'lost_serve', 'lost_receive']
_KEY = ['tournament', 'match', 'set']


def _read(path, columns):
    if path is None or not path.exists():
        return pd.DataFrame(columns=columns)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(df.columns) != columns:
        raise IngestError(f'{path.name}: expected columns {columns}, got {list(df.columns)}')
    df['set'] = df['set'].astype(int)
    if df.duplicated(_KEY + (['rotation', 'column'] if 'column' in columns else [])).any():
        raise IngestError(f'{path.name}: duplicate rows')
    return df


def load(directory=C.CORRECTIONS):
    """directory=None gives no corrections (the tables exactly as charted)."""
    path = (lambda name: directory / name) if directory else (lambda name: None)
    rallies = _read(path('rallies.csv'), _KEY + ['rotation', 'column', 'delta', 'source', 'note'])
    rallies['delta'] = rallies['delta'].astype(int)
    bad = rallies[~rallies.rotation.isin(C.ROTATIONS) | ~rallies.column.isin(SIDEOUT_COLUMNS)]
    if len(bad):
        raise IngestError(f'rallies.csv: unknown rotation or column in rows {bad.index.tolist()}')

    scores = _read(path('scores.csv'), _KEY + ['points_for', 'points_against', 'note'])
    setters = _read(path('setters.csv'), _KEY + ['setter', 'other_setter', 'note'])
    unknown = (set(setters.setter) | set(setters.other_setter)) - C.ROSTER - {''}
    if unknown:
        raise IngestError(f'setters.csv: names not in ROSTER: {sorted(unknown)}')

    return dict(
        rallies=rallies,
        scores={tuple(getattr(r, k) for k in _KEY): (int(r.points_for), int(r.points_against))
                for r in scores.itertuples()},
        setters={tuple(getattr(r, k) for k in _KEY): (r.setter, r.other_setter)
                 for r in setters.itertuples()},
    )


def keys(corr):
    """Every (tournament, match, set) a correction refers to."""
    r = corr['rallies']
    return set(zip(r.tournament, r.match, r.set)) | set(corr['scores']) | set(corr['setters'])


def apply_rallies(vals, corr, tid, match, set_no):
    """Return the set's sideout counts with any rally corrections added."""
    r = corr['rallies']
    r = r[(r.tournament == tid) & (r.match == match) & (r.set == set_no)]
    if r.empty:
        return vals
    vals = vals.copy()
    for row in r.itertuples():
        vals.loc[row.rotation, row.column] += row.delta
    if (vals[SIDEOUT_COLUMNS] < 0).any().any():
        raise IngestError(f'rallies.csv: {tid} / {match} set {set_no} goes negative')
    return vals
