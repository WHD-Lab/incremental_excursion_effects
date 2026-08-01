# Layout pattern catalogue

Every class in `theme/print-tech.scss`, what it is for, and the Quarto markup
that produces it. Patterns are listed roughly in order of how often you should
reach for them.

---

## 1. `.statement` — one sentence, nothing else

The workhorse. Roughly half of a good deck. Vertically centred, headline capped
at 20ch so it breaks into two or three commanding lines.

```markdown
## A prompt to skip the salt might do nothing today and everything by March. {.statement}

::: {.lede}
Optional. One sentence of amplification, never two.
:::

::: {.kicker}
Optional attribution, bottom-left, small caps.
:::
```

Use it for: the AND slides, the BUT slide, every transition, the close.
Do not use it for: anything with a figure, table, or equation.

---

## 2. `.divider` — numbered section break

Bottom-aligned, with a short accent rule above the eyebrow. Three or four per
talk. These are the handholds an audience uses to re-enter after drifting.

```markdown
## Identification {.divider}

::: {.eyebrow}
[01]{.num} · the technical half starts here
:::

::: {.lede}
One sentence on what this section will establish.
:::
```

The `[01]{.num}` span renders the number in accent. Keep the eyebrow to about
six words after the number.

---

## 3. `.mathframe` — the hero equation

Hairlines above and below, left-aligned display math, a gloss beneath.

```markdown
## The estimand is a derivative, not a contrast.

::: {.mathframe}
$$
\psi_t(\delta) = \left.\frac{\partial}{\partial \epsilon}
\mathbb{E}\!\left[ Y \mid H_t \right]_{\pi_\epsilon}\right|_{\epsilon=0}
$$

::: {.gloss}
The local derivative of expected downstream utility under an infinitesimal
log-odds tilt of future treatment probabilities.
:::
:::
```

With coloured terms and a legend:

```markdown
::: {.mathframe}
$$
\psi_t = \mathbb{E}\!\left[ Y \cdot \textcolor{#B4471F}{\sum_{s \ge t} \delta_s (A_s - \pi_s)}
\mid H_t \right]
$$
:::

::: {.mathkey}
[a sum of centered treatment scores]{.k-accent}
[a product of future weights]{.k-second}
:::
```

Use `\textcolor` with the literal hex — `#B4471F` accent, `#2E5C4D` second,
`#8C877E` faint. **No `\gdef` macros**: a literal `#` inside a macro body must
be doubled, and KaTeX does not reliably carry `\gdef` between math blocks under
Quarto. The `.mathkey` classes `.k-accent` / `.k-second` must match the colours
you used.

---

## 4. `.theorem` and `.defn` — formal blocks

A rule above, a small-caps label, then the statement. Rigour without Beamer's
grey boxes.

```markdown
::: {.theorem}
[Proposition 1 · score representation]{.label}

Under sequential randomization and bounded utility, the effect admits the
representation above, with variance growing **linearly** rather than
**geometrically** in the horizon.
:::
```

`.defn` is identical but with a faint rather than accent label — use it when the
block is setting up notation rather than claiming a result.

Never put a proof on a slide. Put the one step that matters, as a `.statement`.

---

## 5. `.note` — recessed aside

Sunk background, accent left border. For assumptions, scope limits, and the
caveat you would otherwise say apologetically.

```markdown
::: {.note}
[assumption]{.label}
Randomization probabilities are known and bounded away from 0 and 1 — which,
in a micro-randomized trial, they are by design.
:::
```

One per slide, maximum. Two notes means the slide is a caveat slide, which is
never a slide anyone wants.

---

## 6. `.cols` — column grids

```markdown
:::: {.cols .two .ruled}

::: {.c}
[Deterministic regime]{.t}

Compare "always treat" to "never treat".
:::

::: {.c}
[Incremental tilt]{.t}

Perturb the odds and read the derivative.
:::

::::
```

Modifiers: `.two`, `.three`, `.wide-left` (1.55:1), `.wide-right` (1:1.55),
and `.ruled` to add a hairline between columns.

