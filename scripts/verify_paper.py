# -*- coding: utf-8 -*-
r"""Check every number the JMI manuscript reports against its source file.

Run from the project root:
    .venv/Scripts/python.exe scripts/verify_paper.py

Nothing here reads a value out of the manuscript's prose and compares it with
itself. Each expected figure is written out in this file and checked against
the result file it came from, so a typo in the paper shows as a mismatch.
Exits non-zero if anything fails.

The last part checks what a numeric sweep misses: that the architectural
comparison and the evaluation-design comparison are two experiments, and that
the paper says so. Slices cannot be withheld from training without training
again, so the ten evaluation fits are not among the 90. The paper claimed the
two shared checkpoints for several drafts, and they never did.
"""
import csv
import json
import os
import re
import subprocess
import zipfile
import statistics
import sys
from pathlib import Path

try:                                        # a failure must be printable
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                           # older stream, or none at all
    pass


ROOT = Path(".").resolve()
MD = (ROOT / "docs/paper/jmi_evaluation_design.md").read_text(encoding="utf-8")

fails: list[str] = []
checks = 0


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def eq(label, got, want, tol=5e-5):
    global checks
    checks += 1
    ok = abs(got - want) <= tol if isinstance(got, float) else got == want
    print(f"  {'ok ' if ok else 'FAIL'}  {label:<58} {got!r:>24}  vs  {want!r}")
    if not ok:
        fails.append(label)


def in_md(label, text):
    global checks
    checks += 1
    ok = text in MD
    print(f"  {'ok ' if ok else 'FAIL'}  {label:<58} "
          + ("present" if ok else f"MISSING: {text[:70]!r}"))
    if not ok:
        fails.append(label)


def chk(label, ok, note=""):
    global checks
    checks += 1
    print(f"  {'ok ' if ok else 'FAIL'}  {label:<62} {note}")
    if not ok:
        fails.append(label)


skipped: list[str] = []


def skip(label, why):
    """Record a check that cannot run here, rather than pass it silently.

    Only for checks that measure something deliberately absent from the
    public release -- never to make a failing check go away. A skip is
    printed, counted separately, and listed again at the end, so the
    difference between "checked" and "could not check" stays visible.
    """
    skipped.append(label)
    print(f"  skip  {label:<62} {why}")


print("\n-- Arms (results/analysis_arms.json) --")
arms = load("results/analysis_arms.json")
C = arms["comparisons"]
# as Table 2 prints them
ROWS = [
    ("C - A (encoder depth)", "2D:resnet50 minus 2D:resnet18",
     0.0140, -0.0146, 0.0468, -0.0129, 0.0491, 0.0508),
    ("A - B (inter-slice context)", "2D:resnet18 minus 2.5D:resnet18",
     0.0125, -0.0326, 0.0661, -0.0260, 0.0812, 0.0844),
    ("C - B", "2D:resnet50 minus 2.5D:resnet18",
     0.0265, -0.0123, 0.0740, -0.0074, 0.0857, 0.0743),
]
for label, key, point, lo, hi, blo, bhi, sd in ROWS:
    c = C[key]
    eq(f"{label}: point", round(c["mean_difference"]["point"], 4), point)
    eq(f"{label}: pct lower", round(c["mean_difference"]["ci_lower"], 4), lo)
    eq(f"{label}: pct upper", round(c["mean_difference"]["ci_upper"], 4), hi)
    eq(f"{label}: BCa lower", round(c["mean_difference_bca"]["ci_lower"], 4), blo)
    eq(f"{label}: BCa upper", round(c["mean_difference_bca"]["ci_upper"], 4), bhi)
    eq(f"{label}: SD", round(c["sd_difference"], 4), sd)
    eq(f"{label}: interval contains zero",
       c["mean_difference"]["ci_lower"] < 0 < c["mean_difference"]["ci_upper"], True)

eq("largest arm difference is C - B",
   max(round(C[k]["mean_difference"]["point"], 4) for k in C), 0.0265)
eq("A - B splits five to five",
   C["2D:resnet18 minus 2.5D:resnet18"]["n_favouring_b"], 5)

base = {k: v["mean"] for k, v in arms["per_patient"]["2D:resnet18"].items()}
eq("baseline per-patient minimum", round(min(base.values()), 4), 0.3336)
eq("baseline per-patient maximum", round(max(base.values()), 4), 0.7531)
eq("ten patients in every arm",
   {len(v) for v in arms["per_patient"].values()}, {10})
eq("three arms", len(arms["per_patient"]), 3)
eq("resamples", arms["resamples"], 10000)

p = arms["protocol"]
eq("image size", p["img_size"], 256)
eq("batch size", p["batch_size"], 4)
eq("accumulation steps", p["accum_steps"], 2)
eq("effective batch", p["effective_batch_size"], 8)
eq("learning rate", p["learning_rate"], 0.001)
eq("K = 3, so 2K+1 = 7 slices", 2 * p["k_slices"] + 1, 7)
eq("patience", p["patience"], 15)
eq("minimum epochs", p["min_epochs"], 20)
eq("maximum epochs", p["epochs_max"], 100)
eq("selection tolerance", p["selection_tolerance"], 1e-06, tol=0)

print("\n-- Evaluation designs and aggregations "
      "(results/leakage_aggregation_sensitivity.json) --")
agg = load("results/leakage_aggregation_sensitivity.json")
A, D = agg["aggregations"], agg["decomposition"]
eq("n runs", agg["n_runs"], 10)
eq("pooled: slice-level mean", A["pooled_volumetric"]["mean_leaky"], 0.7632)
eq("pooled: patient-level mean", A["pooled_volumetric"]["mean_clean"], 0.6533)
eq("pooled: mean optimism", A["pooled_volumetric"]["mean_optimism"], 0.1098)
eq("pooled: median optimism", A["pooled_volumetric"]["median_optimism"], 0.1256)
eq("pooled: positive in", A["pooled_volumetric"]["n_positive"], 9)
eq("slice mean: gap", A["slice_mean"]["mean_optimism"], -0.0271)
eq("slice mean: positive in", A["slice_mean"]["n_positive"], 3)
eq("slice mean: slice-level", A["slice_mean"]["mean_leaky"], 0.4966)
eq("slice mean: patient-level", A["slice_mean"]["mean_clean"], 0.5236)
eq("batch mean: gap", A["batch_mean"]["mean_optimism"], 0.0590)
eq("batch mean: positive in", A["batch_mean"]["n_positive"], 7)
eq("batch mean: slice-level", A["batch_mean"]["mean_leaky"], 0.6198)
eq("batch mean: patient-level", A["batch_mean"]["mean_clean"], 0.5607)
eq("pooling lifts slice-level side", D["pooling_lifts_leaky_side_by"], 0.2666)
eq("pooling lifts patient-level side", D["pooling_lifts_clean_side_by"], 0.1297)
eq("asymmetry", D["asymmetry"], 0.1369)
eq("asymmetry = difference of the two lifts",
   round(D["pooling_lifts_leaky_side_by"] - D["pooling_lifts_clean_side_by"], 4),
   D["asymmetry"])
eq("asymmetry exceeds reported optimism",
   D["asymmetry"] > D["reported_optimism"], True)
eq("reported optimism matches the pooled row",
   D["reported_optimism"], A["pooled_volumetric"]["mean_optimism"])
# the reported optimism is the mean of the ten per-run differences, which is
# not the difference of the two rounded means (0.7632 - 0.6533 = 0.1099)
eq("optimism = mean of the ten per-run differences",
   round(statistics.fmean(A["pooled_volumetric"]["per_run"].values()), 4), 0.1098)
eq("median optimism = median of the same ten",
   round(statistics.median(A["pooled_volumetric"]["per_run"].values()), 4), 0.1256)
eq("nine of the ten are positive",
   sum(v > 0 for v in A["pooled_volumetric"]["per_run"].values()), 9)

print("\n-- The leakage confidence interval (results/leakage_2D_analysis.json) --")
lk = load("results/leakage_2D_analysis.json")
flat = json.dumps(lk)
# full precision in the file, four decimals in the paper: round, don't grep
for path, want in [(("mean_optimism", "ci_lower"), 0.0388),
                   (("mean_optimism", "ci_upper"), 0.1883),
                   (("median_optimism", "point"), 0.1256),
                   (("median_optimism", "ci_lower"), 0.0427),
                   (("median_optimism", "ci_upper"), 0.1598),
                   (("mean_clean_dice", "point"), 0.6533),
                   (("mean_clean_dice", "ci_lower"), 0.5807),
                   (("mean_clean_dice", "ci_upper"), 0.7158)]:
    eq(" / ".join(path), round(lk[path[0]][path[1]], 4), want)
eq("mean leaky Dice", round(lk["mean_leaky_dice"], 4), 0.7632)
eq("the leakage interval excludes zero", lk["mean_optimism"]["excludes_zero"], True)

print("\n-- Quantifiers --")
opt = A["pooled_volumetric"]["mean_optimism"]
single = round(C["2D:resnet18 minus 2.5D:resnet18"]["mean_difference"]["point"], 4)
largest = 0.0265
eq("'nearly nine times' the single-variable contrast",
   8.0 <= opt / single < 9.0, True)
print(f"        ratio = {opt / single:.2f}")
eq("'about four times' the largest arm difference",
   3.5 <= opt / largest < 4.5, True)
print(f"        ratio = {opt / largest:.2f}")

print("\n-- Cohort (audit/duke_audit.json) --")
try:
    S = load("audit/duke_audit.json")["subjects"]
    ig = [s["inter_grader_mean_dice"] for s in S]
    bur = [s["lesion_prevalence_pct"] for s in S]
    eq("patients in the cohort", len(S), 10)
    eq("B-scans per volume", {s["n_slices"] for s in S}, {61})
    eq("annotated per volume", {s["n_annotated"] for s in S}, {11})
    eq("B-scan geometry", {(s["height"], s["width"]) for s in S}, {(496, 768)})
    eq("annotated pixels", sum(s["annotated_px"] for s in S), 41902080)
    eq("inter-grader Dice", round(statistics.fmean(ig), 4), 0.4939)
    eq("inter-grader minimum", round(min(ig), 4), 0.3427)
    eq("inter-grader maximum", round(max(ig), 4), 0.6390)
    eq("lesion burden minimum (%)", round(min(bur), 3), 0.104)
    eq("lesion burden maximum (%)", round(max(bur), 3), 2.123)
