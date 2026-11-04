"""Pin the pipeline to hand-verified numbers. If any of these fail after a change,
the pipeline is wrong, not the baseline."""
import pytest

from vb import config as C
from vb.ingest import build

pytestmark = pytest.mark.skipif(not C.RAW.exists(), reason='raw data not present')


@pytest.fixture(scope='module')
def t():
    return build()


def totals(t, tournament, player=None):
    p = t['players']
    p = p[p.tournament == tournament]
    if player:
        p = p[p.player == player]
    return p.groupby('metric').value.sum()


def test_boilermaker_sideout_by_rotation(t):
    so = t['sideout']
    got = so[so.tournament == 'boilermaker_2026'].groupby('rotation')[
        ['won_serve', 'won_receive', 'lost_serve', 'lost_receive']].sum()
    expected = {
        '1 (Setter)': [22, 28, 31, 17],
        '2 (OH 1)': [22, 27, 27, 9],
        '3 (MB 1)': [22, 26, 26, 8],
        '4 (OP)': [23, 24, 24, 11],
        '5 (OH 2)': [14, 23, 24, 15],
        '6 (MB 2)': [13, 28, 22, 25],
    }
    for rot, row in expected.items():
        assert got.loc[rot].tolist() == row, rot


def test_boilermaker_team_and_record(t):
    s = t['sets'][t['sets'].tournament == 'boilermaker_2026']
    assert len(s) == 13 and s.won.sum() == 9
    tot = totals(t, 'boilermaker_2026')
    assert (tot.kills, tot.att_total, tot.aces, tot.service_errors) == (132, 325, 27, 53)


def test_boilermaker_tengis(t):
    tot = totals(t, 'boilermaker_2026', 'Tengis')
    assert (tot.assists, tot.aces, tot.service_errors, tot.att_total, tot.kills) == (96, 7, 16, 15, 4)


def test_bear_excludes_c_match(t):
    s = t['sets'][t['sets'].tournament == 'bear_2026']
    assert 'C' not in set(s.match) and len(s) == 8 and s.won.all()
    assert 'C' not in set(t['players'].query("tournament == 'bear_2026'").match)


def test_spring_season(t):
    p = t['players'][t['players'].season == 'spring-2026']
    assert p.groupby('tournament').match.nunique().sum() == 21
    tot = p[p.player == 'Tengis'].groupby('metric').value.sum()
    serves = sum(tot[m] for m in C.SERVE_METRICS)
    assert (serves, tot.service_errors, tot.assists) == (200, 22, 413)
    assert 'Tegnis' not in set(p.player)


def test_no_totals_sheet_disagreements(t):
    assert 'totals_sheet_mismatch' not in set(t['validation'].check)
