"""The stopping rule: rally scoring decides how many receive rallies each rotation gets.

    python -m analysis.stopping_rule

Part 1 (exact, real data). For each rotation's season totals (y sideouts in n receive
rallies), compare a fixed-n binomial design with "receive until the y-th sideout"
(negative binomial). The likelihoods differ only by a constant, so the Beta(1,1)
posteriors are identical; the frequentist one-sided p-values for "this rotation is
below the team average" are not.

Part 2 (simulation). Play seasons of 47 sets rally by rally under real rules (sets to
25, win by 2; a sideout rotates us and gives us the serve; a lost serve leaves us
receiving in the same rotation). The number of receive rallies per rotation is then
an outcome, not a design choice. Compare with a fixed-n design that gives every
rotation the same expected number of rallies. Report raw-rate bias, coverage of
Beta(1,1) 80% credible intervals and of 80% Wald intervals, and the correlation
between a rotation's rally count and its observed rate.

Writes results/stopping_rule/{exact.csv, simulation.csv, summary.json}.
"""
import json

import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import expit, logit

from vb import config as C

OUT = C.ROOT / 'results' / 'stopping_rule'
SEED = 5105
SETS, SEASONS = 47, 2000
P_SERVE = 0.40          # our point-win rate on serve (breakpoint); fall 2026 is about 0.4
Z80 = stats.norm.ppf(0.9)


def exact(so):
    t = so.groupby('rotation')[['won_receive', 'lost_receive']].sum().loc[C.ROTATIONS]
    y, n = t.won_receive.to_numpy(), (t.won_receive + t.lost_receive).to_numpy()
    p0 = y.sum() / n.sum()
    grid = np.linspace(1e-4, 1 - 1e-4, 20001)
    rows = []
    for rot, yi, ni in zip(C.ROTATIONS, y, n):
        # posteriors on a grid under each likelihood, Beta(1,1) prior
        lb = stats.binom.logpmf(yi, ni, grid)
        ln = stats.nbinom.logpmf(ni - yi, yi, grid)      # failures before the y-th success
        pb, pn = np.exp(lb - lb.max()), np.exp(ln - ln.max())
        pb, pn = pb / pb.sum(), pn / pn.sum()
        rows.append(dict(
            rotation=rot, sideouts=int(yi), rallies=int(ni), rate=yi / ni,
            max_abs_posterior_diff=float(np.abs(pb - pn).max()),
            post_p_below_avg=float(stats.beta(1 + yi, 1 + ni - yi).cdf(p0)),
            # H0: p = p0 vs H1: p < p0 ("this rotation is weak")
            pvalue_binomial=float(stats.binom.cdf(yi, ni, p0)),          # few successes in n
            pvalue_negbinomial=float(stats.nbinom.sf(ni - yi - 1, yi, p0)),  # many failures before y
        ))
    return pd.DataFrame(rows), p0


def play_set(p, rng, y, n):
    """One set to 25 (win by 2) under rally scoring; adds receive outcomes into y, n."""
    us = them = 0
    if rng.random() < .5:
        r, serving = 0, True            # start serving in R1
    else:
        r, serving = 5, False           # start receiving in R6
    while not ((us >= 25 or them >= 25) and abs(us - them) >= 2):
        if serving:
            if rng.random() < P_SERVE:
                us += 1
            else:
                them += 1
                serving = False         # lost serve: now receiving, same rotation
        else:
            n[r] += 1
            if rng.random() < p[r]:
                us += 1
                y[r] += 1
                r = (r + 1) % 6         # sideout: rotate and serve
                serving = True
            else:
                them += 1


def simulate(p0, rng):
    rows = []
    for scenario in ('identical rotations', 'rotations differ (sd 0.2 log-odds)'):
        for s in range(SEASONS):
            if scenario.startswith('identical'):
                p = np.full(6, p0)
            else:
                p = expit(logit(p0) + rng.normal(0, .2, 6))
            y, n = np.zeros(6, int), np.zeros(6, int)
            for _ in range(SETS):
                play_set(p, rng, y, n)
            # fixed-n comparison: same expected total, split evenly, chosen in advance
            n_fix = np.full(6, int(round(n.mean())))
            y_fix = rng.binomial(n_fix, p)
            for design, yy, nn in (('rally scoring', y, n), ('fixed n', y_fix, n_fix)):
                ph = yy / nn
                lo, hi = stats.beta(1 + yy, 1 + nn - yy).ppf([[.1], [.9]])
                se = np.sqrt(ph * (1 - ph) / nn)
                rows.append(dict(
                    scenario=scenario, design=design, season=s,
                    bias=float((ph - p).mean()),
                    bayes80=float(((lo <= p) & (p <= hi)).mean()),
                    wald80=float(((ph - Z80 * se <= p) & (p <= ph + Z80 * se)).mean()),
                    corr_n_rate=float(np.corrcoef(nn, ph)[0, 1]) if nn.std() > 0 else np.nan,
                    spread=float(ph.max() - ph.min()),
                    rallies=float(nn.mean())))
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    so = pd.read_csv(C.TIDY / 'sideout.csv')
    so = so[so.season == 'fall-2026']
    ex, p0 = exact(so)
    ex.to_csv(OUT / 'exact.csv', index=False)
    sim = simulate(p0, np.random.default_rng(SEED))
    sim.to_csv(OUT / 'simulation.csv', index=False)
    agg = sim.groupby(['scenario', 'design'])[['bias', 'bayes80', 'wald80', 'corr_n_rate',
                                               'spread', 'rallies']].mean()
    summary = dict(team_rate=p0, seasons=SEASONS, sets_per_season=SETS, p_serve=P_SERVE,
                   max_posterior_diff=float(ex.max_abs_posterior_diff.max()),
                   simulation={' | '.join(k): v for k, v in agg.round(4).to_dict('index').items()})
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(ex.round(4).to_string(index=False))
    print(agg.round(4).to_string())


if __name__ == '__main__':
    main()
