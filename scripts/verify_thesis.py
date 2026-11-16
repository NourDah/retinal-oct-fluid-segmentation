"""Check the thesis against the result files it was written from.

Same discipline as scripts/verify_paper.py: every expected value is written
out here and compared against the source file, so a typo in the thesis shows
up as a mismatch rather than quietly agreeing with itself. Run from the
repository root.
"""
from __future__ import annotations

import atexit
import json
import os
import pathlib
import re
import sys

try:                                        # a failure must be printable
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                           # older stream, or none at all
    pass


ROOT = pathlib.Path(__file__).resolve().parent.parent
THESIS = (ROOT / "docs/thesis/full_export.md").read_text(encoding="utf8")

checks: list[tuple[bool, str, str]] = []


def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def ok(passed: bool, label: str, detail: str = "") -> None:
    checks.append((bool(passed), label, detail))


# ---------------------------------------------------------------- report --
#
# Registered rather than written at the foot of the file. It used to be
# written there, and twice a new block of checks was appended BELOW the
# line that computed the failures: once on 4 Nov 2026, leaving 41 checks
# that ran, were counted in the total and could not fail, and again on
# 5 Nov when four more were added the same way. Both were found only by
# sabotage-testing, not by reading the file. atexit runs after the module
# body whatever is appended to it, so the ordering cannot be got wrong
# again. A crash and an empty run both exit non-zero too, so a report of
# "0 failed" now means the checks actually ran.

_crashed = False


def _note_crash(*exc):
    global _crashed
    _crashed = True
    sys.__excepthook__(*exc)


sys.excepthook = _note_crash


@atexit.register
def _report() -> None:
    print()
    fails = [c for c in checks if not c[0]]
    for passed, label, detail in checks:
        if not passed:
            print(f"  FAIL {label:<58} {detail}")
    print()
    print(f"{len(checks)} checks, {len(fails)} failed")
    sys.stdout.flush()
    os._exit(1 if (fails or _crashed or not checks) else 0)


def says(needle: str, label: str) -> None:
    """The thesis contains this string exactly once."""
    n = THESIS.count(needle)
    ok(n == 1, label, "" if n == 1 else f"found {n} times")


def r4(x: float) -> str:
    return f"{x:.4f}"


# --------------------------------------------------------------- arms -----
arms = load("results/analysis_arms.json")
per = arms["per_patient"]

print("-- Per-patient Dice, Table 4-3 --")
LABEL = {"2D:resnet18": "2D R-18", "2.5D:resnet18": "2.5D R-18",
         "2D:resnet50": "2D R-50"}
for key, label in LABEL.items():
    bad = []
    for subject, rec in per[key].items():
        mean = rec["mean"] if "mean" in rec else rec.get("mean_dice")
        # The thesis escapes the underscore for Markdown, so the needle is
        # built literally and escaped, not written as a pattern.
        head = re.escape(f"| {subject.replace('_', chr(92) + '_')} |")
        row = re.search(head + r"([^\n]+)", THESIS)
        if not row:
            bad.append(f"{subject}: no row")
            continue
        cells = [c.strip() for c in row.group(1).split("|")]
        want = r4(mean)
        column = list(LABEL).index(key)
        if cells[column] != want:
            bad.append(f"{subject}: thesis {cells[column]} vs file {want}")
    ok(not bad, f"{label} column matches analysis_arms.json",
       "; ".join(bad[:3]))

for key, label in LABEL.items():
    mean = sum(r["mean"] for r in per[key].values()) / len(per[key])
    # Not "exactly once": Dice and F1 are the same quantity, so the arm mean
    # legitimately appears in Table 4-3, Table 4-6 and the frontier table.
    ok(f"**{r4(mean)}**" in THESIS,
       f"{label} arm mean {r4(mean)} appears bolded")

