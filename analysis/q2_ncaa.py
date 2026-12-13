"""Q2: how does my game compare with the NCAA setters I model my play on?

    python -m analysis.q2_ncaa

Data: data/external/ncaa_setters.csv, one row per setter-season, copied by hand from
official team stats pages (URL in `source`). NCAA box scores report season totals and
sets played but not serve or set attempts, so every comparison is per set.

With a handful of named setters there is no population to model, so each setter-season
(and me) gets its own rate. For a count y over s sets, y ~ Poisson(lambda * s) and the
Jeffreys prior lambda ~ Gamma(1/2, 0) give the exact posterior Gamma(y + 1/2, s): no MCMC.
Reported per metric: my posterior rate and P(my rate > theirs). Hitting percentage uses
(kills, errors, other) ~ Multinomial(attempts, .) with a Dirichlet(1/2) prior.

My rates use the fall 2026 sets I set (`sets.setter == 'Tengis'`).
Caveats for the write-up: club opponents are weaker (inflating my aces, deflating
errors); my team's rallies per set differ from an NCAA program's; each NCAA row is one
season of one player. Read as a reference point for my playing style, not a grade.

Writes results/q2/{rates.csv, comparison.csv, summary.json, setters.png/pdf}.
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from vb import config as C

EXT = C.ROOT / 'data' / 'external' / 'ncaa_setters.csv'
OUT = C.ROOT / 'results' / 'q2'
SEED = 5105
D = 20_000
PER_SET = ['assists', 'aces', 'service_errors', 'digs']
LABEL = dict(assists='assists / set', aces='aces / set', service_errors='service errors / set',
             digs='digs / set', hit_pct='hitting pct')


def mine():
    p = pd.read_csv(C.TIDY / 'players.csv')
    s = pd.read_csv(C.TIDY / 'sets.csv')
    s = s[(s.season == 'fall-2026') & (s.setter == 'Tengis')]
    p = p.merge(s[['tournament', 'match', 'set']], on=['tournament', 'match', 'set'])
    q = p[p.player == 'Tengis'].groupby('metric').value.sum()
    return dict(player='Tengis (club)', season='fall 2026', sets=len(s),
                assists=int(q.assists), aces=int(q.aces), service_errors=int(q.service_errors),
                digs=int(q.digs), kills=int(q.kills), attack_errors=int(q.attack_errors),
                attempts=int(q.att_total))


def draws(r, rng):
    out = {m: rng.gamma(r[m] + 0.5, 1 / r['sets'], D) for m in PER_SET}
    k, e = r['kills'], r['attack_errors']
    pk = rng.dirichlet([k + .5, e + .5, r['attempts'] - k - e + .5], D)
    out['hit_pct'] = pk[:, 0] - pk[:, 1]
    out['ace_error'] = out['aces'] / out['service_errors']
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    ncaa = pd.read_csv(EXT)
    me = mine()
    rows = [me] + ncaa.assign(player=ncaa.player + ' (' + ncaa.team + ')').to_dict('records')
    post = {}
    rates = []
    for r in rows:
        key = f"{r['player']} {r['season']}"
        post[key] = draws(r, rng)
        rates.append(dict(setter=key, sets=r['sets'], **{
            m: v for mm in list(PER_SET) + ['hit_pct', 'ace_error'] for m, v in (
                (mm, post[key][mm].mean()), (mm + '_lo', np.quantile(post[key][mm], .1)),
                (mm + '_hi', np.quantile(post[key][mm], .9)))}))
    rates = pd.DataFrame(rates)
    mk = next(iter(post))
    comp = [dict(vs=k, metric=m, p_me_higher=float((post[mk][m] > post[k][m]).mean()))
            for k in list(post)[1:] for m in list(PER_SET) + ['hit_pct', 'ace_error']]
    comp = pd.DataFrame(comp)
    pd.set_option('display.width', 220)
    print(rates[['setter', 'sets'] + list(PER_SET) + ['hit_pct', 'ace_error']].round(3).to_string(index=False))
    print(comp.pivot(index='vs', columns='metric', values='p_me_higher').round(3))
    rates.to_csv(OUT / 'rates.csv', index=False)
    comp.to_csv(OUT / 'comparison.csv', index=False)
    (OUT / 'summary.json').write_text(json.dumps(dict(me=me, n_ncaa_rows=len(ncaa)), indent=2))
    figure(rates)


def figure(rates):
    mets = ['aces', 'service_errors', 'assists', 'hit_pct']
    fig, axes = plt.subplots(1, 4, figsize=(10, 2.6), sharey=True)
    y = np.arange(len(rates))[::-1]
    for ax, m in zip(axes, mets):
        col = ['#c05621' if s.startswith('Tengis') else '#2b6cb0' for s in rates.setter]
        ax.hlines(y, rates[m + '_lo'], rates[m + '_hi'], color=col, lw=2.5)
        ax.scatter(rates[m], y, color=col, s=22, zorder=3)
        ax.set_title(LABEL[m], fontsize=9)
        ax.grid(axis='x', color='0.92')
        ax.spines[['top', 'right']].set_visible(False)
        ax.tick_params(labelsize=8)
    axes[0].set_yticks(y, rates.setter, fontsize=8)
    fig.text(0.99, 0.0, 'posterior mean and 80% interval; per-set rates', ha='right', fontsize=7.5, color='0.4')
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(OUT / f'setters.{ext}', dpi=200, bbox_inches='tight')


if __name__ == '__main__':
    main()
