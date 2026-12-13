"""Figures for the final report, built from saved results (no refitting).

    python -m final.figures

Same colour roles as the slides: blue = posterior / model, orange = raw data or me.
Writes final/figs/{q1.pdf, serving.pdf}; the report also uses results/q1_all/marginals.pdf,
results/heldout/locked_vs_observed.pdf and results/q3/hitters.pdf directly.
"""
import json
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from vb import config as C

OUT = C.ROOT / 'final' / 'figs'
R = C.ROOT / 'results'
BLUE, ORANGE, GRAY, INK, INK2 = '#257de0', '#f47230', '#b4b4b4', '#191919', '#666666'
SHORT = ['R1 Setter', 'R2 OH1', 'R3 MB1', 'R4 OPP', 'R5 OH2', 'R6 MB2']
PCT = matplotlib.ticker.PercentFormatter(1, decimals=0)

plt.rcParams.update({
    'font.size': 8.5, 'axes.edgecolor': GRAY, 'axes.labelcolor': INK2,
    'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False,
    'axes.spines.right': False, 'axes.titlesize': 9, 'axes.titleweight': 'bold',
    'axes.titlecolor': INK, 'axes.titlelocation': 'left', 'legend.frameon': False,
    'savefig.bbox': 'tight',
})


def save(fig, name):
    for ext in ('pdf', 'png'):
        fig.savefig(OUT / f'{name}.{ext}', dpi=220)
    plt.close(fig)


def fig_q1():
    t = pd.read_csv(R / 'q1_all' / 'rotations.csv')
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.3), gridspec_kw=dict(width_ratios=[1.3, 1, 1]))
    y = np.arange(6)[::-1]

    ax = axes[0]
    ax.hlines(y, t.lo80, t.hi80, color=BLUE, lw=3, alpha=.35)
    ax.plot(t.post_mean, y, 'o', color=BLUE, ms=5, label='posterior (80%)')
    ax.plot(t.raw_rate, y, 'D', color=ORANGE, ms=4.5, label='raw split')
    ax.set_yticks(y, [f'{s} ({n})' for s, n in zip(SHORT, t.rallies)])
    ax.set_xticks([.62, .65, .68, .71])
    ax.xaxis.set_major_formatter(PCT)
    ax.set_xlabel('sideout rate')
    ax.set_title('(a) Raw vs. posterior')
    ax.legend(loc='upper center', bbox_to_anchor=(.45, -.3), ncol=2, fontsize=7.5, handletextpad=.2)
    ax.grid(axis='x', color='#eeeeee'); ax.set_axisbelow(True)

    ax = axes[1]
    ax.barh(y, t.p_weakest, color=BLUE, height=.6)
    for yi, p in zip(y, t.p_weakest):
        ax.text(p + .01, yi, f'{p:.0%}', va='center', fontsize=7.5, color=INK)
    ax.axvline(1 / 6, color=GRAY, ls='--', lw=1)
    ax.text(1 / 6 + .01, 5.45, '1 in 6', color=INK2, fontsize=7.5)
    ax.set_yticks(y, [s.split()[0] for s in SHORT])
    ax.set_xlim(0, .4)
    ax.xaxis.set_major_formatter(PCT)
    ax.set_xlabel('P(weakest rotation)')
    ax.set_title('(b) P(weakest)')

    ax = axes[2]
    ybar = t.sideouts.mean()
    pp = np.linspace(.6, .72, 50)
    ax.plot(pp, ybar / pp, color=GRAY, lw=1.2, ls='--')
    ax.plot(t.raw_rate, t.rallies, 'D', color=ORANGE, ms=4.5)
    for s, x, n in zip(SHORT, t.raw_rate, t.rallies):
        ax.annotate(s.split()[0], (x, n), xytext=(4, 2), textcoords='offset points', fontsize=7.5)
    ax.xaxis.set_major_formatter(PCT)
    ax.set_xlabel('raw sideout rate')
    ax.set_ylabel('receive rallies')
    ax.set_title('(c) Trials vs. rate')
    fig.tight_layout(w_pad=1.2)
    save(fig, 'q1')


def fig_serving():
    cp = json.loads((R / 'changepoint' / 'summary.json').read_text())
    u = pd.DataFrame(cp['units'])
    q2 = pd.read_csv(R / 'q2' / 'rates.csv')
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.2), layout='constrained',
                             gridspec_kw=dict(width_ratios=[1.3, 1, 1]))

    ax = axes[0]
    x = np.arange(len(u))
    from scipy import stats
    ci = [stats.beta.ppf([.1, .9], e + 1, n - e + 1) for e, n in zip(u.errors, u.serves)]
    ax.vlines(x, [c[0] for c in ci], [c[1] for c in ci], color=ORANGE, lw=2.5, alpha=.4)
    ax.plot(x, u.error_rate, 'D', color=ORANGE, ms=4.5, label='per tournament (80%)')
    best = cp['errors_best'][0]
    rates = [float(r.strip('%')) / 100 for r in best['rates'].split(' | ')]
    groups = [len(g.split('+')) for g in best['split'].split(' | ')]
    start = 0
    for r, g in zip(rates, groups):
        ax.hlines(r, start - .3, start + g - 1 + .3, color=BLUE, lw=2,
                  label='most probable regimes' if start == 0 else None)
        start += g
    ax.set_xticks(x, ['spring', 'Boiler.', 'Bear', 'Cougar', 'Billiken'], rotation=30, ha='right')
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylabel('service error rate')
    ax.set_title('(a) My service errors over time')
    ax.set_ylim(0, .78)
    ax.legend(fontsize=7, loc='upper left', handletextpad=.3, ncol=1)

    lab = ['me, fall 2026 (club)' if s.startswith('Tengis') else
           re.sub(r' \(.*\)', '', s).split(' ', 1)[1] for s in q2.setter]
    y = np.arange(len(q2))[::-1]
    for ax, m, title in ((axes[1], 'aces', '(b) aces / set'), (axes[2], 'service_errors', '(c) service errors / set')):
        col = [ORANGE if s.startswith('Tengis') else BLUE for s in q2.setter]
        ax.hlines(y, q2[m + '_lo'], q2[m + '_hi'], color=col, lw=2.5, alpha=.5)
        ax.scatter(q2[m], y, color=col, s=14, zorder=3)
        ax.set_title(title)
        ax.grid(axis='x', color='#eeeeee'); ax.set_axisbelow(True)
    axes[1].set_yticks(y, lab)
    axes[2].set_yticks(y, [])
    save(fig, 'serving')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig_q1()
    fig_serving()


if __name__ == '__main__':
    main()
