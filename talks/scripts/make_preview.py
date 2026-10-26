"""
make_preview.py — render the specimen slides as a static contact sheet.

Why: Quarto is the production path, but reviewing a design shouldn't require
installing a toolchain. This script compiles theme/print-tech.scss down to
plain CSS (the theme deliberately uses no SCSS nesting, so a variable
substitution is sufficient) and emits talks/preview.html — a scrollable board
of 1280x720 slide frames you can open in any browser.

Run from the repo root:   python talks/scripts/make_preview.py
"""

from __future__ import annotations

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TALK = os.path.dirname(HERE)


# ---------------------------------------------------------------------
# Minimal SCSS -> CSS
# ---------------------------------------------------------------------
def compile_scss(src: str) -> str:
    variables: dict[str, str] = {}
    out_lines: list[str] = []

    var_decl = re.compile(r"^\s*(\$[A-Za-z0-9_-]+)\s*:\s*(.+?);\s*$")
    # Strip `//` line comments, but not the `//` inside a url(https://...).
    line_comment = re.compile(r"(?<!:)//.*$")

    for raw in src.splitlines():
        if "scss:defaults" in raw or "scss:rules" in raw:
            continue
        line = line_comment.sub("", raw).rstrip()
        if not line.strip():
            continue
        m = var_decl.match(line)
        if m:
            name, value = m.group(1), m.group(2)
            variables[name] = substitute(value, variables)
            continue
        out_lines.append(line)

    css = substitute("\n".join(out_lines), variables)
    return resolve_functions(css)


def substitute(text: str, variables: dict[str, str]) -> str:
    # Longest names first so $ink-soft isn't clobbered by $ink.
    for name in sorted(variables, key=len, reverse=True):
        text = text.replace(name, variables[name])
    return text


def resolve_functions(css: str) -> str:
    def _rgba(m: re.Match) -> str:
        hexcol, alpha = m.group(1).strip(), m.group(2).strip()
        h = hexcol.lstrip("#")
        r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
        return f"rgba({r}, {g}, {b}, {alpha})"

    def _darken(m: re.Match) -> str:
        hexcol, pct = m.group(1).strip(), float(m.group(2).strip().rstrip("%"))
        h = hexcol.lstrip("#")
        rgb = [int(h[i : i + 2], 16) for i in (0, 2, 4)]
        rgb = [max(0, int(c * (1 - pct / 100))) for c in rgb]
        return "#%02X%02X%02X" % tuple(rgb)

    css = re.sub(r"rgba\(\s*(#[0-9A-Fa-f]{6})\s*,\s*([\d.]+)\s*\)", _rgba, css)
    css = re.sub(r"darken\(\s*(#[0-9A-Fa-f]{6})\s*,\s*([\d.]+%)\s*\)", _darken, css)
    return css


