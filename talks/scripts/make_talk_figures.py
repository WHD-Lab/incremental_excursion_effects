"""
make_talk_figures.py — figures specific to the JITAI policy-gradient talk.

Run from the repo root:   python talks/scripts/make_talk_figures.py

Splits from make_figures.py (which builds the specimen plates) so neither file
grows unwieldy. Both write into talks/figures/.

  mrt-design.svg            what a micro-randomized trial actually does
  policy-propagation.svg    one policy change, fanning through the horizon
  lowsalt-design.svg        the LowSalt4Life 2 study, as a strip
  PLACEHOLDER-engagement.png    <- synthetic, watermarked, must be replaced
  PLACEHOLDER-clinical.png      <- synthetic, watermarked, must be replaced

The two PLACEHOLDER plates carry invented numbers. They exist so the deck can
be laid out and rehearsed before the real estimates land. They are watermarked
on the face of the figure so they cannot be presented by accident.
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
# 1. What an MRT does — the repeating unit
# =====================================================================
def mrt_design() -> str:
    W, H = 980, 300
    s = Sketch(W, H, seed=41)

    y = 140
    boxes = [
        (60, 176, "context", "$X_t$"),
        (276, 172, "randomize", "$A_t \\sim \\pi$"),
        (490, 172, "intervene\nor not", ""),
        (704, 216, "proximal outcome", "$Y_{t+1}$"),
    ]

    for i, (x, w, label, _sym) in enumerate(boxes):
        fill = "#FFFFFF"
        col = INK
        if i == 1:
            fill, col = ACCENT_SOFT, ACCENT
        s.rect(x, y - 34, w, 68, fill=fill, color=col, width=1.7, rough=1.4)
        lines = label.split("\n")
        for j, ln in enumerate(lines):
            s.text(
                x + w / 2,
                y + 6 - (len(lines) - 1) * 10 + j * 20,
                ln,
                size=16,
                color=INK,
                anchor="middle",
                weight="600" if i == 1 else "400",
            )
        if i < len(boxes) - 1:
            nx = boxes[i + 1][0]
            s.arrow(x + w + 8, y, nx - 10, y, color=INK_FAINT, width=1.5, rough=1.1)

    # the loop back — this is the part people forget
    s.curve(820, y + 40, 148, y + 40, bow=44, color=INK_FAINT, width=1.4,
            rough=1.3, passes=1, dash="6 7")
    s.text(484, y + 116, "and again, at the next decision point",
           size=14, color=INK_FAINT, anchor="middle", italic=True)

    s.label(60, 44, "01 · the repeating unit", color=ACCENT, size=10)
    s.text(918, 48, "× ~540", size=26, color=ACCENT, anchor="end", weight="600")
    s.text(918, 72, "over six months", size=12.5, color=INK_FAINT, anchor="end", italic=True)
    s.underline(838, 920, 56, color=ACCENT_SOFT, width=3.0)

    return s.save(os.path.join(OUT, "mrt-design.svg"))


# =====================================================================
# 2. One policy change fans out through the horizon
# =====================================================================
def policy_propagation() -> str:
    W, H = 980, 400
    s = Sketch(W, H, seed=53)

    ox, oy = 92, 210
    s.circle(ox, oy, 17, fill=ACCENT, color=ACCENT, width=2.0)
    s.text(ox, oy + 52, "change the policy here", size=14, color=ACCENT,
           anchor="middle", weight="600")

    # downstream decision points, fanning
    targets = [(300, 128), (300, 210), (300, 292)]
    for tx, ty in targets:
        s.curve(ox + 22, oy, tx - 16, ty, bow=10 if ty == oy else 16,
                color=ACCENT, width=1.5, rough=1.2, passes=1)
        s.circle(tx, ty, 11, fill=ACCENT_SOFT, color=ACCENT, width=1.4)

    second = [(500, 96), (500, 168), (500, 240), (500, 312)]
    for tx, ty in second:
        for sx, sy in targets:
            s.curve(sx + 14, sy, tx - 14, ty, bow=8, color=ACCENT, width=1.0,
                    rough=1.0, passes=1, opacity=0.34)
        s.circle(tx, ty, 9, fill=ACCENT_SOFT, color=ACCENT, width=1.2)

    s.text(400, 366, "every later decision point shifts too", size=14,
           color=INK_FAINT, anchor="middle", italic=True)

    # the two outcomes it lands on
    for by, title, sub in ((122, "proximal", "engagement, response"),
                           (262, "distal", "blood pressure at 6 months")):
        s.rect(690, by - 40, 232, 80, fill="#FFFFFF", color=INK, width=1.7, rough=1.4)
        s.text(806, by - 4, title, size=19, color=INK, anchor="middle", weight="600")
        s.label(806, by + 24, sub, color=INK_SOFT, size=9.5, anchor="middle")
        for tx, ty in second:
            s.curve(tx + 12, ty, 682, by, bow=6, color=INK_FAINT, width=0.9,
                    rough=0.9, passes=1, opacity=0.4)

    s.label(60, 44, "02 · why one nudge is not the whole story", color=ACCENT, size=10)
    s.text(60, 74, "Both move. A proximal-only estimand sees one of them.",
           size=15, color=INK, weight="600")

    return s.save(os.path.join(OUT, "policy-propagation.svg"))


# =====================================================================
# 3. LowSalt4Life 2, as a strip
# =====================================================================
def lowsalt_design() -> str:
    W, H = 980, 290
    s = Sketch(W, H, seed=67)

    y = 150
    x0, x1 = 74, 828
    s.line(x0, y, x1, y, color=INK_FAINT, width=1.7, rough=1.3)

    # month ticks
    for m in range(7):
        x = x0 + (x1 - x0) * m / 6
        s.line(x, y - 8, x, y + 8, color=INK_FAINT, width=1.3, rough=0.7, passes=1)
        s.text(x, y + 32, f"M{m}", size=12.5, color=INK_FAINT, anchor="middle")

    # geofence triggers — irregular, because life is
    triggers = [0.06, 0.13, 0.19, 0.28, 0.31, 0.42, 0.47, 0.55, 0.61,
                0.68, 0.74, 0.79, 0.86, 0.93]
    for t in triggers:
        x = x0 + (x1 - x0) * t
        s.line(x, y - 12, x, y - 46, color=ACCENT, width=1.9, rough=0.9, passes=1)
        s.circle(x, y - 50, 4.5, fill=ACCENT, color=ACCENT, width=1.0)

    s.text(x0, y - 82, "prompt opportunity at a grocery store or restaurant",
           size=14.5, color=ACCENT, weight="600")

    # measurement points
    for t, lab in ((0.0, "BP"), (0.5, "BP"), (1.0, "BP")):
        x = x0 + (x1 - x0) * t
        s.rect(x - 20, y + 52, 40, 30, fill="#FFFFFF", color=ACCENT_2, width=1.6, rough=1.1)
        s.text(x, y + 73, lab, size=13, color=ACCENT_2, anchor="middle", weight="600")

    s.text((x0 + x1) / 2, y + 116, "engagement measured continuously · clinical endpoint at 0, 3, 6 months",
           size=13, color=INK_FAINT, anchor="middle", italic=True)

    s.label(74, 44, "03 · lowsalt4life 2", color=ACCENT, size=10)
    s.text(918, 154, "adults with", size=12.5, color=INK_FAINT, anchor="end")
    s.text(918, 174, "hypertension", size=12.5, color=INK_FAINT, anchor="end")

    return s.save(os.path.join(OUT, "lowsalt-design.svg"))


# =====================================================================
# 4 & 5. PLACEHOLDER result plates — synthetic, watermarked
# =====================================================================
def _placeholder_plate(fname: str, title: str, ylab: str, kind: str) -> str:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.style.use(os.path.join(TALK, "theme", "print-tech.mplstyle"))
    rng = np.random.default_rng(4)

    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    t = np.arange(1, 25)  # weeks

    if kind == "engagement":
        est = 0.22 * np.log1p(t) + rng.normal(0, 0.012, t.size)
        se = 0.055 + 0.004 * t
        colour = "#B4471F"
    else:
        est = 0.03 * np.ones_like(t, dtype=float) + rng.normal(0, 0.010, t.size)
        se = 0.070 + 0.006 * t
        colour = "#2E5C4D"

    ax.axhline(0, color="#8C877E", lw=0.9, zorder=1)
    ax.fill_between(t, est - 1.96 * se, est + 1.96 * se, color=colour, alpha=0.14, lw=0)
    ax.plot(t, est, color=colour, zorder=3)

    ax.set_xlabel("weeks since the decision time the tilt starts from")
    ax.set_ylabel(ylab)
    ax.set_title(title, pad=14)
    ax.set_xlim(1, 24)

    # Watermark — deliberately unmissable.
    ax.text(
        0.5, 0.5, "PLACEHOLDER", transform=ax.transAxes,
        fontsize=44, color="#B4471F", alpha=0.16, ha="center", va="center",
        rotation=17, fontweight="bold", zorder=5,
    )
    fig.text(0.005, -0.035,
             "SYNTHETIC DATA — replace before presenting. Generated by make_talk_figures.py.",
             fontsize=7.5, color="#B4471F", ha="left")

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, fname)
    fig.savefig(path)
    plt.close(fig)
    return path


def placeholder_engagement() -> str:
    return _placeholder_plate(
        "PLACEHOLDER-engagement.png",
        "Future-path effect on cumulative engagement",
        "estimated gradient  ψ̂",
        "engagement",
    )


def placeholder_clinical() -> str:
    return _placeholder_plate(
        "PLACEHOLDER-clinical.png",
        "Future-path effect on systolic blood pressure at six months",
        "estimated gradient  ψ̂",
        "clinical",
    )


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (mrt_design, policy_propagation, lowsalt_design,
               placeholder_engagement, placeholder_clinical):
        try:
            print("wrote", os.path.relpath(fn(), TALK))
        except ImportError as exc:
            print(f"skipped {fn.__name__}: {exc}")
