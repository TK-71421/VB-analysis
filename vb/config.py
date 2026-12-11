"""Everything the pipeline needs to know about the raw files.

Adding a tournament: drop the workbook in data/raw/ and register it in
TOURNAMENTS. Ingestion fails on unregistered files, unknown players, unknown
sheet names, or changed column headers, so nothing is silently skipped.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
TIDY = ROOT / 'data' / 'tidy'
SNAPSHOTS = ROOT / 'data' / 'snapshots'
CORRECTIONS = ROOT / 'data' / 'corrections'   # hand-entered fixes; see vb/corrections.py

# layout 'set':     fall 2026 format -- one Stats and one Sideout sheet per set
# layout 'match':   spring 2026 format -- one player sheet per match, no rotation data
# layout 'derived': summary workbook rebuilt from the others; not ingested
TOURNAMENTS = {
    '2026 Nationals Stats.xlsx':
        dict(id='nationals_2026', name='Nationals', season='spring-2026', layout='match'),
    'Conference_championships_26.xlsx':
        dict(id='conference_2026', name='Conference Championships', season='spring-2026', layout='match'),
    'D2 Invite_26.xlsx':
        dict(id='d2_invite_2026', name='D2 Invite', season='spring-2026', layout='match'),
    'Division 1 Crossover_26.xlsx':
        dict(id='d1_crossover_2026', name='Division 1 Crossover', season='spring-2026', layout='match'),
    'Boilermaker Classic 26-27_STAT_ANALYSIS.xlsx':
        dict(id='boilermaker_2026', name='Boilermaker Classic', season='fall-2026', layout='set'),
    'Bear Classic Stats 26-27.xlsx':
        dict(id='bear_2026', name='Bear Classic', season='fall-2026', layout='set'),
    '2026 Cougar Clash.xlsx':
        dict(id='cougar_2026', name='Cougar Clash (SIUE)', season='fall-2026', layout='set'),
    'Billikin Bash 2026 Stats.xlsx':
        dict(id='billiken_2026', name='Billiken Bash (SLU)', season='fall-2026', layout='set'),
    'Season Stats.xlsx':
        dict(id='season_stats', name='Season Stats', season='fall-2026', layout='derived'),
    'Season Stats_latest.xlsx':
        dict(id='season_stats_latest', name='Season Stats (all fall tournaments)',
             season='fall-2026', layout='derived'),
}

# (tournament id, match) -> reason. Dropped from the tidy tables, logged in validation.csv.
EXCLUDE_MATCHES = {
    ('bear_2026', 'C'): 'intra-club scrimmage against our own C team; sheets mix both sides',
}

ROSTER = {
    'Albert', 'Alex', 'Amiel', 'Ashton', 'Ben', 'Brady', 'Caleb', 'Campbell', 'Cedric',
    'Christian', 'Daniel Li', 'Daniel Yoo', 'David Garcia', 'David Lasky', 'Hadi', 'Jack',
    'Jackie', 'Jackson', 'Jayden', 'Liam', 'Lucas', 'Luke', 'Mateo', 'Morgan', 'Noah',
    'Richard', 'Ross', 'Ryan Taylor', 'Shonn', 'Stovitz', 'Tengis', 'Tim', 'TJ', 'Titus',
    'Will', 'Yao',
}
ALIASES = {'Tegnis': 'Tengis'}
# Stray cells in the player-name column that are not players.
IGNORE_NAMES = {'28,09'}

ROTATIONS = ['1 (Setter)', '2 (OH 1)', '3 (MB 1)', '4 (OP)', '5 (OH 2)', '6 (MB 2)']
SIDEOUT_HEADER = ['Rotation and serving player', 'Points won in serve', 'Points won in receive',
                  'Points lost in serve', 'Points lost in receive']

# Raw header -> tidy metric name, in the exact column order of each layout.
SET_COLUMNS = {
    'In System Attack Attempts': 'att_in',
    'Out Of System Attack Attempts': 'att_oos',
    'Kills': 'kills',
    'Attack Errors': 'attack_errors',
    'Aces': 'aces',
    '1 Serves': 'serve_1',
    '2 Serves': 'serve_2',
    '3 Serves': 'serve_3',
    'Service Errors': 'service_errors',
    'Assists': 'assists',
    'Setting Errors': 'setting_errors',
    'Successful Digs': 'digs',
    'Unsuccessful Digs': 'dig_errors',
    'Kill Blocks': 'kill_blocks',
    'Non-kill Blocks': 'nonkill_blocks',
    'Block Assists': 'block_assists',
    'Block Touches': 'block_touches',
    'Block Errors': 'block_errors',
    '0 Receives (Aced)': 'rcv_0',
    '1 Receives': 'rcv_1',
    '2 Receives': 'rcv_2',
    '3 Receives': 'rcv_3',
}
MATCH_COLUMNS = {
    'Total Attacks': 'att_total',
    **{k: v for k, v in SET_COLUMNS.items()
       if k not in ('In System Attack Attempts', 'Out Of System Attack Attempts', 'Setting Errors')},
}
# First-column header seen in the wild; some fall sheets have a typo.
NAME_HEADERS = {'Player Name', 'o'}

SERVE_METRICS = ['aces', 'serve_1', 'serve_2', 'serve_3', 'service_errors']
RECEIVE_METRICS = ['rcv_0', 'rcv_1', 'rcv_2', 'rcv_3']
