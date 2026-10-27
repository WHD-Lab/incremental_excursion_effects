#!/usr/bin/env python3
"""Draw two matched, editable conversation schematics for the talk.

The dialogue is invented solely to illustrate the study sequence. This script
reads no transcripts or data, fits no model, and generates no empirical result.
The slide source supplies the unknown-response-law statement in native math.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures/research/llm"
NAVY, MAIZE, INK = "#00274C", "#FFCB05", "#17334D"
SOFT, WASH, PALE = "#586B7A", "#F1F5F8", "#FFF7D6"

SPECS = {
    "coaching-conversation": {
        "title": "Illustrative coaching conversation with stochastic AI responses",
        "eyebrow": "ILLUSTRATIVE COACHING CONVERSATION",
        "prompt_role": "Person prompt",
        "response_role": "AI coach response",
        "turns": [
            ["I want to be", "more active."],
            ["When could a", "short walk fit?"],
            ["Lunchtime", "might work."],
            ["Choose a time;", "check in", "tomorrow."],
        ],
        "outcome_heading": "Later outcome",
        "outcome": ["Activity or", "self-management"],
        "outcome_context": "At program end",
        "footer": "Illustrative dialogue, not a real transcript. The outcome is a measurement target.",
        "description": "A person prompt, a stochastic AI-coach response, a follow-up prompt, another stochastic response, and a later activity or self-management outcome. Each history contains the prompt and earlier turns. Response probabilities are unknown and need not be evaluated. No observed transcript or outcome is shown.",
    },
    "reviewing-conversation": {
        "title": "Illustrative LLM review assistance with stochastic AI responses",
        "eyebrow": "ILLUSTRATIVE LLM REVIEW-ASSISTANCE CONVERSATION",
        "prompt_role": "Reviewer prompt",
        "response_role": "AI review assistant",
        "turns": [
            ["What supports", "this claim?"],
            ["Examine the", "ablation results."],
            ["What else", "should I check?"],
            ["Compare", "assumptions", "and evidence."],
        ],
        "outcome_heading": "Later outcomes",
        "outcome": ["AC review quality", "Recorded reviewer", "usefulness"],
        "outcome_context": "After review submission",
        "footer": "Illustrative dialogue, not a real transcript. The reviewer remains responsible for the review.",
        "description": "A reviewer prompt, a stochastic AI-review-assistant response, a follow-up prompt, another stochastic response, and two recorded outcomes after review submission: area-chair review quality and recorded reviewer usefulness. The assistant supports the reviewer rather than authoring the review. Response probabilities are unknown and need not be evaluated. No observed transcript or numerical result is shown.",
    },
}


def text(x: float, y: float, value: str, *, size: int = 20,
         color: str = NAVY, weight: str = "400", anchor: str = "middle") -> str:
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>')


def render(spec: dict) -> str:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="320" viewBox="0 0 1100 320" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(spec["title"])}</title>',
        f'<desc id="desc">{escape(spec["description"])}</desc>',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="#00274C"/></marker></defs>',
        '<g font-family="Arial, sans-serif">',
        '<rect x="12" y="13" width="26" height="4" fill="#FFCB05"/>',
        text(49, 23, spec["eyebrow"], size=16, weight="700", anchor="start"),
    ]
    x_positions = [12, 204, 418, 610]
    widths = [164, 186, 164, 186]
    for index, (x, width, lines) in enumerate(zip(x_positions, widths, spec["turns"])):
        is_response = index % 2 == 1
        fill = PALE if is_response else WASH
        parts.append(f'<rect x="{x}" y="58" width="{width}" height="160" rx="7" fill="{fill}" stroke="#DCE3E9" stroke-width="1.5"/>')
        if is_response:
            parts.append(f'<path d="M{x+7} 58H{x+width-7}" stroke="{MAIZE}" stroke-width="5"/>')
        cx = x + width / 2
        parts.append(text(cx, 88, spec["response_role"] if is_response else spec["prompt_role"], size=18, weight="700"))
        baseline = 124 if len(lines) == 3 else 134
        for line_number, line in enumerate(lines):
            parts.append(text(cx, baseline + 24 * line_number, line, size=20, color=INK))
        if is_response:
            parts.append(text(cx, 203, "STOCHASTIC", size=14, weight="700"))
    for left, right in [(182, 197), (396, 411), (588, 603), (802, 817)]:
        parts.append(f'<path d="M{left} 139H{right}" fill="none" stroke="{NAVY}" stroke-width="2.5" marker-end="url(#arrow)"/>')
    parts.append(f'<rect x="824" y="58" width="264" height="160" rx="7" fill="{NAVY}"/>')
    parts.append(text(956, 88, spec["outcome_heading"], size=18, color=MAIZE, weight="700"))
    outcome_y = 123 if len(spec["outcome"]) == 3 else 130
    for index, line in enumerate(spec["outcome"]):
        parts.append(text(956, outcome_y + 25 * index, line, size=21, color="white"))
    parts.append(text(956, 204, spec["outcome_context"], size=16, color="#D7E2EC"))
    parts.append(text(550, 260, "Each new prompt joins all earlier turns in the next conversation history.", size=20, color=NAVY))
    parts.append('<line x1="12" y1="278" x2="1088" y2="278" stroke="#DCE3E9"/>')
    parts.append(text(550, 305, spec["footer"], size=17, color=SOFT))
    parts.append('</g></svg>')
    return "\n".join(parts) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, spec in SPECS.items():
        target = OUT / f"{name}.svg"
        target.write_text(render(spec))
        records[target.name] = {
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "dialogue": [" ".join(lines) for lines in spec["turns"]],
            "roles": [spec["prompt_role"], spec["response_role"]] * 2,
            "outcomes": spec["outcome"],
            "description": spec["description"],
        }
    manifest = {
        "kind": "Matched conceptual conversation schematics; invented illustrative dialogue",
        "source": "User-requested teaching examples; no transcript, participant data, fitted model, or empirical estimate",
        "generator": "talks/scripts/make_conversation_diagrams.py",
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "response_law": "Both AI-response boxes are stochastic. The slide source separately states that p_t(r|H_t) is unknown and need not be evaluated.",
        "review_role": "AI review assistance supports reviewer judgment; the reviewer remains responsible for the submitted review.",
        "outputs": records,
    }
    (OUT / "conversation-diagrams.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print("\n".join(str(OUT / name) for name in records))


if __name__ == "__main__":
    main()
