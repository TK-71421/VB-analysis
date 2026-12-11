"""Score the pre-registered Q1 predictions on the held-out November tournaments.

    python -m analysis.heldout

Everything predictive here uses the posterior *as locked on 27 Nov 2026*: the draws are
read from git commit LOCKED_COMMIT, not from whatever results/q1/ holds now, so no later
refit can leak into the test. The held-out data are the two tournaments charted after
that date (Cougar Clash, 7 Nov; Billiken Bash, 14 Nov). I set every held-out set, so the
setter term is never used.

Three checks, written to results/heldout/:
  1. locked.csv       the committed intervals, scored exactly as committed
  2. calibration.csv  randomized PIT and interval coverage with the actual rally counts,
                      for two ways of handling the (unknown) opponent:
                        'new'     a fresh opponent effect b ~ N(0, sigma_opp^2) per match
                                  (what the pre-registration did)
                        'average' b = 0, i.e. ignore opponent-to-opponent variation
  3. scores.csv       out-of-sample log predictive density per set x rotation cell for
                      raw splits (no pooling), one shared rate (complete pooling), and the
                      hierarchical model
"""
import io
import json
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import expit, gammaln, logsumexp

from vb import config as C

LOCKED_COMMIT = 'cf2e21b'
TRAIN = ['boilermaker_2026', 'bear_2026']
HELD = {'cougar_2026': 'Cougar Clash (7 Nov)', 'billiken_2026': 'Billiken Bash (14 Nov)'}
OUT = C.ROOT / 'results' / 'heldout'
SEED = 5105
BLUE, ORANGE, GRAY, INK, INK2 = '#257de0', '#f47230', '#b4b4b4', '#191919', '#666666'
SHORT = ['R1 Setter', 'R2 OH1', 'R3 MB1', 'R4 OPP', 'R5 OH2', 'R6 MB2']


def git_csv(path):
    text = subprocess.run(['git', 'show', f'{LOCKED_COMMIT}:{path}'], cwd=C.ROOT,
                          capture_output=True, text=True, check=True).stdout
    return pd.read_csv(io.StringIO(text))


def load_sideout():
    so = pd.read_csv(C.TIDY / 'sideout.csv')
    so['n'] = so.won_receive + so.lost_receive
    so['y'] = so.won_receive
    return so


def predictive(draws, cells, how, rng):
    """Predictive draws of summed sideouts for each group of cells.

    cells: DataFrame with rotation, match, n (one row per set x rotation).
    Returns array (S,) of y_rep summed over the cells. One opponent effect per match
    and posterior draw, shared by that match's sets ('new'), or none ('average')."""
    S = len(draws)
    mu = draws['mu'].to_numpy()
    total = np.zeros(S)
    b = {m: (rng.normal(0, draws['sigma_opp'].to_numpy()) if how == 'new' else np.zeros(S))
         for m in cells['match'].unique()}
    for row in cells.itertuples():
        p = expit(mu + draws[f'a_rot[{row.rotation}]'].to_numpy() + b[row.match])
        total += rng.binomial(row.n, p)
    return total


def pit(y, rep, rng):
    """Randomized PIT for a discrete outcome: Uniform(0,1) if the predictions are calibrated."""
    below, equal = (rep < y).mean(), (rep == y).mean()
    return below + rng.uniform() * equal


def check_locked(held):
    pre = pd.read_csv(C.ROOT / 'preregistration' / '2026-11-27_q1_sideout.csv')
    rows = []
    obs_t = held.groupby(['tournament', 'rotation'])[['y', 'n']].sum().reset_index()
    for r in obs_t.itertuples():                # each tournament vs the 10-set intervals
        iv = pre[(pre.horizon == 'per 10 sets') & (pre.rotation == r.rotation)].iloc[0]
        rows.append(dict(scope=HELD[r.tournament], horizon='per 10 sets', rotation=r.rotation,
                         rallies_pred=iv.rallies, rallies_obs=r.n, rate=r.y / r.n,
                         in50=iv.lo50 <= r.y / r.n <= iv.hi50, in80=iv.lo80 <= r.y / r.n <= iv.hi80))
    both = held.groupby('rotation')[['y', 'n']].sum()
    for rot in C.ROTATIONS:                     # both tournaments vs the 20-set intervals
        iv = pre[(pre.horizon == 'per 20 sets') & (pre.rotation == rot)].iloc[0]
        y, n = both.loc[rot]
        rows.append(dict(scope='both tournaments', horizon='per 20 sets', rotation=rot,
                         rallies_pred=iv.rallies, rallies_obs=n, rate=y / n,
                         in50=iv.lo50 <= y / n <= iv.hi50, in80=iv.lo80 <= y / n <= iv.hi80))
    return pd.DataFrame(rows), pre


def check_calibration(held, draws, rng):
    rows = []
    for how in ('new', 'average'):
        for t in HELD:
            for rot in C.ROTATIONS:
                cells = held[(held.tournament == t) & (held.rotation == rot)]
                y = cells.y.sum()
                rep = predictive(draws, cells, how, rng)
                rows.append(dict(opponent=how, tournament=t, rotation=rot, y=y, n=cells.n.sum(),
                                 pit=pit(y, rep, rng),
                                 in50=np.quantile(rep, .25) <= y <= np.quantile(rep, .75),
                                 in80=np.quantile(rep, .10) <= y <= np.quantile(rep, .90),
                                 pred_lo80=np.quantile(rep, .10) / cells.n.sum(),
                                 pred_hi80=np.quantile(rep, .90) / cells.n.sum()))
    return pd.DataFrame(rows)


