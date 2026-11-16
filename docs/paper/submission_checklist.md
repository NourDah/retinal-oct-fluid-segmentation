# JMI submission checklist

Built from the Journal of Medical Imaging author guidelines (policy sections),
the SPIE Guidelines for Ethical Publishing, and the supervisor's notes of
30 October 2026. Items marked **BLOCKER** must be resolved before the
manuscript can be submitted at all.

## Blockers

- ~~**Figs 1 to 3 are the thesis artwork, not journal artwork.**~~ **Resolved.**
  `scripts/fig_journal.py` now draws journal variants of all three, from the
  same result files, with no embedded title, no commentary and no conclusion.
  Fig. 3's series are labelled by what they are -- "an unseen patient" against
  "held-out slices from training patients" -- rather than "leaky", which the
  manuscript's own Secs. 3.3, 4.1 and 5 refuse. All four figures in the built
  `.docx` are now journal variants, and caption-to-image pairing was
  re-verified inside it.

  Two further faults were found in the redraw and fixed:

  - **Fig. 1's caption described a partition the figure never drew.** The
    caption promises "the two evaluation sets drawn from one fold" and the
    twenty-per-cent split; the thesis figure showed only patient roles. The
    journal variant draws the 71 / 11 / 17 / 11 partition of the 110
    annotated slices, derived from `audit/duke_audit.csv` rather than typed in.
  - **The leakage figure drew one patient outside its own axis** -- in the
    thesis as well as here. The y range was written in by hand as 0.50 to
    0.85 and the lowest per-patient Dice is 0.4002, so that patient's point
    landed in the footnote, across the printed confidence interval. The range
    is now derived from the data in `figures/make_figures.py` (`_dice_axis`),
    which both figures use, so it cannot drift from the results again. The
    thesis figure and its PNG have been regenerated.

| # | Item | What is required | State |
| --- | --- | --- | --- |
| 1 | **Human-participants statement** | A statement identifying the institutional oversight or licensing body that approved the study, plus confirmation that informed consent was obtained or waived by that body. | **THE ONLY REMAINING BLOCKER, and the route below is closed as of 16 November 2026** — see *The determination will not be sought* at the foot of this file. The signed-determination plan is kept for the record, not as the plan: one document went to the Faculty as `determination.md`, built as *Determination - for signature.docx*, Part 3 the applicants' declaration signed by Daher and El Moussaoui, Part 4 the Faculty's determination signed by Dr. Said Hussein as Director, determining that the study is not research with human participants so that approval and consent do not apply. SPIE's consent limb is conditional on human participants and therefore does not bite either way. |
| 2 | Authorship agreed in writing | Authorship and order discussed and agreed, preferably in writing, before submission. | **Settled.** Supervisor's note 2: Daher first author, El Moussaoui corresponding and senior author, on the documented contributions. Applied to the manuscript. Keep his written note as the record. |
| 3 | Coauthor review | Every coauthor must have the opportunity to review the manuscript before submission. | **In progress.** Supervisor's note 3 requires his written approval of the final version before submission. The bundle below is what he asked for. |
| 4 | AI disclosure confirmed by the authors | Which AI tool was used and how, in Materials and Methods. SPIE's ethics page additionally asks that the prompts be described. | **Drafted to his note 7** in Sec. 2.8: what the tool did, the four kinds of prompt, what it did *not* do, and the authors' verification of every reference, value, analysis and interpretation, with full responsibility accepted. Both authors must read it and confirm it describes what actually happened. |

## Required statements — all now present

| Item | Requirement | State |
| --- | --- | --- |
| Disclosures | A **Disclosures** header **before** the Acknowledgments. | Present and correctly placed. |
| Funding | Sources of financial support, or a statement that there were none. | His wording, verbatim: "This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors." |
| CRediT roles | Each contributor assigned one or more of the 14 roles; published with the article. | His note 4, applied exactly. Daher: software, formal analysis, investigation, data curation, validation, visualization, writing – original draft, methodology (shared). El Moussaoui: conceptualization, supervision, project administration, validation, writing – review and editing, methodology (shared). No funding acquisition. |
| Code and data availability | Expected practice. | Drafted. **Needs the repository URL**, and a decision on whether the repository becomes public. The frozen design document is now in the repository as `docs/frozen_design.md`, carrying the hypotheses, the frozen experiment table, all four amendments and all three factual corrections. Calendar dates and the programme's own review and scheduling record are omitted from it by decision. `docs/protocol_amendments.md` has been stripped the same way and keeps every amendment and correction in full substance; only two numerals left it, both from the superseded sign-off line. The availability sentences name the design document rather than listing the log separately. **The supervisor's call, and it turns on how the repository is published:** the dated copy is recoverable from commits `d5922a3` and `e8d636a`, so publishing with history publishes the dates and the approvals regardless and the stripping is cosmetic. Publishing a fresh snapshot without history makes it effective. Keeping the record is the third option and the strongest for the pre-registration claim, since dates are what evidence the ordering. Nothing is published yet — there is no remote — so all three are still open. |
| Corresponding author | One named, with an address for correspondence. | El Moussaoui named. **Needs his institutional e-mail address.** |
| ORCID | Encouraged, not required. | Register at orcid.org if either author lacks one. |
| Prior publication | Any prior or concurrent appearance must be disclosed at submission. | Not a proceedings paper. The thesis deposit **is** disclosed, in the cover letter. Overlap with the thesis currently measures 8.7% of 8-word sequences, longest verbatim run 33 words — ordinary for a derived paper, and declared rather than discovered. |

