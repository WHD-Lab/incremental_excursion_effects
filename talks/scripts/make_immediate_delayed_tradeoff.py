#!/usr/bin/env python3
"""Exact hypothetical immediate/later engagement tradeoff, with no Monte Carlo.

Everyone starts in S1=0. The first prompt raises the probability of opening now
from .2 to .4 but reduces later receptivity from .8 to .2. At the next decision,
a prompt is delivered with reference probability .5, and Y3=S2*A2. Thus later
opening is .4 without the first prompt and .1 with it. The immediate and later
rewards are illustrative binary app openings, not observed LS4L findings.

Conditional on A1, Y2 and S2 are independent in this teaching model. The tilt
changes action odds only in state0: A1 has probability expit(epsilon), and A2
has that probability when S2=0 but stays .5 when S2=1. U=Y2+Y3. Every binary
(A1,Y2,S2,A2,Y3) configuration is enumerated using exact rational arithmetic;
16 of the 32 configurations have positive probability because Y3 is fixed by
S2 and A2. No study data are read, no model is fitted, and no draws are made.
"""
from __future__ import annotations

from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib
import json

TALK = Path(__file__).resolve().parents[1]
OUT = TALK / "figures/research"


def bernoulli(value: int, probability: F) -> F:
    return probability if value else 1 - probability


def exact_quantities() -> dict:
    mass, score_mean = F(0), F(0)
    value_now, value_later = F(0), F(0)
    derivative_now, derivative_later = F(0), F(0)
    branch_mass = {a: F(0) for a in (0, 1)}
    branch_now = {a: F(0) for a in (0, 1)}
    branch_later = {a: F(0) for a in (0, 1)}
    paths = []
    for a1, y2, s2, a2, y3 in product((0, 1), repeat=5):
        now_probability = F(1, 5) + F(1, 5) * a1
        receptivity_probability = F(4, 5) - F(3, 5) * a1
        probability = (
            F(1, 2)
            * bernoulli(y2, now_probability)
            * bernoulli(s2, receptivity_probability)
            * F(1, 2)
            * int(y3 == s2 * a2)
        )
        score = F(a1) - F(1, 2) + (1 - s2) * (F(a2) - F(1, 2))
        mass += probability
        score_mean += probability * score
        value_now += probability * y2
        value_later += probability * y3
        derivative_now += probability * y2 * score
        derivative_later += probability * y3 * score
        branch_mass[a1] += probability
        branch_now[a1] += probability * y2
        branch_later[a1] += probability * y3
        paths.append({
            "a1": a1, "y2": y2, "s2": s2, "a2": a2, "y3": y3,
            "probability": str(probability), "score": str(score),
        })
    now = {a: branch_now[a] / branch_mass[a] for a in (0, 1)}
    later = {a: branch_later[a] / branch_mass[a] for a in (0, 1)}
    assert mass == 1 and score_mean == 0
    assert now == {0: F(1, 5), 1: F(2, 5)}
    assert later == {0: F(2, 5), 1: F(1, 10)}
    assert value_now == F(3, 10) and value_later == F(1, 4)
    assert derivative_now == F(1, 20) and derivative_later == -F(3, 40)
    assert value_now + value_later == F(11, 20)
    assert derivative_now + derivative_later == -F(1, 40)
    assert (now[1] - now[0] + later[1] - later[0]) * F(1, 4) == -F(1, 40)
    assert len(paths) == 32
    assert sum(F(path["probability"]) > 0 for path in paths) == 16
    return {
        "reference_value": value_now + value_later,
        "reference_immediate_value": value_now,
        "reference_later_value": value_later,
        "derivative": derivative_now + derivative_later,
        "immediate_derivative": derivative_now,
        "later_derivative": derivative_later,
        "immediate_contrast": now[1] - now[0],
        "later_contrast": later[1] - later[0],
        "paths": paths,
    }


