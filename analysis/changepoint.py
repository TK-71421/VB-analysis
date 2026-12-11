"""Did my service error rate change, and when? Exact Bayesian changepoint analysis.

    python -m analysis.changepoint

Units, in time order: spring 2026 (four tournaments pooled, since their dates are not
recorded), Boilermaker, Bear Classic, Cougar Clash (7 Nov), Billiken Bash (14 Nov).
Within a regime the error rate is constant: errors ~ Binomial(serves, e), e ~ Beta(1,1).
Conjugacy gives each model's marginal likelihood in closed form, so the posterior over
changepoint locations is exact (no MCMC):

    p(data | regimes) = prod_units C(n_u, y_u) * prod_regimes B(1 + Y_k, 1 + N_k - Y_k)

Models: 0, 1 or 2 changepoints, every location equally likely a priori, and each number
of changepoints given prior probability 1/3. BIC (maximum likelihood, one parameter per
regime rate plus one per changepoint) is reported alongside, as in the proposal.

The behaviour log (log/behavior.md) records two changes: more aggressive serving from
the start of fall, and situational serve choice at the two November tournaments.
Writes results/changepoint/{models.csv, units.csv, summary.json}.
"""
import itertools
import json

import numpy as np
import pandas as pd
from scipy.special import betaln, gammaln

from vb import config as C

OUT = C.ROOT / 'results' / 'changepoint'
ORDER = [('spring 2026', ['d1_crossover_2026', 'd2_invite_2026', 'conference_2026', 'nationals_2026']),
         ('Boilermaker', ['boilermaker_2026']), ('Bear Classic', ['bear_2026']),
         ('Cougar Clash', ['cougar_2026']), ('Billiken Bash', ['billiken_2026'])]
SERVES = ['aces', 'serve_1', 'serve_2', 'serve_3', 'service_errors']


def units():
    p = pd.read_csv(C.TIDY / 'players.csv')
    p = p[(p.player == 'Tengis') & p.metric.isin(SERVES)]
    rows = []
    for name, tids in ORDER:
        q = p[p.tournament.isin(tids)].groupby('metric').value.sum()
        n = int(q[SERVES].sum())
        rows.append(dict(unit=name, serves=n, errors=int(q.service_errors), aces=int(q.aces)))
    u = pd.DataFrame(rows)
    u['error_rate'] = u.errors / u.serves
    u['ace_rate'] = u.aces / u.serves
    return u


def log_choose(n, k):
    return gammaln(n + 1) - gammaln(k + 1) - gammaln(n - k + 1)


def regimes(cuts, K):
    edges = [0, *cuts, K]
    return [list(range(a, b)) for a, b in zip(edges, edges[1:])]


def evaluate(u, col='errors'):
    y, n = u[col].to_numpy(), u.serves.to_numpy()
    K, N = len(u), n.sum()
    const = log_choose(n, y).sum()
    rows = []
    for k in (0, 1, 2):
        locs = list(itertools.combinations(range(1, K), k))
        for cuts in locs:
            regs = regimes(cuts, K)
            Y = [y[r].sum() for r in regs]
            M = [n[r].sum() for r in regs]
            log_ml = const + sum(betaln(1 + a, 1 + m - a) for a, m in zip(Y, M))   # B(1,1) = 1
            rates = [a / m for a, m in zip(Y, M)]
            loglik = const + sum(a * np.log(r) + (m - a) * np.log(1 - r) if 0 < r < 1 else 0
                                 for a, m, r in zip(Y, M, rates))
            params = len(regs) + k
            rows.append(dict(
                changepoints=k,
                split=' | '.join('+'.join(u.unit[i] for i in r) for r in regs),
                rates=' | '.join(f'{r:.1%}' for r in rates),
                log_marglik=log_ml, log_prior=np.log(1 / 3) - np.log(len(locs)),
                bic=params * np.log(N) - 2 * loglik))
    m = pd.DataFrame(rows)
    lp = m.log_marglik + m.log_prior
    m['posterior'] = np.exp(lp - np.logaddexp.reduce(lp))
    return m.sort_values('posterior', ascending=False).reset_index(drop=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    u = units()
    err = evaluate(u, 'errors')
    ace = evaluate(u, 'aces')
    u.to_csv(OUT / 'units.csv', index=False)
    err.to_csv(OUT / 'models_errors.csv', index=False)
    ace.to_csv(OUT / 'models_aces.csv', index=False)

    def by_k(m):
        return {int(k): float(g.posterior.sum()) for k, g in m.groupby('changepoints')}

    K = len(u)
    # posterior probability of a change between each consecutive pair of units
    boundary = {}
    for b in range(1, K):
        mask = err.split.apply(lambda s: s.count('|') > 0 and _has_cut(s, u, b))
        boundary[f'{u.unit[b - 1]} -> {u.unit[b]}'] = float(err.posterior[mask].sum())
    cut_sets = err.split.apply(lambda s: set(np.cumsum([len(p.split('+')) for p in s.split(' | ')])[:-1]))
    fall = cut_sets.apply(lambda c: 1 in c)                 # spring -> first fall tournament
    nov = cut_sets.apply(lambda c: bool(c & {3, 4}))        # into or between the Nov tournaments
    summary = dict(
        units=u.round(3).to_dict('records'),
        errors_p_change_spring_to_fall=float(err.posterior[fall].sum()),
        errors_p_change_after_october=float(err.posterior[nov].sum()),
        errors_p_both=float(err.posterior[fall & nov].sum()),
        errors_p_number_of_changepoints=by_k(err),
        errors_p_change_at_boundary=boundary,
        errors_best=err.head(3)[['split', 'rates', 'posterior', 'bic']].to_dict('records'),
        errors_best_bic=err.sort_values('bic').head(1)[['split', 'rates', 'bic']].to_dict('records'),
        aces_p_number_of_changepoints=by_k(ace),
        aces_best=ace.head(2)[['split', 'rates', 'posterior']].to_dict('records'),
    )
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(u.round(3).to_string(index=False))
    print(err.head(8).round(3).to_string(index=False))
    print(json.dumps({k: summary[k] for k in summary if k != 'units'}, indent=2))


def _has_cut(split, u, b):
    """True if the model's regime boundaries include the one before unit b."""
    sizes = [len(part.split('+')) for part in split.split(' | ')]
    return b in np.cumsum(sizes)[:-1]


if __name__ == '__main__':
    main()
