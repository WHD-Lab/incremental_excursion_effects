#!/usr/bin/env python3
"""Create the pJITAI schematic and render the original supplied trial design.

The architecture is an editable conceptual SVG, not an empirical result. The
trial figure is rendered from the complete original PDF page without cropping,
relabeling, recoloring, or changing any of its content. No analysis is run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

import fitz

TALK = Path(__file__).resolve().parents[1]
OUT = TALK / "figures/research"
SOURCE = OUT / "sources/trial_design_pJITAI_2mo.pdf"
SOURCE_SHA = "8360042315ff641899c8ee622a2d633ecee192264d490593c4996a0a80e328b1"
NAVY, MAIZE = "#00274C", "#FFCB05"
INK, SOFT, WASH, RULE = "#17334D", "#586B7A", "#F1F5F8", "#DCE3E9"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def label(x: float, y: float, value: str, size: int = 22, *,
          color: str = NAVY, bold: bool = False,
          anchor: str = "middle") -> str:
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" '
            f'fill="{color}" font-weight="{700 if bold else 400}" '
            f'text-anchor="{anchor}">{escape(value)}</text>')


def box(x: int, y: int, width: int, height: int, *, dark: bool = False) -> str:
    fill = NAVY if dark else WASH
    return (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="7" fill="{fill}" stroke="{RULE}" stroke-width="1.5"/>'
            f'<path d="M{x+7} {y}H{x+width-7}" '
            f'stroke="{MAIZE}" stroke-width="4"/>')


def arrow(path: str) -> str:
    return (f'<path d="{path}" fill="none" stroke="{NAVY}" '
            'stroke-width="2.5" stroke-linejoin="round" '
            'marker-end="url(#arrow)"/>')


def architecture() -> str:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="400" '
        'viewBox="0 0 1100 400" role="img" aria-labelledby="title desc">',
        '<title id="title">Personalized JITAI learning and decision architecture</title>',
        '<desc id="desc">Current context and participant ID enter the decision '
        'algorithm. The ID indexes participant-specific model parameters. Logged '
        'contexts, IDs, actions, and observed rewards enter a learning algorithm, '
        'which supplies an updated model to the decision algorithm. The '
        'decision algorithm chooses an action. The observed reward '
        'comes from the resulting interaction and is logged for later learning. '
        'The diagram is conceptual and does not assert clinical benefit or '
        'require an immediate reward.</desc>',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="5" markerHeight="5" orient="auto">'
        f'<path d="M0 0L10 5L0 10z" fill="{NAVY}"/></marker></defs>',
        '<g font-family="Arial, Liberation Sans, sans-serif">',
        box(10, 45, 230, 140),
        label(125, 78, "Current inputs", 24, bold=True),
        label(125, 111, "Context", 23, color=INK),
        label(125, 140, "Participant ID", 23, color=INK),
        label(125, 166, "(parameter index)", 17, color=SOFT),
        box(465, 45, 280, 140, dark=True),
        label(605, 82, "Decision algorithm", 24, color="white", bold=True),
        label(605, 120, "Use current inputs", 21, color="white"),
        label(605, 151, "and learned model", 21, color="white"),
        box(795, 45, 120, 140),
        label(855, 86, "Action", 24, bold=True),
        label(855, 122, "Chosen", 19, color=INK),
        label(855, 150, "intervention", 18, color=INK),
        box(960, 45, 130, 140),
        label(1025, 85, "Observed", 22, bold=True),
        label(1025, 114, "reward", 22, bold=True),
        label(1025, 151, "Feedback", 18, color=INK),
        box(10, 255, 340, 104),
        label(180, 290, "Logged experience", 25, bold=True),
        label(180, 325, "Context · ID · actions · rewards", 20, color=INK),
        box(465, 255, 280, 104),
        label(605, 289, "Learning algorithm", 24, bold=True),
        label(605, 320, "Update participant-specific", 19, color=INK),
        label(605, 344, "model parameters", 19, color=INK),
        arrow("M240 112H455"),
        label(350, 97, "Current inputs", 21),
        arrow("M745 112H785"),
        arrow("M915 112H950"),
        arrow("M125 185V245"),
        label(140, 222, "Record inputs", 18, anchor="start", color=SOFT),
        arrow("M350 307H455"),
        label(404, 292, "Past data", 18, color=SOFT),
        arrow("M605 255V195"),
        label(621, 227, "Updated model", 21, anchor="start"),
        arrow("M1025 185V386H180V369"),
        label(735, 378, "Log each action and observed reward", 20),
        '</g></svg>',
    ]
    return "\n".join(parts) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE,
                        help="Original supplied PDF, copied unchanged into sources/.")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.source.exists():
        parser.error(f"Original trial-design PDF not found: {args.source}")
    if sha(args.source) != SOURCE_SHA:
        parser.error("Trial-design PDF hash differs from the verified supplied original.")
    SOURCE.parent.mkdir(parents=True, exist_ok=True)
    if args.source.resolve() != SOURCE.resolve():
        SOURCE.write_bytes(args.source.read_bytes())

    schematic = OUT / "pjitai-architecture.svg"
    schematic.write_text(architecture(), encoding="utf-8")
    image = OUT / "ls4l-trial-design-original.png"
    with fitz.open(SOURCE) as doc:
        if len(doc) != 1:
            raise ValueError("Expected exactly one source PDF page")
        page = doc[0]
        page_rect = list(page.rect)
        original_text = page.get_text()
        page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False).save(image)
    manifest = {
        "generator": "scripts/make_opening_figures.py",
        "generator_sha256": sha(Path(__file__)),
        "architecture": {
            "file": schematic.name,
            "sha256": sha(schematic),
            "kind": "Original editable conceptual SVG, not observed data or results",
            "participant_id": "Index into participant-specific parameters, not a numeric predictor",
            "reward": "Generic observed reward; timing and clinical value are not asserted",
        },
        "trial_design": {
            "source": str(SOURCE.relative_to(TALK)),
            "source_filename": "trial_design_pJITAI_2mo.pdf",
            "source_sha256": sha(SOURCE),
            "source_kind": "User-supplied original PDF, uploaded October 29, 2026",
            "page": 1,
            "page_rect_points": page_rect,
            "file": image.name,
            "sha256": sha(image),
            "render": "PyMuPDF full page, 3x scale, opaque white; no cropping or content edits",
            "pymupdf_version": fitz.VersionBind,
            "original_text": original_text,
            "endpoint_note": "Original labels urinary sodium primary and blood pressure among secondary outcomes; later protocol differs. The image labels are preserved.",
        },
    }
    (OUT / "opening-assets.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {schematic.relative_to(TALK)}")
    print(f"Wrote {image.relative_to(TALK)} from unchanged PDF {SOURCE_SHA}")
    print("Wrote figures/research/opening-assets.json")


if __name__ == "__main__":
    main()
