"""
check_deck.py — structural lint for a print-tech deck.

    python talks/scripts/check_deck.py talks/jitai-policy-gradients.qmd

Quarto's reveal.js output is produced by pandoc's revealjs writer, so running
that writer directly reproduces Quarto's slide structure without needing Quarto
installed. This catches the failure modes that a plain markdown parse does not:

  * content between the YAML fence and the first `##`, which silently becomes a
    blank slide right after the title
  * `####` headings inside a card or column div, which make pandoc emit a
    <section> — the column becomes a vertical sub-slide instead of a column
  * `[01]{.n}` followed immediately by another line, which markdown swallows as
    lazy paragraph continuation so the card never gets its parts
  * unbalanced fenced divs
  * figure paths that do not resolve

Exit status is non-zero if anything failed, so it works as a pre-commit hook.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from html.parser import HTMLParser


class SlideTree(HTMLParser):
    """Collects top-level (horizontal) and nested (vertical) reveal sections."""

    def __init__(self) -> None:
        super().__init__()
        self.in_slides = False
        self.depth = 0
        self.top: list[tuple[str, str]] = []
        self.nested: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "div" and a.get("class") == "slides":
            self.in_slides = True
            return
        if self.in_slides and tag == "section":
            self.depth += 1
            rec = (a.get("id", "(no id)"), a.get("class", ""))
            (self.top if self.depth == 1 else self.nested).append(rec)

    def handle_endtag(self, tag):
        if self.in_slides and tag == "section":
            self.depth -= 1


def check(path: str) -> int:
    src = open(path, encoding="utf-8").read()
    root = os.path.dirname(os.path.abspath(path))
    problems: list[str] = []
    notes: list[str] = []

    # ---- 1. content before the first slide heading ----------------------
    fm_end = src.index("\n---\n", 3) + 5
    body = src[fm_end:]
    m = re.search(r"^## ", body, re.M)
    preamble = body[: m.start()] if m else body
    if preamble.strip():
        problems.append(
            "content between the YAML fence and the first '## ' — this renders "
            "as a blank slide after the title. Move it into the YAML as "
            "'#' comments."
        )

    # ---- 2. fenced div balance ------------------------------------------
    depth, negative = 0, []
    for n, line in enumerate(src.splitlines(), 1):
        t = line.strip()
        if re.match(r"^:{3,}\s*\{", t):
            depth += 1
        elif re.match(r"^:{3,}$", t):
            depth -= 1
            if depth < 0:
                negative.append(n)
    if depth:
        problems.append(f"fenced divs unbalanced — final depth {depth}")
    if negative:
        problems.append(f"fenced div closed before opening at line(s) {negative}")

    # ---- 3. lazy continuation after a card span -------------------------
    for pat, what in ((r"^\[\d\d\]\{\.n\}\n(?!\n)", "[NN]{.n}"),
                      (r"^\[[^\]]+\]\{\.t\}\n(?!\n)", "[...]{.t}")):
        hits = [src[:m.start()].count("\n") + 1 for m in re.finditer(pat, src, re.M)]
        if hits:
            problems.append(
                f"{what} not followed by a blank line at line(s) {hits} — "
                "markdown merges it into the next line as one paragraph"
            )

    # ---- 4. headings inside divs ----------------------------------------
    if re.search(r"^#{4,} ", src, re.M):
        problems.append(
            "'####' heading found — inside a card or column div this makes "
            "pandoc emit a <section>, turning the column into a vertical "
            "sub-slide. Use [Title]{.t} instead."
        )

    # ---- 5. figures resolve ---------------------------------------------
    for fig in sorted(set(re.findall(r"\]\((figures/[^)\s]+)\)", src))):
        if not os.path.isfile(os.path.join(root, fig)):
            problems.append(f"figure not found: {fig}")

    # ---- 6. run pandoc's revealjs writer --------------------------------
    try:
        out = subprocess.run(
            ["pandoc", path, "-f", "markdown", "-t", "revealjs", "-s",
             "--slide-level=2", "-o", "-"],
            capture_output=True, text=True, check=True,
        ).stdout
    except FileNotFoundError:
        notes.append("pandoc not on PATH — skipped the structural render check")
        out = ""
    except subprocess.CalledProcessError as exc:
        problems.append(f"pandoc failed: {exc.stderr.strip()[:400]}")
        out = ""

    if out:
        tree = SlideTree()
        tree.feed(out)
        notes.append(f"top-level slides: {len(tree.top)}")
        if tree.nested:
            problems.append(
                "nested <section> elements — these become vertical sub-slides "
                "reachable only with the DOWN arrow: "
                + ", ".join(f"{k} (.{c})" for k, c in tree.nested)
            )
        blanks = [k for k, _ in tree.top if k == "(no id)"]
        if blanks:
            problems.append(f"{len(blanks)} slide(s) with no heading and no id")
        if "#### " in out:
            problems.append("literal '#### ' leaked into rendered text")

    # ---- report ----------------------------------------------------------
    name = os.path.basename(path)
    for n in notes:
        print(f"  {name}: {n}")
    if problems:
        print(f"\n  {name}: {len(problems)} PROBLEM(S)")
        for p in problems:
            print(f"    ✗ {p}")
        return 1
    print(f"  {name}: OK")
    return 0


if __name__ == "__main__":
    targets = sys.argv[1:]
    if not targets:
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        targets = sorted(
            os.path.join(here, f) for f in os.listdir(here) if f.endswith(".qmd")
        )
    sys.exit(max(check(t) for t in targets))
