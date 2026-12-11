"""Slide figures for the class presentation, built from saved results (no refitting).

    python -m presentation.figures

Reads results/q1/, preregistration/, data/tidy/. Writes presentation/figs/*.png.
Colour roles are fixed across every figure: blue = posterior / model, orange = raw data.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from vb import config as C

OUT = C.ROOT / 'presentation' / 'figs'
BLUE, ORANGE, GRAY, INK, INK2 = '#257de0', '#f47230', '#b4b4b4', '#191919', '#666666'
SHORT = ['R1 Setter', 'R2 OH1', 'R3 MB1', 'R4 OPP', 'R5 OH2', 'R6 MB2']

plt.rcParams.update({
    'font.size': 13, 'axes.edgecolor': GRAY, 'axes.labelcolor': INK2,
    'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False,
    'axes.spines.right': False, 'axes.titlesize': 14, 'axes.titleweight': 'bold',
    'axes.titlecolor': INK, 'axes.titlelocation': 'left', 'legend.frameon': False,
    'savefig.dpi': 220, 'savefig.bbox': 'tight',
})


def rotations():
    return pd.read_csv(C.ROOT / 'results' / 'q1' / 'rotations.csv')


def fig_shrinkage(t):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = np.arange(6)[::-1]
    ax.hlines(y, t.lo80, t.hi80, color=BLUE, lw=4, alpha=.35, capstyle='round')
    ax.plot(t.post_mean, y, 'o', color=BLUE, ms=9, label='Posterior mean (80% interval)')
    ax.plot(t.raw_rate, y, 'D', color=ORANGE, ms=8, label='Raw split (what we act on)')
    for yi, a, b in zip(y, t.raw_rate, t.post_mean):
        ax.annotate('', (b, yi), (a, yi), arrowprops=dict(arrowstyle='->', color=GRAY, lw=1.2))
    avg = t.sideouts.sum() / t.rallies.sum()
    ax.axvline(avg, color=GRAY, ls=':', lw=1.2)
    ax.text(avg + .002, 4.5, f'team average {avg:.0%}', color=INK2, fontsize=10.5, va='center')
    ax.set_xticks(np.arange(.6, .801, .05))
    ax.set_yticks(y, [f'{s}  (n={n})' for s, n in zip(SHORT, t.rallies)])
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlabel('Sideout rate')
    ax.set_title('Raw splits are pulled toward the team average')
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.18), ncol=2, fontsize=11)
    ax.grid(axis='x', color='#eeeeee'); ax.set_axisbelow(True)
    fig.savefig(OUT / 'shrinkage.png'); plt.close(fig)


def fig_pweakest(t):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    y = np.arange(6)[::-1]
    ax.barh(y, t.p_weakest, color=BLUE, height=.6)
    for yi, p in zip(y, t.p_weakest):
        ax.text(p + .008, yi, f'{p:.0%}', va='center', color=INK, fontsize=12)
    ax.axvline(1 / 6, color=GRAY, ls='--', lw=1.2)
    ax.text(1 / 6 + .005, 3.5, 'no information\n(1 in 6)', color=INK2, fontsize=10.5, va='center')
    ax.set_yticks(y, SHORT)
    ax.set_xlim(0, .5)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlabel('Posterior probability of being the weakest rotation')
    ax.set_title('No rotation is confidently the weakest')
    fig.savefig(OUT / 'p_weakest.png'); plt.close(fig)


def fig_chance(t, sims=20000, seed=5105):
    """Six rotations with the SAME true rate, observed with our rally counts."""
    rng = np.random.default_rng(seed)
    p = t.sideouts.sum() / t.rallies.sum()
    n = t.rallies.to_numpy()
    rates = rng.binomial(n, p, size=(sims, 6)) / n
    spread = (rates.max(1) - rates.min(1)) * 100
    obs = (t.raw_rate.max() - t.raw_rate.min()) * 100
    frac = (spread >= obs).mean()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    bins = np.arange(0, 45, 2)
    ax.hist(spread, bins=bins, color=BLUE, alpha=.55, rwidth=.92)
    ax.axvline(obs, color=ORANGE, lw=3)
    ax.text(obs + .6, ax.get_ylim()[1] * .92,
            f'Our observed spread: {obs:.0f} pts\n{frac:.0%} of identical-team\nsimulations are at least this wide',
            color=INK, fontsize=11.5, va='top')
    ax.set_yticks([])
    ax.spines['left'].set_visible(False)
    ax.set_xlabel('Best rotation minus worst rotation (percentage points)')
    ax.set_title(f'If all six rotations were identical ({p:.0%} sideout)...')
    fig.savefig(OUT / 'chance_spread.png'); plt.close(fig)
    return obs, frac


def fig_stopping(t):
    """Weak rotations collect more trials: sideouts per rotation are ~constant."""
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ybar = t.sideouts.mean()
    pp = np.linspace(.58, .8, 100)
    ax.plot(pp, ybar / pp, color=GRAY, lw=2, ls='--')
    ax.text(.70, 71, 'if every rotation is visited equally often,\nrallies = sideouts / rate',
            color=INK2, fontsize=10.5, va='top')
    ax.plot(t.raw_rate, t.rallies, 'D', color=ORANGE, ms=9)
    for s, x, n in zip(SHORT, t.raw_rate, t.rallies):
        ax.annotate(s, (x, n), xytext=(7, 4), textcoords='offset points', fontsize=10.5, color=INK)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlabel('Raw sideout rate')
    ax.set_ylabel('Receive rallies (trials)')
    ax.set_title('Worse rotations get more trials: n is not fixed in advance')
    fig.savefig(OUT / 'stopping_rule.png'); plt.close(fig)


def fig_prereg():
    pr = pd.read_csv(sorted((C.ROOT / 'preregistration').glob('*_q1_sideout.csv'))[-1])
    pr = pr[pr.horizon == 'per 20 sets'].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    y = np.arange(6)[::-1]
    ax.hlines(y, pr.lo80, pr.hi80, color=BLUE, lw=5, alpha=.3, capstyle='round', label='80% interval')
    ax.hlines(y, pr.lo50, pr.hi50, color=BLUE, lw=5, capstyle='round', label='50% interval')
    ax.plot(pr['median'], y, '|', color='white', ms=14, mew=2)
    ax.set_yticks(y, SHORT)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlabel('Predicted sideout rate over ~20 new sets (new opponents)')
    ax.set_title('Locked predictions for the 7 & 14 Nov tournaments')
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.2), ncol=2, fontsize=11)
    fig.savefig(OUT / 'preregistered.png'); plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t = rotations()
    fig_shrinkage(t)
    fig_pweakest(t)
    obs, frac = fig_chance(t)
    fig_stopping(t)
    fig_prereg()
    print(f'observed spread {obs:.1f} pts; {frac:.1%} of identical-rotation sims at least as wide')
    print('wrote', sorted(p.name for p in OUT.glob('*.png')))


if __name__ == '__main__':
    main()
