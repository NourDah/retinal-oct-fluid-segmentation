"""Guards on how the defence deck frames H4.

The thesis and the manuscript each have a verifier. The deck did not, and
the deck is the artefact that is spoken aloud at the defence, so it is the
one most likely to drift back to the framing of 4 November - that the
evaluation-design gap resolved, and that its size is established. These
checks hold it to the classification of 5 November: directionally
consistent, statistically inconclusive.

They read the generator's source rather than the .pptx, because the
generator is where the wording is edited and where a regression would be
introduced.

Run: .venv/Scripts/python.exe scripts/verify_deck.py
"""

import ast
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = (ROOT / "docs/make_defence_deck.py").read_text(encoding="utf-8")

# Parse rather than read. A slide's wording is written as several adjacent
# string literals, so the raw source has a quote and a newline in the middle
# of every sentence; and non-ASCII is stored as an escape. The parser joins
# the literals and decodes the escapes, which gives the text as the slide
# will actually carry it.
TEXT = "\n".join(
    node.value for node in ast.walk(ast.parse(SRC))
    if isinstance(node, ast.Constant) and isinstance(node.value, str))
FLAT = " ".join(TEXT.split())

checks = 0
fails = []


def chk(label, passed, note=""):
    global checks
    checks += 1
    if passed:
        print(f"  ok    {label}")
    else:
        fails.append(label)
        print(f"  FAIL  {label:<62} {note}")


print("\n-- The H4 framing of 5 November --")

# The slide title must not say the comparison resolved.
chk("no slide calls H4 the difference that resolved",
    "the only difference that resolved" not in FLAT)
chk("and the title states what actually holds",
    "the direction holds, the size does not" in FLAT)

# Nothing may assert that H4 is supported.
NEGATED = ("nor", "not", "never", "no", "neither", "only")
claims = []
for m in re.finditer(r"(H4 is supported|supports H4)", FLAT):
    lead = FLAT[max(0, m.start() - 24):m.start()]
    if not any(w in lead.lower().split() for w in NEGATED):
        claims.append(FLAT[max(0, m.start() - 24):m.end()])
chk("nothing claims H4 is supported", not claims, " || ".join(claims))

# The pre-specified figure may appear, but never as a settled rate.
bad = [s for s in re.split(r"(?<=[.;]) +", FLAT)
       if ("0.110" in s or "0.1098" in s) and re.search(r"inflat", s)]
unqualified = [s for s in bad if not re.search(
    r"declared|pre-specified|this seed|at the seed|inconclusive|over three", s)]
chk("and none that the design inflates Dice by 0.110",
    not unqualified, " || ".join(s[:80] for s in unqualified))

# Wherever the headline estimate is spoken, the two-level result goes with
# it. Both the numbers slide and the figure slide must carry it.
chk("the numbers slide gives the two-level interval",
    "0.004 to +0.182" in FLAT and "contains" in FLAT)
chk("and names the two further seeds",
    "+0.058 and +0.049" in FLAT)
chk("the figure caption says the two-level interval contains zero",
    "the two-level " in FLAT and "interval contains zero" in FLAT)

# The ratio against the architectural effect is the declared seed's, and
# must be given beside the three-seed figure, not alone.
for ratio, over_three in (("nine times", "nearer six"),
                          ("4.1 times", "nearer three times")):
    chk(f"the {ratio} ratio is paired with its three-seed value",
        ratio not in FLAT or over_three in FLAT,
        f"{ratio!r} present, {over_three!r} missing")
chk("no bare 'nearly nine times more' survives",
    "nearly nine times more" not in FLAT)

# The spoken notes must still say the significance claim is gone, since
# that sentence is the one the committee will hear.
chk("the notes concede the significance claim",
    "the claim of statistical significance is gone" in FLAT)
chk("and that the direction is what holds",
    "what holds is the direction, not the size" in FLAT)