def draw() -> str:
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="360" viewBox="0 0 1100 360" role="img" aria-labelledby="title desc">
<title id="title">Immediate gain, lower later engagement: a hypothetical two-decision example</title>
<desc id="desc">Illustrative opening probabilities, not LS4L estimates. Sending the first prompt raises opening now from20 to40 percent but reduces later receptivity under an assumed burden mechanism. Later opening falls from40 to10 percent under the same later delivery rule, which sends with probability one half when responsive. The first-action contrasts are positive20 percentage points immediately and negative30 percentage points later. This does not show a negative effect of the second prompt: the assumed harm is the first prompt's effect on later receptivity.</desc>
<g font-family="Arial, Liberation Sans, sans-serif" fill="#00274C">
<rect x="12" y="13" width="28" height="4" fill="#FFCB05"/>
<text x="52" y="25" font-size="17" font-weight="700" letter-spacing="1">ILLUSTRATIVE EXAMPLE · TWO DECISIONS</text>
<text x="135" y="69" font-size="25" font-weight="700" text-anchor="middle">First decision</text>
<text x="443" y="65" font-size="25" font-weight="700" text-anchor="middle">Opens now</text>
<text x="443" y="87" font-size="17" fill="#586B7A" text-anchor="middle">immediate response</text>
<text x="704" y="69" font-size="20" font-weight="700" text-anchor="middle">Later receptivity</text>
<text x="974" y="65" font-size="25" font-weight="700" text-anchor="middle">Opens later</text>
<text x="974" y="87" font-size="17" fill="#586B7A" text-anchor="middle">same later delivery rule</text>
<rect x="12" y="103" width="1076" height="69" rx="7" fill="#F1F5F8"/>
<rect x="12" y="193" width="1076" height="69" rx="7" fill="#F1F5F8"/>
<rect x="12" y="103" width="245" height="69" rx="7" fill="#00274C"/>
<rect x="12" y="193" width="245" height="69" rx="7" fill="#00274C"/>
<text x="135" y="147" font-size="26" font-weight="700" fill="white" text-anchor="middle">Send prompt</text>
<text x="135" y="237" font-size="26" font-weight="700" fill="white" text-anchor="middle">No prompt</text>
<text x="443" y="153" font-size="44" font-weight="700" text-anchor="middle">40%</text>
<text x="443" y="243" font-size="44" font-weight="700" text-anchor="middle">20%</text>
<text x="704" y="132" font-size="21" text-anchor="middle">Less receptive</text>
<text x="704" y="156" font-size="17" fill="#586B7A" text-anchor="middle">hypothetical burden</text>
<text x="704" y="222" font-size="21" text-anchor="middle">More receptive</text>
<text x="704" y="246" font-size="17" fill="#586B7A" text-anchor="middle">without this prompt</text>
<text x="974" y="153" font-size="44" font-weight="700" text-anchor="middle">10%</text>
<text x="974" y="243" font-size="44" font-weight="700" text-anchor="middle">40%</text>
<rect x="307" y="280" width="272" height="52" rx="5" fill="#FFF4C2"/>
<rect x="838" y="280" width="250" height="52" rx="5" fill="#FFF4C2"/>
<text x="443" y="299" font-size="16" font-weight="700" text-anchor="middle">IMMEDIATE CONTRAST</text>
<text x="443" y="323" font-size="23" font-weight="700" text-anchor="middle">+20 percentage points</text>
<text x="963" y="299" font-size="16" font-weight="700" text-anchor="middle">LATER CONTRAST</text>
<text x="963" y="323" font-size="23" font-weight="700" text-anchor="middle">−30 percentage points</text>
<text x="12" y="354" font-size="17" fill="#586B7A">Hypothetical opening probabilities; not observed LowSalt4Life results.</text>
</g></svg>
'''


def main() -> None:
    result = exact_quantities()
    OUT.mkdir(parents=True, exist_ok=True)
    svg = OUT / "immediate-delayed-tradeoff.svg"
    svg.write_text(draw(), encoding="utf-8")
    manifest = {
        "kind": "Exact hypothetical teaching example; no clinical data or observed LS4L findings",
        "model": {
            "initial_state": 0,
            "immediate_reward": "Y2|A1 ~ Bernoulli(1/5 + A1/5)",
            "responsive_transition": "S2|A1 ~ Bernoulli(4/5 - 3*A1/5)",
            "conditional_independence": "Y2 and S2 are independent conditional on A1 in this illustrative model",
            "later_reward": "Y3=S2*A2",
            "utility": "U=Y2+Y3",
            "reference_policy": "p1=p2=1/2",
            "direction": "g_u=1{S_u=0}; state1 delivery stays at1/2",
            "mechanism_status": "Burden and reduced later receptivity are assumed, not empirical claims",
        },
        "branch_probabilities": {
            "no_first_prompt": {"opens_now": "1/5", "later_responsive": "4/5", "opens_later": "2/5"},
            "send_first_prompt": {"opens_now": "2/5", "later_responsive": "1/5", "opens_later": "1/10"},
            "later_interpretation": "Opens later averages over S2 under the same50% later action rule when responsive; not conditional on receiving a second prompt",
        },
        "value_curve": "V(epsilon)=3/5-expit(epsilon)/10",
        "exact_values": {key: str(value) for key, value in result.items() if key != "paths"},
        "decimal_values": {key: float(value) for key, value in result.items() if key != "paths"},
        "verification": {
            "method": "Exact rational enumeration and independent analytic derivative check; no Monte Carlo",
            "binary_configurations": 32,
            "positive_probability_paths": 16,
            "deterministic_terminal_reward": "Y3=S2*A2 makes half the binary configurations zero-probability",
            "main_figure_omits_derivatives": True,
            "paths": result["paths"],
        },
        "script": "scripts/make_immediate_delayed_tradeoff.py",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "svg": svg.name,
        "svg_sha256": hashlib.sha256(svg.read_bytes()).hexdigest(),
    }
    target = OUT / "immediate-delayed-tradeoff.json"
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Exact reference value11/20=.55; immediate derivative1/20=.05; "
          "later derivative-3/40=-.075; total derivative-1/40=-.025.")
    print(f"Wrote {svg.relative_to(TALK)} and {target.relative_to(TALK)}")


if __name__ == "__main__":
    main()
