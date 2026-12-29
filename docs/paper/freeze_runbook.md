# Freeze, archive and submit — the runbook

Written 16 December 2026, against the supervisor's instruction of the same
day: *finish the ethics determination, freeze the repository, generate the
Zenodo DOI, perform the JMI formatting precheck, run iThenticate, perform one
final consistency audit, submit.*

The steps below are in dependency order. Three of them cannot be done from
this machine by me, and they are marked **YOU** or **HIM**. Nothing after a
blocked step can start until it clears.

---

## The circularity, resolved first

The manuscript cites a repository release by URL, tag, commit and DOI — and
the manuscript lives in that repository. It cannot cite the commit that
contains it.

It does not need to. What is archived and cited is the **code, protocol and
per-fit results** at the frozen commit. The four citation fields are filled in
afterwards, which makes a later commit. That later commit is not the cited
one, and does not need to be: the archive is immutable and complete for its
purpose, which is to let a reader recompute every number in the paper.

So: freeze, mint, then fill. Do not try to make the archive contain its own
DOI.

---

## 1. The ethics determination — **DONE, 28 December 2026**

He returned it signed: reference **ULR-P126**, dated **08/12/2026**,
issued as *Associate Professor - MIS department*. His operative wording is
transcribed into the manuscript's *Use of Human Participants* section,
quoted rather than paraphrased, with consent recorded as **not applicable**
(his Part 4 says the requirement does not arise) rather than waived. Open
fields: eight → four.

Two things outstanding from it: **Part 3, the applicant's declaration, is
still unsigned** — sign it and reissue the PDF; and the signed PDF is
**gitignored and must never be committed**, because publishing this
repository publishes every blob in its history and a signature cannot be
withdrawn afterwards.

~~Blocking everything.~~ Originally:

Blocking everything. `docs/paper/Determination - for signature.docx` needs:

| Field | Who supplies it |
| --- | --- |
| The role and office under which he issues it | Dr. El Moussaoui |
| The exact operative wording of the determination | Dr. El Moussaoui |
| Its reference number, if he assigns one | Dr. El Moussaoui |
| The date of signature | Dr. El Moussaoui |

Then transcribe the operative wording into the manuscript's *Use of Human
Participants* section **verbatim, not paraphrased**, replacing the bracketed
placeholder. His item 1 is explicit about that.

That closes four of the eight open bracketed fields.

---

## 1b. History rewrite — **DONE, 28 December 2026**

Before the first push, while it was still free to do, `git filter-repo
--replace-text` purged a personal mailbox from the two old blobs of
`scripts/make_references.py` that carried it as a Crossref User-Agent
contact. 167 commits preserved, the `phase1-freeze` tag preserved, working
tree unchanged, `git fsck` clean, and zero commits still containing the
string. A full backup bundle of the pre-rewrite history was written first to
`C:/Users/Lenovo/Desktop/m2-thesis-backup-before-rewrite.bundle` and verified
as a complete history; keep it until the push has succeeded.

**The supervisor's address was deliberately NOT purged.** `--replace-text`
rewrites every blob including the current ones, so purging it would have
stripped it from the manuscript's *Address all correspondence to* line, which
JMI prints and requires. It stays, and it is published in the paper in any
case.

Two consequences of the rewrite, both fixed: `check_draft4_email.py` named
commit `51141ba` by hash and silently counted an empty diff afterwards — it
now finds that commit by its subject line, which survives a rewrite; and the
checklist cited `e8d636a`, now `3357aa1`.

**Commit author metadata — DONE, 28 December 2026.** GitHub account
`NourDah` (numeric id 374841947) was created, and a second `git
filter-repo --mailmap` run put every author and committer entry on the
account's no-reply address. 338 entries, all now that address; 169
commits; tag preserved; `git fsck` clean. The repository's local
`user.email` is set to the same address so the next commit does not
reintroduce the old one.

That rewrite renumbered every commit a second time, so the two hashes the
tracker cites changed again — now `e76be82` and `eddf4cb`, quoted there
with their subject lines. `verify_paper.py` now resolves every hash the
tracker quotes, so a dangling pointer fails instead of sitting there.

**No further rewrites.** Each one renumbers everything. The next step is
the push.

---

## 2. Freeze the repository — **YOU** for the remote, then me

There is no git remote. Creating the account and the repository is yours;
pushing is publishing, so it is also yours to authorise.

Before anything is pushed, run:

```powershell
.venv\Scripts\python.exe scripts/check_release_ready.py
```

It checks the eleven contents his item 1 enumerates, and three safety
properties whose failure cannot be undone once the repository is public: that
no patient image, credential or restricted artefact is in the working tree, in
**any commit in history**, or among the images ever committed. Publishing a
repository publishes every blob ever committed — deleting a file does not
remove it.

All three pass. The check prints how many objects it scanned and how many
images have ever been committed — at the time of writing, 20 images, every
one a generated chart or schematic and none a scan. The object count rises
with every commit, so read it from the run rather than from here.