print()
print("-- Paired comparisons, Table 4-4 --")
hier = load("results/analysis_hierarchical.json")["comparisons"]
WANT = {
    "2D:resnet18 minus 2.5D:resnet18": "2D − 2.5D",
    "2D:resnet50 minus 2D:resnet18": "R-50 − R-18 (2D)",
    "2D:resnet50 minus 2.5D:resnet18": "R-50 − 2.5D",
}
for key, label in WANT.items():
    c = arms["comparisons"][key]
    mean = c["mean_difference"]
    lo, hi = mean["ci_lower"], mean["ci_upper"]
    bca = c["mean_difference_bca"]
    row = re.search(rf"\| {re.escape(label)} \|([^\n]+)", THESIS)
    if not row:
        ok(False, f"{label}: row present", "no such row")
        continue
    cells = [c2.strip() for c2 in row.group(1).split("|")]
    sign = lambda v: ("+" if v >= 0 else "−") + f"{abs(v):.4f}"
    ok(cells[0] == sign(mean["point"]), f"{label} mean difference",
       f"thesis {cells[0]} vs file {sign(mean['point'])}")
    want_ci = f"\\[{sign(lo)}, {sign(hi)}\\]"
    ok(cells[1] == want_ci, f"{label} percentile interval",
       f"thesis {cells[1]} vs file {want_ci}")
    want_bca = f"\\[{sign(bca['ci_lower'])}, {sign(bca['ci_upper'])}\\]"
    ok(cells[2] == want_bca, f"{label} BCa interval",
       f"thesis {cells[2]} vs file {want_bca}")
    h = hier[key]
    want_h = f"\\[{sign(h['ci_lower'])}, {sign(h['ci_upper'])}\\]"
    ok(cells[3] == want_h, f"{label} hierarchical interval",
       f"thesis {cells[3]} vs file {want_h}")
    ok(abs(h["point"] - mean["point"]) < 5e-4,
       f"{label}: the hierarchical point matches the flat one")
    ok(not h["excludes_zero"],
       f"{label}: the hierarchical interval still contains zero")
    ok(cells[5] == f"{c['sd_difference']:.4f}", f"{label} SD",
       f"thesis {cells[5]} vs file {c['sd_difference']:.4f}")
    n = c["n_favouring_b"]
    ok(str(n) in cells[4], f"{label} favours-count", f"{cells[4]} vs {n}")

print()
print("-- The leakage experiment, Table 4-9 --")
lk = load("results/leakage_2D_analysis.json")


def find(d, *keys):
    for k in keys:
        if isinstance(d, dict) and k in d:
            d = d[k]
        else:
            return None
    return d


opt = find(lk, "optimism") or lk
for name, path in [("Mean optimism", ("mean",)), ("Median optimism", ("median",))]:
    node = find(opt, *path)
    if isinstance(node, dict) and "point" in node:
        e, lo, hi = node["point"], node["ci_lower"], node["ci_upper"]
        s = ("+" if e >= 0 else "−") + f"{abs(e):.4f}"
        ok(s in THESIS, f"{name} {s} appears in the thesis")
        want = (f"\\[{'+' if lo >= 0 else '−'}{abs(lo):.4f}, "
                f"{'+' if hi >= 0 else '−'}{abs(hi):.4f}\\]")
        ok(want in THESIS, f"{name} interval {want} appears")

print()
print("-- The three aggregations, Table 4-10 --")
agg = load("results/leakage_aggregation_sensitivity.json")
for name, rec in agg["aggregations"].items():
    for field in ("mean_leaky", "mean_clean", "mean_optimism"):
        v = rec[field]
        s = f"{v:.4f}" if abs(v) < 1 else f"{v:.4f}"
        s = s if v >= 0 else "−" + f"{abs(v):.4f}"
        ok(s.lstrip("+") in THESIS or f"{v:.4f}".lstrip("-") in THESIS,
           f"{name}.{field} = {v} appears", s)
    ok(str(rec["n_positive"]) in THESIS,
       f"{name} positive-run count {rec['n_positive']} appears")
# Table 4-10 gained a 95% interval column after the review of 4 November.
# Each is checked against the file, and the frozen endpoint's has to be the
# interval H4 itself reports, or the thesis would print two values for one
# quantity. Sec. 4-6-5 then has to carry the deletion check as well, because
# that is the part which assumes no independence.
MINUS = chr(0x2212)
BRA, KET = chr(92) + "[", chr(92) + "]"


