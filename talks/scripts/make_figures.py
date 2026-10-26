"""
make_figures.py — builds the specimen figures for the print-tech sample deck.

Run from the repo root:   python talks/scripts/make_figures.py

Produces three plates that between them exercise every figure pathway the
skill supports:

  1. mrt-timeline.svg        hand-drawn schematic  (narrative / motivating)
  2. tilt-vs-regime.svg      hand-drawn comparison (conceptual contrast)
  3. horizon-curse.png       matplotlib plate      (quantitative result)
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TALK = os.path.dirname(HERE)
OUT = os.path.join(TALK, "figures")
sys.path.insert(0, HERE)

from sketch import (  # noqa: E402
    ACCENT,
    ACCENT_2,
    ACCENT_SOFT,
    INK,
    INK_FAINT,
    INK_SOFT,
    RULE,
    Sketch,
)


# =====================================================================
# 1. The MRT decision-point timeline, with a future-path tilt at time t
# =====================================================================
def mrt_timeline() -> str:
    W, H = 980, 330
    s = Sketch(W, H, seed=11)

    y = 190
    x0, x1 = 70, 770
    n = 8
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    t_idx = 3  # the decision time the estimand is anchored at

    # baseline: the participant's follow-up
    s.line(x0 - 24, y, x1 + 58, y, color=RULE, width=1.6, rough=1.4)

    # decision points
    for i, x in enumerate(xs):
        future = i >= t_idx
        if i == t_idx:
            s.circle(x, y, 15, fill=ACCENT, color=ACCENT, width=2.0)
        elif future:
            s.circle(x, y, 12, fill=ACCENT_SOFT, color=ACCENT, width=1.5)
        else:
            s.circle(x, y, 11, fill="#FFFFFF", color=INK_FAINT, width=1.4)

        lab = "t" if i == t_idx else (f"t+{i - t_idx}" if future else f"t−{t_idx - i}")
        s.math(x, y + 36, lab, size=14, color=(INK if i == t_idx else INK_FAINT), anchor="middle")

    # the tilt: a bracket over every future decision point
    bx0, bx1 = xs[t_idx] - 26, xs[-1] + 26
    s.polyline([(bx0, y - 46), (bx0, y - 62), (bx1, y - 62), (bx1, y - 46)],
               color=ACCENT, width=1.7, rough=1.6)
    s.text((bx0 + bx1) / 2, y - 76, "log-odds tilt δ applied to every remaining randomization",
           size=13, color=ACCENT, anchor="middle", weight="600")

    # the past: fixed, observed
    s.text((x0 + xs[t_idx - 1]) / 2, y + 74, "observed history, left alone",
           size=12.5, color=INK_FAINT, anchor="middle", italic=True)

    # downstream utility
    bxl, bxr = 856, 950
    s.rect(bxl, y - 34, bxr - bxl, 68, fill="#FFFFFF", color=INK, width=1.7, rough=1.5)
    s.math((bxl + bxr) / 2, y + 8, "Y", size=24, color=INK, anchor="middle")
    s.label((bxl + bxr) / 2, y + 58, "downstream utility", color=INK_SOFT, size=9.5,
            anchor="middle")

    s.arrow(xs[-1] + 22, y, bxl - 12, y, color=INK_FAINT, width=1.5, rough=1.2)

    # the question, as a scribbled aside
    s.curve(xs[t_idx], y - 22, 300, 62, bow=-34, color=INK_FAINT, width=1.3,
            rough=1.2, passes=1, dash="5 6")
    s.text(296, 52, "what does nudging the whole rest of the path do to Y?",
           size=14, color=INK, anchor="start", italic=True)

    s.label(x0 - 24, 32, "01 · the estimand", color=ACCENT, size=10)

    return s.save(os.path.join(OUT, "mrt-timeline.svg"))


# =====================================================================
# 2. Deterministic regime vs. incremental tilt
# =====================================================================
def tilt_vs_regime() -> str:
    W, H = 980, 380
    s = Sketch(W, H, seed=23)

    def panel(ox: float, title: str, sub: str, accent: str, deterministic: bool) -> None:
        y = 210
        xs = [ox + 34 * i for i in range(9)]

        s.label(ox, 52, title, color=accent, size=10.5)
        s.text(ox, 84, sub, size=15, color=INK, weight="600")

        s.line(ox - 14, y, xs[-1] + 24, y, color=RULE, width=1.4, rough=1.2)

        for i, x in enumerate(xs):
            if deterministic:
                # every future draw pinned to 1 — a spike, no spread
                s.line(x, y, x, y - 62, color=accent, width=2.4, rough=1.0)
                s.circle(x, y - 62, 4.5, fill=accent, color=accent, width=1.0)
            else:
                # odds nudged — the draw stays random, the mass just leans
                base = 34
                s.line(x, y, x, y - base, color=INK_FAINT, width=1.6, rough=1.0)
                s.line(x, y - base, x, y - base - 13, color=accent, width=2.4, rough=1.0)
                s.circle(x, y - base - 13, 4.0, fill=accent, color=accent, width=1.0)

        s.text(ox, y + 44, "P(A=1) at each future decision", size=11.5, color=INK_FAINT)

    panel(70, "the usual contrast", "Set every future treatment.", ACCENT_2, True)
    panel(560, "what we do instead", "Tilt every future odds a little.", ACCENT, False)

    # the vertical rule between panels — the deck's hairline, by hand
    s.line(505, 40, 505, 340, color=RULE, width=1.2, rough=1.0, passes=1)

    # the consequence line, under each
    s.text(70, 312, "Weights are products over the horizon.", size=13.5, color=INK_SOFT)
    s.text(70, 336, "They blow up exactly when the horizon matters.",
           size=13.5, color=INK_SOFT)
    s.text(560, 312, "Weights collapse to a sum of centered scores.", size=13.5, color=INK_SOFT)
    s.text(560, 336, "The horizon stops being the enemy.", size=13.5, color=INK_SOFT)
    s.underline(560, 866, 344, color=ACCENT)

    return s.save(os.path.join(OUT, "tilt-vs-regime.svg"))


# =====================================================================
# 3. The quantitative plate — why products lose to sums
# =====================================================================
def horizon_curse() -> str:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.style.use(os.path.join(TALK, "theme", "print-tech.mplstyle"))

    # Illustrative, not estimated: variance of an IPW product weight grows
    # geometrically in the horizon, while the score representation grows
    # only linearly. This is the whole argument in one panel.
    horizon = np.arange(1, 41)
    p = 0.4  # randomization probability
    var_product = (1.0 / p) ** horizon - 1.0
    var_score = horizon * (1 - p) / p

    fig, ax = plt.subplots(figsize=(7.4, 4.0))

    ax.plot(horizon, var_product, label="product of future weights", color="#B4471F")
    ax.plot(horizon, var_score, label="sum of centered scores", color="#2E5C4D")

    ax.set_yscale("log")
    ax.set_xlabel("decision points remaining in the horizon")
    ax.set_ylabel("relative variance  (log scale)")
    ax.set_title("The curse of the horizon, and the way around it", pad=14)
    ax.legend(loc="upper left")
    ax.set_xlim(1, 40)

    # A single annotated moment beats six gridlines of explanation.
    k = 24
    decades = np.log10(var_product[k - 1] / var_score[k - 1])
    ax.annotate(
        f"at {k} remaining decisions,\n{decades:.0f} orders of magnitude apart",
        xy=(k, var_product[k - 1]),
        xytext=(k - 20.0, var_product[k - 1] * 1e-4),
        fontsize=8.5,
        color="#56534D",
        va="center",
        arrowprops=dict(arrowstyle="-", color="#8C877E", lw=0.8,
                        connectionstyle="angle3,angleA=0,angleB=80"),
    )

    fig.text(0.005, -0.03, "Illustrative: p = 0.4, independent randomizations.",
             fontsize=7.5, color="#8C877E", ha="left")

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "horizon-curse.png")
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (mrt_timeline, tilt_vs_regime, horizon_curse):
        try:
            print("wrote", os.path.relpath(fn(), TALK))
        except ImportError as exc:
            print(f"skipped {fn.__name__}: {exc}")
