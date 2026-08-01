# talk/ — print-tech presentation system

Quarto → reveal.js decks in a warm-paper editorial style: one claim per slide,
ABT narrative structure, KaTeX math, hand-drawn schematics for concepts and
styled matplotlib plates for results.

## The talk

`jitai-policy-gradients.qmd` — **What Happens When You Change the Policy?**
45 slides, ~45 min, mixed audience. `outline.md` has the headline-only view
with per-act timings and the open items.

```bash
python talk/scripts/check_deck.py                        # lint first
quarto render talk/jitai-policy-gradients.qmd            # → talk/_output/
quarto render talk/jitai-policy-gradients.qmd --to pdf   # venue backup
```

> **⚠ Slides 39–40 use synthetic placeholder estimates.** The figures are
> watermarked PLACEHOLDER and each slide carries a visible note. Regenerate
> from the real LowSalt4Life fit and delete both notes before presenting.

## Install Quarto

WSL / Linux:

```bash
curl -LO https://quarto.org/download/latest/quarto-linux-amd64.deb
sudo dpkg -i quarto-linux-amd64.deb
```

macOS: `brew install --cask quarto`. Nothing else is needed — KaTeX and the
fonts load from CDN and fall back gracefully offline.

## Look at the design without rendering

Open **`preview.html`**. It is a static contact sheet of every layout pattern
at true 1280×720, built from the same CSS the deck uses. Regenerate after
editing the theme:

```bash
python talk/scripts/make_preview.py
```

## Regenerate figures

```bash
python talk/scripts/make_figures.py       # specimen plates
python talk/scripts/make_talk_figures.py  # figures for this talk
```

Requires `matplotlib`. The hand-drawn SVGs have no dependencies.

## What's here

| Path | What it is |
|:---|:---|
| `jitai-policy-gradients.qmd` | The talk |
| `outline.md` | Headline-only view, timings, open items |
| `specimen.qmd` | Specimen deck — every layout pattern |
| `preview.html` | Static contact sheet, generated |
| `theme/print-tech.scss` | The design system |
| `theme/fonts.html` | Fraunces / Inter / JetBrains Mono, loaded from Google Fonts |
| `_quarto.yml` | Format defaults + the `render:` list — only the two decks are built |
| `theme/print-tech.mplstyle` | matplotlib rcparams matched to the deck |
| `scripts/sketch.py` | Hand-drawn SVG primitives (no dependencies, seeded) |
| `scripts/make_figures.py` | Specimen figures |
| `scripts/make_talk_figures.py` | Talk-specific figures |
| `scripts/make_preview.py` | Builds `preview.html` |
| `scripts/check_deck.py` | Structural lint — run before every render |
| `skill/print-tech-talk/` | The agent skill: narrative discipline + pattern catalogue |

## Math

Written as plain TeX — `\mathbb{E}`, `\operatorname{logit}`,
`\textcolor{#B4471F}{...}` — with **no `\gdef` macros**. Macros were tried and
removed: a literal `#` inside a macro body must be doubled (`##`), and KaTeX
only carries `\gdef` between blocks when `globalGroup` is set, which Quarto
does not expose. Plain TeX renders identically under KaTeX and MathJax.

## The two rules

1. **The headline is a sentence you will say out loud.** Not a topic label.
2. **One claim per slide.** Two claims is two slides.

## Palette

| | Hex | Use |
|:---|:---|:---|
| paper | `#F5F4F2` | ground |
| ink | `#1A1917` | headlines, data |
| soft | `#56534D` | body |
| faint | `#8C877E` | eyebrows, captions, axes |
| rule | `#D6D2CA` | hairlines |
| accent | `#B4471F` | **one** accent — the term the slide is about |
| second | `#2E5C4D` | a two-series contrast, and nothing else |

Type: **Fraunces** (display + body, driven through its `opsz` / `SOFT` /
`WONK` axes), Inter (chart furniture, eyebrows), JetBrains Mono (code).
