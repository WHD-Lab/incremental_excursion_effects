---
name: print-tech-talk
description: Build conference and seminar talks as Quarto reveal.js decks in the print-tech style — warm-paper editorial typography, one claim per slide, ABT narrative structure, KaTeX math, hand-drawn schematics. Use when Walter asks for a talk, seminar, deck, slides, colloquium, job talk, or presentation, or asks to turn a paper into a talk. Also use when editing or restyling an existing print-tech deck.
---

# print-tech talks

A system for building talks that argue rather than enumerate. It exists because
the default academic deck — a title, six bullets, a theorem, repeat — makes the
audience read instead of listen, and makes the speaker narrate their own slides.

Two things are non-negotiable and everything else follows from them:

1. **The headline is a sentence you will say out loud.** Not a topic label.
   "Estimation" is a label. "The product collapses into a sum, and that is the
   whole contribution" is a headline.
2. **One claim per slide.** If a slide carries two claims, it is two slides.
   Slides are free; attention is not.

---

## Before writing any slides

Ask, or infer from context, four things. Do not start drafting without them.

- **Length.** 30 min ≈ 26–34 slides. 45 min ≈ 38–48. 60 min ≈ 50–62. These
  counts are high because most slides carry one sentence and go by in 20 seconds.
- **Audience.** Statistics/biostatistics? Applied health science? Mixed? This
  decides how many slides sit before the first equation. For a data-science /
  stat audience, expect the first display equation around slide 12–15.
- **The one thing they should remember.** Write it down as a single sentence
  before drafting. If you cannot, the talk is not ready to build.
- **Whether there is a "what I've been up to" opener.** If yes it is one slide
  by default, and it is *not* a CV recital — see "The opener" below.

---

## Structure: ABT, not IMRaD

A paper is IMRaD. A talk is **ABT** — *And, But, Therefore*. Every talk, and
every section inside it, has this shape:

- **AND** — the settled world. What we do, what we already believe. Calm,
  familiar, no tension. Usually 25% of the runtime.
- **BUT** — the break. Something does not work, and the audience should feel
  slightly uncomfortable. This is the single most important slide in the talk.
  It gets a `.statement` layout and nothing else on it.
- **THEREFORE** — the response. Your contribution, then the evidence for it.
  Roughly 60% of the runtime.

Failure modes to watch for in your own draft:

- **"And, and, and."** A list of true things with no tension. Symptom: no slide
  in the first third makes the audience uneasy.
- **"Despite, however, yet."** Multiple competing tensions. Symptom: the
  audience cannot say afterwards what the problem was. Pick one BUT.

Write the ABT as three sentences in a comment at the top of the `.qmd` before
writing slides, and check the draft against it at the end.

### The opener ("what I've been up to")

When the talk starts with a research-programme framing, it must earn the
technical half, not preface it. **Default to one slide**: a `.steps` block with
one card per prior thread, and the turn as the `.lede` beneath — "every one of
them assumes X; none of them asks Y." Citations go in the `.kicker`, not on
cards.

Expand past one slide only if the prior work *is* the talk. Never a slide of
paper thumbnails. Never a grant list. The opener is narrative setup for the
BUT, not evidence of productivity.

---

## Toolchain

Quarto → reveal.js. Chosen because KaTeX renders statistical display math
natively, figures come straight from the Python pipeline, and the whole visual
system lives in one SCSS file.

```
talks/
  _quarto.yml                  format defaults + an explicit `render:` list
  <talkname>.qmd               the deck
  theme/print-tech.scss        the design system
  theme/print-tech.mplstyle    matplotlib rcparams matched to the deck
  scripts/sketch.py            hand-drawn SVG primitives
  scripts/make_figures.py      figure build
  scripts/make_preview.py      static contact sheet, no Quarto needed
  figures/                     generated — never hand-edited
```

Build:

```bash
quarto render talks/<talkname>.qmd              # → talks/_output/<talkname>.html
quarto render talks/<talkname>.qmd --to pdf     # venue backup (needs Chrome)
python talks/scripts/make_figures.py            # regenerate figures
python talks/scripts/make_preview.py            # contact sheet, opens in any browser
```

`_quarto.yml` must carry an explicit `render:` list. With `type: default` and
no list, Quarto renders every `.qmd` **and `.md`** in the directory, so README
and outline files come out as slide decks.

Speaker notes go in `::: {.notes}` blocks. Press `S` in the rendered deck.

If Quarto is unavailable, `make_preview.py` still produces a reviewable
`talks/preview.html` — use it to check design work without a render.

---

## The visual system

Full class catalogue: **`references/patterns.md`**. Read it before writing
slides. The short version:

| Pattern | Class | Use for |
|:---|:---|:---|
| Statement | `{.statement}` | One sentence, nothing else. ~half the deck. |
| Divider | `{.divider}` | Numbered section break. Three or four per talk, max. |
| Hero equation | `.mathframe` | A single equation between hairlines. |
| Formal block | `.theorem` / `.defn` | Propositions, definitions. |
| Aside | `.note` | Assumptions, caveats, scope limits. |
| Comparison | `.cols.two.ruled` | Only when the contrast *is* the point. |
| Pipeline | `.steps` | Four numbered phase cards, never five. |
| Schematic | `.sketch` | Hand-drawn SVG on bare paper. |
| Result plate | `.plate` | Matplotlib figure in a hairline frame. |