## Scientific positioning — his note 6

He required that the +0.1098 never be attributed to slice-level leakage alone,
because the compared evaluation sets also differ in aggregation breadth and
equal slice weighting reverses the contrast, and that the qualification be
central in the title, abstract, methods, results and discussion. Where it now
sits:

| Place | What it says |
| --- | --- |
| Title | "Evaluation independence and aggregation choices move reported segmentation accuracy further than the tested architectural differences" |
| Abstract, Results | "That figure is not attributable to patient non-independence alone … an asymmetry worth +0.1369" |
| Abstract, Conclusions | "The two are not separable in this design, which is itself the finding" |
| Sec. 2.4 | A fourth stated property of the design: the sets differ in pooling breadth, 17 slices from eight patients against 11 from one, and the design cannot separate the two effects |
| Sec. 3.2 | A closing paragraph: +0.1098 is the size of both changes together, not of either alone |
| Sec. 3.3 | "What this experiment measures is the joint effect of evaluation independence and aggregation" |
| Sec. 4.1 | The leakage reading refused outright, with the +0.1369 decomposition |
| Sec. 4.3 | The limitation retitled "The two evaluation decisions are not separable here" |
| Sec. 5 | "The +0.1098 is not a measurement of leakage: the pooling asymmetry between the two evaluation sets exceeds it" |

## The bundle he asked for (note 3)

| Item | File |
| --- | --- |
| Manuscript, Word | `docs/paper/JMI manuscript - draft 2.docx` — 20 pp., double-spaced, line-numbered |
| Manuscript, source | `docs/paper/jmi_evaluation_design.md` |
| Figures, original vector | `figures/fig-nested-cv.svg`, `fig-leakage.svg`, `fig-aggregation-journal.svg`, `fig-paired-h1.svg` |
| Figures, raster | `figures/png/` — the same four at ~1800 px wide |
| Tables | Tables 1–4, in the manuscript after the references |
| Cover letter | `docs/paper/cover_letter.md` → *Cover letter - draft.docx* |
| Ethics determination | `docs/paper/determination.md` → *Determination - for signature.docx*. One combined form: the applicants declare and sign in Part 3, the Faculty determines and signs in Part 4. The earlier separate request, `docs/paper/ethics_determination.md`, is superseded by it and kept only as the record of what was first sent to the supervisor. |
| Data and code availability | In the manuscript, after Disclosures |
| Funding, disclosures, CRediT | In the manuscript, after the Conclusion |
| Supplementary material | `docs/paper/supplementary.md` → *JMI supplementary - draft 3.docx*, two pages. Three sections: S1 the storage and run-time figures behind Recommendation 4, S2 the four categories of generative-AI prompt, S3 a pointer to the protocol-deviation audit trail in the repository. Built with the same script as the manuscript (`--src docs/paper/supplementary.md`). `docs/frozen_design.md` and the per-fit result files stay linked in the repository rather than submitted. |

## Deep re-check before the supervisor and the journal — resolved

- **All 28 references verified against publisher metadata**, via Crossref and
  the publishers' own records: authors, title, journal, volume, issue, pages
  and year. All 28 are correct as printed. Three apparent mismatches in the
  20 added entries were each already adjudicated in `audit/reference_ledger.json`
  and are deliberate: Cao is cited by workshop year (2022) where the
  proceedings volume carries 2023, Isensee by issue year (2021) where Crossref
  records the online date (2020), and Schmitt's issue is printed `(1)` where
  the journal's own metadata zero-pads it. Kim's end page (3591) is the single
  detail no index confirms — Crossref carries only the start page, 3576 — so
  it is worth a glance at the article's first page. Sec. 2.8 claims "Every
  reference cited here was checked by the authors against the published
  source"; it now holds for all 28.
- **Attributed claims re-checked against the ledger's verified content
  records**, not only against abstracts. This caught one of our own: the
  Introduction had described López-Varela as a segmentation method exploiting
  adjacent-slice correlation, when it is a slice-synthesis method. Corrected.
  Two further attributions were tightened to match exactly what the ledger
  records each source as supporting.