# The ordering claim is what the study keeps; it must be labelled
# descriptive wherever the two magnitudes are placed side by side.
chk("the ordering is named as the result",
    "The ordering is the result" in FLAT)
chk("and the cross-experiment comparison stays descriptive",
    FLAT.count("descriptively") >= 2, f"{FLAT.count('descriptively')} found")

# -- The limitations slide must name the fold overlap --
# The supervisor asked for this limitation to be preserved, and the H4
# reclassification rests on it: without it the slide understates why the
# pre-specified interval was withdrawn as a conclusion.
chk("limitations name the overlapping folds", "Overlapping folds" in FLAT)
chk("and say the ten models share nine of their ten training patients",
    "share nine of their ten training patients" in FLAT)
chk("and that no accuracy interval is confirmatory",
    "no interval on the accuracy axis is confirmatory" in FLAT)
chk("the spoken note counts five, not four",
    "All five were written into the frozen design" in FLAT
    and "All four were written" not in FLAT)

# -- Subject 09 is 2.40x the next largest difference, not three times --
chk("no inflated ratio for Subject 09",
    "three times the next largest" not in FLAT)
chk("and the real multiple is stated", "2.4 times the next largest" in FLAT)

# -- The deck must not assume the jury hold a superseded copy --
# It did, between 5 Nov 14:02 and the resend. Once the current build is
# sent, any answer phrased around "the copy you have" is false.
for phrase in ("The copy you have", "in my copy", "that copy gives",
               "after I sent the copy"):
    chk(f"no answer assumes an older copy: {phrase!r}", phrase not in FLAT)
chk("the resend is explained instead",
    "Why did you send a second copy of the thesis?" in FLAT)
chk("and the refusal to keep fitting is spoken, not only written",
    "Could another analysis have recovered significance?" in FLAT
    and "that is why I stopped" in FLAT)

# -- The arc the supervisor asked for on 13 Nov 2026 --
# what the literature built -> where it stops -> the gaps -> the problem
# -> the contribution. Each link has to be on a slide, not only in a note.
chk("the deck shows what the literature built",
    "What has been built, and where each stops" in FLAT)
for who in ("Kermany", "Chiu", "Venhuizen", "Bogunovi", "Isensee", "De Fauw"):
    chk(f"  and cites {who}", who in FLAT)
chk("it says what they collectively leave open",
    "None reports what it cost, or how far the evaluation design moves it"
    in FLAT)
chk("the four gaps are named with their questions",
    all(g in FLAT for g in ("Dimensionality — RQ1", "Resource cost — RQ2",
                            "Evaluation integrity — RQ3",
                            "Quantification — RQ4")))
chk("and the contribution is stated on a slide, not only spoken",
    "The contribution is the two magnitudes measured on one cohort" in FLAT)
chk("the agenda announces the literature and the gaps",
    "What the literature built and where it stops" in FLAT)
# -- Kermany's own figure, and whose the saturation figure is --
# The slide read "Above 99% - a label, not a quantity" against Kermany's
# four-class row, and the note said Kermany "and the work after it" sit above
# ninety-nine. Kermany et al. report 96.6% accuracy, with sensitivity 97.8,
# specificity 97.4 and AUC 99.9; the thesis has it right in both places
# (full_export.md lines 289 and 648) and attributes above-99% to later work on
# the benchmark, not to Kermany. The reference audit of 16 November 2026 found
# the deck had collapsed the two. These guards keep them apart.
chk("Kermany's own accuracy is the figure the slide gives",
    "Four-class classification at 96.6%" in FLAT,
    "Kermany et al. report 96.6%, not above 99%")
chk("and above-99% is not attributed to Kermany anywhere",
    "Above 99%" not in FLAT and "above 99%" not in FLAT,
    "the saturation figure belongs to the work after Kermany")
chk("the saturation claim is about the benchmark, not the paper",
    "the benchmark is now saturated" in FLAT)
