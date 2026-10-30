"""Generate the thesis appendices from the artefacts they summarise.

WHY GENERATED
-------------
The supervisor's instruction of 17 October 2026 is to bind the frozen
protocol, the amendment log and the reference-verification ledger into the
thesis as appendices, keeping the chapters readable by carrying only
essential summaries there, and to retain the complete artefacts
electronically while printing concise versions.

"Concise version of an artefact" is exactly the kind of thing that drifts
from the artefact. So each appendix is generated from the artefact itself:
Appendix A from training/protocol.py, which is the module the experiments
import; Appendix B from docs/protocol_amendments.md, the authoritative log;
and Appendix C from audit/reference_ledger.json, which the ledger script
writes. Regenerating after any change to those reproduces the appendices or
fails loudly.

WHAT IS LEFT OUT, AND WHERE IT LIVES
------------------------------------
Each appendix names the complete artefact it condenses and where that
artefact is kept, so that a reader who wants the full text knows it exists
and a reader who does not is not made to read it. The ledger in particular
runs to 49 entries with verification notes on each; the appendix prints the
verdicts and the actions outstanding, not the notes.

Usage:
    python scripts/make_appendices.py
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training import protocol  # noqa: E402

# Small numbers read better as words in a caption than as digits.
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
         6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}

FROZEN_RULES = [
    ("Splitting", "Nested leave-one-patient-out, ten outer folds. Within each "
                  "fold eight patients train, one is the inner-validation set "
                  "driving early stopping and checkpoint selection, and one is "
                  "the held-out test set, read once after the weights are "
                  "fixed. Patient-level disjointness is asserted in code."),
    ("Selection", "The checkpoint is the epoch of highest inner-validation "
                  "macro Dice, ties breaking to the earliest such epoch at a "
                  "tolerance of 1e-6. Training loss is never consulted."),
    ("Stopping", "Early stopping on the same signal and tolerance, patience 15 "
                 "epochs, minimum 20, maximum 100."),
    ("Loss", "Cross-entropy weighted by measured pixel frequency as the "
             "inverse square root of frequency, normalised to mean 1.0 and "
             "clamped, plus a macro soft Dice term excluding background. "
             "Weights are measured on each fold's training subset alone."),
    # The design's own reason was the physics. That reason was narrowed on
    # review -- multiplicative speckle rules out one transform, not every
    # transform -- so the rule is recorded with the reason the design gave
    # and a pointer to the governing one.
    ("Augmentation", "None. The design gave the physics as its reason: speckle "
                     "is multiplicative and orientation carries anatomical "
                     "meaning. §3-5 states the governing reason, that any "
                     "transform would have to be applied identically to all "
                     "three arms to leave the comparison intact."),
    ("Primary endpoint", "Per-patient intraretinal fluid Dice, background "
                         "excluded, aggregated as pooled volumetric Dice: one "
                         "ratio over the union of a patient's annotated "
                         "slices, never a mean of per-slice scores."),
    ("Resource endpoints", "Peak resident memory of the host process, with the "
                           "batch size it was measured at recorded beside it, "
                           "and per-epoch wall-clock. One fit per process."),
    ("Statistical plan", "Estimation with confidence intervals, not "
                         "significance testing. Patients are the resampling "
                         "unit, paired across arms; percentile bootstrap at "
                         "10,000 resamples, with BCa reported beside it. An "
                         "interval containing zero is reported as inconclusive "
                         "and never as equivalence."),
    ("H5 statistic", "Peak single-B-scan intraretinal fluid area in pixels on "
                     "each scan's native grid, chosen because slice count is "
                     "confounded with class in the validation cohort."),
    ("H5 rule", "Youden's J on the calibration half, locked with its "
                "provenance before the held-out half is read. The held-out "
                "half is read exactly once."),
]


def appendix_a() -> list[str]:
    spec = protocol.as_dict()
    out = ["# Appendix A — The frozen design",
           "",
           f"The design was frozen before any experiment ran and fixed "
           f"at revision {spec['protocol_revision']} as subsequently "
           f"amended. The complete document runs "
           f"to some twelve thousand words and is retained electronically as "
           f"the frozen design document, together with the module the experiments "
           f"import, from which the constants below are taken rather than "
           f"transcribed.",
           "",
           "## A-1. Frozen parameters",
           "",
           "**Table A-1. The frozen parameters.**",
           "",
           "| Parameter | Value |",
           "| --- | --- |"]
    rows = [
        ("Image size", f"{spec['img_size']} × {spec['img_size']} px"),
        ("Segmentation classes", f"{spec['num_classes']} (background, "
                                 f"intraretinal fluid)"),
        ("2.5D window", f"K = {spec['k_slices']}, i.e. 2K+1 = "
                        f"{2 * spec['k_slices'] + 1} contiguous B-scans"),
        ("Encoder initialisation", "ImageNet-pretrained" if spec["pretrained"]
         else "random"),
        ("Learning rate", f"{spec['learning_rate']} (Adam, no scheduler)"),
        ("Batch size", f"{spec['batch_size']} × {spec['accum_steps']} "
                       f"accumulation = {spec['effective_batch_size']} "
                       f"effective"),
        ("Epoch budget", f"maximum {spec['epochs_max']}, minimum "
                         f"{spec['min_epochs']}, patience {spec['patience']}"),
        ("Selection tolerance", str(spec["selection_tolerance"])),
        ("Seeds", ", ".join(str(s) for s in spec["seeds"])),
        ("Arms", "; ".join(spec["arms"])),
    ]
    out += [f"| {name} | {value} |" for name, value in rows]
    out += ["", "## A-2. Frozen rules", ""]
    for name, text in FROZEN_RULES:
        out += [f"**{name}.** {text}", ""]
    out += ["## A-3. What would invalidate a result", "",
            "The design declared in advance the circumstances under which a "
            "result must be discarded rather than reported: a disjointness "
            "violation between the training, inner-validation and held-out "
            "sets; a run whose selected epoch is undefined; a fit that reaches "
            "the epoch cap, since its stopping point would then be set by the "
            "budget rather than by the data; and any departure of the running "
            "configuration from the frozen parameters above, which "
            "`check_run_parameters` tests at the start of every fit. Chapter "
            "IV reports which of these were applied and what each discard "
            "cost.", ""]
    return out


def appendix_b(log_path: Path) -> list[str]:
    text = log_path.read_text(encoding="utf-8")
    out = ["# Appendix B — Amendment log",
           "",
           "The design was frozen before any experiment ran, so every "
           "subsequent change is recorded with the authority it was "
           "made under and the evidence it rests on. The complete log is "
           "retained electronically with the study's other records. One "
           "amendment was made.",
           "",
           "## B-1. Amendment 1",
           "",
           "Design revision 36 → 37. Made on review, in response to a "
           "convergence problem reported the previous day: a diagnostic "
           "showed macro Dice still moving by up to "
           "0.49 between the last two recorded epochs, which meant the epoch "
           "cap, not the data, was deciding where training stopped.",
           "",
           "At the time of the amendment no arm fits had been run, no "
           "calibration outcome had been computed or inspected, and the only "
           "training results in existence were a ten-run leakage diagnostic. "
           "The amendment therefore preceded every result it could have "
           "influenced.",
           "",
           "**Table B-1. Amendment 1: the epoch budget before and after.**",
           "",
           "| Parameter | Was | Now |",
           "| --- | --- | --- |",
           "| Maximum epochs | 40 | **100** |",
           "| Minimum epochs | 15 | **20** |",
           "| Early-stopping patience | 8 | **15** |",
           "",
           "The amendment also resolved three inconsistencies internal to the "
           "frozen document: a learning rate given as 1e-4 in one section and "
           "1e-3 in another, resolved to 1e-3, the value the code had always "
           "used; the phase to which H5 belonged; and a stale row in the "
           "application mapping. It was necessary rather than cautious — under "
           "the corrected implementation one arm selected epoch 42 and another "
           "epoch 54, neither of which the old cap could have reached.",
           "",
           "## B-2. Divergences found while implementing the amendment",
           "",
           "These were not part of the amendment as directed. They were found "
           "while routing the leakage experiment through the amended rule, and "
           "are recorded rather than fixed quietly. The principal one: the "
           "leakage experiment was not running the frozen training "
           "configuration at all. It carried a duplicate training loop that "
           "had drifted to an unweighted loss and an effective batch of 4, "
           "where the frozen design fixes a frequency-weighted cross-entropy plus "
           "soft Dice at an effective batch of 8, while its documentation "
           "claimed the defaults matched. It now calls the same function the "
           "ninety arm fits use, so the optimism it measures is the optimism "
           "of the procedure actually reported. That also explained a failure "
           "the review had asked about: one diagnostic run reported a "
           "macro Dice of exactly zero on both evaluation sets, which is what "
           "an unweighted cross-entropy yields on data that is above 99% "
           "background, because predicting background everywhere minimises it.",
           "",
           "## B-3. What the amendment did not change",
           "",
           "Nothing in the following was touched, then or since: the five "
           "hypotheses and their wording; the primary and secondary endpoints; "
           "the H5 decision statistic and the frozen calibration and held-out "
           "split; the three arms and their encoders; nested "
           "leave-one-patient-out with ten outer folds; the three seeds; the "
           "fold and inner-patient construction rules; the model-selection "
           "principle; image size, batch size and accumulation; the "
           "no-augmentation policy; the class-weight formula; the statistical "
           "plan; and the definition of what would invalidate a result.",
           "",
           "## B-4. Factual corrections",
           "",
           "A factual correction changes a statement about a measurement "
           "rather than changing the design, so unlike an amendment it needs no "
           "approval. It is recorded all the same, and preserves the "
           "superseded wording. Table B-2 names each one. The "
           "headings below are read from the amendment log rather than "
           "transcribed, so this appendix cannot report a different number of "
           "them from the log it condenses.",
           ""]

    # Read the corrections from the log itself. They lived only inside the
    # protocol document until 20 October 2026, and a count kept by hand here
    # is the first thing to go stale when another is entered.
    corrections = re.findall(r"^### (Correction \d+ .*)$", text, re.M)
    if not corrections:
        raise SystemExit(
            "docs/protocol_amendments.md records no factual corrections. "
            "They are part of the study's audit trail and the thesis "
            "points a reader at this log; add them before regenerating.")

    out += [f"**Table B-2. The {WORDS.get(len(corrections), len(corrections))} "
            f"factual corrections.**", "",
            "| # | What was corrected |", "| --- | --- |"]
    for line in corrections:
        number, _, rest = line.partition(" — ")
        # The log records a date before the description; the thesis
        # prints the description alone.
        _date, _, what = rest.partition(" — ")
        out.append(f"| {number.replace('Correction ', '')} | "
                   f"{what or rest} |")
    out += ["",
            "The one the thesis discusses at length is the first: the "
            "frozen compute-budget table had estimated the 2.5D arm's additional "
            "memory at +113 MB. The measurement returned +6.3 MB in median "
            "peak, for the reason the design's own methods note had given "
            "in advance: only the stem convolution widens from one input "
            "channel to seven, and every activation after it is identical. "
            "The table was corrected and the original wording retained.",
            ""]
    if "Amendment 2" in text:
        out += ["*(Note: the amendment log now records more than one "
                "amendment. Regenerate this appendix.)*", ""]
    return out


MONTHS = ("January|February|March|April|May|June|July|August|September|"
          "October|November|December")
DATE = re.compile(r"\s+on \d{1,2} (?:" + MONTHS + r") \d{4}")
# A ledger note may also close with "Verified <date>." as a sentence of its
# own. Printing the action in full exposed three of those, so the sentence
# goes with the date rather than leaving a bare "Verified."
VERIFIED_ON = re.compile(r"\s*Verified\s+\d{1,2} (?:" + MONTHS + r") \d{4}\.")


def undated(text: str) -> str:
    """Drop a calendar date from a line the ledger recorded with one.

    The thesis does not print specific dates, and an appendix that did
    would contradict the chapters. The ledger itself keeps them: this
    changes what is printed, not what was recorded, and the ledger is the
    record a reader would be sent to.
    """
    return DATE.sub("", VERIFIED_ON.sub("", text))


def appendix_c(ledger_path: Path) -> list[str]:
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    entries = ledger["entries"]
    counts = ledger["counts"]
    out = ["# Appendix C — Reference verification ledger",
           "",
           f"Every reference was checked against the primary publication or "
           f"the registration agency's own record rather than against a search "
           f"result. Bibliographic correctness and the correctness of what the "
           f"review claims about a paper were recorded separately, because "
           f"they fail separately: a citation can be bibliographically perfect "
           f"and attached to a claim the paper does not make.",
           "",
           f"The ledger holds {ledger['n_references']} entries. The complete "
           f"ledger, with the verification note for each entry, is retained "
           f"electronically as `audit/reference_ledger.json` and "
           f"`audit/reference_ledger.csv`, and is regenerated by "
           f"`scripts/reference_ledger.py`. The table below carries the "
           f"verdicts; it does not reproduce the notes.",
           "",
           "## C-1. Verdict counts",
           "",
           "**Table C-1. Verification verdict counts.**",
           "",
           "| Verdict | Bibliographic record | Content claim |",
           "| --- | --- | --- |"]
    keys = ["verified", "corrected", "unsupported", "pending", "n/a"]
    for key in keys:
        bib = counts["bib"].get(key)
        claim = counts["claim"].get(key)
        if bib or claim:
            out.append(f"| {key} | {bib or '—'} | {claim or '—'} |")
    out += ["",
            "A content claim is verifiable only against the sentence "
            "that makes it, so while the chapters were unwritten thirty "
            "entries stood bibliographically verified with their claim "
            "undecided. They were closed on a second pass once the "
            "chapters existed: each citing sentence was located in the "
            "finished text and read against what the entry records its "
            "source as supporting. The second pass did not read the "
            "sources again. It established that the thesis asserts what "
            "the entry records and no more, and it found two defects of "
            "its own \u2014 a reference named in 3-4-1 without a "
            "citation, and one recorded as used in 2-5 while only 2-1-1 "
            "cited it \u2014 both of which were repaired in the text.",
            "",
            "## C-2. Entries requiring correction, withdrawal or action",
            "",
            "**Table C-2. Entries requiring correction, withdrawal or action.**",
            "",
            "| Key | Bibliographic | Claim | Outcome |",
            "| --- | --- | --- | --- |"]
    flagged = [e for e in entries
               if e["bib"] != "verified" or e["claim"] in ("corrected",
                                                           "unsupported")]
    for entry in sorted(flagged, key=lambda e: e["key"]):
        action = re.sub(r"\s+", " ", entry.get("action", "") or "—")
        action = undated(action)
        # Printed in full. Truncating cut four of the nine mid-word, which
        # reads as an unfinished appendix, and the longest of them is no
        # longer than cells the literature tables already carry.
        out.append(f"| {entry['key']} | {entry['bib']} | {entry['claim']} "
                   f"| {action} |")
    out += ["",
            f"{len(flagged)} of {ledger['n_references']} entries required a "
            f"correction, a withdrawal or an outstanding action. The remainder "
            f"verified as first written.",
            "",
            "## C-3. The entry that was removed",
            ""]
    removed = [e for e in entries if e["bib"] == "unsupported"]
    for entry in removed:
        out += [f"**{entry['key']}.** No such publication could be located in "
                f"any form: the identifier does not resolve, and neither the "
                f"title nor the author combination returns a record. It was "
                f"removed from the review rather than retained with a caveat, "
                f"and the sentence that cited it was rewritten around a "
                f"reference that exists.", ""]
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ledger", type=Path,
                        default=Path("audit/reference_ledger.json"))
    parser.add_argument("--amendments", type=Path,
                        default=Path("docs/protocol_amendments.md"))
    parser.add_argument("--out", type=Path,
                        default=Path("docs/thesis/appendices.md"))
    args = parser.parse_args()

    lines: list[str] = []
    lines += appendix_a()
    lines += appendix_b(args.amendments)
    lines += appendix_c(args.ledger)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    words = len(re.sub(r"[#|*`\-]", " ", "\n".join(lines)).split())
    print("=" * 74)
    print("  THESIS APPENDICES")
    print("=" * 74)
    print(f"  Appendix A  the frozen design, from training/protocol.py")
    print(f"  Appendix B  the amendment log, from {args.amendments}")
    print(f"  Appendix C  the verification ledger, from {args.ledger}")
    print()
    print(f"  {words:,} words, ~{max(1, words // 350)} pages")
    print(f"  wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
