"""Q1: is any rotation consistently weak? Hierarchical binomial sideout model.

    python -m analysis.q1_sideout

Reads data/tidy/{sideout,sets}.csv (corrected tables). Writes results/q1/ and, with
--preregister, a dated prediction file in preregistration/.

Model (one row per set x rotation, y = sideouts won, n = receive rallies):
    logit p = mu + a[rotation] + b[opponent] + c * albert_setting
    a ~ N(0, sigma_rot), b ~ N(0, sigma_opp), half-normal(0.5) scales, non-centred.
The stopping rule (n depends on how badly a rotation sides out) does not enter the
likelihood, so by the likelihood principle the posterior is the same as under a fixed-n
binomial design.
"""
import argparse
import json
from datetime import date
from pathlib import Path

import arviz as az
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymc as pm
from scipy import stats

from vb import config as C

OUT = C.ROOT / 'results' / 'q1'
# Which tournaments each fit uses. 'nov27' is the training data behind the locked
# 27 Nov predictions (results/q1/); 'all' adds the held-out November tournaments.
DATASETS = {
    'nov27': (['boilermaker_2026', 'bear_2026'], C.ROOT / 'results' / 'q1', 0.95),
    'all': (['boilermaker_2026', 'bear_2026', 'cougar_2026', 'billiken_2026'],
            C.ROOT / 'results' / 'q1_all', 0.99),
}
PREREG = C.ROOT / 'preregistration'
SEED = 5105


def load(tournaments):
    so = pd.read_csv(C.TIDY / 'sideout.csv')
    so = so[so.tournament.isin(tournaments)]
    sets = pd.read_csv(C.TIDY / 'sets.csv')[['tournament', 'match', 'set', 'setter']]
    df = so.merge(sets, on=['tournament', 'match', 'set'], how='left', validate='m:1')
    assert df.setter.notna().all()
    df['n'] = df.won_receive + df.lost_receive
    df = df[df.n > 0].reset_index(drop=True)
    # one effect per opposing team: a team met at two tournaments, or twice in one
    # (pool and bracket), shares its effect
    df['opponent'] = df.match.str.replace(r' (Pool|Bracket)$', '', regex=True)
    return df


def fit_hier(df, target_accept=0.95):
    rot = pd.Categorical(df.rotation, categories=C.ROTATIONS)
    opp = pd.Categorical(df.opponent)
    coords = dict(rotation=C.ROTATIONS, opponent=list(opp.categories))
    with pm.Model(coords=coords) as m:
        mu = pm.Normal('mu', 0.5, 0.5)                    # ~62% sideout, weak
        s_rot = pm.HalfNormal('sigma_rot', 0.5)
        s_opp = pm.HalfNormal('sigma_opp', 0.5)
        z_rot = pm.Normal('z_rot', 0, 1, dims='rotation')
        z_opp = pm.Normal('z_opp', 0, 1, dims='opponent')
        a = pm.Deterministic('a_rot', s_rot * z_rot, dims='rotation')
        b = pm.Deterministic('b_opp', s_opp * z_opp, dims='opponent')
        c = pm.Normal('c_albert', 0, 0.5)
        eta = mu + a[rot.codes] + b[opp.codes] + c * (df.setter == 'Albert').to_numpy()
        pm.Binomial('y', n=df.n.to_numpy(), logit_p=eta, observed=df.won_receive.to_numpy())
        # sideout rate for each rotation vs an average opponent, Tengis setting
        pm.Deterministic('p_rot', pm.math.invlogit(mu + a), dims='rotation')
        idata = pm.sample(2000, tune=1500, chains=4, cores=1, target_accept=target_accept,
                          random_seed=SEED, idata_kwargs=dict(log_likelihood=True),
                          progressbar=False)
        pm.sample_posterior_predictive(idata, extend_inferencedata=True, random_seed=SEED,
                                       progressbar=False)
    return idata


