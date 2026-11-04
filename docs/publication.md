# Publishing the repository, and archiving it for a DOI

The supervisor's instruction of 4 November 2026: publish under the first
author's GitHub account, identify both authors and Lebanese University
clearly, create a fixed tagged release, and archive that release through
Zenodo to obtain a permanent DOI. Exclude the Duke images, masks, derived
annotations, credentials and restricted files.

Every step below is one the author runs. Nothing here has been done.

## Why the order matters

Zenodo mints the DOI from a GitHub *release*, and it only sees releases
created after the repository is connected to it. Connecting afterwards does
nothing for a tag that already exists, so the sequence is: audit, publish,
connect Zenodo, then tag. Reversing the last two is the common mistake and
costs a second tag.

## 1 — Audit before the remote exists

```bash
.venv/Scripts/python.exe scripts/audit_publication.py
```

This reads every blob reachable from every ref, not the working tree, because
publication exposes the whole history and a file deleted in a later commit is
still served by the remote. It exits non-zero on any forbidden path, any
imaging or checkpoint file type, or any credential value, and it prints what
it found without printing the credential itself.

Run as of 4 November 2026: 912 blobs, 250 distinct paths, nothing forbidden.
The Duke archives, the images, the masks, `results/predictions/`,
`figures/screens/`, `users.json` and the local settings have never been
committed on any ref.

**If it ever fails**, deleting the file does not fix it. The history needs
rewriting with `git filter-repo`, or a fresh repository created from the
current tree with no history at all. Do not publish and tidy afterwards: a
public commit is assumed to have been cloned.

## 2 — Fill the three fields that are still placeholders

| Where | Placeholder | Becomes |
| --- | --- | --- |
| `CITATION.cff` | `repository-code: https://github.com/OWNER/REPO` | the real URL |
| `CITATION.cff` | no `doi:` field | the Zenodo **concept** DOI, after step 5 |
| `docs/paper/jmi_evaluation_design.md` §5 | `[repository URL to be inserted]` | the real URL |

Neither author has a confirmed ORCID. The submission checklist records that
ORCID is encouraged and not required by the journal, but Zenodo deposits are
easier to attribute correctly with one, so registering at orcid.org before
step 5 is worth the five minutes. Add `orcid:` lines to `CITATION.cff` if so.

Use the **concept** DOI in the citation file and the paper — the one that
always resolves to the newest version. The version DOI pins release v1.0.0
and goes stale the moment there is a v1.0.1.

## 3 — Create the repository and push

Create it empty on GitHub, under the first author's account, then:

```bash
git remote add origin https://github.com/OWNER/REPO.git
```

```bash
git push -u origin master
```

Points worth settling as you create it:

- **Public from the start.** A repository that is private first and public
  later still publishes its whole history when it flips.
- **Name it for the paper, not the app.** `oct-evaluation-design` reads better
  from a reference list than `m2-thesis-web-app`.
- **Description**: one line naming both the finding and the cohort.
- Do **not** let GitHub add a licence, a README or a `.gitignore` — all three
  exist here and an auto-generated one creates a merge on the first push.

## 4 — Connect Zenodo, before tagging

Sign in at zenodo.org with GitHub, authorise it, then flip the switch for this
repository on the GitHub tab. Zenodo then watches for releases.

## 5 — Tag the release, which is what gets archived

```bash
git tag -a v1.0.0 -m "Version accompanying the JMI submission"
```

```bash
git push origin v1.0.0
```

Then publish a GitHub *Release* from that tag — Zenodo archives releases, not
bare tags. Zenodo reads `CITATION.cff`, so both authors and the affiliation
come across without being retyped; check the deposit before publishing it, and
correct the author order there if GitHub's own metadata has overridden it.

A tag is a fixed point and the paper will cite it. If anything needs changing
after the DOI exists, make a v1.0.1 rather than moving v1.0.0: a moved tag
breaks the archive's claim to be a fixed record, which is the only reason for
archiving it.

## What is deliberately not in the repository

Stated here because the paper's data-availability sentence promises it, and
because a reader who finds the directories empty should find the reason
beside them rather than assume an oversight.

- **The Duke diabetic macular edema cohort** (`data/raw/`, `data/*/images/`,
  `data/*/masks/`). Obtained from its publishers under their terms. Both the
  B-scans and the grader annotations are theirs to distribute.
- **The Noor Eye Hospital cohort.** Same.
- **`results/predictions/`** — the sweep's retained predictions. These were
  saved on the supervisor's instruction so any statistic could be recomputed
  without refitting, and they are preserved outside git. They are excluded
  because each file holds a `target` array, which is a Duke grader annotation.
- **Model checkpoints** (`models/`). Weights fitted on a licensed cohort are a
  derivative of it.
- **`figures/screens/`** — application screenshots, which render a real Noor
  B-scan. Showing one as a thesis figure is ordinary academic use; committing
  it is redistribution.
- **`users.json`** — PBKDF2-HMAC-SHA256 password hashes.

What *is* committed is every derived file that carries no pixels and no
identifiers: the frozen design and its amendment log, the conversion and audit
manifests with their checksums, the per-subject statistics, and every per-fit
result file behind every number in the paper.
