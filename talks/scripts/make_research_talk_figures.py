#!/usr/bin/env python3
"""Render verified aggregate results for the 35-minute Michigan-style talk.

This script only reads saved, paper-facing aggregate CSV files. It does not
read participant data, fit models, simulate observations, or estimate new
study results. Paths are resolved from the repository root, not the shell cwd.

Motivation lines are exact derivatives from the known model (not fitted
estimates). Efficiency intervals describe paired Monte Carlo uncertainty in
variance ratios. Application intervals are pointwise participant-level ratio
95% Wald intervals for local log-odds derivatives, not finite policy effects.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'research-talk-matplotlib'))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'talks/figures/research'
MOTIVATION = ROOT / 'aim1_simulation_example/paper_run/future_path/tables/sim_time_series_summary.csv'
REGIMES = ROOT / 'simulation_study/output/efficiency_ladder_core_20261021_recovered/paired_comparisons.csv'
PERFORMANCE = ROOT / 'simulation_study/output/section72_structured_20261023/section72_summary.csv'
APPLICATION = ROOT / 'application_lowsalt4life/output/pooled_paper_20261023/paper/table_cells.csv'
PRIOR_ENGAGEMENT = ROOT / 'application_lowsalt4life/output/pooled_paper_20261023/paper/figure2_cells.csv'
NAVY, MAIZE, LIGHT, GRAY, INK = '#00274C', '#FFCB05', '#F2F5F8', '#8493A2', '#172534'
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 18,
    'axes.labelsize': 18, 'axes.titlesize': 21,
    'xtick.labelsize': 18, 'ytick.labelsize': 18,
    'legend.fontsize': 18, 'axes.spines.top': False,
    'axes.spines.right': False, 'axes.spines.left': False,
    'axes.edgecolor': '#BCC7D1', 'axes.labelcolor': INK,
    'xtick.color': INK, 'ytick.color': INK, 'text.color': INK,
    'axes.axisbelow': True, 'savefig.facecolor': 'white',
    'figure.facecolor': 'white', 'svg.fonttype': 'none',
    'pdf.fonttype': 42,
})
MANIFEST = {}


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def save(fig, name, source, meaning):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ['svg', 'pdf', 'png']:
        fig.savefig(OUT / f'{name}.{ext}', dpi=170, bbox_inches='tight', pad_inches=.12)
    plt.close(fig)
    sources = source if isinstance(source, list) else [source]
    MANIFEST[name] = {
        'sources': [{'path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources],
        'meaning': meaning,
        'outputs': [f'{name}.{ext}' for ext in ['svg', 'pdf', 'png']],
    }


def clean(ax):
    ax.grid(axis='y', color='#DEE5EB', linewidth=.8)
    ax.tick_params(axis='both', length=0, pad=10)
    ax.spines['bottom'].set_color('#BCC7D1')


def motivation():
    data = rows(MOTIVATION)
    x = [int(r['time']) for r in data]
    fig, ax = plt.subplots(figsize=(11.8, 4.5))
    ax.plot(x, [float(r['personalized_truth']) for r in data], color=NAVY, lw=3.5,
            label=r'Personalized direction $g_u=X$')
    ax.plot(x, [float(r['common_truth']) for r in data], color=GRAY, lw=3,
            linestyle=(0, (6, 3)), label=r'Common direction $g_u=1$')
    ax.set(xlabel='Starting decision time, t', ylabel='Long-run derivative', xlim=(min(x), max(x)), ylim=(0, .028))
    ax.yaxis.set_major_locator(MaxNLocator(4))
    clean(ax)
    ax.legend(loc='lower left', frameon=False)
    fig.subplots_adjust(left=.12, right=.98, top=.98, bottom=.21)
    save(fig, 'motivation_future_path', MOTIVATION,
         'Exact future-average utility derivatives versus excursion start in known two-state model; signed observed-type direction and common upward direction. These are oracle truths, not confidence intervals or fitted estimates.')


def efficiency():
    data = rows(REGIMES)
    scenarios = ['small_gap', 'prefix_sufficient', 'future_correction']
    labels = ['Small gap', 'C sufficient', 'F adds value']
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.6), sharey=True)
    for ax, n in zip(axes, [100, 300]):
        for offset, estimator, reference, color, marker in [
            (-.11, 'prefix', 'tail', NAVY, 'o'),
            (.11, 'full', 'prefix', MAIZE, 'D'),
        ]:
            rr = [next(r for r in data if r['scenario']==s and int(r['n'])==n and r['estimator']==estimator and r['reference']==reference) for s in scenarios]
            yy = np.array([100*(1-float(r['variance_ratio'])) for r in rr])
            lo = np.array([100*(1-float(r['variance_ratio_ci_upper'])) for r in rr])
            hi = np.array([100*(1-float(r['variance_ratio_ci_lower'])) for r in rr])
            ax.errorbar(np.arange(3)+offset, yy, yerr=np.vstack([yy-lo, hi-yy]), fmt=marker,
                        color=color, ecolor=color, markeredgecolor=NAVY, ms=10, lw=2.2,
                        capsize=5, capthick=2)
        ax.axhline(0, color='#8493A2', lw=1.1)
        ax.set_xticks(range(3), labels)
        ax.set_title(f'n = {n}', pad=13, color=NAVY)
        ax.set(xlim=(-.4, 2.4), ylim=(-8, 60))
        clean(ax)
    axes[0].set_ylabel('Reduction in sampling variance (%)')
    handles = [Line2D([], [], color=NAVY, marker='o', lw=2, ms=9, label='Past-score C: gain over tail'),
               Line2D([], [], color=MAIZE, marker='D', markeredgecolor=NAVY, lw=2, ms=9, label='Future-score F: gain after C')]
    fig.legend(handles=handles, loc='lower center', ncol=1, frameon=False, bbox_to_anchor=(.54, -.005))
    fig.subplots_adjust(left=.10, right=.98, top=.9, bottom=.29, wspace=.17)
    save(fig, 'efficiency_regimes', REGIMES,
         'Matched fitted estimator comparisons, 1000 replicates per cell; points show percentage reduction in sampling variance with paired pointwise 95% Monte Carlo intervals. C gain uses tail variance denominator, F gain uses tail+C denominator; gains are not additive. Fixed start t=21, T=40, p=.8. Full F includes decisions before and after start.')


def performance():
    data = rows(PERFORMANCE)
    keys = ['direct', 'aug_full_crossfit', 'aug_tail_crossfit', 'tail_prefix_crossfit', 'tail_prefix_f_crossfit', 'aug_tail_oracle']
    labels = ['Direct score', 'Full-regression\naugmentation', 'Recursive tail', 'Tail + C', 'Tail + C + F', 'Oracle tail']
    rr = [next(r for r in data if r['estimator']==k) for k in keys]
    vals = [float(r['empirical_sd']) for r in rr]
    fig, ax = plt.subplots(figsize=(11.5, 5.5))
    y = np.arange(len(labels))
    ax.barh(y, vals, color=[GRAY, GRAY, NAVY, NAVY, NAVY, MAIZE], height=.57)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    for yy,v in zip(y,vals):
        ax.text(v+.002, yy, f'{v:.4f}', va='center', fontsize=18, color=NAVY)
    ax.set(xlabel='Monte Carlo standard deviation', xlim=(0, .127))
    ax.xaxis.set_major_locator(MaxNLocator(4))
    ax.grid(axis='x', color='#DEE5EB', linewidth=.8)
    ax.tick_params(axis='both', length=0, pad=10)
    ax.spines['bottom'].set_color('#BCC7D1')
    fig.subplots_adjust(left=.30, right=.98, top=.98, bottom=.17)
    save(fig, 'estimator_precision', PERFORMANCE,
         'Binary-outcome estimator experiment, n=300, T=100, p=.5, 1000 replicates. MC SD, not estimated within-study SE. Full versus recursive-tail comparison changes both response and prefix use, so it does not isolate recursion alone. Exact oracle-tail removable variance is only .24%; fitted C/F offer no gain in this setting.')


def application(outcome):
    data = [r for r in rows(APPLICATION) if r['table']=='main' and r['family']=='full_utility' and r['direction']=='dosage' and r['outcome']==outcome]
    phases = ['month_0_2', 'month_3_4', 'month_5_6']
    fig, ax = plt.subplots(figsize=(11.8, 4.8))
    for offset, key, color, marker, label in [
        (-.08, 'direct', GRAY, 'o', 'Direct score'),
        (.08, 'plain', NAVY, 'D', 'Complete-utility augmentation'),
    ]:
        rr = [next(r for r in data if r['phase']==p and r['estimator']==key) for p in phases]
        yy = np.array([float(r['estimate']) for r in rr])
        lo = np.array([float(r['ci_low']) for r in rr])
        hi = np.array([float(r['ci_high']) for r in rr])
        ax.errorbar(np.arange(3)+offset, yy, yerr=np.vstack([yy-lo,hi-yy]), fmt=marker,
                    color=color, ecolor=color, ms=10, lw=2.6, capsize=6, capthick=2.6, label=label)
    ax.axhline(0, color='#8493A2', lw=1.1)
    ax.set_xticks(range(3), ['Months 0–2', 'Months 3–4', 'Months 5–6'])
    ax.set(xlabel='Starting-time phase', xlim=(-.45, 2.45))
    if outcome=='engagement':
        ax.set(ylabel='Engagement derivative\n(proportion per unit log-odds tilt)', ylim=(-.20,.20))
        ax.yaxis.set_major_locator(MaxNLocator(5))
    else:
        ax.set(ylabel='SBP-improvement derivative\n(10-mmHg units per\nunit log-odds tilt)', ylim=(-6.3,4))
        ax.yaxis.set_major_locator(MaxNLocator(5))
    clean(ax)
    ax.legend(loc='upper center', bbox_to_anchor=(.5,1.20), ncol=2, frameon=False, columnspacing=1.5, handletextpad=.6)
    fig.subplots_adjust(left=.18, right=.98, top=.82, bottom=.20)
    save(fig, f'application_{outcome}', APPLICATION,
         f'Fixed App+JITAI group, 101 participants and 4831 eligible starts; dosage g=1. {outcome} local derivative by starting-time phase, pointwise participant-level ratio 95% Wald intervals. Engagement response is future average observed opening-within-30-minutes at recorded eligible opportunities; SBP improvement is (baseline minus final)/10. This is not a pJITAI-versus-control treatment contrast and not the estimated impact of a finite probability increase.')


def prior_engagement():
    data = [r for r in rows(PRIOR_ENGAGEMENT) if r['estimator']=='plain' and r['outcome']=='engagement' and r['direction']=='dosage']
    phases = ['month_0_2','month_3_4','month_5_6']
    fig, ax=plt.subplots(figsize=(11.8,4.8))
    for offset, prior, color, marker, label in [(-.07,'0',GRAY,'o','No previous opening'),(.07,'1',NAVY,'D','Previous opening')]:
        rr=[next(r for r in data if r['phase']==p and r['prior_engagement']==prior) for p in phases]
        yy=np.array([float(r['estimate']) for r in rr]); lo=np.array([float(r['ci_low']) for r in rr]); hi=np.array([float(r['ci_high']) for r in rr])
        ax.errorbar(np.arange(3)+offset, yy, yerr=np.vstack([yy-lo,hi-yy]), fmt=marker, ms=10, color=color, ecolor=color, lw=2.6, capsize=6, label=label)
    ax.axhline(0,color=GRAY,lw=1.1)
    ax.set_xticks(range(3),['Months 0–2','Months 3–4','Months 5–6'])
    ax.set(xlabel='Starting-time phase',ylabel='Engagement dosage derivative',xlim=(-.4,2.4),ylim=(-.1,.4))
    clean(ax)
    ax.legend(loc='upper center', bbox_to_anchor=(.5,1.18), ncol=2, frameon=False)
    fig.subplots_adjust(left=.15,right=.98,top=.82,bottom=.20)
    save(fig,'application_prior_engagement',PRIOR_ENGAGEMENT,
         'Augmented held-out contribution summaries grouped by previous eligible-visit opening, without refitting. Pointwise participant-level ratio 95% CIs. All six intervals include zero; this descriptive display does not establish effect modification or a difference between strata.')


if __name__=='__main__':
    motivation(); efficiency(); performance(); application('engagement'); application('sbp'); prior_engagement()
    (OUT/'provenance.json').write_text(json.dumps(MANIFEST,indent=2)+'\n')
    print('\n'.join(str(OUT/f'{name}.svg') for name in MANIFEST))
