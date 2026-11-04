r"""Decide whether this repository can be made public, from the history.

WHY THIS EXISTS
---------------
The supervisor's instruction of 4 November 2026 is to publish the code with
a tagged release archived for a DOI, and to exclude the Duke images, the
masks, derived annotations, credentials and restricted files. A .gitignore
makes that true of the working tree only. Publication exposes every commit
ever made, so the question is not "is it ignored now" but "was it ever
committed", and a file removed in a later commit is still in the history and
still served by the remote.

This answers that question against `git rev-list --objects --all`, which
enumerates every blob reachable from every ref, and it exits non-zero if
anything forbidden is found. It is meant to be run immediately before
creating the remote and again before the tag.

WHAT IT CANNOT TELL YOU
-----------------------
It matches paths and file contents by signature. It cannot recognise a
patient image that was committed under an innocuous name and an innocuous
extension, so it is a check against accident and not a proof of absence.
The two substantive protections remain the .gitignore and the fact that the
conversion scripts write every dataset under data/, which has never been
tracked.

    .venv/Scripts/python.exe scripts/audit_publication.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Paths that must never appear in any commit. Each is a reason, not just a
# pattern, so a failure explains itself to whoever has to act on it.
FORBIDDEN_PATHS = [
    (re.compile(r"^data/raw/"),
     "the Duke source archives -- 195 MB of .mat files, redistribution"),
    (re.compile(r"^data/[^/]+/(images|masks|raw)/"),
     "patient B-scans or grader masks"),
    (re.compile(r"^results/predictions/"),
     "predictions AND targets; the targets are Chiu et al.'s annotations"),
    (re.compile(r"^figures/screens/"),
     "screenshots showing a real Noor Eye Hospital B-scan"),
    (re.compile(r"^users\.json$"),
     "PBKDF2-HMAC-SHA256 password hashes"),
    (re.compile(r"^\.claude/settings\.local\.json$"),
     "per-machine permission grants with absolute home paths"),
    (re.compile(r"^models/[^/]+/"),
     "trained checkpoints; weights fitted on the licensed cohort"),
    (re.compile(r"^uploads/[^/]+/"),
     "uploaded volumes, which may be patient data"),
    (re.compile(r"^sample_data/(images|masks)/"),
     "generated demo volumes, a build artefact"),
]

# Extensions that carry imaging or weights whatever they are called.
FORBIDDEN_SUFFIXES = {
    ".mat": "MATLAB volume, the Duke distribution format",
    ".dcm": "DICOM",
    ".nii": "NIfTI",
    ".npz": "array archive -- predictions, targets or volumes",
    ".npy": "array",
    ".pt": "PyTorch checkpoint",
    ".pth": "PyTorch checkpoint",
    ".ckpt": "checkpoint",
    ".h5": "HDF5 weights",
    ".tif": "image",
    ".tiff": "image",
}

# Content signatures, checked on every text blob small enough to read.
#
# These match credential VALUES, not the code that produces them. An earlier
# version matched "pbkdf2_hmac" and flagged app/auth.py, which is the module
# that computes the hashes -- a false positive of the worst kind, because a
# check that cries wolf on its own hashing code gets switched off. A stored
# hash is a long digest assigned to a field, or an encoded algorithm$cost$
# string, and nothing in the source should contain either.
SECRETS = [
    (re.compile(r"pbkdf2[_-]?sha256\$\d+\$"), "an encoded password hash"),
    (re.compile(r"(?i)\"(hash|digest|salt|password_hash|secret_key)\"\s*:\s*"
                r"\"[A-Za-z0-9+/=]{32,}\""), "a stored credential value"),
    (re.compile(r"(?i)\b(secret|password|passwd|api[_-]?key|token)\s*[:=]\s*"
                r"['\"][^'\"\s]{8,}['\"]"), "an assigned credential"),
    (re.compile(r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),
     "a GitHub token"),
    (re.compile(r"-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----"),
     "a private key"),
]

TEXT_SUFFIXES = {".py", ".md", ".txt", ".json", ".yml", ".yaml", ".cfg",
                 ".ini", ".toml", ".html", ".js", ".css", ".cff", ".sh"}


def git(*args: str) -> str:
    out = subprocess.run(("git", *args), cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    if out.returncode:
        raise SystemExit(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout


def every_blob() -> list[tuple[str, str]]:
    """(sha, path) for every blob reachable from every ref, ever."""
    seen = []
    for line in git("rev-list", "--objects", "--all").splitlines():
        sha, _, path = line.partition(" ")
        if path:                                  # trees and commits have none
            seen.append((sha, path.strip()))
    return seen


def main() -> int:
    findings: list[str] = []
    notes: list[str] = []

    blobs = every_blob()
    paths = {p for _, p in blobs}
    print(f"  {len(blobs)} blob(s) across every ref, {len(paths)} distinct "
          f"path(s)")

    print()
    print("-- paths that must never have been committed --")
    for pattern, why in FORBIDDEN_PATHS:
        hit = sorted(p for p in paths if pattern.search(p))
        label = pattern.pattern
        if hit:
            findings.append(f"{len(hit)} blob(s) at {label}: {why}"
                            f" -- e.g. {hit[0]}")
            print(f"  FAIL {label:38} {len(hit)} found")
        else:
            print(f"  ok   {label:38} never committed")

    print()
    print("-- file types that carry imaging or weights --")
    for suffix, why in sorted(FORBIDDEN_SUFFIXES.items()):
        hit = sorted(p for p in paths if p.lower().endswith(suffix))
        if hit:
            findings.append(f"{len(hit)} {suffix} blob(s) ({why}): {hit[0]}")
            print(f"  FAIL {suffix:8} {len(hit)} found: {hit[0]}")
    print(f"  ok   none of {len(FORBIDDEN_SUFFIXES)} imaging or weight "
          f"extensions appears"
          if not findings else "")

    print()
    print("-- credentials in blob contents --")
    checked = 0
    for sha, path in blobs:
        if Path(path).suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            size = int(git("cat-file", "-s", sha).strip())
        except SystemExit:
            continue
        if size > 2_000_000:
            notes.append(f"{path} at {size} bytes was not scanned")
            continue
        body = git("cat-file", "-p", sha)
        checked += 1
        for pattern, why in SECRETS:
            m = pattern.search(body)
            if m:
                # The matched text is never printed: that would put the
                # credential in a log, which is the thing being prevented.
                findings.append(f"{why} in {path} at blob {sha[:10]}")
                print(f"  FAIL {path}: {why}")
    print(f"  {checked} text blob(s) scanned")

    print()
    print("-- the working tree, as a second opinion --")
    for name in ("users.json", ".claude/settings.local.json"):
        on_disk = (ROOT / name).exists()
        ignored = name in git("status", "--ignored", "--porcelain")
        print(f"  {name}: on disk {on_disk}, ignored by git {ignored}")
        if on_disk and not ignored:
            findings.append(f"{name} exists and git does not ignore it")
    untracked = [l[3:] for l in git("status", "--porcelain").splitlines()
                 if l.startswith("??")]
    if untracked:
        print(f"  {len(untracked)} untracked path(s) that a careless "
              f"'git add -A' would commit:")
        for u in untracked[:10]:
            print(f"     {u}")

    print()
    if notes:
        for n in notes:
            print(f"  note: {n}")
    if findings:
        print(f"  NOT PUBLISHABLE -- {len(findings)} finding(s):")
        for f in findings:
            print(f"    - {f}")
        print()
        print("  A blob in the history cannot be removed by deleting the "
              "file. It needs the history rewritten (git filter-repo) or a "
              "fresh repository created from the current tree.")
        return 1

    print("  PUBLISHABLE: no forbidden path, file type or credential appears "
          "in any commit on any ref.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
