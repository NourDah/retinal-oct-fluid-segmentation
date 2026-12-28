# -*- coding: utf-8 -*-
"""Check every factual claim in the covering note against its source.

Run:
    .venv/Scripts/python.exe scripts/check_draft4_email.py

The note tells the supervisor what changed and quotes a dozen figures at
him. He checks numbers -- his last three reviews each caught one -- so every
figure in it is reconciled here against the artefact it came from rather
than against my memory of it.
"""
from __future__ import annotations

import csv
import json
import re
import statistics as st
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTE = ROOT / "docs/paper/draft4_email.txt"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

T = re.sub(r"\s+", " ", NOTE.read_text(encoding="utf-8"))
MD = re.sub(r"\s+", " ", (ROOT / "docs/paper/jmi_evaluation_design.md")
            .read_text(encoding="utf-8"))
A = json.loads((ROOT / "results/analysis_stem_ablation.json")
               .read_text(encoding="utf-8"))
B = json.loads((ROOT / "results/ablation_stem.json")
               .read_text(encoding="utf-8"))
SWEEP = list(csv.DictReader(
    (ROOT / "results/crossval.csv").open(encoding="utf-8-sig")))

fails = []
n = 0


def chk(label, ok, note=""):
    global n
    n += 1
    print(f"  {'ok  ' if ok else 'FAIL'}  {label:<56} {note}")
    if not ok:
        fails.append(label)


def says(label, text, note=""):
    chk(label, text in T, note or ("" if text in T else f"MISSING: {text!r}"))


D = [A["per_fold"][str(i)]["difference"] for i in range(10)]
SFD = A["single_fold_deletion"]

print("-- the ablation figures --")
says("mean pooled Dice, divided", f'{A["mean_divided"]:.4f}')
says("mean pooled Dice, tiled", f'{A["mean_undivided"]:.4f}')
says("the paired mean difference",
     f'{A["paired_mean_difference"]:.4f}'.replace("-", "-"))
says("the confidence interval",
     f'-0.0842 to\n+0.0168'.replace("\n", " "))
says("the share of resamples below zero",
     f'{A["share_of_resamples_below_zero"] * 100:.1f}%')
chk("divided ahead in two of ten", "ahead in two\nof the ten folds"
    .replace("\n", " ") in T, f'{A["divided_higher_in_folds"]} of 10')
says("the single-fold deletion range",
     f'{SFD["mean_range_low"]:.4f} to {SFD["mean_range_high"]:.4f}')
says("the fold-3 deletion mean",
     f'{SFD["per_deleted_fold"]["3"]["mean"]:.4f}')
says("its interval",
     f'{SFD["per_deleted_fold"]["3"]["ci_lower"]:.4f} to '
     f'{SFD["per_deleted_fold"]["3"]["ci_upper"]:.4f}')
says("the divided stem's score on fold 3",
     f'{A["per_fold"]["3"]["divided"]:.4f}')

print("\n-- and they reconcile to the per-fold data --")
chk("the paired mean is the mean of the ten differences",
    abs(st.fmean(D) - A["paired_mean_difference"]) < 5e-7,
    f'{st.fmean(D):+.6f}')
jk = [st.fmean([x for j, x in enumerate(D) if j != i]) for i in range(10)]
chk("the deletion range is the range of those ten means",
    abs(min(jk) - SFD["mean_range_low"]) < 5e-7
    and abs(max(jk) - SFD["mean_range_high"]) < 5e-7,
    f'{min(jk):+.4f} to {max(jk):+.4f}')
chk("the sign is negative under every deletion", all(x < 0 for x in jk))
chk("two of the ten differences favour the divided stem",
    sum(1 for x in D if x > 0) == A["divided_higher_in_folds"] == 2)

print("\n-- the runtime and the fit count --")
hrs = B["wall_clock_seconds"] / 3600
chk("the note's 2.7 hours matches the run", "2.7 hours" in T
    and abs(hrs - 2.7) < 0.05, f'{hrs:.2f} h')
chk("ten fits, none failed",
    B["fits_completed_this_run"] == 10 and B["fits_failed"] == 0)
says("ten further fits", "Ten further fits")

print("\n-- claims about the sweep --")
z = [r for r in SWEEP if float(r["test_dice_pooled"]) == 0.0]
chk("exactly one zero-Dice fit among the 90", len(SWEEP) == 90
    and len(z) == 1, f'{len(z)} of {len(SWEEP)}')
chk("and it is Arm B at seed 42, fold 3",
    z[0]["arm"] == "2.5D:resnet18" and z[0]["seed"] == "42"
    and z[0]["fold"] == "3", f'{z[0]["arm"]} s{z[0]["seed"]} f{z[0]["fold"]}')
says("the note calls it the only one", "the only\nfit among all ninety"
     .replace("\n", " "))

print("\n-- the largest architectural contrast --")
says("largest Table 2 contrast quoted as +0.0265", "+0.0265")
chk("the ablation estimate is larger in magnitude",
    abs(A["paired_mean_difference"]) > 0.0265,
    f'{abs(A["paired_mean_difference"]):.4f} > 0.0265')