chk("and the spoken figure matches the slide",
    "ninety-six point six per cent" in FLAT
    and "above ninety-nine on the same benchmark" in FLAT)
# Verified against the published abstract: "an overall Dice coefficient of
# 0.754 +/- 0.136" for intraretinal cystoid fluid segmentation.
chk("Venhuizen's Dice is the figure the paper reports",
    "Dice 0.754" in FLAT)

# -- Universal claims about the literature, bounded as the thesis bounds
# them. 2-7 is explicit that the four gaps are the boundary of what was
# established, not of what exists, and the deck said otherwise.
for overclaim in ("is never measured", "Nobody weighs it",
                  "Nobody reports what it costs"):
    chk(f"no bare universal: {overclaim!r}", overclaim not in FLAT)
chk("the six studies are what 'none' refers to",
    "All of them report accuracy. None reports what it cost" in FLAT)
chk("and the scope of the gaps is spoken",
    "not in the field as a whole" in FLAT
    and "the search did not cover" in FLAT)

# -- Specificity is 1.00 on the calibration half and 0.96 held out. Two
# consecutive slides show both, so each has to say which half it is.
chk("the calibration-half figure names its half",
    "Perfect specificity on the calibration half" in FLAT)
chk("and the held-out figure names its half",
    "read exactly once on the held-out half" in FLAT)

# -- The clinical picture slide, added 16 November 2026 --
# The deck defined the condition in words and never showed it. The slide is
# built from scripts/fig_dme.py, which crops Subject 05's slice 28 and draws
# the grader's outline over a copy of it. Two numbers are spoken: fifteen
# pockets, which that script recomputes from the mask on every build and
# refuses to write the figure if it disagrees, and eleven annotated B-scans
# of sixty-one, which is the cohort's own geometry.
chk("the deck shows the disease, not only defines it",
    "What the fluid looks like" in FLAT)
# The panel labels are drawn into the PNG by the figure script, so they are
# not in this module's text. Read that script rather than skip them: a label
# that goes missing there is as wrong as one missing here.
FIG = (ROOT / "scripts/fig_dme.py").read_text(encoding="utf-8")
chk("both panels are labelled",
    '"As the device produces it"' in FIG
    and '"With the fluid the grader outlined"' in FIG)
chk("the figure's own labels clear the deck's 8 pt floor",
    "LABEL_PT = 17" in FIG,
    "17 pt at final size; the first version set 27 px, which was 4.7 pt")
chk("the pocket count on the slide is the one the figure script checks",
    "fifteen of them on this one B-scan" in FLAT and "POCKETS = 15" in FIG,
    "scripts/fig_dme.py recounts it from the mask and aborts on a mismatch")
chk("the figure is built from patient data that is not committed",
    "figures/screens/dme-bscan.png" in FIG
    and "figures/screens/" in (ROOT / ".gitignore").read_text(encoding="utf-8"))
chk("and the annotated fraction is stated, not implied",
    "eleven of the sixty-one B-scans in each volume" in FLAT)
chk("the slide says whose judgement the target is",
    "trained to reproduce" in FLAT and "set here, not by the" in FLAT)
chk("the spoken note does not call the outlines ground truth",
    "not ground truth" in FLAT)

# -- The module docstring claimed every number came from Chapter IV,
# which stopped being true when the literature slide was added.
chk("the docstring does not overclaim the source of every number",
    "every number is the number Chapter IV reports" not in FLAT)

# -- How the work ran, added 17 November 2026 --
# The deck gave the method as three commitments and the process nowhere, so
# a jury could see what was established and not how it was arrived at. The
# slide is Table 3-1 of the thesis. These guards hold it to that table,
# because a gate row quietly dropped from a slide is a claim about process
# that the thesis makes and the talk then does not.
chk("the deck shows how the work ran, not only what it concluded",
    "Five gates, and the experiments they protect" in FLAT)