def interval(lo, hi):
    return (BRA + f"{lo:+.4f}".replace("-", MINUS) + ", "
            + f"{hi:+.4f}".replace("-", MINUS) + KET)


for name, rec in agg["aggregations"].items():
    c = rec["mean_optimism_ci"]
    ok(interval(c["ci_lower"], c["ci_upper"]) in THESIS,
       f"{name} interval appears in Table 4-10",
       interval(c["ci_lower"], c["ci_upper"]))
    ok(c["n_units"] == 10 and c["units_are_dependent"] is True,
       f"{name} interval is ten dependent fold-level units")
    j = rec["jackknife"]
    ok(f"{j['min']:+.4f}".replace("-", MINUS) in THESIS
       and f"{j['max']:+.4f}".replace("-", MINUS) in THESIS,
       f"{name} range under deletion appears in 4-6-5")
    ok(j["sign_survives_every_single_deletion"],
       f"{name} keeps its sign under every single deletion")

h4ci = load("results/leakage_2D_analysis.json")["mean_optimism"]
pooled = agg["aggregations"]["pooled_volumetric"]["mean_optimism_ci"]
ok(round(pooled["ci_lower"], 4) == round(h4ci["ci_lower"], 4)
   and round(pooled["ci_upper"], 4) == round(h4ci["ci_upper"], 4),
   "Table 4-10's frozen-endpoint interval is H4's own")
ok([agg["aggregations"][k]["mean_optimism_ci"]["excludes_zero"]
    for k in ("pooled_volumetric", "slice_mean", "batch_mean")]
   == [True, False, False],
   "only the frozen endpoint's interval excludes zero")
ok("one patient carries 93% of its magnitude" in THESIS,
   "4-6-5 says one patient carries 93% of the sign change")

ok(agg["n_runs"] == 10, "the aggregation sensitivity covers ten runs")
ok("No model was refitted" in THESIS,
   "the thesis says no model was refitted where it reports Table 4-10")

print()
print("-- H5, the locked threshold --")
h5 = load("results/h5_heldout_result.json")
thr = h5["threshold_px2"]
ok(f"{int(thr)} px" in THESIS, f"threshold {int(thr)} px² appears",
   str(thr))
ok(h5["rule"] == "youden" and "Youden" in THESIS,
   "the rule is named as Youden's in both")
ok(h5["model"]["arm"] == "2D:resnet18",
   "H5 ran on the baseline arm", h5["model"]["arm"])
ok(len(h5["model"]["training_groups"]) == 10,
   "the H5 model trained on all ten Duke patients")
c = h5["confusion"]
met = h5["metrics"]
ok(abs(c["tp"] / (c["tp"] + c["fn"]) - met["sensitivity"]) < 5e-3,
   "sensitivity follows from the confusion matrix",
   f"{c['tp']}/{c['tp'] + c['fn']}")
ok(abs(c["tn"] / (c["tn"] + c["fp"]) - met["specificity"]) < 5e-3,
   "specificity follows from the confusion matrix",
   f"{c['tn']}/{c['tn'] + c['fp']}")
ok(abs(met["sensitivity"] + met["specificity"] - 1 - met["youden_j"]) < 5e-3,
   "Youden J is sensitivity + specificity - 1")
ok(f"fourteen of twenty-five" in THESIS or str(c["fn"]) in THESIS,
   f"the {c['fn']} missed cases are stated")
# Specificity is 0.96 on the held-out half: one control was flagged. Only the
# calibration half was perfect, and the two must not be run together.
held = re.search(r"[^.]*held-out[^.]*perfect specificity[^.]*", THESIS)
ok(held is None, "no claim of perfect specificity on the held-out half",
   held.group(0)[:70] if held else "")
ok(c["fp"] == 1, "exactly one control was flagged", str(c["fp"]))

m = re.search(r"\| Youden's J \| \*\*([\d.]+)\*\* \| \\\[([\d.]+), ([\d.]+)\\\]",
              THESIS)
