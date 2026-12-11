import pandas as pd
import pytest

from vb import checks
from vb import config as C
from vb.readers import IngestError, parse_player_sheet


def sheet(rows, first_header='Player Name', columns=C.MATCH_COLUMNS):
    header = [first_header, *columns]
    return pd.DataFrame([header] + [[name, *vals] for name, vals in rows])


def zeros(**kw):
    vals = dict.fromkeys(C.MATCH_COLUMNS, None)
    vals.update(kw)
    return list(vals.values())


def test_alias_typo_header_and_blank_cells():
    df = sheet([('Tegnis', zeros(Kills=2, Aces=' ')), ('Jackie', zeros())], first_header='o')
    wide, _ = parse_player_sheet(df, C.MATCH_COLUMNS, 'test')
    assert list(wide.index) == ['Tengis']  # alias applied, empty row dropped
    assert wide.loc['Tengis', 'kills'] == 2


def test_unknown_player_fails():
    with pytest.raises(IngestError, match='unknown player'):
        parse_player_sheet(sheet([('Newguy', zeros(Kills=1))]), C.MATCH_COLUMNS, 'test')


def test_changed_header_fails():
    cols = dict(C.MATCH_COLUMNS)
    cols['Kill'] = cols.pop('Kills')
    with pytest.raises(IngestError, match='unexpected header'):
        parse_player_sheet(sheet([], columns=cols), C.MATCH_COLUMNS, 'test')


def test_rotation_flow():
    def sideout(won_receive, lost_serve):
        n = len(C.ROTATIONS)
        return pd.DataFrame(dict(won_serve=[1] * n, won_receive=won_receive,
                                 lost_serve=lost_serve, lost_receive=[1] * n), index=C.ROTATIONS)
    empty = pd.DataFrame(0, index=[], columns=C.SERVE_METRICS + C.RECEIVE_METRICS)
    ok = sideout([3, 3, 3, 3, 3, 3], [4, 3, 3, 3, 3, 2])     # received first in R6, lost the set in R1
    bad = sideout([3, 3, 3, 3, 3, 3], [5, 3, 3, 3, 3, 2])
    flow = lambda v: [i for i in checks.set_level('t', 'm', 1, v, empty) if i['check'] == 'rotation_flow']
    assert not flow(ok)
    assert flow(bad)
    # a +1 means the set ended on a lost point, so it contradicts a won set
    assert flow_final(ok, (25, 23)) and not flow_final(ok, (23, 25))


def flow_final(vals, final):
    empty = pd.DataFrame(0, index=[], columns=C.SERVE_METRICS + C.RECEIVE_METRICS)
    return [i for i in checks.set_level('t', 'm', 1, vals, empty, final) if i['check'] == 'rotation_flow']


def test_final_score_from_corrections():
    n = len(C.ROTATIONS)
    vals = pd.DataFrame(dict(won_serve=[2] * n, won_receive=[2] * n, lost_serve=[2] * n,
                             lost_receive=[1] * n), index=C.ROTATIONS)   # charted 24-18
    empty = pd.DataFrame(0, index=[], columns=C.SERVE_METRICS + C.RECEIVE_METRICS)
    found = lambda final: {i['check'] for i in checks.set_level('t', 'm', 1, vals, empty, final)} - {'serve_count'}
    assert 'incomplete_score' in found(None)
    assert found((25, 18)) == {'uncharted_rallies'}
    assert 'bad_final_score' in found((24, 18))


def test_rows_below_total_are_notes_not_players():
    import datetime
    df = sheet([('Tengis', zeros(Kills=1)), ('Total', zeros(Kills=1)),
                (datetime.time(11, 42), zeros())])
    wide, notes = parse_player_sheet(df, C.MATCH_COLUMNS, 'test')
    assert list(wide.index) == ['Tengis'] and notes == ['11:42:00']


def test_totals_sheet_covers_same_opponent_played_twice():
    groups = {'SLU B Pool': [1], 'SLU B Bracket': [2, 3], 'SLU A': [4]}
    assert sorted(checks._parts(groups, 'SLU B')) == [1, 2, 3]
    assert checks._parts(groups, 'SLU A') == [4]