except FileNotFoundError:
    print("  -- audit/duke_audit.json not found")

eq("41,902,080 = 110 slices x 496 x 768", 110 * 496 * 768, 41902080)
eq("610 B-scans = 10 patients x 61", 10 * 61, 610)
eq("110 annotated = 10 patients x 11", 10 * 11, 110)
eq("500 unannotated = 610 - 110", 610 - 110, 500)
eq("90 fits = 3 arms x 3 seeds x 10 folds", 3 * 3 * 10, 90)
eq("fold partition sums to 110", 71 + 11 + 17 + 11, 110)
eq("17 is 20% of the 88 training-patient slices", int(0.20 * 88), 17)
eq("88 = 8 patients x 11", 8 * 11, 88)
eq("71 = 88 - 17", 88 - 17, 71)
eq("burden spread is twenty-fold", round(2.123 / 0.104), 20)

print("\n-- Internal consistency of the manuscript --")
# These are checked against the ABSTRACT, not the whole manuscript. Three
# of them used to search all of MD and so could be satisfied by a figure
# caption elsewhere -- "abstract optimism matches results" was passing on
# Fig. 3's caption after the abstract had been rewritten.
ABSTRACT = MD.split("## Abstract", 1)[1].split("**Keywords", 1)[0]
MINUS = chr(0x2212)


def in_abstract(label, text):
    chk(label, text in ABSTRACT, "present" if text in ABSTRACT
        else f"MISSING from the abstract: {text!r}")


# Item 3 of the review of 15 November 2026: the abstract leads with the
# three-seed mean and identifies +0.1098 as the pre-specified seed-42
# result and as the largest of the three. It may not lead with +0.1098.
in_abstract("abstract gives all three seed estimates",
            "+0.1098, +0.0581 and +0.0494 Dice")
in_abstract("and marks their mean as descriptive",
            "descriptive mean +0.0724")
in_abstract("and says every two-level interval contains zero",
            "each seed-specific two-level interval including zero")
in_abstract("and names seed 42 as the pre-specified one",
            "Seed 42 was prespecified")
# The guard this replaces required the three-seed mean to precede the
# seed-42 claim. The abstract no longer makes a seed-42 claim at all, so
# the guard becomes the stronger one it was standing in for: the largest
# estimate may never appear on its own, only in the company of the
# smallest.
_sent = [s for s in ABSTRACT.split(". ") if "+0.1098" in s]
chk("the abstract never gives the largest seed on its own",
    len(_sent) == 1 and "+0.0494" in _sent[0],
    f"{len(_sent)} sentence(s) carry +0.1098"
    + ("" if not _sent else f"; smallest alongside: {'+0.0494' in _sent[0]}"))
# "The direction holds throughout" reads as positive in every fold, which
# is false: the fold counts are 9, 7 and 6 of 10.
chk("and does not claim the direction holds throughout",
    "direction holds throughout" not in ABSTRACT)
chk("and says what did hold instead",
    "positive at each seed" in ABSTRACT)
chk("and that the size is seed-dependent",
    "seed-dependent" in ABSTRACT)
# The decomposition was cut from the abstract for the word limit. What
# must hold is that the abstract does not then attribute the gap to
# non-independence, and that the figure still appears in the body.
# The abstract now states what the study is NOT ("not a general estimate
# of leakage magnitude"), so banning the word would ban the disclaimer.
# What must hold is that no sentence asserts the gap IS leakage.
_leak = [s for s in ABSTRACT.split(". ")
         if "leakage" in s.lower() or "non-independence" in s.lower()]
chk("the abstract does not attribute the gap to leakage",
    all(" not " in s or s.lower().startswith("not ") for s in _leak),
    "; ".join(s[:80] for s in _leak if " not " not in s))
# The abstract had to drop this for the word limit, so it is the
# body that must carry it. Both places are checked by their own
# wording rather than by the phrase the abstract used to use.
in_md("Sec. 3.3 gives the pooling decomposition",
      "equal-slice-weight contrasts is +0.1369")
in_md("and Sec. 4.1 states what it bounds",
      "differ by +0.1369, which exceeds it")
sign = [s for s in ABSTRACT.split(". ") if MINUS + "0.0271" in s]
chk("the abstract mentions the sign change exactly once", len(sign) == 1,
    f"{len(sign)} sentence(s)")
chk("and qualifies it with its interval",
    all("interval contains zero" in s for s in sign))
in_abstract("abstract largest difference matches Table 2",
            "largest observed mean difference between architectures was "
            "0.0265 Dice")
in_abstract("and says every architectural interval contains zero",
            "every architectural interval included zero")
in_md("Fig. 1 caption names all three panels", "(c) The role of each of the ten")
# Review of 27 Nov, item 15: the caption is to run 100-130 words. It was 146
# after the first pass at this item, so the length is now a check rather
# than a thing to remember.
# Count what PRINTS. The source line carries the SVG path and the em dash
# that separates it from the caption, neither of which reaches the page, so
# counting the whole line gave 124 where a reader counts 122. Two words is
# nothing here, but a caption length reported against a limit should be the
# length the reader sees, not the length of the markup.
_cap = MD.split("**Fig. 1**", 1)[1].split("**Fig. 2**", 1)[0]
_cap = _cap.split("—", 1)[1] if "—" in _cap else _cap
_capn = len(re.sub(r"\*+|`|\^[^\^]*\^", "", _cap).split())
chk("Fig. 1 caption is within his 100-130 words", 100 <= _capn <= 130,
    f"{_capn} words")
# The fact that left the caption had to land in Sec. 2.4, not vanish.
in_md("and the fact it shed is in Sec. 2.4 instead",
      "Every patient is held out exactly once.")

# Review of 27 Nov, item 7: Sec. 2.2 may not claim the arms differ in one
# variable. Sec. 2.2 itself, Table 1 and Sec. 3.1 all say otherwise, and the
# ablation sized the second difference at more than any contrast in Table 2.
chk("no sentence claims the arms differ only in input dimensionality",
    not re.search(r"only in input dimensionality", MD),
    "absent")
in_md("2.2 names both differences where it introduces Arm B",
      "Arm B differs from A in input dimensionality and in the stem "
      "adaptation that follows from it")
# The duplicated clause that his item 14c wording was appended to.
chk("and his window wording is not doubled",
    MD.count("clamped at volume boundaries") == 1,
    f'{MD.count("clamped at volume boundaries")} occurrence(s)')
in_md("Fig. 3 caption expands IRF", "intraretinal\nfluid Dice".replace("\n", " "))
in_md("Table 3 caption explains its bold", "Bold marks the endpoint declared")
in_md("Table 4 caption explains its bold", "Bold marks the two differences")

# abstract length
ab = MD.split("## Abstract", 1)[1].split("**Keywords", 1)[0]
n = len(re.sub(r"\*+|\^[\d,\\*ab]+\^|`", "", ab).split())
checks += 1
# JMI's hard limit is 250. SPIE's own precheck (Penelope) tokenizes the
# same abstract 2 words higher than a whitespace split does, so we hold a
# margin rather than sit on the limit and fail someone else's counter.
ok = n <= 245
print(f"  {'ok ' if ok else 'FAIL'}  {'abstract word count (limit 250, margin to 245)':<58} {n}")
if not ok:
    fails.append("abstract word count")

kw = MD.split("**Keywords:**", 1)[1].split("\n", 1)[0]
nk = len([k for k in kw.split(";") if k.strip()])
checks += 1
ok = 3 <= nk <= 6
print(f"  {'ok ' if ok else 'FAIL'}  {'keyword count (3 to 6)':<58} {nk}")
if not ok:
    fails.append("keyword count")

print("\n-- Citations --")
cited = set()
for m in re.findall(r"\^([\d,–\-]+)\^", MD):
    for part in m.split(","):
        part = part.strip()
        if part.isdigit():
            cited.add(int(part))
refs = re.findall(r"^(\d+)\. ", MD.split("## References", 1)[1]
                  .split("\n---", 1)[0], re.M)
listed = {int(r) for r in refs}
eq("every listed reference is cited", sorted(listed - cited), [])
eq("every citation is listed", sorted(cited - listed), [])
eq("reference count", len(listed), 28)

order = []
for m in re.finditer(r"\^([\d,–\-]+)\^", MD.split("## References", 1)[0]):
    for part in m.group(1).split(","):
        part = part.strip()
        if part.isdigit() and int(part) not in order:
            order.append(int(part))
eq("references numbered in order of first citation",
   order, sorted(order))
if order != sorted(order):
    bad = [(i, v) for i, v in enumerate(order) if i and v < order[i - 1]]
    print("        first out of order:", bad[:5])

print("\n-- Cross-references --")
for sec in sorted(set(re.findall(r"Sec\. (\d(?:\.\d)?)", MD))):
    checks += 1
    head = re.search(rf"^#+ {re.escape(sec)} ", MD, re.M)
    ok = head is not None
    print(f"  {'ok ' if ok else 'FAIL'}  section {sec} exists{'':<44}")
    if not ok:
        fails.append(f"Sec. {sec}")
for n_ in sorted(set(int(x) for x in re.findall(r"Fig\. (\d)", MD))):
    checks += 1
    ok = f"**Fig. {n_}**" in MD
    print(f"  {'ok ' if ok else 'FAIL'}  Fig. {n_} has a caption{'':<40}")
    if not ok:
        fails.append(f"Fig. {n_} caption")
for n_ in sorted(set(int(x) for x in re.findall(r"Table (\d)", MD))):
    checks += 1
    ok = f"**Table {n_}**" in MD
    print(f"  {'ok ' if ok else 'FAIL'}  Table {n_} has a caption{'':<38}")
    if not ok:
        fails.append(f"Table {n_} caption")

print("\n-- Figure files --")
for f in re.findall(r"`(figures/[^`]+\.svg)`", MD):
    checks += 1
    ok = (ROOT / f).exists()
    print(f"  {'ok ' if ok else 'FAIL'}  {f} exists")
    if not ok:
        fails.append(f)