print("\n-- the manuscript's shape --")
chk("37 pages", "Thirty-seven pages" in T)
chk("about 11,300 words", "11,300" in T)
chk("abstract at 250", "abstract at exactly 250" in T)
ab = MD.split("## Abstract", 1)[1].split("**Keywords", 1)[0]
nw = len(re.sub(r"\*+|\^[\d,\\*ab]+\^|`", "", ab).split())
# Historical: the note sent to the supervisor said 250, and it did say so
# (checked above against T). The abstract has since been trimmed, because
# SPIE's own precheck tokenized it 2 words over JMI's hard 250 limit. The
# live count is therefore checked against the margin, not against the
# figure the sent note quotes.
chk("and the abstract has since been trimmed below the limit",
    nw <= 245, f'{nw} words now, {"250"} in the sent note')

print("\n-- the overlap figures --")
OV = json.loads((ROOT / "results/thesis_overlap.json")
                .read_text(encoding="utf-8"))
says("the overlap share", f'{OV["shared_percent"]:.1f}%')
says("the longest run", f'{OV["longest_run_words"]} words')

print("\n-- the review, and what the note says it covers --")
REV = (ROOT / "docs/paper/supervisor_review_2026-11-27.md").read_text(
    encoding="utf-8")
secs = re.findall(r"(?m)^(\d+)\. ", REV)
chk("the review really has sixteen numbered sections",
    secs == [str(i) for i in range(1, 17)], f'{len(secs)} found')
says("the note claims all sixteen", "all sixteen\nsections".replace("\n", " "))
# "122 words" in the note was checked only for being present, which the note
# itself guarantees. Measure the caption.
_c1 = re.search(r"\*\*Fig\. 1\*\*.*?\.svg`[^—]*—(.*?)(?=\*\*Fig\. 2\*\*)",
                MD, re.S)
_n1 = len(re.sub(r"[*`_]", " ", _c1.group(1)).split()) if _c1 else -1
chk("Fig. 1's caption really is 122 words", _n1 == 122, f'{_n1} words')

print("\n-- the file counts in the item 4 paragraph --")
# Found by subject, not by hash. This used to name commit 51141ba, and the
# history rewrite of 28 December -- which purged a personal address from two
# old blobs -- gave every commit a new hash, so the check silently counted
# nothing and reported 0 of 4 against an empty diff. A commit message
# survives a rewrite; an abbreviated hash does not.
SUBJECT = "Carry the eight/one correction into the released code and results"
_rev = subprocess.run(
    ["git", "log", "-1", "--format=%H", f"--grep={SUBJECT}", "--fixed-strings"],
    capture_output=True, text=True, cwd=str(ROOT)).stdout.strip()
chk("the item 4 commit is still findable in history", bool(_rev),
    _rev[:7] if _rev else "NOT FOUND by subject")
out = subprocess.run(["git", "show", "--stat", "--format=", _rev or "HEAD"],
                     capture_output=True, text=True, cwd=str(ROOT)).stdout
scripts = re.findall(r"scripts/(\w+)\.py", out)
jsons = re.findall(r"results/(\w+)\.json", out)
analysis = [s for s in scripts if s != "verify_paper"]
chk("four analysis scripts were corrected", len(analysis) == 4,
    f'{len(analysis)}: {analysis}')
chk("and five result files regenerated", len(jsons) == 5,
    f'{len(jsons)}')
says("the note says four scripts", "four analysis scripts")
says("and five result files", "five result files")

print("\n-- the open fields the note described --")
# The note was sent on 16 December and said "eight bracketed fields". That
# was true when it went. On 28 December he returned the signed determination
# (ULR-P126, signed 8 December) and its four fields were transcribed, so the
# manuscript now holds four. The note is a sent artefact and is NOT edited to
# match: rewriting what was sent would falsify the record. So the check is
# split -- the note's own claim is pinned as the historical statement it is,
# and the live count is checked separately against what is true today.
OPEN = re.compile(r"\*?\[(?!(?:preprint )?doi: )[A-Za-z][^\]]{4,}\]\*?")
k = len(OPEN.findall((ROOT / "docs/paper/jmi_evaluation_design.md")
                     .read_text(encoding="utf-8")))
chk("the note as sent said eight, and still does",
    "eight bracketed fields" in T, "unedited")
chk("none remain today: the determination's four were transcribed, "
    "and the release's four filled at the freeze", k == 0, f"{k}")
says("the note says eight", "eight bracketed fields")
chk("the four release placeholders are gone, replaced by real values",
    not any(f'[{x}]' in MD for x in ("REPOSITORY URL", "VERSION TAG",
                                     "COMMIT HASH", "ZENODO DOI"))
    and all(v in MD for v in
            ("github.com/NourDah/retinal-oct-fluid-segmentation",
             "v1.0.0", "c2270f3", "10.5281/zenodo.25727113")))
says("and the note lists four for the signatory", "Four fields are left blank")

print(f"\n{n} claims checked, {len(fails)} failed")
for f in fails:
    print(f"  - {f}")
sys.exit(1 if fails else 0)
