# LLM extension sources

The closing section connects response-policy evaluation to AI coaching and
uses the uploaded NeurIPS conversation-analysis bundle as a proof of concept.

`nature-health-agent.png` and `bloom-first-page.png` are authentic captures
of a coauthor publication listing and the official Bloom project page.
They show the referenced papers; they are not reconstructed PDF pages.
Their source URLs, capture kinds, and hashes are recorded in `provenance.json`.

`neurips-sources/` contains unchanged aggregate results, a specification, and
the working mathematical note copied from the uploaded October 27 bundle.
The main talk displays all eight `Q`, `K=1` directions for both outcomes,
plus the uncertainty-language closing example. The plots and table use `KL_gradient` and the `simultaneous_48_low/high`
columns from `real_K1_anchor_comparison.csv`. These bands use the latest
extension's whole-area-chair refit bootstrap over a fixed 48-coordinate
comparison family. They all include zero; earlier feature selection remains
outside that family. The earlier pipeline report's analytic intervals are
not substituted for these intervals.

The data concern AI-assisted paper review: 422 matched conversations in
345 area-chair groups. The observed experiment has one replay per actual
history. Same-law independent replay and suitable selection/observation
conditions are working assumptions. Semantic anchors are working response
measurements. The results motivate confirmation and eventual evaluation in
coaching; they do not establish a clinical effect.

No supplied analysis code, new simulations, or participant-data analyses
were run to prepare the slides. The original upload remains outside Git.


`neurips-gradients-ac-quality.*` and `neurips-gradients-usefulness.*` show
all eight directions on identical axes, with numeric estimates and bands.
The display label “Criticism (vs praise)” corresponds to critical valence;
“Agreement with user” corresponds to reviewer agreement. These are the
positive poles of the original fixed anchors. `gradient-figures.json`
records all 16 plotted rows and hashes. Rebuild the scientific figures with
`python talks/scripts/make_neurips_gradient_figures.py` from the repo root.


`coaching-conversation.svg` and `reviewing-conversation.svg` use matching
layouts and invented teaching dialogue. The coaching endpoint is hypothetical;
the review version identifies the two observed analysis endpoints. The
reproducible generator and exact SVG hashes are recorded in
`conversation-diagrams.json`. The official design source is documented in
`neurips-design-source.json`; it is distinct from the supplied exploratory
replay/gradient analysis. Study-arm assignment is not response-level sampling.
