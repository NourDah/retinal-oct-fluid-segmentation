# -*- coding: utf-8 -*-
"""The final consistency audit before submission.

WHY A FIFTH CHECKER
-------------------
`verify_paper.py` holds the manuscript to the supervisor's review, claim by
claim. `check_draft4_email.py` holds the covering note to the artefacts. This
one checks the properties neither of them can: that the bundle is internally
coherent as a set of documents, and that nothing in it has quietly gone out
of date.

Those are different failure modes. A claim check asks "is this sentence
true?". This asks "do these five documents still agree with each other, do
the pointers inside the manuscript land on something, and is any date in here
now in the past?" -- the kinds of thing that break not when someone writes
something wrong, but when someone corrects one file and not the other four.
That is exactly how the cover letter came to be offering a withdrawn title
nine days ago.

WHAT IT CHECKS
--------------
  1. Cross-references    every Sec./Table/Fig. pointer lands on something
                         that exists, and every table and figure is both
                         captioned once and referred to at least once.
  2. Shared numbers      every Dice figure quoted in the cover letter or the
                         supplementary appears in the manuscript, unchanged.
  3. Identity            authors, affiliation and corresponding address are
                         spelled the same way in every document.
  4. Dates               no document asserts a date that has passed, or
                         describes as forthcoming something already done.
  5. Open fields         the bracketed fields still open are exactly the ones
                         the trackers say are open, and no more.

Run:
    .venv/Scripts/python.exe scripts/final_consistency_audit.py
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs/paper"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DOCS = {n: (PAPER / f"{n}.md").read_text(encoding="utf-8")
        for n in ("jmi_evaluation_design", "supplementary", "cover_letter",
                  "determination", "ethics_determination")}
MD = DOCS["jmi_evaluation_design"]
FLAT = {n: re.sub(r"\s+", " ", t) for n, t in DOCS.items()}

checks = 0
fails: list[str] = []
notes: list[str] = []


def chk(label: str, ok: bool, note: str = "") -> bool:
    global checks
    checks += 1
    print(f"  {'ok  ' if ok else 'FAIL'}  {label:<58} {note}")
    if not ok:
        fails.append(label)
    return ok


def head(t: str) -> None:
    print(f"\n-- {t} " + "-" * max(0, 60 - len(t)))


# ---------------------------------------------------------------- 1. pointers
head("1. Cross-references land on something")

# Headings run to four levels: 2.6.1 and 2.7.1 are #### and would be missed
# by a two-level pattern, which is what made them look like dangling
# pointers on the first pass of this audit.
sections = set(re.findall(r"(?m)^#{2,5} ([0-9]+(?:\.[0-9]+)*) ", MD))
refs = set(re.findall(r"Secs?\. ([0-9]+(?:\.[0-9]+)*)", MD))
refs |= set(re.findall(r"Secs\. [0-9.]+(?:, [0-9.]+)*,? and ([0-9.]+)", MD))
dangling = sorted(refs - sections, key=lambda s: [int(x) for x in s.split(".")])
chk("every Sec. pointer names a section that exists", not dangling,
    f"{len(sections)} sections; dangling: {dangling}" if dangling
    else f"{len(refs)} pointers into {len(sections)} sections")

# Captions live in the Tables and Figures sections at the end. Matching
# "**Table N**" at the start of a line anywhere catches the body sentence
# "**Table 5** reports both changes.", which begins a line too -- that is a
# reference, not a caption, and counting it made Table 5 look doubled.
_tsec = MD.split("## Tables", 1)[1].split("## Figures", 1)[0]
_fsec = MD.split("## Figures", 1)[1]
tcap = re.findall(r"(?m)^\*\*Table ([0-9]+)\*\* ", _tsec)
fcap = re.findall(r"(?m)^\*\*Fig\. ([0-9]+)\*\* ", _fsec)
chk("each table is captioned exactly once",
    sorted(tcap) == sorted(set(tcap)) == [str(i) for i in
                                          range(1, len(set(tcap)) + 1)],
    f"captions: {sorted(tcap, key=int)}")
chk("each figure is captioned exactly once",
    sorted(fcap) == sorted(set(fcap)) == [str(i) for i in
                                          range(1, len(set(fcap)) + 1)],
    f"captions: {sorted(fcap, key=int)}")

body = MD.split("## Tables", 1)[0]
tref = set(re.findall(r"Table ([0-9]+)", body))
fref = set(re.findall(r"Fig\. ([0-9]+)", body))
chk("every table is referred to in the body",
    set(tcap) <= tref, f"uncited: {sorted(set(tcap) - tref)}")
chk("every figure is referred to in the body",
    set(fcap) <= fref, f"uncited: {sorted(set(fcap) - fref)}")
chk("no reference to a table that does not exist",
    tref <= set(tcap), f"dangling: {sorted(tref - set(tcap))}")
chk("no reference to a figure that does not exist",
    fref <= set(fcap), f"dangling: {sorted(fref - set(fcap))}")

# ------------------------------------------------------------- 2. the numbers
head("2. Every Dice figure agrees across the bundle")

# Signed four-decimal quantities are the paper's Dice figures. A figure
# quoted in a letter or a supplement that the manuscript does not contain is
# either a typo or a number that moved in one file and not the other.
NUM = re.compile(r"[+−-]0\.\d{4}\b")


def nums(t: str) -> set[str]:
    return {m.replace("−", "-").lstrip("+") for m in NUM.findall(t)}


mnums = nums(MD)
for name in ("cover_letter", "supplementary"):
    extra = sorted(nums(DOCS[name]) - mnums)
    chk(f"{name}: every Dice figure also appears in the manuscript",
        not extra, f"not in the manuscript: {extra}" if extra
        else f"{len(nums(DOCS[name]))} figures, all matched")

# The three headline numbers, which are quoted in several places and must
# not drift apart.
A = json.loads((ROOT / "results/analysis_stem_ablation.json")
               .read_text(encoding="utf-8"))
for label, val, where in (
        ("the stem ablation's paired difference",
         A["paired_mean_difference"], ("jmi_evaluation_design",)),
        ("the largest architectural contrast", 0.0265,
         ("jmi_evaluation_design", "cover_letter")),
        ("the prespecified evaluation-design contrast", 0.1098,
         ("jmi_evaluation_design", "cover_letter")),
):
    s = f"{abs(val):.4f}"
    missing = [w for w in where if s not in FLAT[w]]
    chk(f"{label} ({s}) appears where it should",
        not missing, f"missing from: {missing}")

# -------------------------------------------------------------- 3. who we are
head("3. The authors are spelled the same everywhere")

# This used to count the documents a name appeared in and pass at two or
# more, which is the weak-count antipattern the title check below is written
# against: two files agreeing while a third disagrees passed silently. It did
# exactly that when the first author's name was corrected on 28 December --
# reverting any single file was caught by nothing.
#
# The first author's name is deliberately NOT the same in all five. The paper
# spells it "Nour Moustapha Daher". The two determination documents mirror an
# instrument signed on 8 and 28 December that reads "Nour Mostapha Daher",
# and a signed document cannot be restyled after the fact. That split is
# pinned here in both directions, so neither side can drift onto the other:
# correcting the determination to match the paper would make it disagree with
# the signature it carries.
_PAPER_DOCS = ("jmi_evaluation_design", "supplementary", "cover_letter")
_SIGNED_DOCS = ("determination", "ethics_determination")
NAME_PAPER = "Nour Moustapha Daher"
NAME_SIGNED = "Nour Mostapha Daher"

_missing = [n for n in _PAPER_DOCS if NAME_PAPER not in FLAT[n]]
chk("the first author's name is spelled one way across the paper",
    not _missing, f"missing from: {_missing}" if _missing else "all three")
_stale = [n for n in _PAPER_DOCS if NAME_SIGNED in FLAT[n]]
chk("and the pre-correction spelling survives nowhere in it",
    not _stale, f"still in: {_stale}" if _stale else "clean")
# Presence of the signed spelling is not enough: determination.md names the
# applicant twice, so changing one of the two left the other to satisfy a
# mere "appears somewhere" test. The variant must be absent outright.
_drifted = [n for n in _SIGNED_DOCS
            if NAME_SIGNED not in FLAT[n] or NAME_PAPER in FLAT[n]]
chk("the determination still matches the name on the signature",
    not _drifted, f"drifted: {_drifted}" if _drifted else "both")

for label, s, must in (("the second author's name", "Ali El Moussaoui", DOCS),
                       ("the institution", "Lebanese University",
                        [n for n in DOCS if n != "supplementary"])):
    where = [n for n in must if s in FLAT[n]]
    chk(f"{label} is spelled one way, in every document that names it",
        len(where) == len(must), f"in {len(where)} of {len(must)}")

# The corresponding address is quoted in the manuscript and the letter and
# must match character for character; an editor mails it.
EMAIL = "ali.elmoussaoui@ul.edu.lb"
chk("the corresponding e-mail matches in manuscript and letter",
    EMAIL in FLAT["jmi_evaluation_design"] and EMAIL in FLAT["cover_letter"])
chk("and no second address is offered anywhere",
    len({m for n in DOCS for m in
         re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", DOCS[n])}) == 1,
    str(sorted({m for n in DOCS for m in
                re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", DOCS[n])})))

# The title, which travels across four files and has been withdrawn once.
TITLE = ("Patient Independence, Metric Aggregation, and Architecture "
         "Effects in Retinal OCT Fluid Segmentation")
# Naming the documents, not counting them. A count passes while the title is
# missing from whichever file dropped it -- which is the only failure this
# check exists to catch, and is what happened to the cover letter.
MUST_NAME = ("jmi_evaluation_design", "cover_letter", "determination")
_without = [n for n in MUST_NAME if TITLE not in FLAT[n]]
chk("the approved title is identical in all three files that name it",
    not _without, f"missing from: {_without}" if _without
    else ", ".join(MUST_NAME))

# ------------------------------------------------------------------ 4. dates
head("4. No date in the bundle has gone stale")

TODAY = dt.date.today()
print(f"       (today is {TODAY.isoformat()})")

MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], 1)}
DATE = re.compile(r"\b([0-9]{1,2}) (" + "|".join(MONTHS) + r") (20[0-9]{2})\b")

future_claims = []
for name, t in FLAT.items():
    for m in DATE.finditer(t):
        d = dt.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
        before = t[max(0, m.start() - 110):m.start()]
        # A date in a promise ("will be", "before") that has already passed
        # is the stale kind; a date in a record ("sent", "issued") is not.
        if d < TODAY and re.search(r"\b(will|before|by|no later than|"
                                   r"due|expect(?:ed|s)? to)\b[^.]{0,80}$",
                                   before, re.I):
            future_claims.append(f"{name}: {m.group(0)}")
chk("no document promises something by a date already past",
    not future_claims, str(future_claims[:3]) if future_claims else "none")

# The trackers are dated documents; a heading claiming "as of" a date is
# fine, but it should be the latest one in the file.
CHKL = (PAPER / "submission_checklist.md").read_text(encoding="utf-8")
dates = sorted({dt.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
                for m in DATE.finditer(re.sub(r"\s+", " ", CHKL))})
chk("the checklist's latest date is not in the future",
    dates[-1] <= TODAY, f"latest: {dates[-1].isoformat()}")
notes.append(f"the checklist's latest dated entry is "
             f"{dates[-1].isoformat()}, {(TODAY - dates[-1]).days} day(s) "
             f"before today")

# --------------------------------------------------------- 5. the open fields
head("5. The open fields are the ones we think they are")

OPEN = re.compile(r"\*?\[(?!(?:preprint )?doi: )[A-Za-z][^\]]{4,}\]\*?")
counts = {n: len(OPEN.findall(t)) for n, t in DOCS.items()}
for n, c in counts.items():
    print(f"       {n:<26} {c} open")
# Was eight until 28 December: the four release fields, which wait on the
# push and the DOI, plus the four of the determination, which waited on his
# signature. He signed on 8 December under reference ULR-P126 and the ethics
# passage is now transcribed. The count is pinned rather
# than merely bounded, because a field reappearing is as wrong as one
# vanishing, and verify_paper.py checks the transcribed wording itself.
# Eight, then four when he signed the determination, now none: the
# repository was pushed and archived on 28 December and the four release
# fields have answers. Each count in turn was asserted exactly, not merely
# bounded, so that a field reappearing failed as loudly as one vanishing.
chk("the manuscript has no open fields left at all",
    counts["jmi_evaluation_design"] == 0, f'{counts["jmi_evaluation_design"]}')
chk("the supplementary has none", counts["supplementary"] == 0)
RELEASE = ("[REPOSITORY URL]", "[VERSION TAG]", "[COMMIT HASH]",
           "[ZENODO DOI]")
chk("none of the four release placeholders survives",
    not any(f in MD for f in RELEASE),
    f"{sum(f in MD for f in RELEASE)} of 4 still open")
chk("and each has been replaced by a published value",
    all(v in MD for v in ("github.com/NourDah/retinal-oct-fluid-segmentation",
                          "v1.0.0", "c2270f3", "10.5281/zenodo.25727113")))
# The other side of the check this replaced, which asserted the ethics
# passage was STILL a placeholder so that filling it could not go unnoticed.
chk("the ethics placeholder is filled, not still open",
    "TO BE COMPLETED BEFORE SUBMISSION" not in MD)
chk("and the determination it quotes is the one he signed",
    "ULR-P126" in MD and "8 December 2026" in MD)

# The Duke enquiry of 30 October 2026 couples two live documents. The cover
# letter promises that if the laboratory supplies an IRB reference it "will
# be added, and if none is, the manuscript will say so rather than imply
# otherwise". The two must therefore move together, and this check is written
# to stay correct in BOTH worlds rather than to pin today's one: asserting
# "no reply has been received" outright would fail on the day someone
# correctly updates it. The signed determination is deliberately excluded --
# its clause 3.4 speaks of the position at the moment of signing, which no
# later reply can falsify.
_letter = FLAT["cover_letter"]
_no_reply = "No reply has been received" in _letter
_says_none = ("does not itself report an institutional review board "
              "determination") in MD
chk("the Duke enquiry reads the same way in the letter and the manuscript",
    _no_reply == _says_none,
    "both report no reference" if _no_reply and _says_none
    else ("letter updated, manuscript still says none" if _says_none
          else "manuscript updated, letter still says no reply"))

# ------------------------------------------------------------------- verdict
print()
for n in notes:
    print(f"  note: {n}")
print(f"\n{checks} checks, {len(fails)} failed")
for f in fails:
    print(f"  - {f}")
print("\nThis audit checks coherence, not correctness: verify_paper.py holds "
      "the\nmanuscript to the review, and check_draft4_email.py holds the "
      "covering note\nto the artefacts. Run all three.")
sys.exit(1 if fails else 0)
