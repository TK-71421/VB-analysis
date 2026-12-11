"""Q3: does my setting distribution track hitter efficiency?

    python -m analysis.q3_hitters

Data: fall 2026 sets I set (`sets.setter == 'Tengis'`), one row per hitter x set with
in-system attempts, out-of-system attempts, kills and attack errors. My own attacks are
dropped (a setter's dump is not part of the distribution he chooses).

The charting splits *attempts* by system but not kills or errors, so each row's outcome
counts mix the two systems. Each attack ends in {kill, error, in play}, with
probabilities that depend on hitter h and system j (in, out of system):

    eta_k[h, j] = alpha_k + delta_k * oos_j + tau_k * z_k[h] + omega_k * v_k[h] * oos_j
                  + sigma_opp * w[opp]                (k = kill, error; in play = 0)
    pi[h, j]    = softmax(eta_kill, eta_err, 0)
    (K, E, n - K - E)_{h,s} ~ Multinomial(n_{h,s}, (n_in pi[h, in] + n_oos pi[h, oos]) / n)

The mixture likelihood is the multinomial with the attempt-weighted average probability:
exact in its mean, slightly over-dispersed relative to the true sum of two multinomials.
Hitter-specific system effects (v) are identified only through set-to-set variation in a
hitter's in/out mix, so they are heavily shrunk; model `shared` drops them (omega = 0)
and the two are compared by LOO.

Efficiency is the usual (kills - errors) / attempts, i.e. pi_kill - pi_err, reported at
an average opponent. The descriptive question "does usage track efficiency?" is answered
by the posterior of the rank correlation between in-system share and in-system
efficiency, and by P(e_a > e_b) for pairs. An *optimal* distribution is not estimated:
it needs efficiency as a function of usage (blockers adapt), which these data cannot
identify.

Writes results/q3/{hitters.csv, pairs.csv, summary.json, hitters.png/pdf}.
"""
import json
import sys

import arviz as az
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymc as pm
import pytensor.tensor as pt
from scipy import stats

from vb import config as C

OUT = C.ROOT / 'results' / 'q3'
SEED = 5105
MIN_ATT = 20          # hitters reported individually; all hitters are fitted
SETTER = 'Tengis'


def load():
    p = pd.read_csv(C.TIDY / 'players.csv')
    s = pd.read_csv(C.TIDY / 'sets.csv')
    p = p[(p.season == 'fall-2026') & p.metric.isin(['att_in', 'att_oos', 'kills', 'attack_errors'])]
    w = (p.pivot_table(index=['tournament', 'match', 'set', 'player'], columns='metric',
                       values='value', aggfunc='sum').fillna(0).reset_index())
    w = w.merge(s[['tournament', 'match', 'set', 'setter']], on=['tournament', 'match', 'set'])
    w = w[(w.setter == SETTER) & (w.player != SETTER)]
    w['n'] = w.att_in + w.att_oos
    w = w[w.n > 0].copy()
    for c in ['att_in', 'att_oos', 'kills', 'attack_errors', 'n']:
        w[c] = w[c].astype(int)
    w['opp'] = w.tournament + ':' + w.match.str.replace(r' (Pool|Bracket)$', '', regex=True)
    return w.reset_index(drop=True)


def fit(w, hitter_system=True):
    h_idx, hitters = pd.factorize(w.player, sort=True)
    o_idx, opps = pd.factorize(w.opp, sort=True)
    H, O = len(hitters), len(opps)
    f_in = (w.att_in / w.n).to_numpy()
    obs = np.c_[w.kills, w.attack_errors, w.n - w.kills - w.attack_errors]
    with pm.Model(coords=dict(hitter=hitters, opp=opps, outcome=['kill', 'error'], cat=['kill', 'error', 'in_play'])) as m:
        alpha = pm.Normal('alpha', 0, 1, dims='outcome')
        delta = pm.Normal('delta', 0, 1, dims='outcome')
        tau = pm.HalfNormal('tau', 0.5, dims='outcome')
        z = pm.Normal('z', 0, 1, dims=('hitter', 'outcome'))
        sigma_opp = pm.HalfNormal('sigma_opp', 0.5, dims='outcome')
        wo = pm.Normal('w', 0, 1, dims=('opp', 'outcome'))
        u = pm.Deterministic('u', tau * z, dims=('hitter', 'outcome'))
        if hitter_system:
            omega = pm.HalfNormal('omega', 0.5, dims='outcome')
            v = pm.Normal('v', 0, 1, dims=('hitter', 'outcome'))
            dh = pm.Deterministic('delta_h', delta + omega * v, dims=('hitter', 'outcome'))
        else:
            dh = pm.Deterministic('delta_h', pt.zeros((H, 2)) + delta, dims=('hitter', 'outcome'))

        def probs(eta):
            e = pt.concatenate([eta, pt.zeros((eta.shape[0], 1))], axis=1)
            return pt.special.softmax(e, axis=1)

        b = sigma_opp * wo
        eta_in = alpha + u[h_idx] + b[o_idx]
        eta_oos = eta_in + dh[h_idx]
        pi = f_in[:, None] * probs(eta_in) + (1 - f_in[:, None]) * probs(eta_oos)
        pm.Multinomial('y', n=w.n.to_numpy(), p=pi, observed=obs)

        # average-opponent outcome probabilities, per hitter and system
        pm.Deterministic('pi_in', probs(alpha + u), dims=('hitter', 'cat'))
        pm.Deterministic('pi_oos', probs(alpha + u + dh), dims=('hitter', 'cat'))
        idata = pm.sample(2000, tune=1500, chains=4, cores=1, target_accept=0.95,
                          random_seed=SEED, idata_kwargs=dict(log_likelihood=True),
                          progressbar=False)
        pm.sample_posterior_predictive(idata, extend_inferencedata=True, random_seed=SEED,
                                       progressbar=False)
    return idata, hitters


