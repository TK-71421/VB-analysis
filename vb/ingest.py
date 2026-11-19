"""Build the tidy tables from data/raw/.

    python -m vb.ingest

Writes data/tidy/{tournaments,players,sideout,sets,notes,validation}.csv after
copying any previous data/tidy/ to data/snapshots/<timestamp>/. Downstream
analysis should read only data/tidy/.
"""
import shutil
import sys
from datetime import datetime

import pandas as pd

from . import checks
from . import config as C
from . import corrections
from .readers import READERS, IngestError


def build(raw_dir=C.RAW, corrections_dir=C.CORRECTIONS):
    """corrections_dir=None builds the tables exactly as charted."""
    corr = corrections.load(corrections_dir)
    seen = set()
    files = sorted(p for p in raw_dir.glob('*.xlsx') if not p.name.startswith('~$'))
    unregistered = [p.name for p in files if p.name not in C.TOURNAMENTS]
    if unregistered:
        raise IngestError(f'register these files in vb/config.py TOURNAMENTS: {unregistered}')

    tournaments, players, sideout, sets, notes, issues = [], [], [], [], [], []
    for path in files:
        meta = C.TOURNAMENTS[path.name]
        tournaments.append(dict(tournament=meta['id'], name=meta['name'], season=meta['season'],
                                layout=meta['layout'], file=path.name))
        if meta['layout'] == 'derived':
            continue
        tid, season = meta['id'], meta['season']
        raw = READERS[meta['layout']](path, meta)
        issues += checks.totals_sheets(tid, raw)

        for (match, set_no), wide in raw['stats'].items():
            if (tid, match) in C.EXCLUDE_MATCHES:
                continue
            if meta['layout'] == 'set':
                wide = wide.assign(att_total=wide.att_in + wide.att_oos)
            long = wide.rename_axis('player').reset_index().melt(
                id_vars='player', var_name='metric', value_name='value')
            players.append(long.assign(tournament=tid, season=season, match=match, set=set_no))

            if set_no is None:
                continue
            key = (tid, match, set_no)
            seen.add(key)
            vals, _ = raw['sideout'][(match, set_no)]
            vals = corrections.apply_rallies(vals, corr, *key)
            final = corr['scores'].get(key)
            issues += checks.set_level(tid, match, set_no, vals, wide, final)
            setter, other_setter = corr['setters'].get(key, (None, None))
            if setter is None:
                issues.append(checks.issue('missing_setter', *key,
                                           detail='add this set to data/corrections/setters.csv'))
            sideout.append(vals.rename_axis('rotation').reset_index().assign(
                tournament=tid, season=season, match=match, set=set_no))
            pts_for = int(vals.won_serve.sum() + vals.won_receive.sum())
            earned = int(wide[['kills', 'aces', 'kill_blocks']].to_numpy().sum())
            pts_against = int(vals.lost_serve.sum() + vals.lost_receive.sum())
            if final is None and checks.is_final(set_no, pts_for, pts_against):
                final = (pts_for, pts_against)
            sets.append(dict(
                tournament=tid, season=season, match=match, set=set_no,
                setter=setter, other_setter=other_setter or None,
                points_for=pts_for,
                points_against=pts_against,
                final_for=final[0] if final else None,
                final_against=final[1] if final else None,
                serve_rallies=int(vals.won_serve.sum() + vals.lost_serve.sum()),
                serves_charted=int(wide[C.SERVE_METRICS].to_numpy().sum()),
                receive_rallies=int(vals.won_receive.sum() + vals.lost_receive.sum()),
                receptions_charted=int(wide[C.RECEIVE_METRICS].to_numpy().sum()),
                earned_points=earned,
                opponent_errors_implied=pts_for - earned))

        for match, set_no, text in raw['notes']:
            if (tid, match) not in C.EXCLUDE_MATCHES:
                notes.append(dict(tournament=tid, match=match, set=set_no, note=text))
        for (t, match), reason in C.EXCLUDE_MATCHES.items():
            if t == tid:
                issues.append(checks.issue('excluded_match', tid, match, detail=reason, severity='info'))

    unused = corrections.keys(corr) - seen
    if unused:
        raise IngestError(f'data/corrections/ refers to sets that do not exist: {sorted(unused)}')

    sets = pd.DataFrame(sets)
    for c in ('final_for', 'final_against'):
        sets[c] = sets[c].astype('Int64')
    known = sets.final_for.notna()
    sets['won'] = (sets.final_for > sets.final_against).where(known, sets.points_for > sets.points_against)
    sets['won'] = sets['won'].astype(bool)
    # complete: the charted rallies add up to the true final score
    gaps = {(i['tournament'], i['match'], i['set']) for i in issues
            if i['check'] in ('incomplete_score', 'uncharted_rallies')}
    sets['complete'] = [k not in gaps for k in zip(sets.tournament, sets.match, sets.set)]

    def ordered(df, first):
        df = df.copy()
        df['set'] = df['set'].astype('Int64')
        return df[first + [c for c in df.columns if c not in first]]

    keys = ['tournament', 'season', 'match', 'set']
    return dict(
        tournaments=pd.DataFrame(tournaments),
        players=ordered(pd.concat(players, ignore_index=True), keys + ['player', 'metric', 'value']),
        sideout=ordered(pd.concat(sideout, ignore_index=True), keys + ['rotation']),
        sets=ordered(sets, keys),
        notes=ordered(pd.DataFrame(notes), ['tournament', 'match', 'set']),
        validation=ordered(pd.DataFrame(issues), ['severity', 'check', 'tournament', 'match', 'set']),
    )


def write(tables, tidy_dir=C.TIDY, snapshot_dir=C.SNAPSHOTS):
    if tidy_dir.exists() and any(tidy_dir.iterdir()):
        dest = snapshot_dir / datetime.now().strftime('%Y-%m-%d_%H%M%S')
        shutil.copytree(tidy_dir, dest)
        print(f'snapshot of previous tidy/ -> {dest.relative_to(C.ROOT)}')
    tidy_dir.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(tidy_dir / f'{name}.csv', index=False)


def main():
    try:
        tables = build()
    except IngestError as e:
        sys.exit(f'ingest failed: {e}')
    write(tables)
    v = tables['validation']
    print(f"players: {len(tables['players'])} rows   sideout: {len(tables['sideout'])} rows   "
          f"sets: {len(tables['sets'])}")
    print('validation:', v.groupby(['severity', 'check']).size().to_dict())


if __name__ == '__main__':
    main()
