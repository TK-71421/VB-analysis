"""Parse raw workbooks into wide per-unit tables. All format assumptions live here
and fail loudly (IngestError) when a sheet does not look the way we expect."""
import re

import pandas as pd

from . import config as C


class IngestError(Exception):
    pass


SET_SHEET = re.compile(r'^(?P<match>.+) set (?P<set>\d+) (?P<kind>stats|sideout)$', re.I)
FALL_AUX_SHEETS = [re.compile(p, re.I) for p in (
    r'^.+ stat totals$', r'^.+ sideout totals$', r'^tournament total (stats|sideout)$',
    r'^stat key$', r'^ncaa performance summary$')]


def _player_name(raw, where):
    if pd.isna(raw):
        return None
    name = str(raw).strip()
    if name in C.IGNORE_NAMES or name == 'Total':
        return None
    name = C.ALIASES.get(name, name)
    if name not in C.ROSTER:
        raise IngestError(f'{where}: unknown player {name!r} (add to ROSTER or ALIASES in vb/config.py)')
    return name


def parse_player_sheet(df, columns, where):
    """Player rows of a stats sheet -> (wide frame indexed by player, free-text notes).

    Only players with at least one nonzero stat are kept, so a row means "played".
    """
    header = [str(h).strip() for h in df.iloc[0, :1 + len(columns)]]
    if header[0] not in C.NAME_HEADERS or header[1:] != list(columns):
        raise IngestError(f'{where}: unexpected header {header}')
    body = df.iloc[1:]
    stats = body.iloc[:, 1:1 + len(columns)].replace(r'^\s*$', float('nan'), regex=True)
    parsed = stats.apply(pd.to_numeric, errors='coerce')
    bad = stats.notna() & parsed.isna()
    if bad.any().any():
        cells = [repr(stats.iat[i, j]) for i, j in zip(*bad.to_numpy().nonzero())]
        raise IngestError(f'{where}: non-numeric stat cells {cells[:5]}')
    parsed = parsed.fillna(0)
    parsed.columns = list(columns.values())

    rows, notes = {}, []
    after_total = False
    for i, raw_name in body.iloc[:, 0].items():
        # Anything below the Total row is the charter's scratch space (e.g. a film
        # timestamp Excel stored as a time), not a player: keep it as a note.
        if after_total:
            if pd.notna(raw_name) and str(raw_name).strip():
                notes.append(str(raw_name).strip())
            continue
        if pd.notna(raw_name) and str(raw_name).strip() == 'Total':
            after_total = True
            continue
        name = _player_name(raw_name, where)
        if name is None:
            continue
        if name in rows:
            raise IngestError(f'{where}: duplicate row for {name}')
        rows[name] = parsed.loc[i]
    wide = pd.DataFrame(rows).T if rows else pd.DataFrame(columns=parsed.columns)
    wide = wide[wide.sum(axis=1) > 0]

    # The Notes column repeats each player's name; anything else is a charter note.
    names = {str(n).strip() for n in body.iloc[:, 0].dropna()}
    if df.shape[1] > len(columns) + 1:
        for cell in body.iloc[:, len(columns) + 1].dropna():
            text = str(cell).strip()
            if text and text not in names and not text.lower().startswith('weighted av'):
                notes.append(text)
    return wide, notes


def parse_sideout_sheet(df, where):
    header = [str(h).strip() for h in df.iloc[0, :5]]
    if header != C.SIDEOUT_HEADER:
        raise IngestError(f'{where}: unexpected sideout header {header}')
    labels = [str(x).strip() for x in df.iloc[1:7, 0]]
    if labels != C.ROTATIONS:
        raise IngestError(f'{where}: unexpected rotation labels {labels}')
    vals = df.iloc[1:7, 1:5].apply(pd.to_numeric, errors='coerce').fillna(0).astype(int)
    vals.columns = ['won_serve', 'won_receive', 'lost_serve', 'lost_receive']
    vals.index = C.ROTATIONS
    total_row = df.iloc[7, 1:5].apply(pd.to_numeric, errors='coerce').fillna(0).astype(int).to_numpy()
    notes = [str(x).strip() for x in df.iloc[8:].stack() if str(x).strip()]
    return vals, total_row, notes


def read_set_layout(path, meta):
    """Fall format. Returns per-set player stats, per-set sideout, notes, and the
    workbook's own totals sheets (used only for cross-checks)."""
    sheets = pd.read_excel(path, sheet_name=None, header=None)
    stats, sideout, notes = {}, {}, []
    totals = {'players': {}, 'sideout': {}}
    for name, df in sheets.items():
        where = f'{path.name} / {name}'
        m = SET_SHEET.match(name.strip())
        if m:
            key = (m['match'].strip(), int(m['set']))
            if m['kind'].lower() == 'stats':
                stats[key], n = parse_player_sheet(df, C.SET_COLUMNS, where)
            else:
                vals, total_row, n = parse_sideout_sheet(df, where)
                sideout[key] = (vals, total_row)
            notes += [(key[0], key[1], t) for t in n]
        elif name.lower().endswith('stat totals') or name.lower() == 'tournament total stats':
            totals['players'][name] = parse_player_sheet(df, C.SET_COLUMNS, where)[0]
        elif name.lower().endswith('sideout totals') or name.lower() == 'tournament total sideout':
            totals['sideout'][name] = parse_sideout_sheet(df, where)[0]
        elif not any(p.match(name.strip()) for p in FALL_AUX_SHEETS):
            raise IngestError(f'{where}: unrecognized sheet name')
    if stats.keys() != sideout.keys():
        raise IngestError(f'{path.name}: sets without a matching Stats/Sideout pair: '
                          f'{sorted(stats.keys() ^ sideout.keys())}')
    return dict(stats=stats, sideout=sideout, notes=notes, totals=totals)


def read_match_layout(path, meta):
    """Spring format: one player sheet per match, 'Totals*' sheets, and a Key."""
    sheets = pd.read_excel(path, sheet_name=None, header=None)
    stats, notes, totals = {}, [], {}
    for name, df in sheets.items():
        where = f'{path.name} / {name}'
        if name.strip().lower() == 'key':
            continue
        wide, n = parse_player_sheet(df, C.MATCH_COLUMNS, where)
        if name.lower().startswith('totals'):
            totals[name] = wide
        else:
            stats[(name.strip(), None)] = wide
            notes += [(name.strip(), None, t) for t in n]
    return dict(stats=stats, sideout={}, notes=notes, totals={'players': totals, 'sideout': {}})


READERS = {'set': read_set_layout, 'match': read_match_layout}