def draws(idata, name):
    x = np.asarray(idata.posterior[name])            # chain, draw, ...
    return x.reshape(-1, *x.shape[2:])


def main():
    if '--figure' in sys.argv:            # redraw from saved results only
        return figure(pd.read_csv(OUT / 'hitters.csv'))
    OUT.mkdir(parents=True, exist_ok=True)
    w = load()
    print(f'{len(w)} hitter-set rows, {w.n.sum()} attacks, {w.player.nunique()} hitters, '
          f'{w.groupby(["tournament", "match", "set"]).ngroups} sets')

    fits = {}
    for name, hs in (('hitter_system', True), ('shared', False)):
        idata, hitters = fit(w, hs)
        fits[name] = idata
        s = az.summary(idata, var_names=['alpha', 'delta', 'tau', 'sigma_opp'])
        print(name, '\n', s[['mean', 'sd', 'r_hat', 'ess_bulk']])
    comp = {k: az.loo(v) for k, v in fits.items()}
    for k, l in comp.items():
        print(k, 'elpd', round(float(l.elpd), 1), 'se', round(float(l.se), 1),
              'p', round(float(l.p), 1), 'max k', round(float(np.max(l.pareto_k.values)), 2))
    chosen = 'hitter_system'
    idata = fits[chosen]

    # diagnostics for the chosen fit
    s = az.summary(idata, var_names=['alpha', 'delta', 'tau', 'sigma_opp', 'omega', 'z', 'v', 'w'])
    div = int(np.asarray(idata.sample_stats['diverging']).sum())

    pin, poos = draws(idata, 'pi_in'), draws(idata, 'pi_oos')      # draws x H x 3
    e_in = pin[:, :, 0] - pin[:, :, 1]
    e_oos = poos[:, :, 0] - poos[:, :, 1]

    tot = w.groupby('player')[['att_in', 'att_oos', 'kills', 'attack_errors', 'n']].sum().loc[hitters]
    tot['share_in'] = tot.att_in / tot.att_in.sum()
    tot['share_oos'] = tot.att_oos / tot.att_oos.sum()
    tot['raw_eff'] = (tot.kills - tot.attack_errors) / tot.n
    keep = (tot.n >= MIN_ATT).to_numpy()

    rows = []
    for i, h in enumerate(hitters):
        rows.append(dict(
            hitter=h, attempts=int(tot.n.iloc[i]), att_in=int(tot.att_in.iloc[i]),
            att_oos=int(tot.att_oos.iloc[i]), share_in=tot.share_in.iloc[i],
            share_oos=tot.share_oos.iloc[i], raw_eff=tot.raw_eff.iloc[i],
            eff_in_mean=e_in[:, i].mean(), eff_in_lo=np.quantile(e_in[:, i], .1),
            eff_in_hi=np.quantile(e_in[:, i], .9),
            eff_oos_mean=e_oos[:, i].mean(), eff_oos_lo=np.quantile(e_oos[:, i], .1),
            eff_oos_hi=np.quantile(e_oos[:, i], .9),
            kill_in=pin[:, i, 0].mean(), err_in=pin[:, i, 1].mean(),
            reported=bool(keep[i])))
    hit = pd.DataFrame(rows).sort_values('attempts', ascending=False)

    # P(best in-system), among reported hitters
    ki = np.where(keep)[0]
    best = np.bincount(np.argmax(e_in[:, ki], axis=1), minlength=len(ki)) / len(e_in)
    hit['p_best_in'] = hit.hitter.map(dict(zip(hitters[ki], best)))

    # does in-system usage track in-system efficiency? rank correlation per draw
    share = tot.share_in.to_numpy()[ki]
    rho = np.array([stats.spearmanr(share, d).statistic for d in e_in[:, ki]])
    rho_raw = stats.spearmanr(share, (tot.raw_eff.to_numpy())[ki]).statistic

    # pairwise P(e_a > e_b), in system
    pairs = []
    for a in ki:
        for b in ki:
            if a != b:
                pairs.append(dict(a=hitters[a], b=hitters[b],
                                  p_in=float((e_in[:, a] > e_in[:, b]).mean()),
                                  p_oos=float((e_oos[:, a] > e_oos[:, b]).mean())))
    pairs = pd.DataFrame(pairs)

    # reallocation: move 10% of in-system sets from the most-used hitter to each other
    # hitter, holding efficiencies fixed (optimistic: ignores blockers adapting)
    top = int(ki[np.argmax(share)])
    realloc = {hitters[b]: dict(
        gain_per_100=float((10 * (e_in[:, b] - e_in[:, top])).mean()),
        p_gain=float((e_in[:, b] > e_in[:, top]).mean())) for b in ki if b != top}

    # posterior predictive check: spread of per-hitter raw efficiency (reported hitters)
    yrep = np.asarray(idata.posterior_predictive['y'])
    yrep = yrep.reshape(-1, *yrep.shape[2:])                      # draws x rows x 3
    hi = pd.factorize(w.player, sort=True)[0]
    M = np.zeros((len(hitters), len(w)))
    M[hi, np.arange(len(w))] = 1
    K, E = yrep[:, :, 0] @ M.T, yrep[:, :, 1] @ M.T
    eff_rep = (K - E) / tot.n.to_numpy()
    spread_rep = np.ptp(eff_rep[:, ki], axis=1)
    spread_obs = float(np.ptp(tot.raw_eff.to_numpy()[ki]))

    pd.set_option('display.width', 200)
    print(hit.round(3).to_string(index=False))
    print('rho share~eff_in: mean', rho.mean().round(2), '80%', np.quantile(rho, [.1, .9]).round(2),
          'P(rho>0)', (rho > 0).mean().round(3), 'raw', round(rho_raw, 2))
    print('realloc from', hitters[top], realloc)
    print('spread obs', round(spread_obs, 3), 'P(rep wider)', (spread_rep >= spread_obs).mean())

    hit.to_csv(OUT / 'hitters.csv', index=False)
    pairs.to_csv(OUT / 'pairs.csv', index=False)
    summary = dict(
        rows=len(w), attacks=int(w.n.sum()), sets=int(w.groupby(['tournament', 'match', 'set']).ngroups),
        hitters=len(hitters), chosen=chosen, divergences=div,
        r_hat_max=float(s.r_hat.max()), ess_bulk_min=float(s.ess_bulk.min()),
        loo={k: dict(elpd=float(l.elpd), se=float(l.se), p=float(l.p),
                     max_k=float(np.max(l.pareto_k.values))) for k, l in comp.items()},
        delta={k: dict(mean=float(v.mean()), lo=float(np.quantile(v, .1)), hi=float(np.quantile(v, .9)))
               for k, v in zip(['kill', 'error'], draws(idata, 'delta').T)},
        tau={k: float(v.mean()) for k, v in zip(['kill', 'error'], draws(idata, 'tau').T)},
        omega={k: float(v.mean()) for k, v in zip(['kill', 'error'], draws(idata, 'omega').T)},
        team_eff_in=float(np.average(e_in[:, ki], axis=1, weights=share).mean()),
        rho=dict(mean=float(rho.mean()), lo=float(np.quantile(rho, .1)), hi=float(np.quantile(rho, .9)),
                 p_pos=float((rho > 0).mean()), raw=float(rho_raw)),
        most_used=str(hitters[top]), realloc=realloc,
        ppc_spread=dict(observed=spread_obs, p_rep_wider=float((spread_rep >= spread_obs).mean())))
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    figure(hit)