- **Claims attributed to references checked against the sources.** Ref. 1's
  three figures — seventeen fields, 294 papers, eight types — match the
  published *Patterns* version. Worth knowing: the arXiv preprint says 329
  papers, so citing the preprint's number against the published paper would
  have been a visible error. Refs 2, 6 and 7 support what is attributed to
  them, ref. 6 almost word for word.
- **Figures renumbered into order of first citation** (they ran 1, 3, 4, 2).
  The aggregation figure had been pulled early by Sec. 2.8 naming it, which
  would have placed it beside the software disclosure instead of beside the
  section that analyses it; the disclosure now names it by section rather
  than by number, and says the same thing.
- **References renumbered into order of first citation** (they ran 3, 1, 2).
  Chiu is cited first and is now numbered first.
- **The aggregation figure is now cited in Sec. 3.3**, which analyses exactly
  what it shows and previously cited only Table 4. It had no citation in the
  results at all.
- **Prior work on the same cohort now acknowledged.** Ref. 6 validated its
  2.5D module partly on this same public Duke cohort. Sec. 4.2 did not say
  so; a reviewer would have seen it at once. It is now stated and
  distinguished — layer boundaries scored by distance, against fluid scored
  by Dice — so the two are not mistaken for comparable numbers.
- Caption-to-image pairing re-verified inside the built `.docx` after the
  renumbering, which is where a renumber would most easily go wrong.
- **The training configuration is now machine-checked**, not read by eye. The
  arithmetic suite used to die part-way through on a stale assumption about
  `results/crossval.json`, so every check after that point had never run.
  With it fixed the suite completes: ten folds, three seeds, three arms,
  image size 256, batch size 4 with 2 accumulation steps, patience 15,
  minimum 20 and maximum 100 epochs, base seed 42, and 90 rows in
  `crossval.csv` all agree with what Secs. 2.2 and 2.3 state. 33 checks, no
  failures.
- **No reported figure moved during the reference expansion.** Comparing the
  manuscript's numerals against the pre-expansion commit: nothing lost, and
  the only three additions are 400, 20% and 30%, the survey figures from
  ref. 12, each verified against its abstract.

## Pre-submission pass, 1 November 2026

- **Line numbers removed.** They were on because a reviewer who wants to cite
  a line needs them; SPIE does not ask for them, and they clutter a copy meant
  to be read. `--line-numbers` puts them back for anyone who wants them.
- **A submission build that cannot carry a placeholder.** `--submission`
  refuses to build while any bracketed field is unfilled, and drops the
  "Target: SPIE Journal of Medical Imaging … removed before submission"
  working note from the title block. It currently refuses, naming five fields.
  This is the step most likely to be forgotten at one in the morning, so it is
  now enforced rather than remembered.
- **Every reported number re-checked against the file it derives from.** The
  three architectural differences and their six interval bounds; the mean,
  median, both arm means and the nine-of-ten count for the evaluation
  contrast; all twelve cells of Table 4 and the three decomposition terms; the
  cohort (ten patients, 61 B-scans each, 110 annotated, 610 converted,
  41,902,080 labelled pixels at 496 x 768, inter-grader Dice 0.4939 ranging
  0.3427 to 0.6390, lesion burden 0.104% to 2.123%); the baseline spread
  0.3336 to 0.7531; the configuration; 90 rows and no failed fits. No
  discrepancy.
- Two ratios checked as ratios, not as numbers: "nearly nine times" is 8.78x
  and "about four times" is 4.14x. "Twenty-fold" lesion burden is 20.4x.
- **0.2285 traced.** Sec. 4.4's single-fold pooled-against-per-slice gap is not
  recoverable from the aggregation file, which stores differences rather than
  sides. It is sourced in the thesis at 4-8-2: the 2.5D arm scored 0.7116
  pooled against 0.4831 as the mean of its per-slice scores. Correct.
- **Three citations re-checked against the sources, not the ledger.** The
  ledger recorded Teo as supporting the 2045 projection; the manuscript cites
  it for working-age preventable blindness, which its abstract also states.
  Das's abstract gives "the major cause of vision loss in diabetic persons",
  and "central" follows from the oedema being macular. Kim's content claims
  are all carried by its abstract. All three records updated to say what the
  manuscript actually asserts.
- **Kim's end page is still the one unconfirmed detail.** Crossref carries
  volume 17, issue 7, start page 3576, issued 11 June 2026 — and no end page.
  3591 wants a glance at the article's first page.
- References, figures and tables all verified numbered by order of first
  citation, with 28 listed, 28 cited, none orphaned and none missing.
- Word reports 23 pages, 6,121 words, 4 tables, 4 images. All 40 spelling
  flags are British spellings, surnames or technical terms; the 10 grammar
  flags are long sentences.