# The rows are read as structure rather than searched for in FLAT. The
# speaker note for this slide says several of the same phrases aloud, so a
# substring test passes with the row deleted -- which is how the first
# version of these guards was dead, and the third time this project has
# been caught by a token that occurs twice.
GATE_ROWS = [
    ("Stage 0", "References verified at source",
     "A review repeating claims never checked"),
    ("Stage 1", "Data audit: checksums, coverage, inter-grader agreement",
     "Training on data nobody inspected"),
    ("Stage 2", "Pipeline: exact-equality checks, metric unit tests",
     "A metric that scores empty slices as perfect"),
    ("Freeze", "Design: hypotheses, endpoints, split, selection rule",
     "Choosing the analysis after seeing results"),
    ("Preflight", "One fold per arm, 28 assertions",
     "A leak or wiring fault found after 90 fits"),
    ("Stage 3", "Experiments: the leakage study, then arms A, B and C",
     "\u2014"),
]


def gate_table():
    """The `rows` literal inside the gates() slide, as a list of triples."""
    for node in ast.walk(ast.parse(SRC)):
        if not (isinstance(node, ast.FunctionDef) and node.name == "gates"):
            continue
        for inner in ast.walk(node):
            if (isinstance(inner, ast.Assign)
                    and any(isinstance(x, ast.Name) and x.id == "rows"
                            for x in inner.targets)
                    and isinstance(inner.value, ast.List)):
                return [tuple(e.value for e in item.elts)
                        for item in inner.value.elts
                        if isinstance(item, ast.Tuple)
                        and all(isinstance(e, ast.Constant)
                                for e in item.elts)]
    return []


ROWS = gate_table()
chk("the gate table is six rows of three, read as structure",
    len(ROWS) == 6 and all(len(r) == 3 for r in ROWS),
    f"{len(ROWS)} row(s) parsed out of gates()")
for index, expected in enumerate(GATE_ROWS):
    actual = ROWS[index] if index < len(ROWS) else None
    chk(f"  row {index} is Table 3-1's: {expected[0]}", actual == expected,
        f"slide has {actual!r}")

# 3-2-4 counts five defects: three in the training pipeline and two in the
# interface, found during the later design work. The deck said one, in a
# half sentence, for two weeks. A count that drifts back down understates
# the only direct evidence the talk carries that the gates caught anything.
chk("the defect count is the thesis's five, not the three that affected figures",
    FLAT.count("Five defects surfaced") == 2,
    f"3-2-4 counts five; the slide and its note must both say so "
    f"({FLAT.count('Five defects surfaced')} found)")
chk("and the split between pipeline and interface is stated",
    FLAT.count("three in the training pipeline, two in the interface") == 2,
    "once on the slide and once in the note that speaks it")
chk("the re-run is attributed to the endpoint defect that caused it",
    "batch-dependent endpoint cost all ninety fits a re-run" in FLAT,
    "the leak and the unseeded pipeline did not cost the sweep")
# The claim is that they surfaced in the candidate's own checks. Two of the
# five surfaced by driving the application rather than at a numbered gate,
# so the slide must not say the gates caught all five.
chk("the slide does not claim the six gates caught all five",
    "gates caught" not in FLAT and "caught by the gates" not in FLAT)

# -- The twenty-five minutes the supervisor approved --
# Adding the gate slide spent the last of the headroom, which is exactly
# when a budget stops being checked. main() prints the total; nothing
# refused to build on it.
spoken = sum(int(m) for m in re.findall(r"\[~(\d+) seconds", SRC))
chk("the spoken notes still fit the 25 minutes he approved",
    spoken <= 1500, f"{spoken // 60} min {spoken % 60:02d} s of notes")

print(f"\n{checks} checks, {len(fails)} failed")
for f in fails:
    print("  FAILED:", f)
sys.exit(1 if fails else 0)
