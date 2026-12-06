# -*- coding: utf-8 -*-
"""Measure how much of the manuscript's prose it shares with the thesis.

WHY THIS EXISTS
---------------
The manuscript derives from the first author's master's thesis, and the
cover letter discloses that and says a similarity screening report will
reflect it. A figure for the overlap was quoted in the submission checklist
from a measurement taken by hand on an earlier draft, and the manuscript has
been rewritten twice since. A number in a tracker that nobody can recompute
goes stale silently, so the measurement lives here instead.

This is NOT a similarity check against published literature. iThenticate or
Turnitin does that, and the journal asks for it separately. This measures
self-overlap between two documents the authors wrote, which is the thing the
cover letter's disclosure is about.

WHAT IS MEASURED
----------------
Both documents are reduced to a stream of lowercase word tokens with
markdown, punctuation and digits removed, so that formatting differences and
changed numbers do not register as rewriting.

  shared 8-grams   the share of the manuscript's 8-word sequences that also
                   occur somewhere in the thesis. 8 words is long enough
                   that ordinary phrasing does not collide by chance and
                   short enough to catch a reused sentence.

  longest run      the longest sequence of consecutive words occurring in
                   both, in words.

Front matter, the reference list, the biographies and the contributor and
disclosure sections are excluded from the manuscript side: a shared citation
or a repeated author name is not reused prose.

Run:
    .venv/Scripts/python.exe scripts/measure_thesis_overlap.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs/paper/jmi_evaluation_design.md"
THESIS = ROOT / "docs/thesis/full_export.md"
OUT = ROOT / "results/thesis_overlap.json"

N = 8

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def body(md: str) -> str:
    """The manuscript's own prose: Abstract to Disclosures, plus captions.

    Everything from Disclosures onward is submission boilerplate -- funding,
    contributor roles, availability statements, acknowledgments, references
    and biographies -- none of it derived from the thesis, and a repeated
    author name or citation is not reused prose. The Figures section is
    added back because captions are prose and are under test. The Tables
    section is left out: it is numbers.
    """
    if "## Abstract" in md:
        md = md.split("## Abstract", 1)[1]
    prose = md.split("## Disclosures", 1)[0]
    captions = ""
    if "## Figures" in md:
        captions = md.split("## Figures", 1)[1]
    return prose + "\n\n" + captions


def tokens(md: str) -> list[str]:
    t = md
    t = re.sub(r"```.*?```", " ", t, flags=re.S)          # code blocks
    t = re.sub(r"`[^`]*`", " ", t)                        # inline code
    t = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", t)          # links, images
    t = re.sub(r"\^[^^\s]{1,24}\^", " ", t)               # citation markers
    t = re.sub(r"[|#>*_~\-]", " ", t)                     # markdown furniture
    t = t.lower()
    t = re.sub(r"[^a-z\s]", " ", t)                       # drop digits too
    return t.split()


def ngrams(words: list[str], n: int = N) -> list[tuple[str, ...]]:
    return [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]


def longest_run(a: list[str], b: list[str]) -> tuple[int, str]:
    """Longest common run of consecutive words, by suffix extension.

    Only runs that start at a shared N-gram are considered, which is an
    enormous saving and cannot miss the answer: any run of N or more words
    begins with a shared N-gram. A run shorter than N is not of interest.
    """
    index: dict[tuple[str, ...], list[int]] = {}
    for j, g in enumerate(ngrams(b)):
        index.setdefault(g, []).append(j)

    best, best_at = 0, 0
    for i, g in enumerate(ngrams(a)):
        for j in index.get(g, ()):
            k = N
            while (i + k < len(a) and j + k < len(b)
                   and a[i + k] == b[j + k]):
                k += 1
            if k > best:
                best, best_at = k, i
    return best, " ".join(a[best_at:best_at + best]) if best else ""


def main() -> int:
    paper_words = tokens(body(PAPER.read_text(encoding="utf-8")))
    thesis_words = tokens(THESIS.read_text(encoding="utf-8"))

    pg = ngrams(paper_words)
    tg = set(ngrams(thesis_words))
    shared = [g for g in pg if g in tg]
    pct = 100.0 * len(shared) / len(pg) if pg else 0.0

    run, text = longest_run(paper_words, thesis_words)

    print(f"Manuscript prose under test : {len(paper_words):,} word tokens")
    print(f"Thesis export               : {len(thesis_words):,} word tokens")
    print(f"{N}-word sequences in the paper: {len(pg):,}")
    print(f"  also present in the thesis  : {len(shared):,}")
    print(f"\n  shared {N}-grams            : {pct:.1f}%")
    print(f"  longest verbatim run       : {run} words")
    if run:
        print(f"\n  that run reads:\n    \"{text[:300]}\"")

    OUT.write_text(json.dumps({
        "n": N,
        "paper_tokens": len(paper_words),
        "thesis_tokens": len(thesis_words),
        "paper_ngrams": len(pg),
        "shared_ngrams": len(shared),
        "shared_percent": round(pct, 2),
        "longest_run_words": run,
        "longest_run_text": text,
        "paper_source": str(PAPER.relative_to(ROOT)).replace("\\", "/"),
        "thesis_source": str(THESIS.relative_to(ROOT)).replace("\\", "/"),
    }, indent=2), encoding="utf-8")
    print(f"\n  wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