Use `.two.ruled` **only when the contrast is the point.** Two unrelated things
side by side is two slides. `.wide-left` is the right choice for figure-plus-
commentary.

---

## 7. `.steps` — numbered phase cards

Borrowed from the roadmap pattern. An estimation pipeline, a study timeline, a
proof strategy. Four cards. Five will not fit and three looks thin.

```markdown
:::: {.steps}

::: {.step}
[01]{.n}

[Fit the tail]{.t}

Backward continuation values, one regression per decision time.
:::

::: {.step}
[02]{.n}

[Build the pseudo-outcome]{.t}

Combine the centered score with the fitted tail.
:::

::::
```

Card bodies are one sentence. If a card needs two, it needs its own slide.

**Never use a `####` heading inside a card or column.** Pandoc's revealjs
writer turns any div containing a heading into a `<section>`, so the card stops
being a column and becomes a vertical sub-slide reachable only with the DOWN
arrow. Use `[Title]{.t}` — and leave a blank line after `[NN]{.n}` and after
`[Title]{.t}`, or markdown swallows the next line as paragraph continuation.

Outer fences must be longer than inner ones: `::::` around `:::`.

---

## 8. `.sketch` — hand-drawn schematic

```markdown
::: {.sketch}
![](figures/mrt-timeline.svg){width="100%" fig-alt="..."}
:::

::: {.figure-caption}
What to notice, not what it is.
:::
```

No frame — the sketch sits directly on the paper. Generate with
`scripts/sketch.py`; always pass a `seed` so the jitter is reproducible.

Available primitives: `line`, `polyline`, `rect`, `circle`, `arrow`, `curve`,
`underline`, `text`, `label` (small caps), `math` (italic serif, matches KaTeX).

`fig-alt` is required. Describe what the diagram shows, not that it is a diagram.

---

## 9. `.plate` — matplotlib result

```markdown
::: {.plate}
![](figures/horizon-curse.png){width="82%" fig-alt="..."}
:::
```

Hairline frame and white mat, so it reads as a plate set in the same book rather
than a screenshot. Always generate through `theme/print-tech.mplstyle`.

Cap width at ~80% — the theme caps plate height at 12em (480px on a 1280×720
stage). A figure that fills the slide leaves no room for the headline, and the
headline is the argument.

---

## 10. Tables

Plain markdown. The theme handles the rest: uppercase heads, rules top and
bottom, tabular numerals, hairline row separators.

```markdown
| Estimator | Horizon 10 | Horizon 40 |
|:---|---:|---:|
| Direct score | 1.00 | 1.00 |
| **Recursive tail regression** | **0.44** | **0.37** |
```

Six rows is the ceiling. Right-align numbers, left-align labels. Bold the row
that is your result — exactly one row.

---

## 11. Inline text utilities

- `[text]{.mark}` — accent-tinted highlight sitting under the baseline, like a
  pen mark. Once or twice in a whole deck.
- `::: {.eyebrow}` — the small letterspaced caps line above a headline.
- `::: {.lede}` — larger secondary paragraph, capped at 40ch.
- `::: {.kicker}` — small caption, bottom-left, for attribution and study detail.
- `::: {.figure-caption}` — under figures and tables.

---

## 12. Speaker notes

```markdown
::: {.notes}
The thing you actually say here. Press S in the rendered deck.
:::
```

Write these as you draft. On a `.statement` slide the headline is the sentence
you say, so the note should carry the *next* two sentences, not a restatement.

---

## Sizing reference

| Element | Cap | Why |
|:---|:---|:---|
| `.statement` headline | 20ch | Breaks to 2–3 lines at display size |
| Body paragraph | 46ch | Readable measure at projection distance |
| `.lede` | 40ch | Sits visibly narrower than body |
| `.steps` cards | 4 | Fifth card overflows the grid |
| Table rows | 6 | Beyond this it is a handout |
| Figure height | 11.5em sketch / 12em plate | Leaves room for the headline |
| Bullets in a list | 3 | Beyond this, write prose |