print("-- The two experiments really are distinct --")
cv = list(csv.DictReader(open("results/crossval.csv", encoding="utf-8")))
lk = json.loads(Path("results/leakage_2D.json").read_text(encoding="utf-8"))
runs = lk["runs"]
chk("architectural experiment is 90 fits", len(cv) == 90, f"{len(cv)}")
chk("evaluation experiment is 10 fits", len(runs) == 10, f"{len(runs)}")
chk("evaluation experiment is the baseline arm only",
    (lk["config"]["mode"], lk["config"]["encoder"]) == ("2D", "resnet18"),
    f"{lk['config']['mode']}:{lk['config']['encoder']}")
chk("evaluation experiment is one seed", lk["config"]["seed"] == 42,
    f"seed {lk['config']['seed']}")
chk("architectural fits train on 88 slices",
    {int(r["n_items_train"]) for r in cv} == {88})
chk("evaluation fits train on 71 slices",
    {r["n_train_slices"] for r in runs} == {71})
cv42 = {r["val_groups"]: r for r in cv
        if r["seed"] == "42" and r["arm"] == "2D:resnet18"}
shared = sum(abs(r["clean_dice"] - round(float(cv42[r["held_out_volume"]]
                                              ["test_dice_pooled"]), 4)) < 5e-5
             for r in runs)
chk("they do NOT share checkpoints", shared == 0,
    f"{shared}/10 held-out scores coincide")
chk("the paper no longer claims they share checkpoints",
    "the same checkpoints" not in MD)
chk("the paper says the evaluation fits are their own experiment",
    "it is its own experiment" in MD)
chk("the paper gives the 71-against-88 difference",
    "they train on 71 annotated slices where those train on 88" in MD)
# Item 1, mandatory: Methods described ten fits while Results reported
# thirty. These four guards hold the corrected description in place.
in_md("2.4 names the pre-specified seed and the ten outer folds",
      "refitted across ten outer folds at the prespecified seed 42")
in_md("and the post-hoc extension to two further seeds",
      "repeated at seeds 43 and 44 as a post-hoc robustness analysis")
in_md("and the total of 30 evaluation-design fits",
      "30 evaluation-design fits in total")
chk("and the superseded ten-fit description is gone",
    "refitted ten times at seed 42" not in MD
    and "The ten evaluation fits instead compute" not in MD)
in_md("2.4 distinguishes the four analyses",
      "Four analyses must be distinguished")
for which in ("The prespecified seed-42 analysis",
              "The post-hoc extension to seeds 43 and 44",
              "The original seed-42 run",
              "The verification run"):
    in_md(f"  and names it: {which}", which)

print("\n-- Fig. 1 panel (c) draws the experiment it is cited for --")
svg = (ROOT / "figures/fig-nested-cv-journal.svg").read_text(encoding="utf-8")
cells = re.findall(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>(train|inner|test)</text>',
                   svg)
rows: dict[float, list] = {}
for x, y, lab in cells:
    rows.setdefault(round(float(y)), []).append((float(x), lab))
# panel (a) also carries the word "train", as the caption of a role box; the
# grid is the rows that hold one cell per patient
rows = {y: cs for y, cs in rows.items() if len(cs) == 10}
ordered = sorted(runs, key=lambda r: r["held_out_volume"])
patients = sorted(r["held_out_volume"] for r in ordered)
ok = len(rows) == 10
for i, (_, cs) in enumerate(sorted(rows.items())):
    r = ordered[i]
    want = ["test" if p == r["held_out_volume"]
            else "inner" if p == r["inner_val_volume"] else "train"
            for p in patients]
    ok &= [c[1] for c in sorted(cs)] == want
chk("every cell matches results/leakage_2D.json", ok, f"{len(rows)} rows")
chk("the caption says whose folds these are",
    "in each of the ten outer folds" in MD)

print("\n-- The storage figures --")
# .npz only, and not recursively: results/predictions/ holds the 90
# architectural fits and, since 4 November 2026, an h4/ subdirectory with
# the 60 files of the re-run. Summing os.listdir() counted the directory
# entry itself and broke the match.
SUPP = (ROOT / "docs/paper/supplementary.md").read_text(encoding="utf-8")
d = ROOT / "results/predictions"
# results/predictions/ is deliberately NOT in the release: its targets are
# the grader annotations distributed with the Duke dataset, which may not be
# redistributed. The manuscript names this script by path and says it
# re-checks every figure against the released files, so it has to RUN on the
# released files. It used to crash here on a fresh clone -- os.listdir on a
# directory that is not there -- which made that sentence false for anyone
# who tested it. These three checks measure bytes on the author's disk, so
# they are skipped, loudly, when the directory is absent.
if d.is_dir():
    sweep = sum(os.path.getsize(d / f) for f in os.listdir(d)
                if f.endswith(".npz"))
    # Item 18: the exact volumes and run times belong in the supplementary
    # material, not in Recommendation 4. They must still be correct there,
    # and the main paper must no longer carry them.
    h4d = d / "h4"
    h4 = sum(os.path.getsize(h4d / f) for f in os.listdir(h4d)
             if f.endswith(".npz")) if h4d.is_dir() else 0
    chk("the supplement's sweep byte count matches disk",
        f"{sweep:,} bytes" in SUPP, f"{sweep:,} bytes on disk")
    chk("and the re-run's",
        f"{h4:,} bytes" in SUPP, f"{h4:,} bytes on disk")
    abld = d / "ablation_stem"
    abl_bytes = sum(os.path.getsize(abld / f) for f in os.listdir(abld)
                    if f.endswith(".npz")) if abld.is_dir() else 0
    chk("and the stem ablation's", f"{abl_bytes:,} bytes" in SUPP,
        f"{abl_bytes:,} bytes on disk")
else:
    for _lbl in ("the supplement's sweep byte count matches disk",
                 "and the re-run's", "and the stem ablation's"):
        skip(_lbl, "results/predictions/ is not in the release")
    # The figures those bytes describe must still be IN the supplement,
    # which is checkable without the directory, so the claim is not
    # unguarded on a clone -- only its agreement with this disk is.
    chk("the supplement still states all three storage figures",
        len(re.findall(r"[\d,]{7,} bytes", SUPP)) >= 3,
        f'{len(re.findall(r"[\d,]{7,} bytes", SUPP))} figures stated')
# S1 states the sets are counted separately because they are different
# experiments. Any pairwise or three-way total would contradict that, so
# every sum is banned rather than just the one that was printed once.
# Both of these need the byte counts, so both follow the block above.
if d.is_dir():
    chk("the three sets are counted separately, not conflated",
        all(f"{t:,} bytes" not in SUPP for t in
            (sweep + h4, sweep + abl_bytes, h4 + abl_bytes,
             sweep + h4 + abl_bytes)))
    chk("the main paper no longer carries the byte counts",
        f"{sweep:,} bytes" not in MD and f"{h4:,} bytes" not in MD)
else:
    skip("the three sets are counted separately, not conflated",
         "needs the byte counts")
    # Checkable without the directory: the paper must carry no byte count
    # at all, whatever its value.
    chk("the main paper carries no byte count at all",
        not re.search(r"[\d,]{7,} bytes", MD),
        "none in the manuscript")
in_md("and points at where they went",
      "Exact volumes and run times are in Supplementary Sec. S1")
chk("the supplement names the paper it belongs to",
    "Patient Independence, Metric Aggregation, and Architecture Effects"
    in SUPP)

print("\n-- Nothing claims one experiment any more --")
for phrase in ("same experiment", "the same checkpoints",
               "score the same selected weights"):
    chk(f"absent: {phrase!r}", phrase not in MD)

# The supervisor's review of 4 November 2026 found that the design cannot
# attribute the +0.1369 to aggregation, because patient composition, patient
# count, slice count and lesion burden differ between the two evaluation
# sets as well. These fail if the causal phrasing comes back.
print("\n-- No causal claim about aggregation, and no overclaimed terms --")
for phrase in ("pooling lifts", "is what pooling does",
               "favors the slice-level side", "the pooling asymmetry",
               "aggregation rule alone", "Reporting the decomposition",
               "reference standard", "nearly nine times",
               "roughly nine times", "near-duplicates",
               "Both are often unstated", "Neither choice is commonly",
               "the expected outcome", "both splitting protocols",
               "reversed the contrast", "reverses the contrast",
               "aggregation inverted it"):
    chk(f"absent: {phrase!r}", phrase not in MD)

# Table 3's ten fold differences share training data, so the interval over
# them is descriptive. Sec. 2.6 has to keep saying so.
print("\n-- Table 3's interval is disclosed as dependent --")
for phrase in ("as if they were independent",
               "They are not independent",
               "descriptive cross-validation interval",
               "its excluding zero is not confirmatory",
               "reuse substantially overlapping development cohorts",
               "eight patients for gradient training"):
    in_md(f"2.6 says {phrase[:38]!r}", phrase)

# The referee of 4 November asked for intervals on the three aggregation
# differences, so Table 4 and Fig. 4 now carry them. The pooled row has to
# be the interval H4 already reports: the stored Dice values are rounded to
# four decimals, so subtracting them rounds twice and shifts the upper bound
# by a digit, which would print two values for one quantity.
MINUS = chr(0x2212)


def span(lo, hi):
    return (f"{lo:+.4f}".replace("-", MINUS) + " to "
            + f"{hi:+.4f}".replace("-", MINUS))


AGGS = (("pooled_volumetric", "pooled volumetric"),
        ("slice_mean", "equal weight per slice"),
        ("batch_mean", "batch mean"))

print()
print("-- Table 4's three intervals --")
for key, label in AGGS:
    c = A[key]["mean_optimism_ci"]
    in_md(f"Table 4 prints {label}'s interval",
          span(c["ci_lower"], c["ci_upper"]))
    chk(f"{label}: ten fold-level units, declared dependent",
        c["n_units"] == 10 and c["units_are_dependent"] is True)

h4 = load("results/leakage_2D_analysis.json")["mean_optimism"]
pc = A["pooled_volumetric"]["mean_optimism_ci"]
eq("the pooled interval is H4's own, lower", pc["ci_lower"],
   round(h4["ci_lower"], 4))
eq("the pooled interval is H4's own, upper", pc["ci_upper"],
   round(h4["ci_upper"], 4))
chk("only the declared endpoint's interval excludes zero",
    [A[k]["mean_optimism_ci"]["excludes_zero"] for k, _ in AGGS]
    == [True, False, False])
