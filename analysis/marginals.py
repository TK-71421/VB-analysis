"""Marginal posterior distributions from the MCMC samples (professor's question).

    python -m analysis.marginals

Left: each rotation's sideout rate theta_r = invlogit(mu + a_r), fit on the 21 October
sets (light, the locked 27 Nov fit) and on all 47 fall sets (dark). Middle and right:
the two scale parameters, prior vs. both posteriors. Reads results/q1/draws.csv and
results/q1_all/draws.csv; writes results/q1_all/marginals.{png,pdf}.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import expit

from vb import config as C

BLUE, LIGHT, ORANGE, GRAY, INK, INK2 = '#257de0', '#a9cbf2', '#f47230', '#9a9a9a', '#191919', '#666666'
SHORT = ['R1 Setter', 'R2 OH1', 'R3 MB1', 'R4 OPP', 'R5 OH2', 'R6 MB2']
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#b4b4b4', 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.labelcolor': INK2, 'legend.frameon': False})


def kde(x, grid):
    return stats.gaussian_kde(x)(grid)


def main():
    early = pd.read_csv(C.ROOT / 'results' / 'q1' / 'draws.csv')
    full = pd.read_csv(C.ROOT / 'results' / 'q1_all' / 'draws.csv')
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), gridspec_kw=dict(width_ratios=[1.5, 1, 1]))

    ax = axes[0]
    grid = np.linspace(.52, .82, 400)
    for i, rot in enumerate(C.ROTATIONS):
        base = (5 - i) * 1.0
        for d, col, z in ((early, LIGHT, 1), (full, BLUE, 2)):
            th = expit(d['mu'] + d[f'a_rot[{rot}]'])
            dens = kde(th, grid)
            dens = dens / dens.max() * 0.9
            ax.fill_between(grid, base, base + dens, color=col, alpha=.85 if z == 2 else .6,
                            lw=0, zorder=z)
    ax.set_yticks(np.arange(6)[::-1] + .3, SHORT)
    ax.tick_params(axis='y', length=0)
    ax.spines['left'].set_visible(False)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlabel('Sideout rate vs. average opponent')
    ax.set_title('Rotation sideout rates', loc='left', fontweight='bold', color=INK)

    for ax, par, title in ((axes[1], 'sigma_rot', r'$\sigma_{\mathrm{rot}}$: spread between rotations'),
                           (axes[2], 'sigma_opp', r'$\sigma_{\mathrm{opp}}$: spread between opponents')):
        g = np.linspace(0, 1.0, 400)
        ax.plot(g, stats.halfnorm(scale=.5).pdf(g), color=GRAY, ls='--', lw=1.5)
        # reflect at 0 so the KDE is not biased down at the boundary
        for d, col in ((early, LIGHT), (full, BLUE)):
            x = d[par].to_numpy()
            dens = kde(np.r_[x, -x], g) * 2
            ax.fill_between(g, dens, color=col, alpha=.75, lw=0)
        ax.set_xlim(0, 1)
        ax.set_yticks([])
        ax.spines['left'].set_visible(False)
        ax.set_xlabel('log-odds  (0.1 ≈ 2 pct. points)')
        ax.set_title(title, loc='left', fontweight='bold', color=INK)
    handles = [matplotlib.patches.Patch(color=LIGHT, label='posterior, Oct data (21 sets)'),
               matplotlib.patches.Patch(color=BLUE, label='posterior, all fall data (47 sets)'),
               matplotlib.lines.Line2D([], [], color=GRAY, ls='--', lw=1.5, label='prior Half-Normal(0.5)')]
    fig.tight_layout(rect=(0, .1, 1, 1))
    fig.legend(handles=handles, loc='lower center', ncol=3, fontsize=9, frameon=False)
    out = C.ROOT / 'results' / 'q1_all'
    fig.savefig(out / 'marginals.png', dpi=220, bbox_inches='tight')
    fig.savefig(out / 'marginals.pdf', bbox_inches='tight')


if __name__ == '__main__':
    main()
