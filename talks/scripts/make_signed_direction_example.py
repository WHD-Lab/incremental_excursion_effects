#!/usr/bin/env python3
"""Verify a hypothetical signed-direction example by exact rational enumeration.

The balanced marker S in {-1,+1} is observed before a two-decision window and
held fixed. Given S and the actions, the two binary app-opening outcomes are
independent, with no carryover and

    Pr(Y_{u+1}=1 | S=s, A_u=a) = 2/5 + s/10 + s*a/5.

Reference actions are independent Bernoulli(1/2). The utility is the TOTAL
number of openings, U=Y2+Y3. We compare the uniform direction g=1 with the
signed direction g=S. Every (S,A1,Y2,A2,Y3) path is enumerated using fractions;
no participant records are read, no model is fitted, and no random draws or
Monte Carlo experiments are used. This script writes only the JSON manifest.
"""
from __future__ import annotations

from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib
import json


TALK = Path(__file__).resolve().parents[1]
TARGET = TALK / "figures/research/signed-direction-example.json"
REFERENCE_PROBABILITY = F(1, 2)


def bernoulli(value: int, probability: F) -> F:
    return probability if value else 1 - probability


def opening_probability(state: int, action: int) -> F:
    return F(2, 5) + F(state, 10) + F(state * action, 5)


def exact_reference_quantities() -> dict:
    """Enumerate all 32 positive-probability reference-policy paths."""
    totals = {
        "probability_mass": F(0),
        "reference_value": F(0),
        "reference_expected_notifications": F(0),
    }
    directions = {
        name: {
            "score_mean": F(0),
            "theta": F(0),
            "first_opening_derivative": F(0),
            "second_opening_derivative": F(0),
            "kl_metric_J": F(0),
            "net_dosage_derivative": F(0),
        }
        for name in ("uniform", "signed")
    }
    paths = []
    for state in (-1, 1):
        for a1, y2, a2, y3 in product((0, 1), repeat=4):
            probability = (
                F(1, 2)
                * REFERENCE_PROBABILITY
                * bernoulli(y2, opening_probability(state, a1))
                * REFERENCE_PROBABILITY
                * bernoulli(y3, opening_probability(state, a2))
            )
            utility = y2 + y3
            notifications = a1 + a2
            totals["probability_mass"] += probability
            totals["reference_value"] += probability * utility
            totals["reference_expected_notifications"] += probability * notifications
            path_scores = {}
            for name, direction in (("uniform", 1), ("signed", state)):
                score = direction * (
                    F(a1) - REFERENCE_PROBABILITY
                    + F(a2) - REFERENCE_PROBABILITY
                )
                result = directions[name]
                result["score_mean"] += probability * score
                result["theta"] += probability * utility * score
                result["first_opening_derivative"] += probability * y2 * score
                result["second_opening_derivative"] += probability * y3 * score
                result["kl_metric_J"] += probability * (
                    2 * REFERENCE_PROBABILITY
                    * (1 - REFERENCE_PROBABILITY) * direction**2
                )
                result["net_dosage_derivative"] += probability * notifications * score
                path_scores[name] = str(score)
            paths.append({
                "s": state, "a1": a1, "y2": y2, "a2": a2, "y3": y3,
                "probability": str(probability),
                "utility": utility,
                "notifications": notifications,
                "scores": path_scores,
            })

    assert totals == {
        "probability_mass": F(1),
        "reference_value": F(4, 5),
        "reference_expected_notifications": F(1),
    }
    assert len(paths) == 32
    assert all(F(path["probability"]) > 0 for path in paths)
    assert directions["uniform"] == {
        "score_mean": F(0), "theta": F(0),
        "first_opening_derivative": F(0),
        "second_opening_derivative": F(0),
        "kl_metric_J": F(1, 2), "net_dosage_derivative": F(1, 2),
    }
    assert directions["signed"] == {
        "score_mean": F(0), "theta": F(1, 10),
        "first_opening_derivative": F(1, 20),
        "second_opening_derivative": F(1, 20),
        "kl_metric_J": F(1, 2), "net_dosage_derivative": F(0),
    }
    return {"totals": totals, "directions": directions, "paths": paths}


def exact_value_at_probabilities(q_plus: F, q_minus: F) -> tuple[F, F]:
    """Independently enumerate value and dosage for two state-specific policies.

    This uses rational action probabilities directly. For the odds tilt,
    q_plus=q_minus=expit(epsilon) for g=1; q_minus=1-q_plus for g=S.
    """
    mass, value, dosage = F(0), F(0), F(0)
    for state in (-1, 1):
        q = q_plus if state == 1 else q_minus
        for a1, y2, a2, y3 in product((0, 1), repeat=4):
            probability = (
                F(1, 2)
                * bernoulli(a1, q)
                * bernoulli(y2, opening_probability(state, a1))
                * bernoulli(a2, q)
                * bernoulli(y3, opening_probability(state, a2))
            )
            mass += probability
            value += probability * (y2 + y3)
            dosage += probability * (a1 + a2)
    assert mass == 1
    return value, dosage