# Item 10: "an interval that is too narrow and still contains zero would
# contain zero if it were drawn correctly" is false - a corrected
# interval can shift as well as widen - and "that cuts one way only" is
# indefensible. Both must stay out, and the replacement must stay in.
chk("3.3 does not argue that a narrow interval cuts one way",
    "That cuts one way only" not in MD
    and "would contain zero if it were drawn correctly" not in MD
    and "the safe readings" not in MD)
in_md("3.3 says neither interval is evidence of a nonzero contrast",
      "neither provides evidence of a nonzero contrast")
in_md("and that a correct procedure can shift as well as widen",
      "can shift an interval as well as widen it")
in_md("3.3 says the exclusion is not confirmatory",
      "exclusion of zero is therefore not confirmatory")
# Item 11: leave-one-fold-out does not "assume nothing".
chk("the fold-deletion check is not said to assume nothing",
    "which assumes nothing" not in MD)
in_md("it is named as an influence analysis",
      "leave-one-fold-out influence analysis")
in_md("and says what it does not correct",
      "does not correct the dependence between folds")
# The 93% figure demonstrates instability and he asked that it be kept.
in_md("the single-patient influence figure is retained",
      "one patient carries 93% of its magnitude")

# Dropping a fold assumes no independence, so it is the check the dependent
# intervals cannot be.
print()
print("-- And the deletion check, which assumes nothing --")
for key, label in AGGS:
    j = A[key]["jackknife"]
    in_md(f"3.3 prints {label}'s range under deletion",
          span(j["min"], j["max"]))
    chk(f"{label}: the sign survives every single deletion",
        j["sign_survives_every_single_deletion"])
sm = A["slice_mean"]["jackknife"]
eq("the sign change rests most on Subject_07",
   sm["most_influential_fold"], "Subject_07")
eq("which carries 93% of its magnitude",
   round(sm["share_of_the_difference_it_carries"] * 100), 93)
in_md("3.3 says so", "one patient carries 93% of its magnitude")

# The hierarchical interval Table 2 gained on 4 November. It resamples
# patients and then slices within them, so it addresses the within-patient
# level the flat bootstrap ignores. It does not address the overlap between
# folds, and Sec. 2.6 has to keep saying so.
print()
print("-- Table 2's hierarchical column --")
hier = load("results/analysis_hierarchical.json")["comparisons"]
for key, row in (("2D:resnet50 minus 2D:resnet18", "C - A"),
                 ("2D:resnet18 minus 2.5D:resnet18", "A - B"),
                 ("2D:resnet50 minus 2.5D:resnet18", "C - B")):
    h = hier[key]
    in_md(f"Table 2 prints {row}'s hierarchical interval",
          span(h["ci_lower"], h["ci_upper"]))
    eq(f"{row}: it agrees with analysis_arms.py's point estimate",
       round(h["point"], 4),
       round(C[key]["mean_difference"]["point"], 4))
    chk(f"{row}: still contains zero", not h["excludes_zero"])
ratios = [hier[k]["width_ratio"] for k in hier]
eq("the narrowest widening is 6%", round(min(ratios) * 100) - 100, 6)
eq("the widest widening is 10%", round(max(ratios) * 100) - 100, 10)
in_md("2.6 reports that range", "widens the three intervals by 6% to 10%")
in_md("2.6 says which level it does not fix",
      "The overlap between folds remains")
# 2.6 used to have to say Table 3 could NOT have a hierarchical interval,
# which was true until the ten fits were re-run on 4 November 2026. It now
# has to say the analysis was done and point at where it is reported.
chk("2.6 no longer says Table 3 cannot have one",
    "The ten evaluation fits retained no per-slice output" not in MD
    and "The same analysis is not available for Table 3" not in MD)
in_md("2.6 says the fits were run again for it",
      "required those fits to be run again")
in_md("and that the re-run was 30 fits",
      "extended the experiment to seeds 43 and 44 in the same run, for "
      "30 fits")
in_md("and where the procedure is defined",
      "Sec. 2.6.1 defines the procedure and Sec. 3.4 reports the result")
in_md("and that it disagrees with the architectural case",
      "It does not agree with the architectural case")

# The referee asked for the loss's clamp bounds, its Dice smoothing
# constant, whether it sees logits or probabilities, and how empty slices
# are handled. The paper now states all four, and they are checked against
# training/losses.py as text rather than by importing it, which would pull
# in torch for four numbers.
print()
print("-- The loss, as the paper states it, against training/losses.py --")
LOSS = (ROOT / "training/losses.py").read_text(encoding="utf-8")


def default(name, where=""):
    m = re.search(rf"{where}.*?{name}: float = ([\d.]+)", LOSS, re.S)
    return float(m.group(1)) if m else None


eq("Dice smoothing constant", default("smooth", "MulticlassDiceCELoss"), 1.0)
eq("cross-entropy weight", default("ce_weight"), 0.5)
eq("Dice weight", default("dice_weight", "MulticlassDiceCELoss"), 0.5)
eq("presence threshold", default("presence_threshold"), 0.5)
eq("class-weight power", default("power"), 0.5)
eq("class-weight cap", default("cap"), 50.0)
chk("weights sample at most 200 items", "max_items: int = 200" in LOSS)
chk("the Dice term is fed softmax, not logits",
    "self._soft_dice(torch.softmax(logits, dim=1), targets)" in LOSS)
chk("the cross-entropy is fed logits",
    "F.cross_entropy(logits, targets" in LOSS)
chk("smoothing is added to numerator and denominator",
    "(2 * intersection + self.smooth) / (denom + self.smooth)" in LOSS)
in_md("the paper gives the clamp", "clamped to the range 1/50 to 50")
in_md("the paper gives the smoothing",
      "smoothing constant of 1.0 added to both the numerator and the denominator")
in_md("the paper says probabilities, not labels",
      "computed on softmax probabilities rather than on thresholded labels")
in_md("the paper says how an empty slice is treated",
      "is not scored a spurious 1.0")
in_md("and that a hallucinated class is still penalized",
      "a hallucinated compartment is still penalized")

# Section 9 of the referee report asked Fig. 1 to state four things. The
# first was already in the caption; these are the other three.
print()
print("-- Fig. 1's caption answers the four points of review section 9 --")
in_md("17 slices come from the eight training patients",
      "withheld from the eight training patients' slices")
in_md("about two annotated B-scans per training patient",
      "about two annotated B-scans from each of them")
chk("and 17 over 8 patients really is about two", round(17 / 8) == 2, "2.125")
# Item 13: the caption was almost a Methods subsection. It keeps the
# counts; the confound and the window-boundary argument are in Sec. 2.4,
# which is where these two guards now look.
# Review of 27 Nov, item 15: the caption was over length, so these two
# statements moved into Sec. 2.4. They are still required; only their
# address changed, and the caption must now point at it.
in_md("2.4 says the two sets differ in more than independence",
      "differ in patient count and in slice count as well as in patient "
      "independence")
in_md("and the caption points at Sec. 2.4",
      "Sec. 2.4 gives the design and the confounds between the two "
      "evaluation sets")
chk("the caption no longer argues the Methods case",
    "a 2.5D run would have to clamp" not in MD
    and "why Sec. 3.2's figure cannot be read as leakage alone" not in MD)
in_md("2.4 still says no input window crosses the boundary",
      "No input window crosses the training–evaluation boundary")
chk("which the run record confirms",
    load("results/leakage_2D.json")["config"]["mode"] == "2D")

print()
print("-- the title and the biographies, as the supervisor set them --")
# The title is his wording of 4 November 2026 and is not the author's to
# reword. Pinned here so a later editing pass cannot drift it.
# His review of 4 November 2026 chose a title with "Can Outweigh" in it.
# His review of 15 November withdrew it: the paper never tested whether
# one effect outweighs another, so the claim rests on a comparison of
# point estimates. This is the safer title he recommended in its place.
TITLE = ("Patient Independence, Metric Aggregation, and Architecture "
         "Effects in Retinal OCT Fluid Segmentation")
in_md("the title is the one he chose", "# " + TITLE)
chk("and it is the first line, not a heading further down",
    MD.lstrip().startswith("# " + TITLE))
chk("the superseded declarative title is gone",
    "move reported segmentation accuracy further than the tested" not in MD)
chk('and the withdrawn Can-Outweigh title with it',
    "Can Outweigh" not in MD)
# Both biographies present and inside the journal's 75-word limit.
bios = MD.split("## Biographies", 1)[-1].split("---", 1)[0]
paras = [b.strip() for b in bios.split("\n\n") if b.strip()]
chk("both biographies are written", len(paras) == 2, f"{len(paras)} found")
for who, para in zip(("first author", "corresponding author"), paras):
    n = len(para.split())
    chk(f"the {who} biography is within 75 words", n <= 75, f"{n} words")
chk("no biography placeholder survives",
    "professional biography," not in MD and "75 words maximum" not in MD)
# One spelling of his name: the one on the institutional record.
chk("his name carries no middle name anywhere", "Ali Ahmad" not in MD)
chk("and the superseded spelling is gone", "Almoussawi" not in MD)
in_md("the author line names him as he signs", "**Ali El Moussaoui**")

# -- The H4 reclassification of 5 November: direction, not magnitude --
FLATP = " ".join(MD.split())
NEGATED = ("nor", "not", "never", "no", "neither")
claims = []
for _m in re.finditer(r"(H4 is supported|supports H4)", FLATP):
    _lead = FLATP[max(0, _m.start() - 24):_m.start()]
    if not any(w in _lead.lower().split() for w in NEGATED):
        claims.append(FLATP[max(0, _m.start() - 24):_m.end()])
chk("no claim that H4 is supported", not claims, " || ".join(claims))
# No sentence may present the figure as a settled rate of inflation.
bad = [s for s in re.split(r"(?<=[.;]) +", MD.replace(chr(10), " "))
       if "0.1098" in s and re.search(r"inflat", s)]
unqualified = [s for s in bad if not re.search(
    r"pre-specified|declared in advance|inconclusive|neither a measurement|"
    r"not an established|should not be read", s)]
chk("and none that slice-level evaluation inflates Dice by 0.1098",
    not unqualified, " || ".join(s[:90] for s in unqualified))
# The section heading must not assert the magnitude either.
chk("the 3.2 heading states the direction, not the magnitude",
    "### 3.2 The same weights score higher on held-out slices from "
    "training patients than on an unseen patient" in MD
    and "score 0.11 Dice apart" not in MD)
