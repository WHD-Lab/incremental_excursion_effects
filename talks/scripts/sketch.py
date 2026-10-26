"""
sketch.py — a tiny hand-drawn SVG primitive library.

Why this exists: the narrative half of the talk wants schematics that read as
"here is an idea I am explaining", not "here is a result I am reporting".
Appleton's decks get that from illustration. We get it by roughening the
strokes: every line is drawn twice along a jittered path, the way a pen does
when you sketch on paper.

No dependencies. Deterministic given a seed, so figures don't churn in git.

    from sketch import Sketch
    s = Sketch(920, 300, seed=7)
    s.line(40, 150, 880, 150)
    s.circle(200, 150, 18, fill=ACCENT_SOFT)
    s.text(200, 110, "decision point", anchor="middle")
    s.save("figures/timeline.svg")
"""

from __future__ import annotations

import math
import random
from typing import Iterable

# Deck palette — keep in lockstep with theme/print-tech.scss
PAPER = "#F5F4F2"
INK = "#1A1917"
INK_SOFT = "#56534D"
INK_FAINT = "#8C877E"
RULE = "#D6D2CA"
ACCENT = "#B4471F"
ACCENT_SOFT = "#E8D5C9"
ACCENT_2 = "#2E5C4D"

UI_FONT = "Inter, Söhne, Helvetica Neue, Helvetica, Arial, sans-serif"
DISPLAY_FONT = "Spectral, Source Serif 4, Iowan Old Style, Georgia, serif"


class Sketch:
    """Accumulates SVG elements drawn with a deliberately imperfect hand."""

    def __init__(self, width: int, height: int, seed: int = 0, bg: str | None = None):
        self.w = width
        self.h = height
        self.rng = random.Random(seed)
        self.parts: list[str] = []
        self.bg = bg

    # ---- roughening core -------------------------------------------------

    def _wobble(self, amount: float) -> float:
        return self.rng.uniform(-amount, amount)

    def _rough_path(self, pts: list[tuple[float, float]], rough: float) -> str:
        """A single pen pass over `pts` as a quadratic-smoothed jittered path."""
        jittered = [(x + self._wobble(rough), y + self._wobble(rough)) for x, y in pts]
        d = f"M {jittered[0][0]:.1f} {jittered[0][1]:.1f}"
        for i in range(1, len(jittered)):
            x0, y0 = jittered[i - 1]
            x1, y1 = jittered[i]
            # control point pulled off the chord so the stroke bows slightly
            cx = (x0 + x1) / 2 + self._wobble(rough * 1.6)
            cy = (y0 + y1) / 2 + self._wobble(rough * 1.6)
            d += f" Q {cx:.1f} {cy:.1f} {x1:.1f} {y1:.1f}"
        return d

    def _stroke(
        self,
        pts: list[tuple[float, float]],
        color: str = INK,
        width: float = 1.8,
        rough: float = 1.9,
        passes: int = 2,
        opacity: float = 1.0,
        dash: str | None = None,
    ) -> None:
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        for p in range(passes):
            d = self._rough_path(pts, rough * (1.0 + 0.25 * p))
            op = opacity * (1.0 if p == 0 else 0.62)
            self.parts.append(
                f'<path d="{d}" fill="none" stroke="{color}" '
                f'stroke-width="{width:.2f}" stroke-linecap="round" '
                f'stroke-opacity="{op:.2f}"{dash_attr}/>'
            )

    @staticmethod
    def _densify(
        pts: list[tuple[float, float]], step: float = 26.0
    ) -> list[tuple[float, float]]:
        """Insert intermediate points so long straight runs still wobble."""
        out: list[tuple[float, float]] = [pts[0]]
        for i in range(1, len(pts)):
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            dist = math.hypot(x1 - x0, y1 - y0)
            n = max(1, int(dist // step))
            for k in range(1, n + 1):
                t = k / n
                out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
        return out

    # ---- primitives ------------------------------------------------------

    def line(self, x0, y0, x1, y1, **kw) -> None:
        self._stroke(self._densify([(x0, y0), (x1, y1)]), **kw)

    def polyline(self, pts: Iterable[tuple[float, float]], **kw) -> None:
        self._stroke(self._densify(list(pts)), **kw)

    def rect(self, x, y, w, h, fill: str | None = None, radius: float = 0, **kw) -> None:
        if fill:
            self.parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                f'rx="{radius}" fill="{fill}"/>'
            )
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        self._stroke(self._densify(pts), **kw)

    def circle(self, cx, cy, r, fill: str | None = None, **kw) -> None:
        pts = [
            (cx + r * math.cos(2 * math.pi * i / 28), cy + r * math.sin(2 * math.pi * i / 28))
            for i in range(29)
        ]
        if fill:
            self.parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}"/>')
        kw.setdefault("rough", 0.9)
        self._stroke(pts, **kw)

    def arrow(self, x0, y0, x1, y1, head: float = 9.0, **kw) -> None:
        self.line(x0, y0, x1, y1, **kw)
        ang = math.atan2(y1 - y0, x1 - x0)
        color = kw.get("color", INK)
        width = kw.get("width", 1.8)
        for sign in (+1, -1):
            a = ang + sign * 2.55
            self._stroke(
                [(x1, y1), (x1 + head * math.cos(a), y1 + head * math.sin(a))],
                color=color,
                width=width,
                rough=0.7,
                passes=1,
            )

    def curve(self, x0, y0, x1, y1, bow: float = 40.0, **kw) -> None:
        """An arced connector — reads as 'influences' rather than 'flows into'."""
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1.0
        px, py = -dy / n, dx / n
        pts = [(x0, y0), (mx + px * bow, my + py * bow), (x1, y1)]
        self._stroke(self._densify(pts, step=18), **kw)

    def underline(self, x0, x1, y, color: str = ACCENT, **kw) -> None:
        """The scribbled emphasis mark under a word."""
        kw.setdefault("width", 2.6)
        kw.setdefault("rough", 2.2)
        kw.setdefault("passes", 2)
        self._stroke(self._densify([(x0, y), (x1, y)], step=14), color=color, **kw)

    # ---- text (crisp — hand-drawn strokes, typeset labels) ---------------

    def text(
        self,
        x,
        y,
        s: str,
        size: float = 13,
        color: str = INK,
        anchor: str = "start",
        font: str = UI_FONT,
        weight: str = "400",
        tracking: float = 0.0,
        italic: bool = False,
        upper: bool = False,
    ) -> None:
        if upper:
            s = s.upper()
        style = ' font-style="italic"' if italic else ""
        esc = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
            f'letter-spacing="{tracking}"{style}>{esc}</text>'
        )

    def label(self, x, y, s: str, color: str = INK_FAINT, **kw) -> None:
        """Small letterspaced caps — the deck's eyebrow voice, inside a figure."""
        kw.setdefault("size", 10)
        kw.setdefault("weight", "600")
        kw.setdefault("tracking", 1.5)
        self.text(x, y, s, color=color, upper=True, **kw)

    def math(self, x, y, s: str, size: float = 14, color: str = INK, anchor: str = "start") -> None:
        """Italic serif — for symbols that must match the KaTeX on the slide."""
        self.text(x, y, s, size=size, color=color, anchor=anchor, font=DISPLAY_FONT, italic=True)

    # ---- output ----------------------------------------------------------

    def svg(self) -> str:
        bg = f'<rect width="{self.w}" height="{self.h}" fill="{self.bg}"/>' if self.bg else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img">\n{bg}\n'
            + "\n".join(self.parts)
            + "\n</svg>\n"
        )

    def save(self, path: str) -> str:
        import os

        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.svg())
        return path