ok(bool(m), "the Youden J row is present and parseable")
if m:
    j, lo, hi = (float(x) for x in m.groups())
    ok(lo > 0, "H5's J interval excludes zero, which is why the H4 "
               "quantifier had to narrow", f"[{lo}, {hi}]")

print()
print("-- The cohort, as Chapter III states it --")
for needle, label in [
    ("41,902,080", "total labelled pixels"),
    ("0.4939", "inter-grader Dice"),
    ("0.3427", "inter-grader lower bound"),
    ("0.6390", "inter-grader upper bound"),
    ("0.104%", "smallest lesion burden"),
    ("2.123%", "largest lesion burden"),
    ("61 B-scans", "slices per volume"),
    ("110 annotated", "annotated slices"),
]:
    ok(needle in THESIS, f"{label} ({needle}) appears")
ok(10 * 61 * 496 * 768 == 232_366_080,
   "sanity: ten full volumes are 232,366,080 pixels")
ok(10 * 11 * 496 * 768 == 41_902_080,
   "41,902,080 is ten patients x eleven annotated slices x 496 x 768")

print()
print("-- Compute, as Chapter IV states it --")
ok("+24.4%" in THESIS or "24.4%" in THESIS, "the 2.5D per-epoch cost")
ok("+122%" in THESIS, "the ResNet-50 per-epoch cost")
for mb in ("997.7 MB", "1004.0 MB", "1728.4 MB", "730.7 MB"):
    ok(mb in THESIS, f"peak memory {mb} appears")

print()
print("-- Arithmetic the prose states --")
# The ratio the whole argument turns on.
mean_h1 = arms["comparisons"]["2D:resnet18 minus 2.5D:resnet18"][
    "mean_difference"]["point"]
ratio = 0.1098 / abs(mean_h1)
ok(8.5 <= ratio < 9.5, "optimism / H1 difference rounds to nine",
   f"{ratio:.2f}")
says("roughly nine times larger", "§4-6-2 says nine times")

# Peak memory, which the Arabic abstract reports as a percentage.
mem = {"A": 997.7, "B": 1004.0, "C": 1728.4}
delta = mem["C"] - mem["A"]
ok(abs(delta - 730.7) < 0.05, "C − A peak memory is 730.7 MB", f"{delta:.1f}")
pct = 100 * delta / mem["A"]
ok(72.5 <= pct < 73.5, "which is the 73% the abstracts state", f"{pct:.1f}%")

# Every arm mean must sit above the inter-grader Dice, as §4-9 claims.
grader = 0.4939
mins = {label: sum(r["mean"] for r in per[k].values()) / len(per[k])
        for k, label in LABEL.items()}
ok(all(v > grader for v in mins.values()),
   "all three arm means exceed inter-grader Dice 0.4939",
   ", ".join(f"{k} {v:.4f}" for k, v in mins.items()))

print()
print("-- Quantifiers, the class of error numbers checks miss --")
# H5's Youden J interval excludes zero too, so only the narrower claim holds.
# Only UNIQUENESS claims are audited here: "the only X whose interval
# excludes zero". Matching a bare "only" also caught the adverb -- "only
# which side of it the interval fell", "only because it is too narrow" --
# which are not exclusivity claims and have nothing to be bounded to.
SENTENCES = re.split(r"(?<=[.;]) +", THESIS.replace(chr(10), " "))
claims = [s for s in SENTENCES if "the only" in s and "excludes zero" in s]
ok(bool(claims), f"{len(claims)} exclusivity claim(s) found to audit")
SCOPES = ("accuracy axis", "of the two intervals", "of the three")
unbounded = [s for s in claims if not any(k in s.lower() for k in SCOPES)]
ok(not unbounded,
   "every 'the only ... excludes zero' claim names the set it holds within",
   "; ".join(s[:90] for s in unbounded))
ok("the only one in this study that excludes zero" not in THESIS,
   "no unbounded claim that H4's is the only one")