## The ethics determination — a standing problem, now stated in it

The determination was addressed to the Dean of a faculty of economics and
business administration, and it concerns human-participant involvement in
medical imaging. JMI asks for the body that reviewed the work. An editor may
reasonably ask whether a business faculty is a body that exercises
human-subjects oversight, and a determination that does not anticipate the
question is weaker than one that does.

The request now asks, in Part A, that it be referred to Lebanese University's
research ethics committee, institutional review board or equivalent if one
has jurisdiction, and that the Faculty issue it only if no such body exists
or it declines — and, in that case, that the determination say so in those
terms. The Faculty is now the route rather than the presumed signatory, and
every "the Faculty" that presumed otherwise has become "the issuing body".

**This is the item to raise with Dr. El Moussaoui first**, because he will know
what body exists and the authors do not.

## The signatory is settled: Dr. Said Hussein, 2 November 2026

Dr. El Moussaoui was asked and answered: the determination goes to **Dr. Said
Hussein, an administrator of the Faculty of Economics and Business
Administration** — not to the Dean, and not to a university ethics committee.
The document assumed a Dean as the route and a committee as the signatory, so
four things changed.

- **Addressed to him by name**, and the "Through: The Dean" routing line
  deleted. It was wrong and would have looked careless to the person reading
  it.
- **The standing note now records an answered question rather than an open
  one.** It used to ask whether a university body with jurisdiction exists and
  request referral if so. That question has been put and answered, so the note
  now states that the authors asked through the supervisor, were advised to
  come to this office, and have done so. *That is a materially stronger
  record.* An editor who asks why a business faculty issued the determination
  gets an answer on the page: the authors enquired, and this is where the
  institution sent them.
- **Part D no longer presupposes a committee.** An individual administrator
  cannot be a "body", and JMI asks for a named institutional body rather than
  an individual's opinion. The wording is now "The Faculty of Economics and
  Business Administration, Lebanese University, acting through the
  undersigned, has reviewed …", so the Faculty is the body of record and
  Dr. Hussein signs for it. The signature block names him.
- **"Determined at faculty level"** is now in the operative sentence, and the
  authors ask explicitly that it say so. A determination that states where in
  the institution it sits is far stronger before an editor than one that
  leaves it to be inferred — and this one has to survive exactly that question.
- The request adds that if this office considers the matter belongs elsewhere
  after all, it should be redirected rather than refused.

The manuscript's paste-in frame now names the Faculty rather than carrying a
`[exact name of the issuing body]` field, so the sentence is ready to use.

Open fields are down to three in the determination: his exact title, in two
places, and the date of request. **His title is the one thing still to
confirm** — "administrator" is a description, not the formal title that
belongs on a signature block. Ask Dr. El Moussaoui, or read it off any faculty
letter.

Still true and still the weaker framing, stated so it is not forgotten: this
is a faculty-level administrative determination, not a medical ethics
committee review. The document now makes that plain and explains how it came
to be so, which is the best that can be done from here. If JMI pushes back,
the answer is on the page rather than improvised.

## Bundle check before it goes to Dr. El Moussaoui and Dr. Said, 1 November 2026

The Farsiu enquiry has been sent. Both documents that referred to it as
pending now say so:

- The determination said "the authors have prepared an enquiry". They sent
  one, so it now says so, adds that no reply had been received when the
  request was signed, and states that nothing in the determination waits on a
  reply. The date sent is a field rather than a guess — it goes in from the
  sent mail.
- The manuscript's note is no longer "OPTIONAL, AND WORTH DOING" but "SENT,
  AWAITING REPLY", and spells out both outcomes: a reference arriving is one
  added sentence, no reply is a deleted note. The paragraph above it is
  accurate either way, so this item now blocks nothing at all.
- The manuscript's blocker note still said the determination was "drafted for
  signature by the faculty", which contradicted the determination's own Part A
  after the standing question was put into it. Both now say the same thing.

Cross-document check, three documents against each other and against the data:

- The cover letter quotes the manuscript title character for character.
- The three quoted Duke phrases are identical in the manuscript and the
  determination, and both were verified against the live page.
- Both give the same dataset URL. No document now calls the dataset public
  domain.
- +0.1098, 0.0265, −0.0271 and +0.1369 agree between manuscript and cover
  letter.
- All three call it a secondary analysis, state that no new human-participant
  data were collected, and spell both authors and the institution the same way.
- All three audit suites pass; every figure regenerates byte-identically;
  caption-to-image pairing re-verified inside the rebuilt `.docx`.

As built: manuscript 23 pp, 6,138 words, 4 tables, 4 figures. Determination
4 pp, 1,569 words. Cover letter 2 pp, 749 words. Word's spelling flags are
British spellings and surnames throughout; the cover letter raises none.

