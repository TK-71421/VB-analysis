"""Data-quality checks. These report problems rather than raise: the raw files
have known gaps, and the analysis decides what to do with each flagged unit."""
import numpy as np
import pandas as pd

from . import config as C


def issue(check, tournament, match=None, set_no=None, detail='', severity='warn'):
    return dict(severity=severity, check=check, tournament=tournament, match=match,
                set=set_no, detail=detail)


def _diff(expected, actual):
    """Nonzero cells of expected - actual after aligning players and metrics."""
    expected, actual = expected.align(actual, fill_value=0)
    d = expected - actual
    d = d.loc[(d != 0).any(axis=1), (d != 0).any(axis=0)]
    return {f'{p}.{m}': int(v) for p, row in d.iterrows() for m, v in row.items() if v}


def _sum(frames):
    frames = list(frames)
    return pd.concat(frames).groupby(level=0).sum() if frames else pd.DataFrame()


def _parts(groups, match):
    """Units a per-match totals sheet covers: the match of that name or, if there is
    none, every match named '<name> ...' (e.g. 'SLU B' = 'SLU B Pool' + 'SLU B Bracket',
    the same opponent played twice in one tournament)."""
    if match in groups:
        return groups[match]
    return [u for m, us in groups.items() if m.startswith(match + ' ') for u in us]


def totals_sheets(tid, raw):
    """The workbooks carry their own totals sheets; they must equal the sum of the units."""
    out = []
    by_match = {}
    for (match, _), wide in raw['stats'].items():
        by_match.setdefault(match, []).append(wide)
    for name, wide in raw['totals']['players'].items():
        low = name.lower()
        if low.startswith('tournament') or low == 'totals':
            parts = [w for ws in by_match.values() for w in ws]
        elif low.startswith('totals without '):
            skip = name[len('totals without '):].strip()
            parts = [w for m, ws in by_match.items() if m != skip for w in ws]
        else:
            match = name[:-len(' stat totals')].strip()
            parts = _parts(by_match, match)
        d = _diff(wide, _sum(parts))
        if d:
            out.append(issue('totals_sheet_mismatch', tid, detail=f'{name}: {d}'))
    by_match_so = {}
    for (match, set_no), (vals, total_row) in raw['sideout'].items():
        by_match_so.setdefault(match, []).append(vals)
        if not np.array_equal(vals.sum().to_numpy(), total_row):
            out.append(issue('sideout_total_row', tid, match, set_no, f'Total row {total_row.tolist()} '
                             f'!= sum of rotations {vals.sum().tolist()}'))
    for name, vals in raw['totals']['sideout'].items():
        if name.lower().startswith('tournament'):
            parts = [v for vs in by_match_so.values() for v in vs]
        else:
            parts = _parts(by_match_so, name[:-len(' sideout totals')].strip())
        expected = sum(p.to_numpy() for p in parts)
        if not np.array_equal(vals.to_numpy(), expected):
            out.append(issue('totals_sheet_mismatch', tid, detail=f'{name}: sideout totals differ'))
    return out


def is_final(set_no, pts_for, pts_against):
    target = 15 if set_no >= 3 else 25
    hi, lo = max(pts_for, pts_against), min(pts_for, pts_against)
    return hi >= target and hi - lo >= 2 and (hi == target or hi - lo == 2)


def set_level(tid, match, set_no, vals, wide, final=None):
    """Checks that tie one set's sideout sheet to itself and to its player sheet.

    Rotation flow: each visit to rotation r is a serve turn that ends with a point lost
    on serve in r, then receive rallies that end with a sideout won in r (after which
    we rotate to r+1). So lost_serve[r] - won_receive[r] is 0 everywhere except -1
    where we received first (no serve turn before the first sideout) and +1 where the
    set ended after a lost point, i.e. we lost the set.

    `final` is the true score from data/corrections/scores.csv, if known.
    """
    out = []
    pts_for = int(vals.won_serve.sum() + vals.won_receive.sum())
    pts_against = int(vals.lost_serve.sum() + vals.lost_receive.sum())
    if final is None:
        if not is_final(set_no, pts_for, pts_against):
            out.append(issue('incomplete_score', tid, match, set_no, f'{pts_for}-{pts_against}'))
        won = pts_for > pts_against
    else:
        if not is_final(set_no, *final):
            out.append(issue('bad_final_score', tid, match, set_no,
                             f'scores.csv gives {final[0]}-{final[1]}, not a finished set'))
        if (pts_for, pts_against) != tuple(final):
            out.append(issue('uncharted_rallies', tid, match, set_no,
                             f'charted {pts_for}-{pts_against} vs final {final[0]}-{final[1]} '
                             f'(won {final[0] - pts_for:+d}, lost {final[1] - pts_against:+d})',
                             severity='info'))
        won = final[0] > final[1]

    d = (vals.lost_serve - vals.won_receive).to_numpy()
    if (np.abs(d) > 1).any() or (d == 1).sum() > 1 or (d == -1).sum() > 1:
        out.append(issue('rotation_flow', tid, match, set_no, f'lost_serve - won_receive = {d.tolist()}'))
    elif (d == 1).any() and won:
        out.append(issue('rotation_flow', tid, match, set_no,
                         f'lost_serve - won_receive = {d.tolist()}: set appears to end '
                         f'on a lost point, but we won it'))

    serves = int(wide[C.SERVE_METRICS].to_numpy().sum())
    serve_rallies = int(vals.won_serve.sum() + vals.lost_serve.sum())
    if serves != serve_rallies:
        out.append(issue('serve_count', tid, match, set_no,
                         f'{serves} serves charted vs {serve_rallies} serve rallies'))
    receptions = int(wide[C.RECEIVE_METRICS].to_numpy().sum())
    rcv_rallies = int(vals.won_receive.sum() + vals.lost_receive.sum())
    if receptions > rcv_rallies:
        out.append(issue('receive_count', tid, match, set_no,
                         f'{receptions} receptions charted vs only {rcv_rallies} receive rallies'))
    return out
