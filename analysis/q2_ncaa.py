"""Q2 (framework): how does my game compare with NCAA setters?

    python -m analysis.q2_ncaa                # needs data/external/ncaa_setters.csv
    python -m analysis.q2_ncaa --demo         # synthetic NCAA table, to test the code

NCAA box scores report per-player season totals and sets played, not serve attempts,
so the comparison is per set: assists, aces, service errors and digs per set.

Data needed (entered by hand from stats.ncaa.org team pages, one row per setter-season):
    data/external/ncaa_setters.csv:  player, team, division, season, sets, assists, aces,
                                      service_errors, digs
A template with the header only is written if the file is missing.

Model, per metric and per division:
    NCAA setter i:  count_i ~ Poisson(lambda_i * sets_i),  lambda_i ~ Gamma(a, a / m)
    me:             count   ~ Poisson(lambda_me * sets),   lambda_me ~ Gamma(0.5, 0.5 / m_prior)
(a, m) get weak priors (m ~ LogNormal(log mean rate, 1), a ~ Gamma(2, 0.2)), so the
population distribution of setter rates is learned with its uncertainty. Reported:
P(lambda_me > population median) and the posterior of my percentile in the population.
My rates use fall 2026 sets I set (sets.setter == 'Tengis'); every fall set was charted.

Caveats for the write-up: club opponents are weaker than NCAA opponents, which inflates
my aces and assists per set and deflates errors; "per set" depends on rallies per set,
which is similar (sets to 25) but not identical. Read as a reference point, not a grade.
"""
import argparse
import json

import numpy as np
import pandas as pd
import pymc as pm
from scipy import stats

from vb import config as C

EXT = C.ROOT / 'data' / 'external' / 'ncaa_setters.csv'
OUT = C.ROOT / 'results' / 'q2'
SEED = 5105
METRICS = ['assists', 'aces', 'service_errors', 'digs']
COLS = ['player', 'team', 'division', 'season', 'sets'] + METRICS


def mine():
    p = pd.read_csv(C.TIDY / 'players.csv')
    s = pd.read_csv(C.TIDY / 'sets.csv')
    s = s[(s.season == 'fall-2026') & (s.setter == 'Tengis')]
    p = p.merge(s[['tournament', 'match', 'set']], on=['tournament', 'match', 'set'])
    p = p[(p.player == 'Tengis') & p.metric.isin(METRICS)]
    out = p.groupby('metric').value.sum().reindex(METRICS).fillna(0).astype(int).to_dict()
    out['sets'] = len(s)
    return out


def demo_table(rng):
    """Synthetic NCAA setters (clearly fake) so the pipeline can be exercised."""
    rows = []
    for div, n, means in (('D1', 25, dict(assists=10.0, aces=0.30, service_errors=0.55, digs=1.6)),
                          ('D3', 25, dict(assists=9.0, aces=0.35, service_errors=0.60, digs=1.8))):
        for i in range(n):
            sets = int(rng.integers(60, 110))
            r = {k: rng.gamma(8, v / 8) for k, v in means.items()}
            rows.append(dict(player=f'demo{div}_{i}', team='DEMO', division=div, season='demo',
                             sets=sets, **{k: int(rng.poisson(r[k] * sets)) for k in METRICS}))
    return pd.DataFrame(rows)


def fit_metric(counts, sets, my_count, my_sets):
    rate = counts.sum() / sets.sum()
    with pm.Model():
        m = pm.LogNormal('m', np.log(rate), 1)
        a = pm.Gamma('a', 2, 0.2)
        lam = pm.Gamma('lam', a, a / m, shape=len(counts))
        pm.Poisson('y', lam * sets, observed=counts)
        lam_me = pm.Gamma('lam_me', 0.5, 0.5 / rate)
        pm.Poisson('y_me', lam_me * my_sets, observed=my_count)
        idata = pm.sample(1000, tune=1000, chains=4, cores=1, target_accept=0.95,
                          random_seed=SEED, progressbar=False)
    po = idata.posterior
    m_, a_, me = (np.asarray(po[v]).ravel() for v in ('m', 'a', 'lam_me'))
    median = stats.gamma.ppf(0.5, a_, scale=m_ / a_)
    pct = stats.gamma.cdf(me, a_, scale=m_ / a_)
    rh = float(max(float(np.asarray(_rhat(idata, v))) for v in ('m', 'a', 'lam_me')))
    return dict(my_rate=float(me.mean()), my_lo=float(np.quantile(me, .1)), my_hi=float(np.quantile(me, .9)),
                ncaa_median=float(median.mean()), p_above_median=float((me > median).mean()),
                pct_mean=float(pct.mean()), pct_lo=float(np.quantile(pct, .1)),
                pct_hi=float(np.quantile(pct, .9)), n_setters=int(len(counts)), r_hat_max=rh,
                divergences=int(np.asarray(idata.sample_stats['diverging']).sum()))


def _rhat(idata, v):
    import arviz as az
    return az.rhat(idata, var_names=[v])[v]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--demo', action='store_true')
    args = ap.parse_args()
    if args.demo:
        ncaa, out = demo_table(np.random.default_rng(SEED)), OUT / 'demo'
    else:
        if not EXT.exists():
            EXT.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame(columns=COLS).to_csv(EXT, index=False)
            raise SystemExit(f'wrote empty template {EXT}; fill it in and rerun (or use --demo)')
        ncaa, out = pd.read_csv(EXT), OUT
        if ncaa.empty:
            raise SystemExit(f'{EXT} has no rows yet')
    out.mkdir(parents=True, exist_ok=True)
    me = mine()
    print('me:', me)
    rows = []
    for div, g in ncaa.groupby('division'):
        for k in METRICS:
            r = fit_metric(g[k].to_numpy(), g.sets.to_numpy(), me[k], me['sets'])
            rows.append(dict(division=div, metric=k, my_raw=me[k] / me['sets'], **r))
    res = pd.DataFrame(rows)
    pd.set_option('display.width', 200)
    print(res.round(3).to_string(index=False))
    res.to_csv(out / 'comparison.csv', index=False)
    (out / 'summary.json').write_text(json.dumps(dict(me=me, demo=args.demo), indent=2))


if __name__ == '__main__':
    main()
