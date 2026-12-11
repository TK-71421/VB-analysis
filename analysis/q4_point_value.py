"""Q4 (framework): what is a unit of each skill worth in points per set?

    python -m analysis.q4_point_value

Unit: one fall 2026 set (n = 47). Outcome: the share of charted rallies we won,
points_for ~ Binomial(points_for + points_against, p), with

    logit p = beta_0 + sum_j beta_j * x_j (standardised) + sigma_opp * w[opponent]

Set-level team predictors, all built from the player sheets:
    pass_avg   mean reception rating (0-3)                    "upstream"
    in_sys     share of attacks that were in system           "upstream"
    ace_rate   aces / serves
    serr_rate  service errors / serves
    hit_eff    (kills - attack errors) / attacks              "terminal"

Two models: `upstream` (pass_avg, in_sys, ace_rate, serr_rate) and `full` (+ hit_eff).
Aces, service errors, kills and attack errors are themselves points, so their
coefficients are partly accounting identity; pass rating and in-system rate are not.
The point value of a skill is the posterior change in expected points per set
(at the average set's rally count) for a realistic step in that skill. Multiplying by
the team's gap to the NCAA elite threshold (it already
clears every baseline) gives a descriptive practice-priority ranking;
nothing here is causal (opponent quality drives both the predictors and the outcome).

Writes results/q4/{sets.csv, coefs.csv, summary.json}.
"""
import json

import arviz as az
import numpy as np
import pandas as pd
import pymc as pm

from vb import config as C

OUT = C.ROOT / 'results' / 'q4'
SEED = 5105
STEP = dict(pass_avg=0.1, in_sys=0.05, ace_rate=0.02, serr_rate=-0.05, hit_eff=0.05)
# NCAA D1 elite thresholds (CLAUDE.md sec. 4). The team already clears every baseline
# (pass 2.20, aces 10%, service errors 19%, hitting .299), so gaps are measured to elite.
TARGET = dict(pass_avg=2.35, ace_rate=0.12, serr_rate=0.14, hit_eff=0.325)
MODELS = dict(upstream=['pass_avg', 'in_sys', 'ace_rate', 'serr_rate'],
              full=['pass_avg', 'in_sys', 'ace_rate', 'serr_rate', 'hit_eff'])


def load():
    p = pd.read_csv(C.TIDY / 'players.csv')
    s = pd.read_csv(C.TIDY / 'sets.csv')
    p, s = p[p.season == 'fall-2026'], s[s.season == 'fall-2026']
    t = p.pivot_table(index=['tournament', 'match', 'set'], columns='metric', values='value',
                      aggfunc='sum').fillna(0)
    rcv = t[['rcv_0', 'rcv_1', 'rcv_2', 'rcv_3']]
    serves = t[['aces', 'serve_1', 'serve_2', 'serve_3', 'service_errors']].sum(axis=1)
    x = pd.DataFrame(dict(
        pass_avg=(rcv * [0, 1, 2, 3]).sum(axis=1) / rcv.sum(axis=1),
        in_sys=t.att_in / t.att_total,
        ace_rate=t.aces / serves,
        serr_rate=t.service_errors / serves,
        hit_eff=(t.kills - t.attack_errors) / t.att_total,
        receptions=rcv.sum(axis=1), serves=serves)).reset_index()
    d = s.merge(x, on=['tournament', 'match', 'set'])
    d['opp'] = d.tournament + ':' + d.match.str.replace(r' (Pool|Bracket)$', '', regex=True)
    d['rallies'] = d.points_for + d.points_against
    return d


def fit(d, cols):
    X = d[cols].to_numpy()
    mu, sd = X.mean(0), X.std(0)
    Z = (X - mu) / sd
    o_idx, opps = pd.factorize(d.opp, sort=True)
    with pm.Model(coords=dict(x=cols, opp=opps)) as m:
        b0 = pm.Normal('b0', 0, 1)
        beta = pm.Normal('beta', 0, 0.5, dims='x')
        s_opp = pm.HalfNormal('sigma_opp', 0.5)
        w = pm.Normal('w', 0, 1, dims='opp')
        eta = b0 + pm.math.dot(Z, beta) + s_opp * w[o_idx]
        pm.Binomial('y', n=d.rallies.to_numpy(), p=pm.math.invlogit(eta),
                    observed=d.points_for.to_numpy())
        idata = pm.sample(2000, tune=1500, chains=4, cores=1, target_accept=0.95,
                          random_seed=SEED, idata_kwargs=dict(log_likelihood=True),
                          progressbar=False)
    return idata, mu, sd


def flat(idata, name):
    x = np.asarray(idata.posterior[name])
    return x.reshape(-1, *x.shape[2:])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = load()
    d.to_csv(OUT / 'sets.csv', index=False)
    print(len(d), 'sets;', 'mean rallies', d.rallies.mean().round(1))
    print(d[sum(MODELS.values(), [])[:5]].describe().round(3))
    print('correlations\n', d[MODELS['full'] + ['won']].astype(float).corr().round(2))

    N = d.rallies.mean()
    out, loos, coefs = {}, {}, []
    for name, cols in MODELS.items():
        idata, mu, sd = fit(d, cols)
        s = az.summary(idata, var_names=['b0', 'beta', 'sigma_opp'])
        print(name, '\n', s[['mean', 'sd', 'r_hat', 'ess_bulk']])
        loos[name] = az.loo(idata)
        b0, beta = flat(idata, 'b0'), flat(idata, 'beta')
        p0 = 1 / (1 + np.exp(-b0))
        for j, c in enumerate(cols):
            z_step = STEP[c] / sd[j]
            p1 = 1 / (1 + np.exp(-(b0 + beta[:, j] * z_step)))
            pts = N * (p1 - p0)                     # points per set for one step
            row = dict(model=name, x=c, step=STEP[c], pts_mean=pts.mean(),
                       pts_lo=np.quantile(pts, .1), pts_hi=np.quantile(pts, .9),
                       p_positive=(pts > 0).mean(), team_value=float(np.average(
                           d[c], weights=d.receptions if c == 'pass_avg' else d.serves
                           if c in ('ace_rate', 'serr_rate') else None)))
            if c in TARGET:
                gap = max((TARGET[c] - row['team_value']) / STEP[c], 0.0)   # steps to elite
                row['steps_to_elite'] = gap
                row['pts_to_elite'] = gap * row['pts_mean']
                row['pts_to_elite_lo'] = gap * row['pts_lo']
                row['pts_to_elite_hi'] = gap * row['pts_hi']
            coefs.append(row)
        out[name] = dict(divergences=int(np.asarray(idata.sample_stats['diverging']).sum()),
                         r_hat_max=float(s.r_hat.max()), ess_bulk_min=float(s.ess_bulk.min()),
                         elpd=float(loos[name].elpd), se=float(loos[name].se),
                         p_loo=float(loos[name].p),
                         max_k=float(np.max(loos[name].pareto_k.values)))
    coefs = pd.DataFrame(coefs)
    pd.set_option('display.width', 200)
    print(coefs.round(3).to_string(index=False))
    print(json.dumps(out, indent=1))
    coefs.to_csv(OUT / 'coefs.csv', index=False)
    (OUT / 'summary.json').write_text(json.dumps(dict(
        sets=len(d), mean_rallies=float(N), models=out,
        corr=d[MODELS['full']].corr().round(3).to_dict()), indent=2))


if __name__ == '__main__':
    main()