# The two places that previously gave a bare magnitude now qualify it.
# Sec. 3.5 was deleted on his item 13 as a narrative restatement, so the
# Conclusion is now the only place that gives the gap in prose and is the
# only place that has to qualify it by seed.
chk("the Conclusion qualifies the gap by seed",
    "scored higher at every seed tried" in MD)
chk("and Sec. 3.5 is gone rather than reworded",
    "### 3.5" not in MD and "What survives" not in MD)
# Item 9: no section may say one effect outweighs the other.
for phrase in ("outweigh the architecture", "they outweigh",
               "moved reported performance further than the "
               "architectures under test",
               "move a reported Dice further than the architectures",
               "what exceeds the architectural differences"):
    chk(f"no claim that one effect outweighs the other: {phrase!r}",
        phrase not in MD)
in_md("the ordering is stated as point estimates",
      "observed evaluation-design point estimates were larger than the "
      "observed architecture point estimates")
in_md("and the absence of a direct test is stated",
      "no inferential comparison between the two effects was performed")
chk("and says the two-level intervals contain zero",
    "every two-level interval containing zero" in MD)
chk("4.1 rests the claim on ordering and sensitivity, not a magnitude",
    "based on the ordering of the observed point estimates and their "
    "sensitivity to aggregation" in MD
    and "rather than on a statistically significant contrast" in MD)

# -- The built .docx must not announce the style shell's identity --
# Item 19 of the review of 15 November 2026 listed "OCT Segmentation Thesis
# Protocol above the title" as a submission blocker. It was never in the body:
# it is dc:title in docProps, inherited from the thesis-protocol document the
# build uses as a style shell, and Word shows it in its window bar and its
# Properties pane while most PDF readers show it in theirs. The build now
# rewrites both docProps parts from the manuscript's own H1.
print()
print("-- the built manuscript's document properties --")
docx = sorted(ROOT.glob("docs/paper/JMI manuscript - draft *.docx"))
chk("a built manuscript exists to check", bool(docx), f"{len(docx)} found")
if docx:
    z = zipfile.ZipFile(docx[-1])
    core = z.read("docProps/core.xml").decode("utf-8")
    app = z.read("docProps/app.xml").decode("utf-8")
    chk("the shell's title does not travel with the build",
        "OCT Segmentation Thesis Protocol" not in core
        and "OCT Segmentation Thesis Protocol" not in app, docx[-1].name)
    chk("docProps carries the manuscript's own title",
        f"<dc:title>{TITLE}</dc:title>" in core)
    chk("and so does TitlesOfParts", f"<vt:lpstr>{TITLE}</vt:lpstr>" in app)
    chk("the shell's stale counts and dates are gone",
        "2026-09-22" not in core and "<Pages>" not in app
        and "Claude Docs node" not in core)
    # Pinned on purpose, and advanced by hand with each draft: the point of
    # the check is that someone decided this build is draft N, not that the
    # name matches whatever happens to be on disk. Draft 3 was sent on
    # 16 November 2026 and is archived under docs/paper/sent/, which this
    # glob does not reach -- superseded builds are moved there rather than
    # deleted, because two near-identical files in one folder is how the
    # wrong one gets attached to an email.
    chk("the build is named for the draft it is",
        "draft 4" in docx[-1].name, docx[-1].name)
    chk("and no superseded draft is left beside it",
        len(docx) == 1, "; ".join(d.name for d in docx))

# -- The reference list, audited against Crossref and PubMed on 16 Nov 2026 --
# Item 23 of the review of 15 November 2026 asked for the DOIs to be resolved,
# Kim et al. 2026 to be completed, ref 21's proceedings DOI to be checked, and
# refs 8, 9, 24 and 25 to be confirmed against the claims attached to them.
# What that audit established is frozen here, so a later edit to an entry or to
# a claim fails until the source is checked again. Every DOI below returned a
# record (26 from api.crossref.org, ref 21 from api.datacite.org); every page
# range below was confirmed against the PubMed record, not against Crossref,
# because Optica registers only an article's first page.
print()
print("-- the reference list --")
REFS = MD.partition("## References")[2].partition("## Biographies")[0]
entries = {int(m.group(1)): m.group(2)
           for m in re.finditer(r"^(\d+)\. (.+)$", REFS, re.M)}
nums = sorted(entries)
chk("the reference list is numbered 1..n with no gap or repeat",
    nums == list(range(1, len(nums) + 1)), f"{len(nums)} entries: {nums}")

first: list[int] = []
for m in re.finditer(r"\^([\d,]+)\^", MD.partition("## References")[0]):
    for part in m.group(1).split(","):
        if int(part) not in first:
            first.append(int(part))
chk("every reference is cited in the body",
    not (set(nums) - set(first)), f"uncited: {sorted(set(nums) - set(first))}")
chk("and nothing is cited that has no entry",
    not (set(first) - set(nums)), f"no entry: {sorted(set(first) - set(nums))}")
chk("references are numbered in order of first citation",
    first == list(range(1, len(first) + 1)),
    f"first-appearance order: {first}")

RESOLVED = {
    "10.2307/1932409", "10.1126/science.1957169", "10.1088/0034-4885/66/2/204",
    "10.1364/BOE.9.001545", "10.1109/TMI.2022.3228285",
    "10.1109/TMI.2019.2901398", "10.1364/BOE.6.001172",
    "10.1109/TIP.2022.3148814", "10.1016/j.compbiomed.2023.107214",
    "10.1016/j.patter.2023.100804", "10.1186/s12880-015-0068-x",
    "10.1609/aaai.v32i1.11503", "10.1016/j.ophtha.2015.03.024",
    "10.1016/j.ophtha.2021.04.027", "10.1177/24741264231164846",
    "10.1117/1.429925", "10.1007/978-3-319-24574-4_28", "10.1109/CVPR.2016.90",
    "10.1038/s41592-020-01008-z", "10.1007/978-3-031-25066-8_9",
    "10.1038/s41586-020-2649-2",
    "10.1038/s41592-019-0686-2", "10.1364/BOE.599609", "10.1002/mp.15618",
    "10.1016/j.cell.2018.02.010", "10.1038/s41591-018-0107-6",
}
listed = set(re.findall(r"doi: ([^\]]+)", REFS))
chk("every DOI in the list is one the audit resolved",
    listed == RESOLVED,
    f"unresolved: {sorted(listed - RESOLVED)}; dropped: {sorted(RESOLVED - listed)}")

# Bibliographic details the audit had to look up, rather than take on trust.
chk("Kim et al. 2026 carries its completed details",            # his item 23
    "**17**(7), 3576\u20133591 (2026)" in entries[24], entries[24][-80:])
# Review of 27 Nov, item 16: an arXiv DOI stood in for a proceedings paper
# that has none. Verified on papers.nips.cc, 6 December 2026: the NeurIPS
# 2019 record shows no DOI and no page range. The entry therefore cites the
# proceedings page and carries no DOI at all, rather than the preprint's.
chk("ref 21 cites the proceedings and claims no DOI",            # his item 16
    "papers.nips.cc" in entries[21]
    and "doi" not in entries[21].lower(), entries[21][-70:])
chk("the ECCV workshop volume carries its publication year",
    "205\u2013218 (2023)" in entries[20], entries[20][-60:])
for n, pages in ((4, "1545\u20131569"), (7, "1172\u20131194"),
                 (8, "1870\u20131881"), (9, "**163**, 107214 (2023)"),
                 (25, "3705\u20133716"), (11, "29 (2015)"),
                 (17, "234\u2013241"), (18, "770\u2013778")):
    chk(f"ref {n} keeps the pages the PubMed record gives",
        pages in entries[n], entries[n][-70:])
chk("the Duke dataset URL is the one that resolves",
    "Chiu_BOE_2014_dataset.htm" in entries[28], entries[28])

# Claims the audit checked against the cited abstract or full text.
chk("the slice-similarity claim is still ref 8's",              # his item 23
    "learns representations from the similarity of adjacent slices within a "
    "volume,^8^" in MD)
chk("the slice-synthesis claim is still ref 9's",               # his item 23
    "synthesizes intermediate slices from it.^9^" in MD)
chk("the 2.5D motivation is attributed to ref 24 alone",        # his item 23
    "computationally expensive.^24^" in MD
    and "computationally expensive.^24,25^" not in MD,
    "Jiang et al. argue from unused neighborhood information, not from "
    "slice-to-slice inconsistency or 3D cost, and reconstruct angiograms "
    "rather than segment")
chk("and ref 25 is cited for what it actually did",
    "angiography reconstruction" in MD and "neighborhood information" in MD)
chk("ref 24's Duke claim keeps the word that makes it true",
    "validated its cross-slice module partly on the same public Duke cohort"
    in MD, "Kim et al. used a clinical set and the Duke DME set")
chk("and the metric it reported is named correctly",
    "reported boundary distance" in MD)
chk("the leakage count is the published figure, not the preprint's",
    "affecting 294 papers" in MD and "329" not in MD,
    "Patterns says 294; arXiv 2207.07048 says 329")
chk("the documentation figure keeps its per-factor qualifier",
    "in each of the three groups into which the authors sorted them" in MD,
    "Gundersen and Kjensmo report 20-30% for each of three factors")
chk("the doubled 'therefore' is gone from Sec. 1",
    "therefore may therefore" not in MD)

# -- The stem-initialisation ablation (Sec. 3.1, Sec. 4.3) ----------------
# Every figure below is read out of results/analysis_stem_ablation.json, which
# scripts/analysis_stem_ablation.py writes from the two CSVs. The manuscript's
# prose is checked against that file, never against itself.
print("\n-- Stem ablation (results/analysis_stem_ablation.json) --")
st = load("results/analysis_stem_ablation.json")

eq("the ablation pairs ten folds", st["n_folds"], 10)
eq("at the arm the confound belongs to", st["arm"], "2.5D:resnet18")
eq("and at the prespecified seed", st["seed"], 42)
# The undivided comparator must be the reported sweep's own Arm B seed-42
# mean, or the ablation is not paired against what the paper printed.
eq("the comparator is the reported Arm B seed-42 mean",
   round(st["mean_undivided"], 4), 0.6044)
eq("mean pooled Dice with the divided stem",
   round(st["mean_divided"], 4), 0.5692)
eq("the paired mean difference",
   round(st["paired_mean_difference"], 4), -0.0352)