# ---------------------------------------------------------------------
# Specimen slides — one per pattern in the system
# ---------------------------------------------------------------------
SLIDES: list[tuple[str, str, str]] = [
    (
        "title-slide",
        ".title-slide",
        """
        <h1>Future-Path Incremental Excursion Effects</h1>
        <p class="subtitle">What happens when you nudge the whole rest of the
        treatment path?</p>
        <div class="quarto-title-authors">Walter Dempsey · Department of
        Biostatistics, University of Michigan · July 2026</div>
        """,
    ),
    (
        "statement — the narrative workhorse",
        ".statement",
        """
        <h2>A prompt to skip the salt might do nothing today and everything
        by March.</h2>
        <p class="kicker">LowSalt4Life 2 · 180 days · ~540 decision points
        per participant</p>
        """,
    ),
    (
        "statement — the ABT turn",
        ".statement",
        """
        <h2>But our estimands stop at tomorrow.</h2>
        <p class="lede">The causal excursion effect asks what one nudge does to
        the next outcome. It is the right question, asked over the wrong
        horizon.</p>
        """,
    ),
    (
        "sketch — hand-drawn schematic",
        "",
        """
        <p class="eyebrow"><span class="num">01</span> · the estimand</p>
        <h3>So here is the object I actually want.</h3>
        <div class="sketch"><img src="figures/mrt-timeline.svg" alt=""></div>
        <p class="figure-caption">Fix a decision time. Leave the past exactly as
        observed. Tilt the odds of every randomization from there to the end.</p>
        """,
    ),
    (
        "divider — numbered section break",
        ".divider",
        """
        <p class="eyebrow"><span class="num">01</span> · the technical half
        starts here</p>
        <h2>Identification</h2>
        <p class="lede">Three representations of the same derivative. Only one of
        them is estimable.</p>
        """,
    ),
    (
        "mathframe — hero equation",
        "",
        """
        <h3>The estimand is a derivative, not a contrast.</h3>
        <div class="mathframe">
          <div class="katex-display" data-tex="\\psi_t(\\delta) \\;=\\; \\left.\\frac{\\partial}{\\partial \\epsilon}\\, \\mathbb{E}\\!\\left[\\, Y \\;\\middle|\\; H_t \\,\\right]_{\\pi_\\epsilon} \\right|_{\\epsilon = 0}"></div>
          <p class="gloss">The local derivative of expected downstream utility
          under an infinitesimal log-odds tilt of future treatment
          probabilities from time t onward.</p>
        </div>
        <p class="lede">Because it is local to the observed randomization,
        positivity is free. We never ask the data about a path it was never
        going to take.</p>
        """,
    ),
    (
        "mathframe — coloured terms + legend",
        "",
        """
        <h3>Two ways to write it. One survives a long horizon.</h3>
        <div class="mathframe">
          <div class="katex-display" data-tex="\\psi_t(\\delta) = \\mathbb{E}\\!\\left[\\, Y \\cdot \\textcolor{#B4471F}{\\sum_{s \\ge t} \\delta_s (A_s - \\pi_s(H_s))} \\,\\middle|\\, H_t \\right] \\quad\\text{not}\\quad \\mathbb{E}\\!\\left[\\, Y \\cdot \\textcolor{#2E5C4D}{\\textstyle\\prod_{s \\ge t} w_s} \\,\\middle|\\, H_t \\right]"></div>
        </div>
        <div class="mathkey">
          <span class="k-accent">a sum of centered treatment scores</span>
          <span class="k-second">a product of future weights</span>
        </div>
        <p class="lede">Differentiating at zero collapses the product into a sum.
        That single step is the whole technical contribution.</p>
        """,
    ),
    (
        "theorem + note",
        "",
        """
        <h3>What the collapse buys you.</h3>
        <div class="theorem">
          <span class="label">Proposition 1 · score representation</span>
          <p>Under sequential randomization and bounded utility, the
          future-path incremental excursion effect admits the representation
          above, with variance growing <strong>linearly</strong> rather than
          <strong>geometrically</strong> in the number of remaining decision
          points.</p>
        </div>
        <div class="note" style="margin-top:1.1em">
          <span class="label">assumption</span>
          <p>Randomization probabilities are known and bounded away from 0 and
          1 — which, in a micro-randomized trial, they are by design.</p>
        </div>
        """,
    ),
    (
        "cols.two.ruled — comparison",
        "",
        """
        <h3>Two framings, two failure modes.</h3>
        <div class="cols two ruled">
          <div>
            <span class="t">Deterministic regime</span>
            <p>Compare “always treat” to “never treat” over the remaining
            horizon.</p>
            <p>Interpretable. Familiar. Requires positivity at every path,
            which no 180-day trial has.</p>
          </div>
          <div>
            <span class="t">Incremental tilt</span>
            <p>Perturb the odds and read the derivative.</p>
            <p>Anchored to the policy the trial actually ran. Costs you a limit
            interpretation instead of a regime interpretation.</p>
          </div>
        </div>
        """,
    ),
    (
        "sketch — conceptual contrast",
        "",
        """
        <h3>The difference, drawn.</h3>
        <div class="sketch"><img src="figures/tilt-vs-regime.svg" alt=""></div>
        """,
    ),
    (
        "plate — matplotlib figure",
        "",
        """
        <h3>And this is why it matters at 180 days.</h3>
        <div class="plate"><img src="figures/horizon-curse.png"
             style="max-height:52vh" alt=""></div>
        <p class="figure-caption">Illustrative, p = 0.4. At the horizons
        LowSalt4Life actually runs, the product form is arithmetic that no
        sample size repairs.</p>
        """,
    ),
    (
        "steps — numbered phase cards",
        "",
        """
        <h3>Estimation, in four passes.</h3>
        <div class="steps">
          <div class="step"><p><span class="n">01</span></p><p><span class="t">Fit the tail</span></p>
            <p>Backward continuation values, one regression per decision time,
            on the first fold.</p></div>
          <div class="step"><p><span class="n">02</span></p><p><span class="t">Build the
            pseudo-outcome</span></p>
            <p>Combine the centered score with the fitted tail to form the
            augmented signal.</p></div>
          <div class="step"><p><span class="n">03</span></p><p><span class="t">Cross-fit</span></p>
            <p>Swap folds. Average. This keeps nuisance error out of the
            influence function.</p></div>
          <div class="step"><p><span class="n">04</span></p><p><span class="t">Project</span></p>
            <p>Regress the pseudo-outcome on decision-time summaries to read
            off moderation.</p></div>
        </div>
        """,
    ),
    (
        "table",
        "",
        """
        <h3>What the simulation says.</h3>
        <table>
          <thead><tr><th>Estimator</th><th>Horizon 10</th><th>Horizon 25</th>
            <th>Horizon 40</th></tr></thead>
          <tbody>
            <tr><td>Direct score</td><td>1.00</td><td>1.00</td><td>1.00</td></tr>
            <tr><td>Augmented, non-recursive</td><td>0.71</td><td>0.68</td>
              <td>0.66</td></tr>
            <tr><td><strong>Recursive tail regression</strong></td>
              <td><strong>0.44</strong></td><td><strong>0.39</strong></td>
              <td><strong>0.37</strong></td></tr>
            <tr><td>Product-weight IPW</td><td>3.9</td><td>61</td>
              <td>2 400</td></tr>
          </tbody>
        </table>
        <p class="figure-caption">Relative MSE, 2 000 replicates, n = 300.</p>
        """,
    ),
    (
        "statement — the close",
        ".statement",
        """
        <h2>Therefore: you can ask a six-month question of a six-month trial
        without pretending the world is Markov.</h2>
        <p class="lede">That is the whole talk.</p>
        """,
    ),
]