**One thing only Dr. El Moussaoui can settle.** The determination is addressed
to a signatory left blank, and routed "Through: The Dean, Faculty of Economics
and Business Administration". If Dr. Said is the Dean *and* there is no
university-level ethics committee with jurisdiction, then he is both the route
and the signatory and the "Through" line should be deleted before it is sent.
If a university body does exist, he is the route and that body is the
addressee. Ask before filling the addressee in.

## Last pass before the determination goes for signature, 1 November 2026

Everything in the determination was checked against its source, because it is
a document in which the authors assert facts to an institutional body.

- **One contradiction found and fixed.** Part C opened "already published and
  in the public domain" and the table below it recorded that redistribution is
  prohibited. Those cannot both hold: a dataset whose terms restrict
  redistribution is not in the public domain. It now reads "publicly available
  from its originating laboratory under that laboratory's stated terms of
  use", and says explicitly that it is not in the public domain.
- **The terms of use are now quoted rather than paraphrased.** The releasing
  page says "Commercialization/redistribution of the images is prohibited",
  which the draft had compressed to "redistribution prohibited", and "All use
  of the images should include citation and credit to this paper".
- **A term the draft had omitted is now stated**: the page requires anyone who
  finds a remaining identifier not to disclose it and to destroy all copies.
  Recorded, with the fact that no such identifier was encountered and that the
  authors did not look for one. It costs nothing and it is the kind of thing
  an ethics body notices is missing.
- **The three quoted phrases verified against the live page**, word for word.
- **The assertion that Chiu et al. report no ethics determination is now
  evidenced.** The full text was read on PubMed Central (PMC4399658): no
  mention of an institutional review board, ethics approval, informed consent,
  HIPAA or the Declaration of Helsinki appears anywhere in it, reference list
  included. The determination now says so and says how it was established,
  because an assertion of absence that does not is worth little. It also notes
  that a retrospective identification of patients from clinic records would
  ordinarily attract oversight whether or not the publication records it —
  which is the honest framing and the reason the Farsiu enquiry is worth
  sending.
- **The provenance of the images is now in the determination**, not only in
  the manuscript: patients with a diabetic macular oedema billing code
  identified retrospectively from the Duke Eye Center Medical Retina practice,
  imaged under that clinic's standard sixty-one-line volume-scan protocol.
  Verified against the source paper. A signatory should not have to take the
  provenance on trust.
- **Chiu's author list verified** against the published paper: six authors, in
  order, as printed.
- **The date of request is now a field.** It was fixed at 30 October 2026 and
  the document had not yet been sent; it is signed and dated when it goes.

Eight bracketed spots remain, which is correct — four are the issuing body's
to fill, four are the authors'. The signatory fills the body name, the date,
the reference number and the signature block; the authors fill the addressee
and the date of request, and sign the two request lines.

## Who signs what

Only one document needs a signature from outside the two authors.