eq("its lower bound", round(st["ci_lower"], 4), -0.0842)
eq("its upper bound", round(st["ci_upper"], 4), 0.0168)
eq("the share of resamples below zero",
   round(st["share_of_resamples_below_zero"] * 100, 1), 91.5)
eq("the folds the divided stem led in", st["divided_higher_in_folds"], 2)

in_md("3.1 gives the divided-stem mean", "0.5692 with the divided stem")
in_md("and the comparator beside it", "0.6044 with the tiled stem as reported")
in_md("and the paired difference with its interval",
      "−0.0352 Dice (95% CI −0.0842 to +0.0168; 91.5% of resamples "
      "below zero)")
in_md("and the folds the divided stem led in",
      "the divided stem ahead in 2 of the 10 folds")

# The interval contains zero. The paper must call that unresolved, and must
# not call it equivalence -- the distinction the whole paper rests on.
chk("the interval does in fact contain zero",
    st["ci_lower"] < 0 < st["ci_upper"],
    f'[{st["ci_lower"]:+.4f}, {st["ci_upper"]:+.4f}]')
in_md("and 3.1 reports it as unresolved, not as equivalence",
      "do not resolve the effect of the stem adaptation")
# "perform alike" is legitimate in Sec. 2.6, where it is what the paper
# refuses to conclude. It is forbidden anywhere else, so the phrase is pinned
# to that one denial by count rather than banned outright.
DENIAL = "never as evidence that two configurations perform alike"
chk("'perform alike' appears only in the denial that licenses it",
    MD.count("perform alike") == 1 and DENIAL in MD
    and "performs the same" not in MD
    and "perform the same" not in MD,
    f'{MD.count("perform alike")} occurrence(s)')

# The point estimate is larger than every architectural contrast. That is the
# reason the ablation is in the paper at all, so the claim is checked against
# the arms file rather than taken on trust.
biggest = max(abs(r[2]) for r in ROWS)
chk("the stem estimate is larger in magnitude than every Table 2 contrast",
    abs(st["paired_mean_difference"]) > biggest,
    f'{abs(st["paired_mean_difference"]):.4f} > {biggest:.4f}')
in_md("and 3.1 says so, scoped to the one seed it was measured at",
      "larger in magnitude than any of the three architectural contrasts in "
      "Table 2, though measured at one seed where those are averaged over "
      "three")

# Measuring the confound must not be allowed to read as removing it.
in_md("3.1 keeps the reported contrast as run",
      "It is not thereby removed from Table 2: the reported Arm A-minus-Arm B "
      "contrast was run with the tiled stem and stands as such.")
in_md("and 4.3 carries the same limitation",
      "**The stem adaptation is sized, not removed.**")
chk("Table 1 still names both variables in Arm B's row",
    "input dimensionality and resulting stem adaptation" in MD)

# The fold-3 deletion is post hoc and strengthens the result, so the paper is
# required to label it as post hoc and to keep the ten-fold figure as the one
# it reports.
PER = st["per_fold"]
chk("fold 3 is the only zero-Dice fold in the comparator",
    [f for f, v in PER.items() if v["undivided"] == 0.0] == ["3"],
    str([f for f, v in PER.items() if v["undivided"] == 0.0]))
chk("and the divided stem did not collapse there",
    PER["3"]["divided"] > 0.0, f'{PER["3"]["divided"]:.4f}')
eq("the divided stem's score on that fold",
   round(PER["3"]["divided"], 4), 0.1302)
# Recomputed here, not copied: the nine-fold mean the paper quotes.
nine = sum(v["difference"] for f, v in PER.items() if f != "3") / 9
eq("the nine-fold mean the paper quotes", round(nine, 4), -0.0536)
# The deletion interval used to be a string in this file and nowhere else:
# nothing computed it, so nothing could notice it going stale, which is how
# the thesis-overlap figure survived two rewrites. analysis_stem_ablation.py
# now writes the whole single-fold-deletion analysis, and the sentence is
# rebuilt from what it wrote.
SFD = st["single_fold_deletion"]
_f3 = SFD["per_deleted_fold"]["3"]
in_md("3.1 quotes that deletion with its interval",
      f'deleting it moves the paired difference to {_f3["mean"]:+.4f} with '
      f'an interval that excludes zero ({_f3["ci_lower"]:+.4f} to '
      f'{_f3["ci_upper"]:+.4f})'.replace("-", "−").replace("+", ""))
chk("and that interval really does exclude zero",
    _f3["excludes_zero"],
    f'[{_f3["ci_lower"]:+.4f}, {_f3["ci_upper"]:+.4f}]')
# The range over all ten deletions, and the direction claim that rests on it.
# The manuscript sets minus as U+2212, so the expected string is built with
# it rather than with a hyphen.
def _minus(x: float) -> str:
    return f"{x:.4f}".replace("-", "−")


chk("3.1 quotes the single-fold deletion range",
    f'({_minus(SFD["mean_range_low"])} to '
    f'{_minus(SFD["mean_range_high"])})' in FLATP,
    f'({_minus(SFD["mean_range_low"])} to '
    f'{_minus(SFD["mean_range_high"])})')
chk("the sign really is negative under every deletion",
    SFD["negative_under_every_deletion"],
    f'{SFD["mean_range_low"]:+.4f} to {SFD["mean_range_high"]:+.4f}')
chk("and the paper claims no more than that, scoped to the sign",
    "its sign is negative under every single-fold deletion" in FLATP)
in_md("and labels the deletion as not prespecified",
      "that deletion was not prespecified")
in_md("and keeps the ten-fold figure as the reported one",
      "The ten-fold result is the result")

# A zero-Dice fit in the sweep is a fact about the sweep, so it is counted
# from the CSV rather than asserted from the ablation's own file.
sweep = list(csv.DictReader(
    (ROOT / "results/crossval.csv").open(encoding="utf-8")))
zeros = [(r["arm"], r["seed"], r["fold"]) for r in sweep
         if float(r["test_dice_pooled"]) == 0.0]
eq("exactly one of the 90 fits scored zero", len(zeros), 1)
eq("and it is the fold 3 fit of this arm and seed",
   zeros[0], ("2.5D:resnet18", "42", "3"))
in_md("3.1 says it is the only such fit among the 90",
      "the only fit among all 90 in the protocol sweep whose pooled Dice was "
      "exactly zero")

# The two initialisations must never be pooled into one column.
abl = list(csv.DictReader(
    (ROOT / "results/ablation_stem.csv").open(encoding="utf-8")))
chk("every ablation row is marked as the divided stem",
    len(abl) == 10 and all(r["divide_stem"] == "True" for r in abl),
    f"{len(abl)} rows")
# The frozen sweep predates the flag, so crossval.csv has no divide_stem
# column at all -- which makes a r.get("divide_stem", "") test on its rows
# unfailable. The breakable property is that the column stays absent: any
# divided fit appended to this file would bring it along.
sweep_cols = list(sweep[0].keys()) if sweep else []
chk("the frozen sweep file has not gained a divided-stem column",
    "divide_stem" not in sweep_cols,
    f"{len(sweep)} rows, {len(sweep_cols)} columns")
CVCLI = (ROOT / "scripts/crossval_cli.py").read_text(encoding="utf-8")
chk("and the CLI still refuses to append divided fits to it",
    "--divide-stem refuses to write to results/crossval.csv" in CVCLI)


# -- Review item 4 reached the release, not only the manuscript -----------
# "Apply this correction wherever the manuscript refers to nine shared
# training patients." It was applied to the manuscript and nowhere else for
# one draft: four analysis scripts still said a fit trains on nine of the
# same ten patients, and their note strings are written verbatim into five
# result files that Code & Data says are in the release. A released artefact
# contradicting the paper that cites it is the failure these guard.
print("\n-- The eight/one correction reached the code and the results --")
WRONG = ("nine of the same ten", "trains on nine", "train on nine",
         "nine of the ten patients")
offenders = []
for _p in sorted((ROOT / "scripts").glob("*.py")):
    # This file is skipped because WRONG above holds those very strings:
    # a scanner that matches its own banned-word list reports itself.
    if _p.name == "verify_paper.py":
        continue
    _t = _p.read_text(encoding="utf-8")
    offenders += [f"{_p.name}: {w!r}" for w in WRONG if w in _t]
chk("no analysis script says a fit trains on nine patients",
    not offenders, f"{len(offenders)} offender(s): {offenders[:3]}")

# The note the scripts write into the result files must carry his wording,
# and each file is checked separately: regenerating one and not the others
# is exactly how four of five came to disagree.
import json as _json
NOTES = {
    "analysis_h4_hierarchical.json": ["does_not_address"],
    "analysis_h4_hierarchical_s43.json": ["does_not_address"],
    "analysis_h4_hierarchical_s44.json": ["does_not_address"],
    "analysis_hierarchical.json": ["does_not_address"],
}
for _name, _keys in NOTES.items():
    _d = load(f"results/{_name}")
    for _k in _keys:
        _v = str(_d.get(_k, ""))
        chk(f"{_name} states the eight/one design",
            "reuse substantially overlapping development cohorts" in _v
            and not any(w in _v for w in WRONG),
            "ok" if "overlapping development cohorts" in _v else _v[:60])

_agg = load("results/leakage_aggregation_sensitivity.json")
_readings = [v["mean_optimism_ci"]["reading"]
             for v in _agg["aggregations"].values()]
chk("all three aggregation readings state the eight/one design",
    len(_readings) == 3
    and all("reuse substantially overlapping development cohorts" in r
            for r in _readings)
    and not any(w in r for r in _readings for w in WRONG),
    f"{len(_readings)} readings")

# The frozen thesis keeps its wording: it is examined and signed off, and
# this check exists so nobody "fixes" it later.
chk("the examined thesis export is left alone",
    "nine of the same ten" in
    (ROOT / "docs/thesis/full_export.md").read_text(encoding="utf-8"),
    "unchanged, as it must be")


# -- The determination names the right signatory, in both source and build --
# The Faculty route closed on 16 November 2026: no faculty determination was
# issued and Lebanese University has no committee with jurisdiction, so the
# supervisor issues it. Both drafts went on naming the Faculty Director for
# three weeks, and the built .docx beside them did too -- which is the copy
# that gets attached to an email. These guard the source and the build
# together, because fixing one and not the other is what happened.
print("\n-- The determination is addressed to the right signatory --")
def _flat(s: str) -> str:
    """Collapse hard wrapping. These files are wrapped prose, so a needle
    with a space in it can straddle a line break and miss."""
    return re.sub(r"\s+", " ", s)