# Chapter V's version of the same claim, matched on its two load-bearing
# parts rather than on one fixed string. The fixed string this replaces
# failed the moment the claim was made MORE precise -- "only hypothesis
# whose PRE-SPECIFIED interval excludes zero" -- which is the second time
# a fixed-string quantifier check has broken that way.
rq = [s for s in SENTENCES
      if "the only hypothesis" in s and "excludes zero" in s]
# Zero is now the expected count: the reclassification of 5 November
# removed the uniqueness claim from RQ3 altogether, since a
# pre-specified interval that is no longer the basis of a conclusion
# is not worth being unique about. If it ever returns it must be
# bounded, so the check guards the bound rather than the presence.
ok(len(rq) <= 1, "Chapter V makes the claim at most once",
   f"{len(rq)} found")
ok(all("accuracy axis" in s for s in rq),
   "and bounds it to the accuracy axis if it makes it")
ok(all("does not survive" in s or "not confirmatory" in s for s in rq),
   "and does not leave the exclusion standing unqualified")

# The Chapter IV claim that was false and is now bounded to one patient.
ok("ahead on two and behind on three" in THESIS,
   "§4-3-4 reports the high-burden split correctly")
ok("Subject\\_01, Subject\\_03, Subject\\_07 and Subject\\_10 all favour it"
   not in THESIS, "the false high-burden claim is gone")

# H4's verdict, as reclassified on 5 November 2026. This check used to
# require the phrase "H4-null is rejected" to carry its bound in the same
# sentence. There is no longer a rejection to bound: the pre-specified
# result is retained as declared, and the conclusion drawn from it is
# withdrawn, so what has to be guarded now is the classification itself
# and the two claims that must not reappear.
VERDICT = "directionally consistent but statistically inconclusive"
ok(THESIS.count(VERDICT) >= 2,
   "H4 is classified as directionally consistent but inconclusive",
   f"{THESIS.count(VERDICT)} occurrence(s)")
ok("Directionally consistent, statistically inconclusive" in THESIS,
   "and the outcomes table says so in the same terms")
ok(not re.search(r"H4[- ]null is rejected(?! is| of)", THESIS),
   "no bare claim that H4-null is rejected")
# "nor that H4 is supported" is the disclaimer itself, so the
# negated forms are excluded rather than the phrase banned.
FLAT = " ".join(THESIS.split())
NEGATED = ("nor", "not", "never", "no")
claims = []
for _m in re.finditer(r"(H4 is supported|supports H4)", FLAT):
    _lead = FLAT[max(0, _m.start() - 24):_m.start()]
    if not any(w in _lead.lower().split() for w in NEGATED):
        claims.append(FLAT[max(0, _m.start() - 24):_m.end()])
ok(not claims, "and none that H4 is supported", " || ".join(claims))
# The specific sentence the instruction of 5 November forbids: that
# slice-level evaluation inflates Dice by the pre-specified figure.
bad = [s for s in re.split(r"(?<=[.;]) +", THESIS.replace(chr(10), " "))
       if "0.1098" in s and re.search(r"inflat\w*", s)]
unqualified = [s for s in bad if not re.search(
    r"pre-specified|declared|inconclusive|not a measured|does not claim",
    s, re.I)]
ok(not unqualified,
   "no sentence presents 0.1098 as a measured rate of inflation",
   " || ".join(s.strip()[:100] for s in unqualified))
ok("does not claim that slice-level evaluation inflates Dice by 0.1098"
   in THESIS, "and the thesis disclaims it explicitly")
# The analysis-control statement the same instruction requires.
ok("none should be run with the aim of recovering significance" in FLAT,
   "the thesis closes the analysis against significance-hunting")
ok("the better evidence" in THESIS or "are the better evidence" in THESIS,
   "and says which evidence governs where the two disagree")

print()
print("-- Structure --")
heads = re.findall(r"^#{2,5}\s+([0-9]+(?:-[0-9]+)*)-\s", THESIS, re.M)
ok(len(heads) == len(set(heads)), "no duplicated section number")
refs = sorted(set(re.findall(r"§([0-9]+(?:-[0-9]+)+)", THESIS)))
dangling = [r for r in refs if r not in heads]
ok(not dangling, f"all {len(refs)} section cross-references resolve",
   ", ".join(dangling))