| Document | Who signs | When |
| --- | --- | --- |
| **Ethics determination** | **Lebanese University — the body with human-subjects jurisdiction, or the Faculty if none has it.** The only institutional signature in the whole set. | Before submission. Hard blocker. |
| The same determination, "Requested by" | Daher and El Moussaoui, to request it | Before it goes to the signing body |
| SPIE publication agreement | The corresponding author, electronically in SPIE's system | At acceptance, not at submission |
| Authorship and order | Agreed in writing already (supervisor's note 2). No signature required. | Done |
| CRediT roles | Supplied in writing by the supervisor (note 4). No signature required. | Done |
| Coauthor approval of the final version | The supervisor, in writing (his note 3). No signature required. | Outstanding |

Two statements in the submitted text assert written confirmation and must be
true on the day: Sec. CRediT says "Both authors confirmed these roles in
writing before submission", and the cover letter says "Both authors have read
and approved the submitted manuscript". The supervisor's notes cover the
first; the second needs his approval of *this* version, not an earlier one.

## Not yet established — the publication agreement and any fee

The policy guidelines supplied covered ethics and authorship. They said
nothing about the publication agreement or about money, and the checklist had
no entry for either. What is known from public sources, SPIE's own pages being
CAPTCHA-protected:

- SPIE journals run two routes: a copyright transfer, or a CC BY 4.0 licence
  under open access with the author keeping copyright. JMI articles currently
  appear under CC BY 4.0.
- The agreement is signed by the **corresponding author**, electronically,
  effective on acceptance. It is not an institutional signature and is not
  needed at submission.
- Open access carries an article processing charge unless an institutional
  read-and-publish agreement covers it. Those agreements are institution by
  institution, and whether Lebanese University holds one is unknown. The
  current JMI charge could not be read from public sources.

**Worth settling before submission rather than after acceptance.** Ask the
journal directly what the charge is, whether a non-open-access route exists
for this paper, and whether SPIE operates a waiver or discount for authors in
Lebanon. An acceptance followed by an unpayable invoice is a bad surprise.

## The preparation guidelines, finally obtained — 2 November 2026

They were marked "still unknown" for weeks because
`spie.org/publications/journals/author-information` sits behind a CAPTCHA.
**The SPIE Digital Library copy of the same guidelines is not behind one.** It
is rendered by JavaScript, so a plain fetch returns an empty page and only a
real browser gets the text. Saved to `docs/paper/jmi_author_guidelines.md` so
it is read once rather than hunted for again.

`https://www.spiedigitallibrary.org/journals/journal-of-medical-imaging/author-guidelines`,
"Preparing Manuscript".

### What they settle, that had been guessed at

- **No page or word limit** for a Research Paper. 23 pages is not a problem.
- The structured abstract is required and is the form already used, 250 words
  maximum. The abstract is 249.
- 3–6 keywords required; there are 6.
- Reference formatting is **copyedited after acceptance**, so "et al." in
  place of "First, Second, Third, … Last" is not worth fixing by hand. DOIs
  are worth adding, since the ledger has all 28.

### Conformed mechanically, as soon as they were read

| Requirement | Was | Now |
| --- | --- | --- |
| American English | British throughout | 23 substitutions in the body; reference titles left verbatim |
| Acronyms spelled out in the title | "… on retinal OCT" | "… on retinal optical coherence tomography" |
| No bold or italic for emphasis in text | 7 instances | removed; table emphasis kept, which the guidelines sanction |
| Conflicts wording | our own sentence | SPIE's exact sentence |
| Availability heading | "Code and Data Availability" | "Code, Data, and Materials Availability" |
| Single-spaced, single column | double-spaced | `--submission` builds single-spaced |
| **Line and page numbers required** | removed on request | `--submission` puts them back |

**On the line numbers.** They were taken out because JMI did not appear to ask
for them. It does: "Include line numbers and page numbers" is a stated
requirement of the initial PDF. The review copy stays unnumbered and
double-spaced, which is what a supervisor marking it up wants; `--submission`
produces what the journal wants. The two differ in format only.

### Conformed on the pass after, once the figures had been redrawn

| Requirement | What was done |
| --- | --- |
| **Figure text ≥ 8 pt at final size** | All four redrawn. Type is scaled 1.62× on the journal variants, which at the 6¾ in two-column width puts the smallest text at 8.3 pt (Fig. 1) and 8.7 pt (Figs. 2–4). Both generator scripts now refuse to write a journal figure whose smallest type would print under 8 pt, so the fault cannot come back silently. |
| **300–600 ppi** | The rasteriser went from 1800 px to 2400. That is 356 ppi at 6¾ in. The largest of the four PNGs is 270 KB against a 2–3 MB limit. |
| **All line art distinguishable in greyscale** | Checked by converting each rendered figure to greyscale and reading it. Fig. 1 separates its three roles by value and labels every cell in words; Fig. 2 encodes everything by position; Fig. 3 marks its one descending fold with a dash pattern rather than a colour; Fig. 4 carries direction in the arrowheads and the sign in the printed number. |
| **Captions describe every labelled part** | Fig. 1 is a three-panel figure whose caption named no panel; it now walks (a), (b) and (c). Fig. 2's caption says which contrast the upper panel draws and expands r18 and r50. Fig. 3's expands IRF and names the dashed line and the two mean marks. Fig. 4's says what the arrowhead and the right-hand column are. |
| **DOIs in the reference list** | All 27 journal and conference entries now carry `[doi: …]` at the end, taken from the verification ledger. The 28th is a dataset page with no DOI and keeps its URL. |
| **Cover letter: why it belongs in *this* journal** | A paragraph added. It says the result is not a new method, that it is a measurement of the instrument made under the conditions a medical-imaging study runs in, and that the readership is the audience that compares Dice coefficients across papers. |
| **American English** | Three spellings had survived the earlier sweep: two "labelled" and one "per cent". |
| **No bold or italic for emphasis** | The italic note under the figures is now plain text. |

### Still open

| Requirement | State |
| --- | --- |
| **Full affiliation** | Institution, department, city and country are given. The street address and postal code were missing and nothing flagged them; they are now bracketed fields in the manuscript, so the build names them. Only the authors can supply them. |
| **Author biographies, 75 words each** | Required, and absent entirely until 3 November, when a Biographies section was added after the references with a bracketed slot for each author, so the build counts them among the unfilled fields. Both authors must write their own. |
| **Initial submission is PDF, not .docx** | The layout is built and proofed: `docs/make_paper_docx.py --submission` produces the single-spaced, line- and page-numbered copy with figures and tables in-line, and it is exported to PDF. It refuses to build while any bracketed field is unfilled, so the uploadable PDF waits on the eight below. `--allow-open-fields` builds the same layout as a proof, marked as one. |
| **Eight bracketed fields** | The street address; the postal code; the corresponding author's e-mail; the repository URL; the signed institutional determination; the date the Farsiu enquiry was sent; and the two biographies. |
| Plain-language summary, 200 words | Optional, entered on the submission form, not in the manuscript. Worth drafting. |
| The journal's topical section | The submission form asks which section the paper belongs to. The Digital Library's journal and about pages were blocked by its security service on 2 November after the guidelines page had been read, so the section list has not been seen. One look from an ordinary browser settles it. |


## Verification pass, 2 November 2026 — one real fault

`scripts/verify_paper.py` now runs 142 checks and is kept in the repository.
Each expected figure is written out in the script and compared against the
result file it came from, so a typo in the paper shows as a mismatch rather
than agreeing with itself. Everything numeric passed. The fault it found was
not a number.

**The two comparisons are two experiments, and the paper said they were one.**

| | Architectural comparison | Evaluation-design comparison |
| --- | --- | --- |
| Fits | 90 | 10 |
| Arms | three | the baseline only |
| Seeds | 42, 43, 44 | 42 |
| Training slices per fold | 88 | 71 |
| Source | `results/crossval.csv` | `results/leakage_2D.json` |

Seventeen slices have to be withheld before any gradient step, and that
cannot be done without training again, so the two could never have shared
checkpoints. Their held-out scores differ on all ten patients and their
inner-validation draws agree on two of ten. The introduction nevertheless
said they used "the same data, the same pipeline and the same checkpoints",
the abstract said it in miniature, and Sec. 2.4 never said whose fits these
were. Corrected: Sec. 2.4 now states that the ten evaluation fits are their
own experiment, names the seed, gives the 71-against-88 difference, and the
introduction says what actually makes the magnitudes comparable — one
cohort, one pipeline, one frozen protocol, one endpoint, and paired
differences over the same ten patients. Four further "same experiment"
phrasings are gone, and the cover letter carried the same error and is
fixed too.

Fig. 1 was mixed the same way: panels (a) and (b) described the evaluation
experiment's partition while panel (c) drew the architectural experiment's
seed-42 fold table, and the figure is cited only in Sec. 2.4. Panel (c) now
reads `results/leakage_2D.json`, so all three panels describe one experiment
and every cell is checkable against a released file. The thesis figure is a
different composition, in a section about fold construction, and is
unaffected.

Two smaller things. The storage figure for the retained predictions was 664
kilobytes; the directory holds 478,557 bytes in 90 files, and that is what
it now says. The abstract was over the 250-word limit twice during the pass
and is now 248.

Word's checker reports 51 spellings and 12 grammar flags on the manuscript:
every spelling is a proper name, a journal abbreviation, `doi`, or a
superscript affiliation marker read as part of the preceding word, and every
grammar flag is a long sentence rather than an error. The determination had
two British spellings and now has none.

## Worth doing before submission

- ~~Expand the introduction's citations.~~ Done. The reference list is 28 entries,
  inside the 25–40 JMI would expect; the introduction cites 15 of them, and every
  one of the 28 is cited in the body.
- **Penelope.ai** — free automated formatting check for SPIE authors,
  `https://www.penelope.ai/journals/spie/jmi`. It needs a `.docx`, which now
  exists.
- **The Farsiu e-mail.** One message to the corresponding author of the source
  dataset asking whether the original acquisition carried an institutional
  review board approval, and under what reference. If answered, the
  human-participants statement can name the oversight body for the source data
  as well as for the analysis, which is what JMI's wording asks for.
- JMI's editor-in-chief encourages using a **private or on-premise** AI tool to
  challenge the paper's claims before submission. Note the restriction, and
  note that this is about challenging the work, not writing it.

## Not applicable

- Previously rejected paper: no. Resubmission after rejection elsewhere: no.
- medRxiv route: available, but there is no preprint.
- Photographs of identifiable faces: none.


## Requirements pass, 3 November 2026 — two omissions, four undefined abbreviations

Read line by line against `jmi_author_guidelines.md` before sending the draft
to the supervisor. Everything in the guidelines was checked, not only what had
been checked before.

Two required items were missing and, worse, were missing silently: the
**street address and postal code** of the affiliation, and the **author
biographies**, which were not in the manuscript in any form. Both are now
bracketed fields, which is what makes them countable — the build reports eight
unfilled fields where it reported four, and that rise is the point.

Four abbreviations were used without ever being spelled out, against the
guidelines' "spell out every abbreviation and acronym at first use":

| Abbreviation | Where it was | What it says now |
| --- | --- | --- |
| CI | `95% CI` in the abstract and Sec. 3.2; "confidence interval" appeared in full only in Fig. 2's caption, after both | The abstract spells it out, since an abstract has to stand alone; Sec. 2.6 introduces "confidence interval (CI)" and the body uses CI after that |
| AI | `A generative AI assistant` opening Sec. 2.8 | "A generative artificial intelligence (AI) assistant" |
| CPU | `PyTorch 2.13.0 (CPU build)` | "built for the central processing unit (CPU)" |
| GPU | absent; the text said `no CUDA device` | "no graphics processing unit (GPU) available to it" |

Spelling CI out in the abstract cost a word, taking it from 248 to 249 against
the 250 limit. `6.3 GB` became `6.3 gigabytes` in the same pass, which avoids
a fifth abbreviation rather than defining one.

Checked and already conforming: 6 keywords against the 3–6 required; 12-point
body type; four tables, each with a caption, and Tables 3 and 4 explaining
their bold; four figures, each 0.12 to 0.27 MB against the 2–3 MB ceiling,
each with a full-canvas white background rect, none carrying a caption or
title inside the image file, Fig. 1 labelled (a) to (c) and its caption
describing each part; 28 references, all cited, all listed, numbered in order
of first citation, every one with a DOI; Disclosures followed by Code, Data,
and Materials Availability; the corresponding-author footnote present and no
other footnote; no page or word limit to breach, the submission PDF running to
16 pages.

One judgment call left standing. Section 4.3 opens its five limitations with
bold run-in labels ("**Ten patients.**"), and the CRediT section bolds the two
author names. The guidelines forbid bold "to emphasise words in the text".
These are paragraph labels rather than emphasis, the same device the journal
itself requires in the structured abstract, and reference formatting is
copyedited after acceptance in any case. Left as it is, and recorded here so
the decision is visible rather than assumed.

The paragraph that began "Figure files: all four are journal variants" has been
split and removed. Every sentence of it answered a question the journal had
asked the authors, not one a reader has, so the resolution, width, caption
placement, type size, line weight and greyscale checks now sit in the cover
letter, where the editor reads them. One sentence of it was not production
trivia -- that every figure is generated from the recorded per-fit results, so
no figure can disagree with the table beside it -- and that is a reproducibility
control, so it moved to Sec. 2.7 beside the determinism check.

### American English, a second time

Moving that sentence exposed "greyscale", which had been sitting in the
manuscript through the earlier sweep. A proper sweep over the submitted text
then found three more:

| Was | Now | Where |
| --- | --- | --- |
| catalogues | catalogs | Sec. 1, of what the leakage literature does with its forms |
| artefact | artifact | Sec. 1 and Sec. 2.1, twice |
| greyscale | grayscale | the cover letter, having arrived there from the manuscript |
| analyses | analyzes | the ethics determination |

The lesson is the same one the earlier sweep should have taught: a spell checker
set to American English does not flag a British spelling that is also a word,
and "artefact", "catalogues", "greyscale" and "analyses" are all words. The
sweep has to be a list of known pairs, not a reading.

### The unfilled-field guard was too loose

The guard required ten characters inside the brackets, which was long enough to
miss `*[e-mail]*` and `*[telephone]*` in the cover letter -- precisely the two
fields a letter must not go out carrying. It now requires five, which catches
them and raises no false positive across the manuscript, the letter or the
determination. The reported counts rose accordingly: nine open fields in the
manuscript, four in the letter, eight in the determination.

## The determination will not be sought — 16 November 2026

The author's decision, and it supersedes *The signatory is settled* above:
**no Faculty signature and no Director's signature will be obtained, only the
supervisor's.** The 2 November route — `determination.md` to Dr. Said Hussein,
with the Faculty of Economics and Business Administration as the body of
record — is therefore closed, and that section is now history rather than plan.

The supervisor's signature cannot be substituted into it. JMI asks for a named
*institutional* oversight or licensing body, and an individual supervisor is
not one; dropping his name into a sentence drafted for the Faculty reads to an
editor as an individual's opinion, which is precisely what the requirement
exists to exclude.

What replaces it, put to the supervisor in `draft3_email.txt`:

1. **Delete the bracketed sentence** from *Use of Human Participants* and let
   the section stand on the paragraph already there: a secondary analysis of a
   published, fully de-identified dataset, no participants recruited or
   contacted, no intervention, no identifiable record accessed, and the
   originating laboratory's own release terms quoted. That paragraph is already
   written and already cited to refs 7 and 28.
2. **Ask the JMI editorial office in writing, before submitting**, whether 1
   satisfies them for a secondary analysis of a public de-identified dataset,
   and keep the answer with the submission. A no then costs an e-mail rather
   than a desk rejection.

Do both, in that order. Do not re-draft the Faculty request or re-approach
Dr. Hussein unless the supervisor overrules the decision — and if he does, the
bracket stays in and the submission waits, which is the only other option.