DET = _flat((ROOT / "docs/paper/determination.md").read_text(encoding="utf-8"))
REQ = _flat((ROOT / "docs/paper/ethics_determination.md")
            .read_text(encoding="utf-8"))

for _name, _txt in (("determination.md", DET), ("ethics_determination.md",
                                                REQ)):
    # Only the live addressee is pinned. The request must still record that
    # it was first sent to the Faculty Director and that nothing issued:
    # that history is the reason the supervisor is being asked at all.
    chk(f"{_name} is not addressed to the closed Faculty route",
        "Said Hussein" not in _txt,
        "clean" if "Said Hussein" not in _txt else "names the Director")
    chk(f"{_name} names Dr. Ali El Moussaoui as the issuing authority",
        "Dr. Ali El Moussaoui" in _txt)
    # He is the second author. A determination that hides that is worth less
    # than one that states it, and an editor reads the author list anyway.
    chk(f"{_name} discloses that the signatory is a co-author",
        "second author" in _txt and "not independent of the study" in _txt)
    # Until 28 December this asserted that his position was STILL an unfilled
    # field in both places, so that nobody could guess it on his behalf: his
    # review said not to paraphrase or infer the determination. He signed on
    # 8 December and the field now has an answer, so the check is inverted
    # rather than dropped. The reason for counting both copies is unchanged
    # -- a position filled in one place and left blank in the other is the
    # likeliest way this goes wrong -- so both must now carry it. The string
    # is his own, from the signature block of the signed PDF.
    _role = "Associate Professor - MIS department"
    _want = 2
    _have = _txt.count(_role)
    chk(f"{_name} states the position he signed under, in every place",
        _have == _want, f"{_have} of {_want}")
    chk(f"{_name} has no unfilled position field left",
        "[role and office under which this determination is" not in _txt)

chk("the request still records that the Faculty route was tried first",
    "addressed to the Director of the Faculty" in REQ
    and "No faculty determination was issued" in REQ)
chk("determination.md carries the title now on the manuscript",
    "Patient Independence, Metric Aggregation, and Architecture Effects"
    in DET and "Evaluation independence and aggregation choices" not in DET)
# Two signature lines: the applicant in Part 3, the signatory in Part 7.
# Three would mean the supervisor is signing as an applicant as well, which
# is what the draft did before and is the thing being removed.
chk("and the applicant signs it alone, the signatory not being an applicant",
    DET.count("Signature: ______") == 2, f'{DET.count("Signature: ______")}')

# The built copies are what get sent, so they are checked, not assumed.
for _f in ("Determination - for signature.docx",
           "Determination request - for signature.docx"):
    _p = ROOT / "docs/paper" / _f
    if not _p.is_file():
        chk(f"{_f} exists", False, "missing")
        continue
    with zipfile.ZipFile(_p) as _z:
        _d = re.sub(r"<[^>]+>", "",
                    _z.read("word/document.xml").decode("utf-8"))
    chk(f"{_f} is built from the current source",
        "Dr. Ali El Moussaoui" in _d and "Said Hussein" not in _d
        and "second author" in _d,
        "current" if "Said Hussein" not in _d else "STALE: names the Director")

# The determination was signed on 8 December 2026 under reference ULR-P126
# and the placeholder was filled on 28 December. These checks were written
# the other way round: while the field was open they asserted that its
# INSTRUCTION text still demanded the independence disclosure, so that
# filling it in could not quietly drop the point. Filling it in removed the
# instruction, and they had to be inverted rather than deleted -- deleting
# them is exactly the quiet drop they existed to prevent. They now assert
# the prose itself, and bind each transcribed value to the signed document.
print("\n-- The signed determination, as transcribed into the paper --")
_eth = _flat(MD).split("## Use of Human Participants", 1)[1].split("## CRediT", 1)[0]
chk("the determination placeholder is filled, not still open",
    "TO BE COMPLETED" not in _eth and "[Name and position" not in _eth)
# The four values, exactly as the signed PDF carries them.
for _label, _v in (("the signatory is named", "Dr. Ali El Moussaoui"),
                   ("with his position", "Associate Professor in the MIS Department"),
                   ("the reference is quoted", "reference ULR-P126"),
                   ("and the date of signature", "dated 8 December 2026")):
    chk(_label, _v in _eth, _v)
# His operative wording, quoted rather than paraphrased. Both halves of the
# finding are in quotation marks in the paper because they are his sentences.
chk("his operative determination is quoted verbatim",
    '"does not constitute research involving human participants for the '
    'purposes of institutional review"' in _eth)
chk("and so is the consequence he drew from it",
    '"institutional review board approval is accordingly not required for '
    'this study"' in _eth)
# Not applicable, NOT waived: his Part 4 says the requirement does not arise
# because there are no participants, which is not a body waiving a
# requirement that did arise. The distinction is the honest one and JMI asks
# the question separately, so it is pinned in both directions.
chk("informed consent is recorded as not applicable",
    "informed consent for this secondary analysis was not applicable" in _eth)
chk("and is not misdescribed as a waiver",
    "was waived" not in _eth and "waiver" not in _eth)
# The three things the passage must say about who issued it. These are the
# substance the open-field instruction used to demand.
chk("the paper says it was an individual and not a committee",
    "named individual holding a Lebanese University position and not by a "
    "committee" in _eth)
chk("that the individual is an author and not independent",
    "second author of this manuscript and is therefore not independent" in _eth)
chk("that no University body has jurisdiction",
    "no research ethics committee or institutional review board with "
    "jurisdiction over this work" in _eth)
chk("and that no faculty determination was issued",
    "no faculty determination was issued" in _eth)
chk("it is not represented as an institutional review board approval",
    "not an institutional review board approval and is not represented as "
    "one" in _eth)
# The determination's own scope wording bars this, so the paper must not
# claim the determination endorses the findings.
chk("and is not represented as an endorsement of the findings",
    not re.search(r"determination[^.]{0,80}(endors|approv\w* the (findings|"
                  r"methods|study))", _eth, re.I))


# -- The submission checklist tracks the current draft, not an old one -----
# It is an internal tracker, not submitted, so only the two facts that go
# stale and then get copied out of it are pinned: the title and the build it
# names as the bundle. It carried a withdrawn title and named draft 2 for
# three weeks.
print("\n-- The submission checklist is current --")
CHK = (ROOT / "docs/paper/submission_checklist.md").read_text(encoding="utf-8")
# The withdrawn title is banned as the LIVE one, not as a quotation. The
# tracker is also the log of what was withdrawn and why, and a check that
# forbade the words outright made it impossible to record that the cover
# letter had been carrying them -- which is the entry that matters most.
# So: no Title row may name it, and wherever it appears it must be marked.
_wt = "Evaluation independence and aggregation choices"
chk("no Title row in the checklist names the withdrawn title",
    not re.search(r"\|\s*\*{0,2}Title\*{0,2}\s*\|[^|\n]*" + re.escape(_wt),
                  CHK),
    "clean")
_wt_hits = [m.start() for m in re.finditer(re.escape(_wt), CHK)]
chk("and every mention of it is marked as withdrawn or superseded",
    all(re.search(r"withdrawn|superseded|former|old|no longer",
                  CHK[max(0, i - 400):i + 400], re.I) for i in _wt_hits),
    f"{len(_wt_hits)} mention(s)")
# docx[-1] is the one build in docs/paper/; the checklist's bundle table must
# name that file and no earlier one.
_built = docx[-1].name
chk("and names the build that actually exists as the bundle",
    _built in CHK, _built)
_older = [f"JMI manuscript - draft {i}.docx" for i in range(1, 9)
          if f"JMI manuscript - draft {i}.docx" != _built]
_stale = [o for o in _older if o in CHK]
chk("and names no superseded manuscript build as the bundle",
    not _stale, f"{len(_stale)} stale: {_stale[:2]}")


# -- The thesis-overlap figure is computed, not remembered -----------------
# A figure measured by hand and quoted in a tracker goes stale silently: the
# previous one, 8.7% and 33 words, was taken on draft 2 and was still quoted
# after two rewrites. scripts/measure_thesis_overlap.py computes it now, and
# the checklist is checked against what that wrote.
print("\n-- Thesis overlap (results/thesis_overlap.json) --")
ov = load("results/thesis_overlap.json")
eq("the overlap is measured over 8-word sequences", ov["n"], 8)
chk("the measured share is quoted in the checklist",
    f'{ov["shared_percent"]:.1f}%' in CHK, f'{ov["shared_percent"]:.1f}%')
chk("and the longest run with it",
    f'longest verbatim run {ov["longest_run_words"]} words' in CHK,
    f'{ov["longest_run_words"]} words')
chk("the superseded figure is marked superseded, not just deleted",
    "8.7% and 33\nwords, was measured by hand on draft 2" in CHK
    or "8.7% and 33 words, was measured by hand on draft 2" in CHK)
# The cover letter quotes no figure, and the checklist must not say it does.
CL = (ROOT / "docs/paper/cover_letter.md").read_text(encoding="utf-8")
chk("the cover letter still quotes no overlap figure",
    f'{ov["shared_percent"]:.1f}%' not in CL and "8.7%" not in CL,
    "no figure in the letter")
# "not a" alone was trivially true in any English text, so the whole phrase
# is pinned, on a whitespace-collapsed copy because the letter is wrapped.
chk("and the letter discloses that the determination is not independent",
    "not a determination from a body independent of the authors"
    in re.sub(r"\s+", " ", CL)
    and "second author of this manuscript" in re.sub(r"\s+", " ", CL))


# -- The cover letter is held to the same review as the manuscript --------
# It is the first thing the editor reads and it was the least checked file
# in the bundle. Four defects had survived in it, all of a kind the
# manuscript is already guarded against.
print("\n-- Cover letter (docs/paper/cover_letter.md) --")
_cl = _flat(CL)

# Item 2. He approved one title and praised it for no longer saying that one
# effect beats another. The letter's first sentence offered the withdrawn
# comparative one.
chk("the letter offers the title he approved",
    "Patient Independence, Metric Aggregation, and Architecture Effects in "
    "Retinal OCT Fluid Segmentation" in _cl)