PAGE = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<title>print-tech · specimen board</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght,SOFT,WONK@0,9..144,300..700,0..100,0..1;1,9..144,300..700,0..100,0..1&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
<style>
__THEME__

/* ---- contact-sheet chrome (not part of the deck theme) ---- */
html, body { margin:0; padding:0; background:#E4E1DB; }
body { font-family: Inter, system-ui, sans-serif; }
.board { padding: 40px 40px 80px; max-width: 1400px; margin: 0 auto; }
.board > header { margin: 24px 0 40px; }
.board > header h1 {
  font-family: Fraunces, Georgia, serif; font-size: 34px; font-weight: 600;
  font-variation-settings: "opsz" 144, "SOFT" 0, "WONK" 1;
  color:#1A1917; margin:0 0 8px; letter-spacing:-0.02em; }
.board > header p { color:#56534D; font-size:14px; max-width:62ch; margin:0; }
.spec { margin-bottom: 46px; }
.spec > .cap {
  font-size: 11px; font-weight: 600; letter-spacing: 0.14em;
  text-transform: uppercase; color:#8C877E; margin-bottom: 10px;
  display:flex; gap:10px; align-items:baseline; }
.spec > .cap b { color:#B4471F; font-weight:600; }

/* The frame emulates reveal's stage. reveal.js renders a 1280x720 box with a
   40px root font and then scales the whole thing; without that root, every
   em in the theme resolves against the browser's 16px default and the deck
   renders at 40% size with a huge void under each headline. */
.frame {
  width: 1280px; height: 720px; font-size: 40px; transform-origin: top left;
  background:#F5F4F2; box-shadow: 0 2px 26px rgba(0,0,0,0.13);
  overflow: hidden; position: relative; }
.shrink { height: 0; overflow: visible; }
.reveal { width:100%; height:100%; font-size: inherit; }
.reveal > .slides { width:100%; height:100%; }
/* `center: true` in _quarto.yml — reveal centres the content block. */
.reveal > .slides > section {
  width:100%; height:100%; box-sizing:border-box;
  display:flex; flex-direction:column; justify-content:center; }
.reveal > .slides > section.top { justify-content:flex-start; }
.reveal > .slides > section.divider { justify-content:flex-end; }
.reveal img { max-width:100%; }
</style>
</head><body>
<div class="board">
<header>
<h1>print-tech — specimen board</h1>
<p>Every layout pattern in the system, at true 1280×720, scaled to fit. This is
the same CSS the Quarto deck uses; the slide chrome around it is not. Content is
real material from the paper so the type is being tested against long variable
names and display math rather than placeholder text.</p>
</header>
__SLIDES__
</div>
<script>
window.addEventListener('load', function () {
  document.querySelectorAll('.katex-display[data-tex]').forEach(function (el) {
    try { katex.render(el.dataset.tex, el, {displayMode:true, throwOnError:false}); }
    catch (e) { el.textContent = el.dataset.tex; }
  });
  function fit() {
    var w = Math.min(document.querySelector('.board').clientWidth - 80, 1280);
    var s = w / 1280;
    document.querySelectorAll('.frame').forEach(function (f) {
      f.style.transform = 'scale(' + s + ')';
      f.parentElement.style.height = (720 * s) + 'px';
    });
  }
  fit(); window.addEventListener('resize', fit);
});
</script>
</body></html>
"""


def build() -> str:
    scss = open(os.path.join(TALK, "theme", "print-tech.scss"), encoding="utf-8").read()
    theme = compile_scss(scss)

    blocks = []
    for i, (caption, cls, body) in enumerate(SLIDES, start=1):
        blocks.append(
            '<div class="spec">\n'
            f'  <div class="cap"><b>{i:02d}</b><span>{caption}</span></div>\n'
            '  <div class="shrink"><div class="frame">\n'
            '    <div class="reveal"><div class="slides">\n'
            f'      <section class="{cls.lstrip(".")}">{body}</section>\n'
            "    </div></div>\n"
            "  </div></div>\n"
            "</div>"
        )

    html = PAGE.replace("__THEME__", theme).replace("__SLIDES__", "\n".join(blocks))
    path = os.path.join(TALK, "preview.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


if __name__ == "__main__":
    print("wrote", build())
