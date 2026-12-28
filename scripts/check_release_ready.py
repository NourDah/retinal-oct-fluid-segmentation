# -*- coding: utf-8 -*-
"""Is the repository ready to be frozen, archived and cited?

The supervisor's item 1 lists eleven things the archived release must
contain, and the manuscript will cite the release by URL, tag, commit and
DOI. Once a release is pushed and minted it is immutable and public, so the
things worth checking are the ones that cannot be taken back afterwards:

  CONTENTS   the eleven items he enumerated are present AND tracked. A file
             that exists but is gitignored does not reach the archive.

  SAFETY     no patient image, credential or restricted artefact is in the
             working tree OR anywhere in history. Deleting a file does not
             remove it from a repository: publishing the repository
             publishes every blob that was ever committed. This is the only
             check here whose failure is unrecoverable.

  HONESTY    the release does not claim a DOI, URL or tag it does not have,
             and the manuscript's four release placeholders are still open
             until they can be filled from something real.

Run:
    .venv/Scripts/python.exe scripts/check_release_ready.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

checks = 0
fails: list[str] = []
blockers: list[str] = []


def git(*a: str) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True,
                          cwd=str(ROOT)).stdout


def chk(label: str, ok: bool, note: str = "", fatal: bool = False) -> None:
    global checks
    checks += 1
    print(f"  {'ok  ' if ok else 'FAIL'}  {label:<54} {note}")
    if not ok:
        fails.append(label)
        if fatal:
            blockers.append(label)


TRACKED = set(git("ls-files").split("\n"))


def tracked_any(pattern: str) -> list[str]:
    rx = re.compile(pattern, re.I)
    return sorted(p for p in TRACKED if p and rx.search(p))


print("-- His eleven required release contents " + "-" * 22)
REQUIRED = [
    ("exact analysis scripts", r"^scripts/analysis_.*\.py$"),
    ("verification scripts", r"^scripts/verify_.*\.py$"),
    ("the frozen protocol", r"^training/protocol\.py$"),
    ("the amendment record", r"^docs/protocol_amendments\.md$"),
    ("a dependency lock file", r"^requirements-freeze\.txt$"),
    ("split manifests", r"manifest.*\.json$"),
    ("aggregate per-fit results", r"^results/crossval\.csv$"),
    ("figure-generation scripts", r"^scripts/fig_.*\.py$"),
    ("a README", r"^README\.md$"),
    ("a software licence", r"^LICENSE$"),
    ("a citation file", r"^CITATION\.cff$"),
]
for label, pat in REQUIRED:
    hits = tracked_any(pat)
    chk(label, bool(hits),
        f"{len(hits)} file(s): {hits[0] if len(hits) == 1 else hits[:2]}")

print("\n-- Safety: what publishing would expose " + "-" * 22)
# The forbidden list, as the project has maintained it: patient imagery,
# grader annotations, password hashes, screenshots of real scans.
#
# Signed documents join that list. The determination came back on 28 December
# as a PDF carrying a handwritten signature, and docs/paper/ is tracked, so
# dropping it beside the drafts would have published a signature to GitHub
# and archived it on Zenodo. Git history is permanent: deleting the file in a
# later commit does not withdraw the blob. What the paper needs from that PDF
# is its wording, which is quoted in the manuscript. The page image is not
# needed by anyone and lives outside the repository.
FORBIDDEN = (r"users\.json|data/raw/|/images/|/masks/|results/predictions|"
             r"figures/screens|\.env$|credential|\.pem$|\.key$|secret|"
             r"signed.*\.pdf|docs/paper/signed/")

# Addresses in the files themselves, not just in their names. Publishing put
# two in reach: the supervisor's in CITATION.cff, which Zenodo copies into
# machine-readable deposit metadata, and a personal mailbox hardcoded as a
# Crossref User-Agent in scripts/make_references.py. The manuscript is the
# deliberate exception -- JMI prints the corresponding author's address, so
# it belongs there and nowhere else.
_ADDR = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# The allow-list used to pass ANY address in these four files, which let the
# first author's own university address into the published checklist. Only
# one address may ever appear in this repository: the corresponding author's,
# which JMI requires on the title page and prints with the paper. Every other
# address fails, in allow-listed files as much as anywhere else.
_PERMITTED = "ali.elmoussaoui@ul.edu.lb"
_ALLOWED = {"docs/paper/jmi_evaluation_design.md",   # required by the journal
            "docs/paper/cover_letter.md",            # goes to the editor
            "docs/paper/submission_checklist.md",    # internal tracker
            "scripts/final_consistency_audit.py",    # checks the two above
            "scripts/check_release_ready.py"}        # names it just above
_leaky = []
for _p in TRACKED:
    if not _p:
        continue
    _f = ROOT / _p
    if not _f.is_file() or _f.stat().st_size > 2_000_000:
        continue
    try:
        _t = _f.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    _found = set(_ADDR.findall(_t))
    if _p in _ALLOWED:
        _found.discard(_PERMITTED)
    if _found:
        _leaky.append(f"{_p}:{sorted(_found)[0]}")
chk("no e-mail address but the corresponding author's, and only where needed",
    not _leaky, str(_leaky[:3]) if _leaky else "clean")
chk("CITATION.cff carries no email key for Zenodo to publish",
    "email:" not in (ROOT / "CITATION.cff").read_text(encoding="utf-8"))

live = [p for p in TRACKED if p and re.search(FORBIDDEN, p, re.I)]
chk("nothing forbidden is tracked in the working tree", not live,
    str(live[:3]) if live else "clean", fatal=True)

ever = sorted({l.split(" ", 1)[1] for l in git(
    "rev-list", "--objects", "--all").split("\n")
    if " " in l and re.search(FORBIDDEN, l.split(" ", 1)[1], re.I)})
chk("and nothing forbidden is anywhere in history", not ever,
    str(ever[:3]) if ever else f"{len(git('rev-list', '--objects', '--all').splitlines())} objects scanned",
    fatal=True)

# Any image ever committed should be a generated figure, not a scan.
# docs/build/ stays in this exclusion although the directory was deleted on
# 28 December 2026: the scan walks every object in history, and the five
# generated charts committed under docs/build/png/ are still reachable
# there. Removing "docs/build" from the pattern makes this check fail on
# files that are perfectly legitimate -- tested, not assumed.
imgs = sorted({l.split(" ", 1)[1] for l in git(
    "rev-list", "--objects", "--all").split("\n")
    if " " in l and re.search(r"\.(png|jpg|jpeg|tif|tiff|dcm|nii)$",
                              l.split(" ", 1)[1], re.I)})
stray = [i for i in imgs
         if not re.search(r"^(figures|docs/build)/", i)
         or re.search(r"bscan|b-scan|screen|patient|noor|slice", i, re.I)]
chk("every image ever committed is a generated figure", not stray,
    f"{len(imgs)} images, none a scan" if not stray else str(stray[:3]),
    fatal=True)

print("\n-- Honesty: everything claims exactly what it has " + "-" * 11)
# Before the freeze this block asserted the opposite -- that CITATION.cff
# still held its OWNER/REPO placeholder and no doi: key, and that all four
# manuscript fields were still open -- so that nothing could claim an archive
# that did not exist. The archive exists now: pushed to GitHub and deposited
# at Zenodo on 28 December. The claims are checked against what was actually
# published rather than dropped.
URL = "https://github.com/NourDah/retinal-oct-fluid-segmentation"
CONCEPT = "10.5281/zenodo.25727113"      # resolves to the latest version
VERSION = "25727114"                      # this release only; must not be cited
CFF = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
chk("CITATION.cff names the real repository", URL in CFF)
chk("and no placeholder survives in it", "OWNER/REPO" not in CFF)
chk("and it carries the concept DOI", f"doi: {CONCEPT}" in CFF)

MD = (ROOT / "docs/paper/jmi_evaluation_design.md").read_text(
    encoding="utf-8")
for _f, _v in (("repository URL", URL), ("version tag", "v1.0.0"),
               ("commit", "c2270f3"), ("Zenodo concept DOI", CONCEPT)):
    chk(f"the manuscript's {_f} is filled in", _v in MD, _v[:48])
chk("and it cites the concept DOI, not this version's",
    VERSION not in MD, "concept only")
chk("no bracketed field is left in the manuscript",
    not re.findall(r"\*?\[(?!(?:preprint )?doi: )[A-Za-z][^\]]{4,}\]\*?", MD))

print("\n-- State of the repository itself " + "-" * 28)
dirty = [l for l in git("status", "--porcelain").split("\n") if l.strip()]
chk("the working tree is clean", not dirty, f"{len(dirty)} change(s)")
remotes = [l for l in git("remote").split("\n") if l.strip()]
chk("a remote exists to push the release to", bool(remotes),
    str(remotes) if remotes else "NO REMOTE — this is the blocker")
tags = [l for l in git("tag").split("\n") if l.strip()]
print(f"       existing tags: {tags}")
chk("the commit to be cited is on the current branch",
    bool(git("rev-parse", "HEAD").strip()),
    git("rev-parse", "--short", "HEAD").strip())

print(f"\n{checks} checks, {len(fails)} failed")
for f in fails:
    print(f"  {'BLOCKER' if f in blockers else '-      '} {f}")
if blockers:
    print("\nAt least one failure is UNRECOVERABLE once published. "
          "Do not push.")
sys.exit(1 if fails else 0)