tbl = set(re.findall(r"\*\*Table ([A-Z0-9-]+)\.", THESIS))
bad_t = [r for r in set(re.findall(r"Table ([0-9]+-[0-9]+)", THESIS))
         if r not in tbl]
ok(not bad_t, "every table reference is defined", ", ".join(bad_t))
fig = set(re.findall(r"^Figure ([A-Z0-9-]+)\.", THESIS, re.M))
bad_f = [r for r in set(re.findall(r"Figure ([0-9]+-[0-9]+)", THESIS))
         if r not in fig]
ok(not bad_f, "every figure reference is defined", ", ".join(bad_f))

print()
print("-- The two abstracts carry the same figures --")
en = THESIS.split("### Abstract", 1)[1].split("### Résumé", 1)[0]
ar = THESIS.split("### Résumé", 1)[1].split("### Keywords", 1)[0]
num = lambda s: set(re.findall(r"\d+(?:[.,]\d+)?%?", s))
only_ar = num(ar) - num(en)
ok(not only_ar, "no figure appears in the Arabic but not the English",
   ", ".join(sorted(only_ar)))
# The other direction was never checked, which meant a new result could be
# added to the English abstract and leave the Arabic silently behind. The
# four tolerated figures are ones the Arabic renders in words or omits as
# notation ("2.5D", "three seeds", "10,000 resamples"); any FIFTH one is a
# genuine divergence and fails.
TOLERATED = {"10,000", "2", "2.5", "3"}
only_en = num(en) - num(ar) - TOLERATED
ok(not only_en,
   "no new figure appears in the English abstract but not the Arabic",
   ", ".join(sorted(only_en)))

print()
print("-- What the hierarchical analysis can and cannot reach --")
# History of this block, because it has been wrong in both directions.
# It first guarded a false claim that H4's hierarchical interval needed no
# refitting. It then required 5-5-3 to say the per-slice output had not been
# saved -- true until 4 November 2026, when the fits were re-run and it was.
# So what it asserts now is that 5-5-3 reports the analysis as DONE, and
# still states the one level no re-run can reach.
ok("The retained per-slice predictions are sufficient for it" not in THESIS,
   "5-5-3 does not claim H4 needed no refitting")
ok("saved no per-slice output" not in THESIS,
   "nor that the output was never saved, which has stopped being true")
ok("done, and it changed the answer" in THESIS,
   "5-5-3 reports the two-level analysis as done")
ok("widens the three intervals by 6% to 10%" in THESIS
   or "widens those intervals by 6% to 10%" in THESIS,
   "the thesis reports how much the slice level widens the arm intervals")
ok("no resampling of stored predictions can undo that" in THESIS
   or "no resampling of stored predictions can reach" in THESIS
   or "that no resampling of stored predictions can reach" in THESIS,
   "and that the overlap between folds is untouched by it")
# The limitation the supervisor's instruction requires to stay stated.
ok("share nine of their ten training patients" in THESIS
   or "share nine of ten training patients" in THESIS,
   "the fold overlap is still named in the thesis")
ok("not be read as confirmatory" in THESIS
   or "still not confirmatory" in THESIS,
   "and no interval is left readable as confirmatory")

print()
print("-- the post-hoc two-level bootstrap, against its own records --")
# Every figure 4-6-6 quotes is read back from the JSON the analysis wrote,
# so prose and record cannot drift. The seed-42 file carries the
# pre-specified interval too, read from leakage_2D_analysis.json by the
# analysis rather than retyped here.
MINUS = chr(0x2212)


def signed(x: float) -> str:
    return f"{MINUS}{abs(x):.4f}" if x < 0 else f"+{x:.4f}"


H4H = {s: json.loads((ROOT / ("results/analysis_h4_hierarchical"
                              + ("" if s == 42 else f"_s{s}")
                              + ".json")).read_text(encoding="utf-8"))
       for s in (42, 43, 44)}