def verify_closed_curves() -> list[dict]:
    """Check the value curves at exact rational probabilities, without draws."""
    checks = []
    for q in (F(0), F(1, 4), F(1, 2), F(3, 4), F(1)):
        uniform_value, uniform_dosage = exact_value_at_probabilities(q, q)
        signed_value, signed_dosage = exact_value_at_probabilities(q, 1 - q)
        assert uniform_value == F(4, 5)
        assert uniform_dosage == 2 * q
        assert signed_value == F(3, 5) + F(2, 5) * q
        assert signed_dosage == 1
        checks.append({
            "q": str(q),
            "uniform_value": str(uniform_value),
            "uniform_expected_notifications": str(uniform_dosage),
            "signed_value": str(signed_value),
            "signed_expected_notifications": str(signed_dosage),
        })
    # expit'(0)=1/4: check the closed-curve slopes independently of the scores.
    assert F(2, 5) * F(1, 4) == F(1, 10)
    assert 2 * F(1, 4) == F(1, 2)
    return checks


def main() -> None:
    result = exact_reference_quantities()
    curve_checks = verify_closed_curves()
    manifest = {
        "kind": "Exact hypothetical teaching example; not observed LowSalt4Life results",
        "status": {
            "hypothetical": True,
            "participant_records_read": False,
            "model_fitted": False,
            "monte_carlo": False,
            "outputs": ["figures/research/signed-direction-example.json"],
        },
        "model": {
            "state_distribution": "Pr(S=-1)=Pr(S=+1)=1/2",
            "state_timing": "S is observed before the two-decision window and held fixed for both decisions",
            "illustrative_state_labels": {
                "+1": "App opening observed before the two-visit window",
                "-1": "No app opening observed before the two-visit window",
            },
            "state_caution": "This frozen marker is not updated using Y2; it is not the paper's evolving previous-eligible-visit direction or the learner's past-week feature",
            "opening_law": "Y_{u+1}|S=s,A_u=a ~ Bernoulli(2/5+s/10+s*a/5), u=1,2",
            "conditional_independence": "Given S and the actions, Y2 and Y3 are independent; no carryover; S does not change",
            "reference_policy": "A1 and A2 are independently Bernoulli(1/2), conditional on S",
            "utility": "U=Y2+Y3, the total number of openings across two decisions",
            "directions": {"uniform": "g_u=1", "signed": "g_u=S"},
            "tilted_policy": "q_s(epsilon)=expit(epsilon*g(s)) at both decisions",
        },
        "opening_probabilities": {
            "s_plus_1": {"no_send": "1/2", "send": "7/10", "contrast": "1/5"},
            "s_minus_1": {"no_send": "3/10", "send": "1/10", "contrast": "-1/5"},
        },
        "formulae": {
            "general_value": "V_g(epsilon)=4/5+(q_{+1}(epsilon)-q_{-1}(epsilon))/5",
            "uniform_value": "V_uniform(epsilon)=4/5",
            "signed_value": "V_signed(epsilon)=3/5+(2/5)*expit(epsilon)",
            "uniform_expected_notifications": "D_uniform(epsilon)=2*expit(epsilon)",
            "signed_expected_notifications": "D_signed(epsilon)=1",
            "reference_score": "G^g=g(S)*[(A1-1/2)+(A2-1/2)]",
            "utility_derivative": "theta^g=E[U*G^g]=2*(1/4)*E[g(S)*(S/5)]",
            "kl_metric": "J^g=E[sum_{u=1}^2 p_u*(1-p_u)*g(S)^2]=1/2; path KL=(epsilon^2/2)*J^g+o(epsilon^2)",
            "net_dosage_derivative": "D'_g(0)=E[(A1+A2)*G^g]",
        },
        "exact_values": {
            **{key: str(value) for key, value in result["totals"].items()},
            "theta_uniform": str(result["directions"]["uniform"]["theta"]),
            "theta_signed": str(result["directions"]["signed"]["theta"]),
            "J_uniform": str(result["directions"]["uniform"]["kl_metric_J"]),
            "J_signed": str(result["directions"]["signed"]["kl_metric_J"]),
            "net_dosage_derivative_uniform": str(result["directions"]["uniform"]["net_dosage_derivative"]),
            "net_dosage_derivative_signed": str(result["directions"]["signed"]["net_dosage_derivative"]),
        },
        "direction_details": {
            name: {key: str(value) for key, value in quantities.items()}
            for name, quantities in result["directions"].items()
        },
        "units": {
            "theta": "Expected total openings per unit log-odds tilt",
            "net_dosage_derivative": "Expected total notifications per unit log-odds tilt",
            "utility_caution": "Using average openings U=(Y2+Y3)/2 would halve theta_signed to 1/20",
        },
        "verification": {
            "method": "Exact rational path enumeration, independent tilted-policy enumeration, and closed-curve derivative checks; no Monte Carlo",
            "path_count": len(result["paths"]),
            "positive_probability_path_count": len(result["paths"]),
            "rational_probability_curve_checks": curve_checks,
            "curve_check_endpoints": "q=0 and q=1 are support-endpoint checks, corresponding to limits of the finite log-odds tilt",
            "reference_paths": result["paths"],
        },
        "script": "scripts/make_signed_direction_example.py",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Exact rational checks passed: E[U]=4/5; theta_uniform=0; "
          "theta_signed=1/10; J_uniform=J_signed=1/2; "
          "net dosage derivatives uniform=1/2, signed=0.")
    print(f"Wrote {TARGET.relative_to(TALK)}")


if __name__ == "__main__":
    main()