def figure(hit):
    h = hit[hit.reported].sort_values('eff_in_mean')
    y = np.arange(len(h))
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True, sharex=True)
    for ax, sys, share, title in ((axes[0], 'in', 'share_in', 'In system'),
                                  (axes[1], 'oos', 'share_oos', 'Out of system')):
        m, lo, hi = h[f'eff_{sys}_mean'], h[f'eff_{sys}_lo'], h[f'eff_{sys}_hi']
        ax.hlines(y, lo, hi, color='#2b6cb0', lw=2.5)
        ax.plot(m, y, 'o', color='#2b6cb0', ms=6, label='posterior mean, 80% interval')
        ax.set_title(title, fontsize=10)
        ax.set_xlabel('efficiency (kills − errors) / attempts')
        ax.axvline(0, color='0.75', lw=0.8)
        for yi, (s, n) in enumerate(zip(h[share], h[f'att_{sys}'])):
            ax.annotate(f'{s:.0%} ({n})', (1.0, yi), xycoords=('axes fraction', 'data'),
                        xytext=(4, 0), textcoords='offset points', va='center', fontsize=8,
                        color='0.3', annotation_clip=False)
        ax.grid(axis='x', color='0.92')
        ax.spines[['top', 'right']].set_visible(False)
    axes[0].plot(h.raw_eff, y, 'x', color='0.45', ms=6, label='raw, both systems')
    axes[0].set_yticks(y, h.hitter)
    hs, ls = axes[0].get_legend_handles_labels()
    fig.legend(hs + [plt.Line2D([], [], ls='none')], ls + ['right labels: share of attempts in my sets (count)'],
               loc='lower center', ncol=3, fontsize=8, frameon=False)
    fig.tight_layout(w_pad=4.5, rect=(0, .08, 1, 1))
    for ext in ('png', 'pdf'):
        fig.savefig(OUT / f'hitters.{ext}', dpi=200, bbox_inches='tight')


if __name__ == '__main__':
    main()