for seed, rec in H4H.items():
    h = rec["hierarchical"]
    ok(rec["fitting_seed"] == seed, f"seed {seed}: the record is its own")
    ok(not h["excludes_zero"],
       f"seed {seed}: the two-level interval contains zero")
    ok(f"{signed(h['ci_lower'])}, {signed(h['ci_upper'])}" in THESIS,
       f"seed {seed}: the thesis quotes that interval",
       f"[{signed(h['ci_lower'])}, {signed(h['ci_upper'])}]")
    ok(f"{h['share_of_resamples_below_zero'] * 100:.1f}%" in THESIS,
       f"seed {seed}: and the share of resamples below zero")
    ok(h["jackknife"]["sign_survives_every_single_deletion"],
       f"seed {seed}: the sign survives every single fold deletion")
    ok(f"{signed(h['jackknife']['min'])}, "
       f"{signed(h['jackknife']['max'])}" in THESIS,
       f"seed {seed}: and the thesis quotes the deletion range")
    ok(f"{h['folds_with_a_positive_gap']}" in THESIS,
       f"seed {seed}: and the count of folds with a positive gap")

s42 = H4H[42]["hierarchical"]
ok(s42["pre_specified_excluded_zero"],
   "the pre-specified interval did exclude zero, so the reversal is real")
ok(round(s42["width_ratio"], 2) == 1.24,
   "the widening is 1.24x", s42["width_ratio"])
ok("widening of 24%" in THESIS, "which the thesis states as 24%")
# The transfer the result forbids: 1.24x here against the architectural
# 1.06x-1.10x. Read from that analysis's own file.
ARCH = json.loads((ROOT / "results/analysis_hierarchical.json")
                  .read_text(encoding="utf-8"))["comparisons"]
ratios = [c["width_ratio"] for c in ARCH.values()]
ok(max(ratios) < s42["width_ratio"],
   "and it is larger than every architectural widening",
   f"arch max {max(ratios):.3f} < H4 {s42['width_ratio']:.3f}")
ok("6% to 10%" in THESIS, "the thesis states the architectural range")
# The three-seed mean, which the thesis names rather than leaving implied.
mean3 = sum(H4H[s]["hierarchical"]["point"] for s in (42, 43, 44)) / 3
ok(f"+{mean3:.4f}" in THESIS, "the three-seed mean is stated",
   f"+{mean3:.4f}")
ok(H4H[42]["hierarchical"]["point"] == max(
    H4H[s]["hierarchical"]["point"] for s in (42, 43, 44)),
   "and the declared seed really did give the largest of the three")
ok("largest of the three" in THESIS, "which the thesis says in words")
# The re-run must not be presented as having changed the frozen record.
frozen = json.loads((ROOT / "results/leakage_2D.json")
                    .read_text(encoding="utf-8"))["runs"]
rerun = json.loads((ROOT / "results/leakage_2D_rerun_s42.json")
                   .read_text(encoding="utf-8"))["runs"]
same = all(a["optimism_absolute"] == b["optimism_absolute"]
           for a, b in zip(sorted(frozen, key=lambda r: r["held_out_volume"]),
                           sorted(rerun, key=lambda r: r["held_out_volume"])))
ok(same, "the re-run reproduced the frozen record fold for fold")
ok("reproduced the frozen record exactly" in THESIS,
   "and the thesis says so where it reports the re-run")
ok("instead of it" in THESIS or "not instead of it" in THESIS,
   "the post-hoc analysis is reported beside the declared one")

print()
print("-- Chapter V must not out-claim Chapter IV --")
# This thesis has twice had a conclusion that said more than its chapter.
# Every mention of the equal-weight figure outside the abstract has to
# carry the bound Chapter IV puts on it: the sign changes, the size does
# not differ from zero.
MINUS_ = chr(0x2212)
FIG = MINUS_ + "0.0271"
body = THESIS.split("### Abstract", 1)[-1]
body = body.split("### R" + chr(0xe9) + "sum" + chr(0xe9), 1)
body = body[0][:0] + (body[1] if len(body) > 1 else body[0])
sentences = [s for s in re.split(r"(?<=[.;]) +", body.replace(chr(10), " "))
             if FIG in s]