Palette, fixed: paper `#F5F4F2`, ink `#1A1917`, soft `#56534D`, faint `#8C877E`,
rule `#D6D2CA`, accent `#B4471F`, second `#2E5C4D`. **One accent.** The second
colour exists for a two-series contrast and for nothing else — never for
decoration, never for a third bullet.

Type: **Fraunces** for display and body — driven through its `opsz` (144 for
display, 14 for text), `SOFT` and `WONK` axes, which is what gives it presence;
at default settings it is flat. Inter for chart furniture and eyebrows,
JetBrains Mono for code. Headlines are never uppercase; eyebrows always are.

Units in the theme are **em against a 40px root on a 1280×720 stage**. Never
`vw`/`vh` — those resolve against the browser viewport, not the slide, and
break both PDF export and the static preview.

---

## Math

Write **plain TeX**. Do not define `\gdef` / `\newcommand` macros and do not
add an `{{< include >}}` for a macros file. This was tried and it breaks in two
ways: a literal `#` inside a macro body must be doubled (`\gdef\hi#1{\textcolor{##B4471F}{#1}}`),
and even written correctly KaTeX only carries `\gdef` between separate math
blocks when `globalGroup` is set, which Quarto does not expose. So:

| Write this | Not this |
|:---|:---|
| `\mathbb{E}` | `\E` |
| `\operatorname{logit}` | `\logit` |
| `\mid` | `\given` |
| `\textcolor{#B4471F}{...}` | `\hi{...}` |

Rules:

- **One equation per slide, usually.** If a slide has a `.mathframe`, it should
  have a headline, the equation, a gloss, and nothing more.
- **Colour the term you are talking about.** `#B4471F` for the term the slide
  is about, `#2E5C4D` for what it contrasts against, `#8C877E` to de-emphasise.
  Then add a `.mathkey` legend pairing each colour to plain English. An equation
  the audience can read the *shape* of in two seconds is worth six they must
  parse.
- **Every equation gets a gloss** — one sentence in `.gloss` saying what it
  means in words. If you cannot write the gloss, the equation is not ready to
  show.
- **Never paste an equation as an image.** KaTeX handles ordinary statistical
  display math. If KaTeX chokes, simplify the equation rather than rasterising
  it — a display so complex KaTeX fails is too complex for a slide anyway.
- Copy notation from the paper exactly. A symbol that differs between the talk
  and the preprint costs the audience more than the keystrokes save you.

## Figures

Three pathways, and the choice is semantic, not aesthetic:

**Hand-drawn (`scripts/sketch.py` → `.sketch`)** — for anything conceptual: study
schematics, timelines, DAGs, before/after contrasts. The imperfect line tells
the room "this is a diagram of an idea." Use for the narrative half, and for the
MRT trial schematics specifically. Seed every `Sketch` so figures don't churn in git.

**Precise vector (TikZ → SVG → `.sketch` without the roughening)** — when the
diagram must match a figure in the paper exactly.

**Matplotlib (`theme/print-tech.mplstyle` → `.plate`)** — for results.
`plt.style.use("talks/theme/print-tech.mplstyle")` and the figure lands in the
deck's palette and type. Existing paper figures should be *re-rendered* through
this style sheet rather than dropped in as-is; a figure in Computer Modern on a
Spectral slide reads as a screenshot.

Every figure gets a `.figure-caption` that says what to notice — not what it is.
"Relative MSE by horizon" is a label. "The product form is arithmetic no sample
size repairs" is a caption.

---

## Anti-patterns

- **A bullet list where prose would do.** The theme styles `ul` deliberately
  plainly to discourage it. Three bullets is the ceiling and it should feel like
  a concession.
- **A slide with a heading that is a noun phrase.** "Simulation Study" is a
  divider at best. The results slide's headline is what the simulation *showed*.
- **Restating the abstract on slide two.** Outline slides included. The audience
  cannot navigate an outline they have no context for; use `.divider` slides to
  orient them as you arrive.
- **Reading the equation aloud symbol by symbol.** The gloss is what you say.
  The equation is what they look at.
- **Reusing a paper figure at paper density.** A four-panel figure is four
  slides or one panel. Never four panels at 30% scale.
- **A second accent colour.** See palette.
- **Animation.** `transition: none` is set in `_quarto.yml` on purpose. Momentum
  comes from the argument.
- **Backup slides that duplicate the main deck.** Backup slides answer questions
  you expect; they are not the cut material.

---

## Working process

1. Write the ABT in three sentences at the top of the `.qmd`, in a comment.
2. Draft **headlines only** — every slide's one sentence, in order, no bodies.
   Read them top to bottom. They should be a coherent paragraph. Fix the
   argument here, where it is cheap.
3. Fill in bodies, picking the layout pattern that matches the claim.
4. Build figures last. Figures are expensive and the argument moves.
5. Render, then read the deck at `make_preview.py` scale to catch overset type
   and slides that are secretly two slides.
6. Check runtime: count slides, divide by ~1.3 slides/minute for statement-heavy
   decks, ~0.6 for math-heavy ones.