Then, once the remote exists:

```powershell
git remote add origin https://github.com/<your-username>/retinal-oct-fluid-segmentation.git
```

```powershell
git tag -a v1.0.0 -m "Release archived at Zenodo and cited by the JMI manuscript"
```

```powershell
git push origin master --tags
```

The branch is `master`, not `main`. Git Credential Manager is installed and
configured as the credential helper, so the first push opens a browser
window to sign in to GitHub; there is no personal access token to create.

The repository must be **public** before the Zenodo step — Zenodo's GitHub
integration does not see private repositories.

---

## 3. Zenodo — **YOU**

Zenodo mints the DOI from a GitHub release, so this follows step 2.

1. Sign in to Zenodo with the GitHub account, under **GitHub** in the
   settings, and switch the repository on. It must be enabled *before* the
   release is published, or Zenodo will not see it.
2. On GitHub, publish a release from the `v1.0.0` tag.
3. Zenodo deposits automatically and mints two DOIs. **Cite the concept
   DOI** — the one that always resolves to the latest version — not the
   version DOI of this single release.

`.zenodo.json` in the repository root supplies the metadata: title, authors,
affiliations, licence, keywords, and a description that states plainly that
the archive contains no retinal imaging data. It is already consistent with
`CITATION.cff` — the titles are character-identical, and neither carries an
e-mail address.

After the DOI exists, fill in:

- `CITATION.cff` — replace `https://github.com/OWNER/REPO`, and add the
  concept DOI as a `doi:` key
- the manuscript — `[REPOSITORY URL]`, `[VERSION TAG]`, `[COMMIT HASH]`,
  `[ZENODO DOI]`
- the cover letter — `[repository URL]`, and `[date of submission]`, which
  is filled on the day it goes

That closes the remaining four bracketed fields. The build gate will then let
`--submission` produce the uploadable copy.

---

## 4. Formatting precheck — **YOU**

`https://www.penelope.ai/journals/spie/jmi`, free for SPIE authors. It wants a
DOCX. His item 1 asks for it *after* the scientific corrections, on the final
clean build, then a PDF inspected page by page.

Build the submission copy:

```powershell
.venv\Scripts\python.exe docs/make_paper_docx.py --submission --out "docs/paper/JMI manuscript - submission.docx"
```

It refuses to build while any bracketed field is open, so this cannot run
before steps 1 and 3 are done. That refusal is the point.

Build the letter the same way, and only this way:

```powershell
.venv\Scripts\python.exe docs/make_paper_docx.py --src docs/paper/cover_letter.md --out "docs/paper/Cover letter - submission.docx" --style letter --submission
```

Without `--submission` the letter still carries its internal note to the
supervisor — "Draft for the supervisor's approval ... Not to be sent
until ..." — which would go to the editor-in-chief at the top of the first
page. The flag drops it, and refuses to build while the letter's own three
fields are open.

**Done, 28 December 2026.** The submission copy was uploaded with the
author's explicit authorisation, under the first author's university
address rather than a personal one. The report is returned by e-mail from
the precheck service's own contact address. Neither address is recorded
here: this file is published, and `check_release_ready.py` fails the
release if an address-shaped string appears outside the few documents
that must carry one.

The form's last step is a terms agreement, and the author accepted it
rather than having it accepted for them. The clause worth knowing: content
uploaded carries a worldwide, **irrevocable**, royalty-free, sub-licensable
licence to reproduce and store — but publication needs the author's
specific consent, which is the part that matters for an unpublished
manuscript.

### Submission: 29 December 2026

The cover letter is dated 29 December 2026 and the first author performs the
upload. The two are not the same role and the distinction matters on the
form: the manuscript names Dr. El Moussaoui as corresponding author and
prints his address for correspondence, so the submitting author and the
corresponding author differ, and the form must be filled to say so rather
than defaulting to whoever is signed in.

What goes up:

| File | Purpose |
|---|---|
| `JMI manuscript - submission.pdf` | The merged PDF the journal requires at initial submission, figures and tables in-line |
| `Cover letter - submission.pdf` | The separate cover letter the guidelines require |
| `JMI manuscript - submission.docx` | Held back for first revision, when an editable file and individual figure files are requested |

Both PDFs are produced by `scripts/export_pdf.ps1` from the `.docx` builds
and are not tracked, for the reason that directory `docs/build/` was deleted:
a generated file nothing verifies goes stale quietly.

### Submitted

Lodged 29 December 2026 through SPIE's Author Hub at `jmi.msubmit.net`.