ok(len(sentences) >= 4, f"{len(sentences)} sentence(s) cite {FIG} in the body")
BOUNDS = ("contains zero", "interval", "changes sign", "3 of 10",
          "93%", "Table 4-10", "0.0247")
bare = [s for s in sentences if not any(b in s for b in BOUNDS)]
ok(not bare,
   "every mention of the equal-weight figure carries its bound",
   " || ".join(s.strip()[:110] for s in bare))
ok("reverses to " + FIG not in body,
   "and none of them says it simply reverses")

# -- 5-4 must list the fold overlap among the limitations --
# It was stated only in 4-6-6 and 5-5-3 until 5 Nov 2026. The deck's
# limitations slide shows it, so the two would otherwise disagree.
LIM = THESIS.split("### 5-4-", 1)[1].split("### 5-5-", 1)[0]
ok("**Overlapping folds.**" in LIM, "5-4 lists the overlapping folds")
ok("share nine of their ten training patients" in LIM,
   "and says the ten models share nine of their ten training patients")
ok("narrower than it should be" in LIM,
   "and that every accuracy interval is therefore too narrow")
ok("before any result existed" in LIM,
   "and that it was declared in advance")


# -- Two references corrected on 16 November 2026 --
# The reference audit of the manuscript resolved all 27 of its DOIs against
# Crossref and DataCite and found two errors that the thesis shared.
#
# Cao et al.: the ECCV 2022 workshop volume was published in 2023 (Crossref
# gives published-print 2023 and published-online 2023-02-18), so APA's year
# is 2023. The conference year stays inside the proceedings title, which is
# why the entry still reads "ECCV 2022 Workshops" with the year 2023 beside
# the authors. Three in-text citations had to move with it.
#
# Paszke et al.: 10.48550/arXiv.1912.01703 is the preprint's DOI -- it
# resolves to arxiv.org/abs/1912.01703, not to the proceedings -- so an entry
# naming Advances in Neural Information Processing Systems must not carry it.
# The NeurIPS volume registers no DOI at all, so the entry gives the
# proceedings URL instead; it was fetched and returned 200.
REFS = (ROOT / "docs/thesis/references.md").read_text(encoding="utf8")

ok("Wang, M. (2023). Swin-Unet:" in REFS,
   "Cao et al. carries the ECCV workshop volume's publication year",
   "the volume was published in 2023, not 2022")
ok("Wang, M. (2022)." not in REFS,
   "and not the conference year")
ok("ECCV 2022 Workshops" in REFS,
   "while the proceedings title keeps the conference year")
ok("Cao et al. (2022)" not in THESIS,
   "no in-text citation still dates Cao et al. to 2022")
ok(THESIS.count("Cao et al. (2023)") == 3,
   "and all three in-text citations moved with it",
   f"{THESIS.count('Cao et al. (2023)')} found, expected 3")

ok("1912.01703" not in REFS,
   "the PyTorch entry does not carry the preprint's DOI",
   "the arXiv DOI resolves to arxiv.org, not to the NeurIPS volume")
ok("https://proceedings.neurips.cc/paper/2019/hash/"
   "bdbca288fee7f92f2bfa9f7012727740-Abstract.html" in REFS,
   "and gives the proceedings URL that was checked to resolve")

# Kermany's accuracy, which the deck had wrong and the thesis had right.
# 96.6% accuracy, sensitivity 97.8, specificity 97.4, AUC 99.9.
ok("96.6%, sensitivity 97.8%, specificity 97.4%, AUC 99.9%" in THESIS,
   "the comparison table gives Kermany's four reported figures")
ok("Inception-v3 at 96.6%" in THESIS,
   "and the provenance table gives the accuracy, not the AUC")
ok("accuracies above 99% on the public benchmark introduced by Kermany"
   in THESIS,
   "and above-99% is attributed to the benchmark, not to Kermany")