def log_binom(y, n):
    return gammaln(n + 1) - gammaln(y + 1) - gammaln(n - y + 1)


def beta_binom_lpd(y, n, a, b):
    return (log_binom(y, n) + gammaln(y + a) + gammaln(n - y + b) - gammaln(n + a + b)
            + gammaln(a + b) - gammaln(a) - gammaln(b))


def check_scores(held, train, draws, rng):
    """Out-of-sample log predictive density, summed over held-out set x rotation cells.

    No pooling / complete pooling: Beta(1,1) prior updated on the training rallies,
    predicting with the beta-binomial. Hierarchical: Monte Carlo average of the binomial
    likelihood over locked posterior draws with a new opponent effect per draw."""
    tr = train.groupby('rotation')[['y', 'n']].sum()
    Y, N = tr.y.sum(), tr.n.sum()
    S = len(draws)
    b_new = rng.normal(0, draws['sigma_opp'].to_numpy())
    out = {'no pooling (raw splits)': 0.0, 'complete pooling (one rate)': 0.0,
           'hierarchical, new opponent': 0.0, 'hierarchical, average opponent': 0.0}
    held = held[held.n > 0]
    for c in held.itertuples():
        yr, nr = tr.loc[c.rotation]
        out['no pooling (raw splits)'] += beta_binom_lpd(c.y, c.n, 1 + yr, 1 + nr - yr)
        out['complete pooling (one rate)'] += beta_binom_lpd(c.y, c.n, 1 + Y, 1 + N - Y)
        eta = draws['mu'].to_numpy() + draws[f'a_rot[{c.rotation}]'].to_numpy()
        for key, b in (('hierarchical, new opponent', b_new), ('hierarchical, average opponent', 0)):
            ll = stats.binom.logpmf(c.y, c.n, expit(eta + b))
            out[key] += logsumexp(ll) - np.log(S)
    return pd.DataFrame(dict(model=list(out), lpd=list(out.values()), cells=len(held)))


def fig_locked(pre, locked):
    pr = pre[pre.horizon == 'per 20 sets'].set_index('rotation').loc[C.ROTATIONS]
    obs = locked[locked.scope == 'both tournaments'].set_index('rotation').loc[C.ROTATIONS]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    y = np.arange(6)[::-1]
    ax.hlines(y, pr.lo80, pr.hi80, color=BLUE, lw=5, alpha=.3, capstyle='round', label='locked 80% interval')
    ax.hlines(y, pr.lo50, pr.hi50, color=BLUE, lw=5, capstyle='round', label='locked 50% interval')
    ax.plot(obs.rate, y, 'D', color=ORANGE, ms=9, label='held-out result (26 sets)')
    ax.set_yticks(y, [f'{s}  (n={n})' for s, n in zip(SHORT, obs.rallies_obs)])
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlabel('Sideout rate')
    ax.set_title('Pre-registered predictions vs. what happened', loc='left', fontweight='bold')
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.2), ncol=3, frameon=False, fontsize=10)
    fig.savefig(OUT / 'locked_vs_observed.png', dpi=220, bbox_inches='tight')
    fig.savefig(OUT / 'locked_vs_observed.pdf', bbox_inches='tight')
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    draws = git_csv('results/q1/draws.csv')
    so = load_sideout()
    train = so[so.tournament.isin(TRAIN)]
    held = so[so.tournament.isin(HELD)]
    assert held.n.sum() > 0

    locked, pre = check_locked(held)
    calib = check_calibration(held, draws, rng)
    scores = check_scores(held, train, draws, rng)
    locked.to_csv(OUT / 'locked.csv', index=False)
    calib.to_csv(OUT / 'calibration.csv', index=False)
    scores.to_csv(OUT / 'scores.csv', index=False)
    fig_locked(pre, locked)

    # do the raw splits persist? rank agreement of training vs held-out rotation rates
    tr = train.groupby('rotation')[['y', 'n']].sum()
    ho = held.groupby('rotation')[['y', 'n']].sum()
    rho = stats.spearmanr(tr.y / tr.n, ho.y / ho.n)
    summary = dict(
        locked_commit=LOCKED_COMMIT,
        held_sets=int(held.groupby(['tournament', 'match', 'set']).ngroups),
        held_rallies=int(held.n.sum()),
        held_sideout=float(held.y.sum() / held.n.sum()),
        train_sideout=float(train.y.sum() / train.n.sum()),
        locked_in80={k: f'{int(g.in80.sum())}/{len(g)}' for k, g in locked.groupby('horizon')},
        locked_in50={k: f'{int(g.in50.sum())}/{len(g)}' for k, g in locked.groupby('horizon')},
        calib_in80={k: f'{int(g.in80.sum())}/{len(g)}' for k, g in calib.groupby('opponent')},
        calib_in50={k: f'{int(g.in50.sum())}/{len(g)}' for k, g in calib.groupby('opponent')},
        pit_ks_p={k: float(stats.kstest(g.pit, 'uniform').pvalue) for k, g in calib.groupby('opponent')},
        spearman_train_vs_heldout=float(rho.statistic), spearman_p=float(rho.pvalue),
        train_rates=dict(zip(C.ROTATIONS, (tr.y / tr.n).loc[C.ROTATIONS].round(3))),
        heldout_rates=dict(zip(C.ROTATIONS, (ho.y / ho.n).loc[C.ROTATIONS].round(3))),
    )
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(locked.round(3).to_string(index=False))
    print(calib.round(3).to_string(index=False))
    print(scores.round(2).to_string(index=False))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