| | |
|---|---|
| Manuscript number | **JMI-260886P-1** |
| Type and category | Research Paper; Image Perception, Observer Performance, and Technology Assessment |
| Corresponding author, submission and review | Nour Moustapha Daher |
| Corresponding author, post-publication | Ali El Moussaoui, as the title page prints |
| Open access | Declined. Green open access, which SPIE provide free: deposit permitted immediately, no embargo. Gold was 1,675 USD against no funding. |
| Associate editors preferred | Chen, Myers, Astley Theodossiadis, Kupinski, Gavrielides |
| Reviewers suggested | Bogunović (Vienna), Hanbury (TU Wien), Isensee (DKFZ) — each drawn from the reference list |

SPIE's form splits the corresponding-author role in two, which is why the
submitting author and the printed contact can differ without the record
contradicting the manuscript. Review correspondence reaches the first author;
readers of the published paper are directed to the second.

Two of the form's answers are worth recording because they were judgement
calls, not transcription. Human or animal involvement was answered **no**, on
the determination's own wording that the study "does not constitute research
involving human participants for the purposes of institutional review";
answering yes would have put the form at odds with the signed instrument.
Prior publication was answered **no**: the thesis is neither a proceedings
paper nor a journal article, and the cover letter discloses the relationship
to it in writing regardless.

The signed determination was not uploaded. Nothing asked for it, the
manuscript quotes its operative wording and cites ULR-P126, and an
unrequested upload would attach a signed document to the submission record.

### The report, and what was done about it

25 checks: 16 passed, 9 failed, every one of them marked optional. Only
one was a real breach of a JMI rule.

| Flag | Verdict |
|---|---|
| Abstract exceeds the word limit (252) | **Real.** JMI's maximum is 250 and a whitespace split put us at exactly 250, so we were sitting on the limit and failing another counter. Trimmed to 243. |
| No ethical review board named | False positive by design. There is no board; the Use of Human Participants section says so and gives the determination instead. |
| No ethical approval received | Same. The section states approval was not required and why. |
| No abbreviated title | Not a JMI requirement. "Parts of a Manuscript" asks for no running head. |
| No word count | Not a JMI requirement either. |
| No ORCID for each author | Strongly encouraged, not required, and linked on the submission form rather than in the manuscript. Register before submitting. |
| No section called "Funding" | JMI combines it as "Acknowledgments/Funding Sources". Absence of funding is stated in both Disclosures and Acknowledgments. |
| Figures not in this file | False negative. Four PNGs are genuinely embedded; the tool cannot see images. |
| Use the same author information when you submit | Advisory, not a finding. |

The report is generic to journals rather than specific to JMI, so it
misses requirements JMI does make. Those were checked by hand against
"Parts of a Manuscript" and all hold: line numbers and page numbers are
present, there are no footnotes, the abstract is structured in the four
required parts, keywords number six against a 3-to-6 rule, and both
biographies are inside the 75-word limit at 65 and 69.

One judgement call is recorded rather than acted on. JMI reserves bold
and italic for math, and the manuscript uses bold in three ways: run-in
headings in the limitations and availability sections, volume numbers in
the reference list, and two term definitions on first use. The first two
are house style that typesetting expects; only the two definitions could
be read as emphasis. Approved text was not restyled for this.

---

## 5. iThenticate or Turnitin — **YOU**

Needs an institutional account, which I have no access to. Note what it is
and is not: it is a similarity check against *published literature*. The
self-overlap with the thesis is a separate, already-measured quantity — 4.2%
of eight-word sequences, longest verbatim run 32 words, by
`scripts/measure_thesis_overlap.py` — and the cover letter discloses the
derivation without quoting a figure.

Expect the thesis to surface if it has been deposited anywhere indexed. That
is disclosed, not concealed.

---

## 6. Final consistency audit — me, last

Run after every field is filled and before the upload:

```powershell
.venv\Scripts\python.exe scripts/verify_paper.py
```

```powershell
.venv\Scripts\python.exe scripts/final_consistency_audit.py
```

Note that several checks in `verify_paper.py` currently assert the bracketed
fields are **still open**. Once they are filled those checks must be inverted
to assert the real values — tell me when you have the DOI and I will do it in
the same pass. A checker that still demands a placeholder after the
placeholder is gone is a checker that will fail for the wrong reason, and the
temptation then is to delete it.

---

## 7. Submit — **YOU and HIM**

He is corresponding author. The submission form will want:

- the topical section — still not chosen; the list has not been seen
- ORCIDs for both authors — his is still outstanding, yours needs registering
- an optional 200-word plain-language summary
- suggested reviewers, if wanted — three names at neither author's
  institution, none a recent collaborator. The cover letter has a bracketed
  slot for them that is currently empty, and leaving it empty is fine.

The bundle: manuscript PDF, supplementary, cover letter, and the signed
determination held ready in case the editorial office asks.

---

## Housekeeping when it goes

`docs/paper/sent/` holds draft 3. When draft 4 is sent, move it and its
supplementary there, so there is never a second near-identical manuscript
beside the current build. `verify_paper.py` enforces exactly one
`JMI manuscript - draft *.docx` in `docs/paper/` for that reason.