chk("and not the withdrawn comparative title",
    "move reported segmentation accuracy further than" not in _cl
    and "outweigh" not in _cl.lower())

# Item 7. The ablation was run and sized the stem difference at more than
# any contrast in Table 2, so no document may say the arms differ in one
# variable -- our own data contradict it.
chk("the letter does not claim one variable per configuration",
    "single variable each" not in _cl
    and "only in input dimensionality" not in _cl)
chk("and it names the stem adaptation as the second difference",
    "input dimensionality and in the stem adaptation" in _cl)

# The faculty route closed on 16 November: no faculty body would issue a
# determination. A paragraph still said one had, next to the paragraph
# saying the opposite.
chk("the letter carries no faculty-level determination claim",
    "made at faculty level" not in _cl)
chk("and states that no committee has jurisdiction",
    "none does, and none would issue a determination" in _cl)

# A ratio is only true of a denominator. "Some nine times" sat one sentence
# after "+0.0265", against which it is 4.1. The manuscript gives both
# ratios with both denominators; so must the letter.
chk("the letter's ratio names its denominator",
    "8.8 times the +0.0125" in _cl and "4.1 times the +0.0265" in _cl)
chk("and no bare ratio survives",
    "some nine times" not in _cl)
chk("and both ratios are marked descriptive",
    "Both ratios are descriptive" in _cl)

# The Farsiu enquiry was real, sent 30 October, unanswered. Removing the
# paragraph it lived in must not have taken it with it.
chk("the letter still records the originating-laboratory enquiry",
    "written to the originating laboratory" in _cl
    and "30 October 2026" in _cl and "No reply has been received" in _cl)


# -- The release fields are filled, and filled with what was published ----
# Until 28 December this asserted the opposite: that each of the four release
# placeholders was still present AND long enough for the builder's gate to
# count it. That mattered because the gate's minimum of five characters
# inside the brackets had once let "[TAG]" through -- an unfilled field the
# gate could not see, which would have reached a submitted PDF.
#
# The repository was pushed and archived on 28 December, so the fields have
# answers and the old checks fail by construction. Inverting them is the only
# honest move; deleting them would leave the most citation-critical sentence
# in the paper unguarded. They now assert the published values, and the gate
# check is kept in the one form that still means something: no bracketed
# field of any kind survives anywhere in the manuscript.
OPEN_FIELD = re.compile(r"\*?\[(?!(?:preprint )?doi: )[A-Za-z][^\]]{4,}\]\*?")
counted = set(OPEN_FIELD.findall(MD))
chk("no bracketed field is left anywhere in the manuscript",
    not counted, f"{len(counted)} left: {sorted(counted)[:3]}")

_AVAIL = _flat(MD).split("Availability", 1)[1][:1200]
for _label, _want in (
        ("the repository URL is the one that was pushed",
         "https://github.com/NourDah/retinal-oct-fluid-segmentation"),
        ("the version tag is the one that was released", "version tag v1.0.0"),
        ("the commit is the one the release points at", "commit c2270f3"),
        # The CONCEPT DOI, not the version DOI. The version DOI
        # (…25727114) pins a reader to v1.0.0 even after a correction is
        # archived; the concept DOI always resolves to the latest.
        ("the DOI is the concept DOI, not this version's",
         "doi: 10.5281/zenodo.25727113")):
    chk(_label, _want in _AVAIL, _want[:52])
chk("and the version DOI is not cited in its place",
    "25727114" not in MD, "concept DOI only")
# CITATION.cff must agree with the paper, or a reader gets two answers.
_CFF = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
chk("CITATION.cff names the same repository",
    "https://github.com/NourDah/retinal-oct-fluid-segmentation" in _CFF)
chk("and carries the same concept DOI",
    "doi: 10.5281/zenodo.25727113" in _CFF)
chk("and no longer carries the OWNER/REPO placeholder",
    "OWNER/REPO" not in _CFF)


# -- The builder's working-note pattern must still match a working note ----
# make_paper_docx.py strips an internal note under --submission. The pattern
# used to match one literal sentence in the manuscript's title block; that
# sentence was edited away months ago, so the pattern silently became dead
# code -- and the cover letter had meanwhile grown a note of its own,
# "Draft for the supervisor's approval ... Not to be sent until ...", which
# the pattern did not match. The letter is the first thing the editor reads.
# A stripper that strips nothing is the same class of bug as a check that
# checks nothing, so it is tested the same way: against the live documents.
# -- Any commit hash quoted in the tracker must still resolve --------------
# Two history rewrites on 28 December -- one purging a personal address from
# old blobs, one putting commit author metadata on GitHub's no-reply form --
# renumbered every commit. Three places named commits by hash and all three
# went stale silently: a checker that pointed at a missing commit counted an
# empty diff and reported "0 of 4" rather than erroring, and the tracker
# simply cited hashes that no longer existed. A hash in prose is a dangling
# pointer waiting to happen, so every one is resolved here.
print("\n-- Commit hashes quoted in the tracker still resolve --")
_hashes = sorted(set(re.findall(r"`([0-9a-f]{7,40})`", CHK)))
chk("the tracker quotes at least one commit hash", bool(_hashes),
    f"{len(_hashes)} found")
for _h in _hashes:
    _r = subprocess.run(["git", "rev-parse", "--verify", f"{_h}^{{commit}}"],
                        capture_output=True, text=True, cwd=str(ROOT))
    _subj = subprocess.run(["git", "log", "-1", "--format=%s", _h],
                           capture_output=True, text=True,
                           cwd=str(ROOT)).stdout.strip()
    chk(f"  {_h} resolves", _r.returncode == 0, _subj[:54] or "NOT A COMMIT")


print("\n-- The builder still strips the internal working note --")
# Import the builder and use the compiled object. Parsing the pattern out of
# the source text was brittle in exactly the way this check is meant to
# prevent: it depended on how the re.compile call happened to be laid out,
# and a one-line definition made it report "no pattern defined" while a
# multi-line one made it eval a tuple and crash the verifier outright. The
# object is the thing that runs; test the object.
_bld = (ROOT / "docs/make_paper_docx.py").read_text(encoding="utf-8")
sys.path.insert(0, str(ROOT / "docs"))
try:
    import make_paper_docx as _mpd
    _pat = _mpd.WORKING_NOTE
    _ok_import = True
except Exception as _e:                                   # pragma: no cover
    _pat, _ok_import = None, False
    _why = _e
chk("make_paper_docx.py imports and defines a working-note pattern",
    _ok_import and _pat is not None,
    "" if _ok_import else f"import failed: {_why}")
if _pat is not None:
    _notes = {n: len(_pat.findall(t)) for n, t in
              (("cover_letter", CL),
               ("jmi_evaluation_design", MD),
               ("supplementary", SUPP))}
    chk("and it matches the cover letter's note, so it is not dead code",
        _notes["cover_letter"] == 1, f'{_notes["cover_letter"]} match(es)')
    chk("and matches nothing in the manuscript or the supplement",
        _notes["jmi_evaluation_design"] == 0 and _notes["supplementary"] == 0,
        f'{_notes["jmi_evaluation_design"]}, {_notes["supplementary"]}')
chk("the cover letter still carries the note for the reading copy",
    "Draft for the supervisor's approval" in _flat(CL))
chk("and it is dropped only under --submission",
    "manuscript = WORKING_NOTE.sub" in _bld
    and _bld.index("manuscript = WORKING_NOTE.sub")
    > _bld.index("if args.submission"))
# A submission cover letter is dated. The date was a tracked field for as
# long as it was unknowable; it was set to 29 December 2026 on 28 December,
# the day before the first author uploads. The guard is inverted rather than
# deleted, the way the release fields and the ethics placeholder were: it now
# asserts the line carries a real date and no longer the placeholder, so the
# letter cannot regress to shipping "[date of submission]" in its Date line.
_date_line = next((l for l in CL.splitlines() if l.startswith("**Date:**")), "")
chk("the cover letter's date line is filled, not still a placeholder",
    bool(_date_line) and "[date of submission]" not in _date_line
    and re.search(r"\d{1,2} \w+ \d{4}", _date_line) is not None,
    _date_line.replace("**", "") or "no Date line")
chk("and no longer calls itself a proposal in its heading",
    "# Cover letter" in CL and "# Proposed cover letter" not in CL)


# -- The availability statement promises something; the README must keep it -
# "The repository's README gives the commands that regenerate every table and
# every figure in this paper from the released result files, with no access
# to the imaging data required." It did not: README.md documented the web
# application and had no such section, so a reviewer who checked would have
# found the claim false. These bind the sentence to the file it is about.
print("\n-- The README keeps the availability statement's promise --")
RM = (ROOT / "README.md").read_text(encoding="utf-8")
_rmf = _flat(RM)
chk("the README has a reproduction section",
    "## Reproducing the paper" in RM)
chk("and it names the verification script the manuscript names",
    "scripts/verify_paper.py" in RM)
chk("and a command for every figure in the paper",
    all(f"fig-{n}-journal.svg" in RM for n in
        ("nested-cv", "paired-h1", "leakage", "aggregation")),
    "all four figures mapped to a script")
chk("and the scripts behind the tables",
    all(s in RM for s in ("scripts/analysis_arms.py",
                          "scripts/leakage_aggregation_sensitivity.py",
                          "scripts/analysis_stem_ablation.py")))
chk("and it states that the imaging data is not needed",
    "No\nimaging data is needed" in RM or "No imaging data is needed" in _rmf)
chk("and explains what is withheld, and why",
    "results/predictions/" in RM
    and "redistribute the Duke grader annotations" in _rmf)
# The manuscript must still be making the promise the README now keeps; if
# the sentence is ever softened, these checks should be revisited, not left
# guarding a claim nobody makes.
in_md("the manuscript still makes that promise",
      "The repository's README gives the commands that regenerate every "
      "table and every figure in this paper from the released result files")


print(f"\n{checks} checks, {len(fails)} failed"
      + (f", {len(skipped)} skipped" if skipped else ""))
for f in fails:
    print("  FAILED:", f)
for s in skipped:
    print("  SKIPPED:", s)
if skipped:
    print("\nSkipped checks measure files withheld from the public release "
          "(see the\nDerived predictions paragraph of the manuscript). On "
          "the authors' machine all\nof them run; nothing here is skipped "
          "because it failed.")
sys.exit(1 if fails else 0)