def bic_table(df):
    """Maximum-likelihood BIC over individual receive rallies (n = total rallies)."""
    g = df.groupby('rotation')[['won_receive', 'n']].sum().loc[C.ROTATIONS]
    N, Y = g.n.sum(), g.won_receive.sum()
    ll_pool = stats.binom.logpmf(df.won_receive, df.n, Y / N).sum()
    p_r = (g.won_receive / g.n).reindex(df.rotation).to_numpy()
    ll_sep = stats.binom.logpmf(df.won_receive, df.n, p_r).sum()
    return pd.DataFrame(dict(
        model=['complete pooling (1 rate)', 'no pooling (6 rates)'],
        params=[1, 6], loglik=[ll_pool, ll_sep],
        bic=[np.log(N) - 2 * ll_pool, 6 * np.log(N) - 2 * ll_sep]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preregister', action='store_true')
    ap.add_argument('--data', choices=list(DATASETS), default='nov27')
    args = ap.parse_args()
    global OUT
    tournaments, OUT, target_accept = DATASETS[args.data]
    OUT.mkdir(parents=True, exist_ok=True)

    df = load(tournaments)
    idata = fit_hier(df, target_accept)
    post = idata.posterior.to_dataset().stack(s=('chain', 'draw'))
    draws = pd.DataFrame({'mu': post['mu'].values, 'sigma_rot': post['sigma_rot'].values,
                          'sigma_opp': post['sigma_opp'].values,
                          'c_albert': post['c_albert'].values,
                          **{f'a_rot[{r}]': post['a_rot'].values[i]
                             for i, r in enumerate(C.ROTATIONS)},
                          **{f'b_opp[{o}]': post['b_opp'].values[i]
                             for i, o in enumerate(post['b_opp'].coords['opponent'].values)}})
    draws.to_csv(OUT / 'draws.csv', index=False)

    summ = az.summary(idata, var_names=['mu', 'sigma_rot', 'sigma_opp', 'c_albert', 'p_rot'],
                      ci_prob=0.8)
    summ.to_csv(OUT / 'summary.csv')

    p = idata.posterior.to_dataset()['p_rot'].stack(s=('chain', 'draw')).values      # (6, S)
    weakest = np.bincount(p.argmin(0), minlength=6) / p.shape[1]
    raw = df.groupby('rotation')[['won_receive', 'n']].sum().loc[C.ROTATIONS]
    tab = pd.DataFrame(dict(
        rotation=C.ROTATIONS, sideouts=raw.won_receive.values, rallies=raw.n.values,
        raw_rate=(raw.won_receive / raw.n).values,
        post_mean=p.mean(1), lo80=np.quantile(p, 0.1, 1), hi80=np.quantile(p, 0.9, 1),
        p_weakest=weakest))
    tab.to_csv(OUT / 'rotations.csv', index=False)

    # posterior predictive check: per-rotation total sideouts
    ppy = idata.posterior_predictive.to_dataset()['y'].stack(s=('chain', 'draw')).values  # (rows, S)
    idx = pd.Categorical(df.rotation, categories=C.ROTATIONS).codes
    ppc = np.stack([ppy[idx == r].sum(0) for r in range(6)])
    ppc_p = [(ppc[r] >= raw.won_receive.values[r]).mean() for r in range(6)]
    # spread across rotations: observed range of raw rates vs replicated
    rep_range = np.ptp(ppc / raw.n.values[:, None], axis=0)
    obs_range = np.ptp(tab.raw_rate)

    bic = bic_table(df)
    bic.to_csv(OUT / 'bic.csv', index=False)
    loo = az.loo(idata)

    meta = dict(
        n_sets=int(df.groupby(['tournament', 'match', 'set']).ngroups),
        n_rallies=int(df.n.sum()),
        max_rhat=float(summ.r_hat.max()), min_ess_bulk=float(summ.ess_bulk.min()),
        divergences=int(idata.sample_stats.to_dataset().diverging.sum()),
        ppc_tail_p=dict(zip(C.ROTATIONS, map(float, ppc_p))),
        obs_range=float(obs_range), rep_range_median=float(np.median(rep_range)),
        p_rep_range_ge_obs=float((rep_range >= obs_range).mean()),
        loo_elpd=float(loo.elpd), loo_se=float(loo.se), loo_p=float(loo.p),
        loo_pareto_k_gt_0p7=int((loo.pareto_k.values > 0.7).sum()),
    )
    (OUT / 'meta.json').write_text(json.dumps(meta, indent=2))

    # figure: raw vs posterior with 80% intervals
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    y = np.arange(6)[::-1]
    ax.hlines(y, tab.lo80, tab.hi80, color='#1f5fa8', lw=3, label='posterior 80% interval')
    ax.plot(tab.post_mean, y, 'o', color='#1f5fa8', label='posterior mean')
    ax.plot(tab.raw_rate, y, 'x', color='#c0392b', ms=7, label='raw split')
    ax.set_yticks(y, [f'{r}  (n={n})' for r, n in zip(tab.rotation, tab.rallies)], fontsize=7)
    ax.set_xlabel('sideout rate (avg opponent, Tengis setting)', fontsize=8)
    ax.tick_params(axis='x', labelsize=7)
    ax.legend(fontsize=6, loc='lower right', frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / 'rotations.pdf')
    fig.savefig(OUT / 'rotations.png', dpi=200)

    print(tab.round(3).to_string(index=False))
    print(bic.round(1).to_string(index=False))
    print(json.dumps(meta, indent=2))

    if args.preregister:
        preregister(idata, df)


def preregister(idata, df):
    """Predictive intervals for each rotation's observed sideout rate at the next
    tournaments (SIUE 7 Nov, SLU 14 Nov), for a new opponent, Tengis setting, at the
    per-rotation rally count implied by the current data's rallies-per-set."""
    PREREG.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)
    post = idata.posterior.to_dataset().stack(s=('chain', 'draw'))
    S = post.sizes['s']
    n_sets = df.groupby(['tournament', 'match', 'set']).ngroups
    per_set = df.groupby('rotation').n.sum().loc[C.ROTATIONS].values / n_sets
    rows = []
    for k, sets_ahead in [('per 10 sets', 10), ('per 20 sets', 20)]:
        n = np.maximum(1, np.round(per_set * sets_ahead)).astype(int)
        for r, rot in enumerate(C.ROTATIONS):
            # new opponent drawn per rally-block of ~2 sets (a match)
            matches = max(1, sets_ahead // 2)
            b = rng.normal(0, post['sigma_opp'].values[None, :], size=(matches, S))
            eta = post['mu'].values + post['a_rot'].values[r] + b
            pm_ = 1 / (1 + np.exp(-eta))
            split = np.diff(np.linspace(0, n[r], matches + 1).round().astype(int))
            y = sum(rng.binomial(split[j], pm_[j]) for j in range(matches))
            rate = y / n[r]
            rows.append(dict(horizon=k, rotation=rot, rallies=int(n[r]),
                             lo50=np.quantile(rate, .25), hi50=np.quantile(rate, .75),
                             lo80=np.quantile(rate, .1), hi80=np.quantile(rate, .9),
                             median=np.median(rate)))
    out = pd.DataFrame(rows)
    path = PREREG / f'{date.today().isoformat()}_q1_sideout.csv'
    out.to_csv(path, index=False)
    print(out.round(3).to_string(index=False))
    print(f'wrote {path.relative_to(C.ROOT)}')


if __name__ == '__main__':
    main()
