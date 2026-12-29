# JMI submission checklist

Built from the Journal of Medical Imaging author guidelines (policy sections),
the SPIE Guidelines for Ethical Publishing, and the supervisor's notes of
30 October 2026, his review of 4 November, his review of 15 November and his
review of 27 November. Items marked **BLOCKER** must be resolved before the
manuscript can be submitted at all.

**This file is a log.** Dated passes are left as they were written, and a
later decision that replaces one says so at the point of replacement rather
than by editing it away. The tables that describe current state -- the
blockers, the positioning, the bundle, the open items, who signs what -- are
rewritten in place and are current to **7 December 2026**.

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
| 1 | **Human-participants statement** | A statement identifying the institutional oversight or licensing body that approved the study, plus confirmation that informed consent was obtained or waived by that body. | **Done, 28 December 2026.** Issued 8 December as reference ULR-P126 and signed by both parties: Part 7 by the issuing authority on 8 December, Part 3 by the applicant on 28 December. The declaration was signed after the determination that rests on it, which is an irregularity in sequence and is recorded rather than papered over; it was dated the day it was actually signed and not backdated to match. The signed PDF is kept out of the repository. Route decided 7 December 2026 and superseding both earlier ones: **he issues the determination personally** as the Lebanese University authority. `determination.md` is the instrument, built as *Determination - for signature.docx*; `ethics_determination.md` is the covering request, built as *Determination request - for signature.docx*. Daher is the sole applicant in Part 3 and he signs only as the authority in Part 7 — two signature lines, not three, because he cannot declare the facts and determine on them. **His position, the operative wording, the date and the reference number are deliberately unfilled fields and must not be guessed:** his own review said not to paraphrase or infer the determination. His lack of independence is disclosed on the face of both documents — he is the second author — and the manuscript must repeat that and must not call it an institutional review board approval. SPIE's consent limb is conditional on human participants and does not bite either way. |
| 1b | **Repository fields** | The Code, Data and Materials section must name the archived release the manuscript cites. | **Done.** All four filled and published: `https://github.com/NourDah/retinal-oct-fluid-segmentation`, tag `v1.0.0`, commit `c2270f3`, concept DOI `10.5281/zenodo.25727113`. The version DOI is deliberately not cited in its place, and `verify_paper.py` fails if it ever is. `docs/make_paper_docx.py --submission` still refuses to build while any bracketed field is open; it now reports "no open fields: uploadable". |
| 2 | Authorship agreed in writing | Authorship and order discussed and agreed, preferably in writing, before submission. | **Settled.** Supervisor's note 2: Daher first author, El Moussaoui corresponding and senior author, on the documented contributions. Applied to the manuscript. Keep his written note as the record. |
| 3 | Coauthor review | Every coauthor must have the opportunity to review the manuscript before submission. | **In progress.** Supervisor's note 3 requires his written approval of the final version before submission. The bundle below is what he asked for. |
| 4 | AI disclosure confirmed by the authors | Which AI tool was used and how, in Materials and Methods. SPIE's ethics page additionally asks that the prompts be described. | **Drafted to his note 7** in Sec. 2.8: what the tool did, the four kinds of prompt, what it did *not* do, and the authors' verification of every reference, value, analysis and interpretation, with full responsibility accepted. Both authors must read it and confirm it describes what actually happened. |

## Required statements — all now present

| Item | Requirement | State |
| --- | --- | --- |
| Disclosures | A **Disclosures** header **before** the Acknowledgments. | Present and correctly placed. |
| Funding | Sources of financial support, or a statement that there were none. | His wording, verbatim: "This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors." |
| CRediT roles | Each contributor assigned one or more of the 14 roles; published with the article. | His note 4, applied exactly. Daher: software, formal analysis, investigation, data curation, validation, visualization, writing – original draft, methodology (shared). El Moussaoui: conceptualization, supervision, project administration, validation, writing – review and editing, methodology (shared). No funding acquisition. |
| Code and data availability | Expected practice. | Drafted. **Needs the repository URL**, and a decision on whether the repository becomes public. The frozen design document is now in the repository as `docs/frozen_design.md`, carrying the hypotheses, the frozen experiment table, all four amendments and all three factual corrections. Calendar dates and the programme's own review and scheduling record are omitted from it by decision. `docs/protocol_amendments.md` has been stripped the same way and keeps every amendment and correction in full substance; only two numerals left it, both from the superseded sign-off line. The availability sentences name the design document rather than listing the log separately. **The supervisor's call, and it turns on how the repository is published:** the dated copy is recoverable from commits `e76be82` (*Protocol Amendment 1: raise the epoch budget*) and `eddf4cb` (*Fix thirteen numbers, set the rules as equations*) — the subjects are given because the two history rewrites of 28 December renumbered every commit, and `verify_paper.py` now checks that any hash quoted here still resolves, so publishing with history publishes the dates and the approvals regardless and the stripping is cosmetic. Publishing a fresh snapshot without history makes it effective. Keeping the record is the third option and the strongest for the pre-registration claim, since dates are what evidence the ordering. Nothing is published yet — there is no remote — so all three are still open. |
| Corresponding author | One named, with an address for correspondence. | El Moussaoui named. **Needs his institutional e-mail address.** |
| ORCID | Encouraged, not required. | Register at orcid.org if either author lacks one. |
| Prior publication | Any prior or concurrent appearance must be disclosed at submission. | Not a proceedings paper. The thesis deposit **is** disclosed, in the cover letter, which states the derivation and says a similarity report will reflect it; it quotes no figure. Measured on 7 December by `scripts/measure_thesis_overlap.py`: **4.2% of the manuscript's 8-word sequences occur in the thesis, longest verbatim run 32 words** — ordinary for a derived paper, and declared rather than discovered. The run is the nested leave-one-patient-out design, which is the methodological description the letter says is necessarily shared. The earlier figure quoted here, 8.7% and 33 words, was measured by hand on draft 2 and was not reproducible; it is superseded, and the two are not comparable because the method is only now written down. |

## Scientific positioning — his note 6 of 4 November, carried through the later reviews

He required that the +0.1098 never be attributed to slice-level leakage alone,
because the compared evaluation sets also differ in aggregation breadth and
equal slice weighting reverses the contrast, and that the qualification be
central in the title, abstract, methods, results and discussion. His review of
27 November tightened the same requirement again: the phrasing had to stop
sounding as though aggregation had been isolated experimentally, and
Sec. 3.5 had to go. Where the qualification sits as of 7 December:

| Place | What it says |
| --- | --- |
| Title | "Patient Independence, Metric Aggregation, and Architecture Effects in Retinal OCT Fluid Segmentation" — names the three factors and asserts no ordering between them. It replaced the earlier title, which he withdrew on 15 November for stating an ordering |
| Abstract, Conclusions | "This is a single-cohort measurement case study, not a general estimate of leakage magnitude" |
| Sec. 1 | The descriptive change from switching aggregation exceeded the seed-42 contrast, "demonstrating that the latter cannot be attributed to patient non-independence alone" — his replacement wording of 27 November |
| Sec. 2.4 | "The evaluation sets also differ in pooling breadth, which limits attribution of the observed contrast" — his replacement for the earlier "A fourth property governs…" |
| Sec. 3.3 | "The descriptive difference between the pooled and equal-slice-weight contrasts exceeded the prespecified seed-42 evaluation contrast… this comparison does not estimate an isolated aggregation effect" — his replacement wording, verbatim |
| Sec. 4.1 | Retitled "Interpretation of the evaluation-design contrasts" at his request, and the claim now rests "on the ordering of the observed point estimates and their sensitivity to aggregation" rather than on a significant contrast |
| Sec. 4.3 | The limitation "The two evaluation decisions are not separable here", and a second added 6 December: "The stem adaptation is sized, not removed" |
| Sec. 5 | The +0.1098 given as the prespecified seed and as the largest of the three, beside the three-seed descriptive mean of +0.0724, with every two-level interval containing zero |
| ~~Sec. 3.5~~ | **Deleted** on his instruction of 27 November, item 13: a narrative summary rather than a distinct result. A check asserts it is gone rather than reworded |

## The bundle he asked for (note 3)

| Item | File |
| --- | --- |
| Manuscript, Word | `docs/paper/JMI manuscript - draft 4.docx` — double-spaced, not line-numbered; `--submission` produces the line- and page-numbered copy and refuses while a field is open |
| Manuscript, source | `docs/paper/jmi_evaluation_design.md` |
| Figures, journal vector | `figures/fig-nested-cv-journal.svg`, `fig-leakage-journal.svg`, `fig-aggregation-journal.svg`, `fig-paired-h1-journal.svg` — the four the manuscript cites. The thesis variants are separate files and are frozen |
| Figures, raster | `figures/png/` — the same four at ~1800 px wide |
| Tables | Tables 1–5, in the manuscript after the references |
| Cover letter | `docs/paper/cover_letter.md` → *Cover letter - draft.docx*. One field still open: the date of submission, filled on the day it goes. The suggested-reviewers slot is optional and undecided |
| Ethics determination | `docs/paper/determination.md` → *Determination - for signature.docx*. Part 3 is Daher's declaration alone; Part 7 is Dr. El Moussaoui's determination as the issuing authority. No fields open; signed by both parties, 8 and 28 December |
| Determination request | `docs/paper/ethics_determination.md` → *Determination request - for signature.docx*. The covering request, readdressed to him on 7 December. Two fields open, which is correct for a blank covering form: a signature line and its date. Superseded in practice — he signed the determination itself without it. The 4 November build addressed to the Faculty Director is in `docs/paper/sent/` |
| Data and code availability | In the manuscript, after Disclosures |
| Funding, disclosures, CRediT | In the manuscript, after the Conclusion |
| Supplementary material | `docs/paper/supplementary.md` → *JMI supplementary - draft 4.docx*. Five sections: S1 storage and run-time behind Recommendation 4, S2 generative-AI use, S3 the absent-class rule in the Dice term, S4 the two-level resampling procedure step by step, S5 the protocol-deviation audit trail. S3 and S4 moved out of the main text on his instruction of 27 November, items 8 and 9. Built with the same script (`--src docs/paper/supplementary.md`). `docs/frozen_design.md` and the per-fit result files stay linked in the repository rather than submitted |
| Superseded builds | `docs/paper/sent/` — draft 3 of the manuscript and supplementary, and the superseded determination request. The verifier requires exactly one build in `docs/paper/`, so a superseded one cannot sit beside it waiting to be attached to an email by mistake |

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
| **Ethics determination**, Part 7 | **Dr. Ali El Moussaoui**, as the Lebanese University authority, with his position, the operative wording, the date and a reference number. Decided 7 December 2026. The only signature in the set from outside Part 3 — and, because he is also the second author, not an independent one, which both documents say on their face. | Before submission. Hard blocker. |
| The same determination, Part 3 | **Daher alone.** He was a co-signing applicant until 7 December, which would have had him declare the facts and then determine on them. | Before it goes for signature |
| The covering request | Daher alone | With the determination |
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
| ~~**Full affiliation**~~ | **Done.** "Lebanese University, Faculty of Economics and Business Administration, Place du Musée, Badaro, P.O. Box 6573/14, Beirut, Lebanon." |
| ~~**Author biographies, 75 words each**~~ | **Done.** Both written, after the references. |
| ~~**Corresponding author's e-mail**~~ | **Done.** ali.elmoussaoui@ul.edu.lb. |
| **Initial submission is PDF, not .docx** | The layout is built and proofed: `docs/make_paper_docx.py --submission` produces the single-spaced, line- and page-numbered copy with figures and tables in-line, and it is exported to PDF. It refuses to build while any bracketed field is unfilled, so the uploadable PDF waits on the eight below. `--allow-open-fields` builds the same layout as a proof, marked as one. |
| **Eight bracketed fields**, as the build counts them on 7 December | Four release fields: `[REPOSITORY URL]`, `[VERSION TAG]`, `[COMMIT HASH]`, `[ZENODO DOI]`. Four inside the ethics placeholder: the instruction block itself, `[exact operative determination]`, `[number]` and `[waived / not applicable]`. The five listed here before — street address, postal code, e-mail, the Farsiu enquiry date and the two biographies — have all been filled. |
| Plain-language summary, 200 words | Optional, entered on the submission form, not in the manuscript. **Drafted, 28 December 2026**, in `docs/paper/plain_language_summary.md`: 196 words, screened for jargon and for overclaiming. It closes by saying the study changes nothing about how patients are diagnosed or treated, because JMI asks for importance "without overstating the potential impact" and a ten-patient measurement study is easy to oversell. |
| The journal's topical section | **Still unseen, 28 December 2026.** The About page loaded this time and its Scope was captured; the issue listings and article pages return 403 from the Digital Library's security service, and after several requests the guidelines page began refusing too, so no list of named sections has been read and none is guessed here. The submission form presents the list, so it settles itself at upload. On the published Scope the paper sits under quantitative image analysis and the application of machine learning along the imaging chain, and under technology assessment methodology, which is the closer fit: the work assesses an evaluation procedure rather than proposing a method. |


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
- ~~**The Farsiu e-mail.**~~ **Sent 30 October 2026**, asking the corresponding
  author of the source dataset whether the original acquisition carried an
  institutional review board approval and under what reference. **No reply.**
  Both determination documents record the enquiry and the silence, and say
  that a reference will be added if one arrives and that the manuscript will
  state the absence rather than imply otherwise. Nothing waits on it.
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

## The determination will not be sought — 16 November 2026 — SUPERSEDED 7 December 2026

> **Superseded.** This pass concluded that no determination would be sought
> at all. The review of 27 November reopened it as blocker 1, and on
> 7 December the decision became that Dr. El Moussaoui issues it personally.
> See *Review of 27 November 2026* at the foot of this file. The reasoning
> below is kept because its central objection survives and is now disclosed
> in the documents themselves: an individual is not an institutional body,
> and this determination does not pretend to be one.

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

## Review of 27 November 2026 — sixteen sections, audited 6 and 7 December

His review of draft 3 is kept verbatim in `docs/paper/supervisor_review_2026-11-27.md`,
and it recommended major revision before submission. Every section has been
applied and then audited, two tests per item: his replacement wording present,
and the wording he flagged absent. **86 tests, 84 pass.** The two that do not
are blockers 1 and 1b above, which need a person rather than an edit.

Three of the eight the audit first reported open were faults in the audit, not
the paper — a needle missing because the source wrapped mid-sentence, and a
volume number missing because it was bolded. It now collapses whitespace and
emphasis before searching, which is the only reason the remaining two can be
trusted.

### What the audit found that had been missed

- **Sec. 2.2 still said the arms "differ only in input dimensionality"** —
  the exact claim his item 7 told the authors to stop making. The same
  sentence also carried a word-for-word duplication, his item 14c replacement
  having been pasted in without the clause it replaced being removed. Both
  fixed 6 December.
- **The Fig. 1 caption was 146 words** against the 100–130 of his item 15,
  after an earlier pass had already been made at that item. Now 124, with the
  one fact that left it moved into Sec. 2.4 as he asked rather than cut.
- **His item 4 correction had reached the manuscript and nothing else.** He
  wrote "apply this correction wherever the manuscript refers to nine shared
  training patients". Four analysis scripts still said each fit trains on nine
  of the same ten patients, and their note strings are written verbatim into
  five result files that the Code and Data section says are in the release —
  so the released artefacts contradicted the paper citing them. Corrected in
  `analysis_h4_hierarchical.py`, `analysis_hierarchical.py`,
  `fig_aggregation.py` and `leakage_aggregation_sensitivity.py`, and the five
  files regenerated: **341 fields compared, 0 numeric changes, 6 prose fields
  changed**, which is also a check on the reproducibility the paper claims.
  `docs/thesis/full_export.md` keeps its wording — the thesis is examined and
  signed off — and a check asserts that it does.

One alarm was the audit's own. Fig. 4 was flagged for not naming seed 42
inside the image; its figure title already reads "The same predictions,
aggregated three ways: prespecified seed 42 only." That is what item 15 asks
for, and the same structure he approved for Fig. 3. The wrong artefact had
been checked.

### The ablation he asked for, item 7

Ten fits at Arm B, seed 42, the same ten outer folds and the same frozen
protocol, with the tiled first-convolution kernel divided by the input channel
count — which removes the initialisation-scale difference and leaves input
dimensionality as the only change from Arm A. Ten of ten completed, 2.72 h.
`scripts/analysis_stem_ablation.py` pairs them fold by fold against the
reported fits and writes `results/analysis_stem_ablation.json`.

| | |
| --- | --- |
| Mean pooled Dice, tiled stem as reported | 0.6044 |
| Mean pooled Dice, divided stem | 0.5692 |
| Paired mean difference | **−0.0352**, 95% CI [−0.0842, +0.0168] |
| Resamples below zero | 91.5% |
| Divided stem ahead in | 2 of 10 folds |

The interval contains zero, so ten paired folds at one seed do not resolve the
stem adaptation's effect; Sec. 3.1 says that and not that the two
initialisations perform alike. Two things are still reported of the point
estimate: it is **larger in magnitude than every contrast in Table 2**, whose
largest is 0.0265, and its sign is negative under every single-fold deletion,
−0.0536 to −0.0195. Dividing the stem did not recover accuracy. Table 1 keeps
"input dimensionality and resulting stem adaptation" in Arm B's row, as his
item 7 required, and Sec. 4.3 carries "The stem adaptation is sized, not
removed": the reported contrast was run with the tiled stem and is not
corrected by the measurement.

Fold 3 is reported separately. It is the only fit among all 90 in the protocol
sweep whose pooled Dice was exactly zero, and it is a tiled-stem fit of this
arm and seed; the divided stem reached 0.1302 on the same held-out patient.
Deleting it moves the difference to −0.0536 with an interval that excludes
zero, [−0.0949, −0.0151]. **The ten-fold figure remains the reported one** —
that deletion was not prespecified — and the manuscript says so.

### The rest of the sixteen, in one line each

| § | What he asked for | Where it is |
| --- | --- | --- |
| 1 | Ethics, repository fields, formatting precheck, similarity check | Blockers 1 and 1b; the precheck and similarity run are below |
| 2 | Present it as a methodological sensitivity study, not a confirmed leakage magnitude | Title, abstract and the positioning table above |
| 3 | Stop implying aggregation was isolated; stop implying the two experiments are statistically comparable | His replacement wordings, verbatim, in Sec. 3.3 and Sec. 1 |
| 4 | Eight training patients and one inner-validation patient, not nine; call the bootstrap a sensitivity analysis | Applied throughout, and now in the released code and result files too |
| 5 | Give all three seed estimates, their range and median; mark the mean descriptive | Abstract and Sec. 3.4; "a descriptive mean of +0.0724" |
| 6 | External replication, or position as a measurement case study | His fallback taken: "a measurement case study on one cohort". RETOUCH could not be obtained on terms this study could satisfy, and Sec. 4.3 says so |
| 7 | Ablation, or stop claiming one variable; Table 1 row rewritten | Ablation run, above. Table 1 row is his wording |
| 8 | Say the absent-class rule's firing cannot be quantified retrospectively; move the criticism out of the main text | His sentence verbatim; the discussion is Supplementary S3 |
| 9 | Compress the Methods; move the audit history and pseudocode to supplementary | S4 and S5; the leak narrative is out of the main text |
| 10 | Replace the supplementary's slogans with neutral accounting; shorten the AI disclosure | S1 rewritten to stored size, reruns, CPU time and the conclusion; S2 compressed |
| 11 | Three specific abstract rewordings | All three verbatim. The abstract is **250 words against JMI's limit of 250** — no headroom; any addition costs a cut |
| 12 | Bound the novelty claim to the literature actually reviewed | "Within the literature reviewed for this study, we did not identify…" |
| 13 | Delete Sec. 3.5 | Deleted, and a check asserts it is gone rather than reworded |
| 14 | Ten word-level corrections | All ten applied; each is a REQUIRED/REMOVED pair in the audit |
| 15 | Figure and table corrections | Fig. 1 caption 124 words; Fig. 2 gives the seed count and the averaging; Fig. 3 relabelled the prespecified seed-42 analysis **and given a three-seed panel (b)**, which was his preferred option; Fig. 4's title names seed 42; Tables 3 and 4 titled "Seed 42 only." with "(seed 42)" in the first column heading; Table 5's column renamed "Bootstrap replicates with contrast < 0" |
| 16 | Verify the references | Kim et al. 2026 confirmed final at *Biomed. Opt. Express* **17**(7), 3576–3591, with a 29 June 2026 author-list correction notice; the arXiv DOI is off the PyTorch reference; the Duke page carries an access date |

### Verification

`scripts/verify_paper.py` went from 322 checks to **387**, all passing, and
every new check was sabotage-tested — the property it guards broken on
purpose, to confirm the check names itself as failed. That found **one check
dead on arrival**: `results/crossval.csv` has no `divide_stem` column at all,
so testing its rows with `r.get("divide_stem", "")` could never fail. It now
asserts the column stays absent and that the CLI guard keeping it absent is
intact. Several harness defects were found and fixed before any run counted,
including a newline round-trip that silently rewrote every line ending of an
LF-stored file under `core.autocrlf`.

All three verifiers clean on 7 December: **396 paper, 170 thesis, 58 deck** at the end of that pass; **410 paper** after the bundle check below.

## Pre-send bundle check, 7 December 2026 — four defects, all in the cover letter

Everything in `scripts/verify_paper.py` enforced his review against the
manuscript. The cover letter goes to the same editor, makes the same claims,
and was checked for two things only: that it quotes no overlap figure, and
that it discloses the determination's non-independence. So it drifted, and a
cross-document sweep of his review against **every** file in the bundle found
four defects in it and none anywhere else.

| # | Defect | Why it mattered |
| --- | --- | --- |
| 1 | The letter offered the paper under the **withdrawn comparative title** — "Evaluation independence and aggregation choices move reported segmentation accuracy further than the tested architectural differences" | His item 2 approved a different title *because* it no longer says one effect beats another. This was the first sentence the editor reads, and it was the one place in the bundle not carrying his title |
| 2 | "Three configurations **differing in a single variable each**" | His item 7 says stop claiming this unless the ablation is run. It was run, and it sized the second difference at more than any contrast in Table 2 — so our own data contradicted the sentence |
| 3 | A leftover paragraph claiming the determination "**was made at faculty level**, by the Faculty of Economics and Business Administration" | It sat directly beneath the corrected paragraph saying the University has no competent body and a named individual who is the second author issued it. An editor reading both would see the authors contradict themselves about who issued their own ethics determination. The faculty route closed on 16 November; no faculty determination was ever issued |
| 4 | "**Some nine times** the architectural difference under test", one sentence after "none larger than +0.0265 Dice" | 0.1098/0.0265 is 4.1. Nine is the ratio against the +0.0125 single-variable contrast — a denominator the sentence did not name, immediately after naming a different one. The manuscript gives both ratios with both denominators; the letter now does too |

All four are corrected. The Farsiu enquiry, which lived inside the deleted
paragraph, is kept — moved into the paragraph that survives, now with its date
and the fact that no reply came.

**Ten new checks hold the letter to his review**, and all ten were
sabotage-tested: the defect each one exists to catch was reintroduced, the
verifier run, and the check required to name itself as failed. Ten caught,
none missed, the file byte-identical afterwards.

### A quoted number that nothing computed

Sec. 3.1's fold-3 deletion interval, −0.0949 to −0.0151, existed only as a
string in the manuscript and a matching string in the verifier. Nothing
computed it, so nothing could notice it going stale — which is exactly how the
thesis-overlap figure survived two rewrites. `analysis_stem_ablation.py` now
writes the whole single-fold-deletion analysis, and the manuscript's sentence
is rebuilt from what it wrote. Re-running the script changed **none** of the 52
pre-existing fields and added 44 under one new key. Four more sabotage-tested
checks bind the text to it.

Both numbers reproduce exactly from the per-fold data: mean of ten −0.035182,
deletion range −0.0536 to −0.0195 and negative under every deletion, fold 3
deleted −0.053557 with a bootstrap interval of [−0.094918, −0.015068] at the
analysis's own seed.

### Caption length: 122, not 124

The Fig. 1 caption check counted the source line, which carries the SVG path
and the em dash separating it from the caption. Neither prints. A reader counts
122 words; the check reported 124. It now counts what prints. Still inside his
100–130, and the covering note quotes 122.

### What was checked and found sound

- **Staleness.** Three result files were newer than the four journal figures
  built from them. All four were rebuilt: **byte-identical**, which
  independently confirms the earlier finding that regenerating those files
  changed no number.
- **Build currency.** All five documents rebuilt from current source to
  identical byte sizes, so nothing on disk lagged its Markdown. Of the four
  rebuilt but unchanged, `word/document.xml` hashed identically — only zip
  timestamps differed — so they were restored rather than committed as churn.
- **Rendering.** The built manuscript was opened and read back: 37 pages, 300
  paragraphs, 5 tables with the right headers, 4 figures at sensible
  dimensions, and **no leaked markup** — no `**`, no pipes, no carets, no
  backticks, no markdown links, no SVG paths in the text.
- **Every figure in Sec. 3.1** reconciled to `results/` and to
  `crossval.csv`: the one zero-Dice fit among all 90 is fold 3 of
  `2.5D:resnet18` at seed 42, and the divided stem reached 0.1302 there.
- **The covering note.** 39 of its factual claims are checked against the
  artefacts they came from by `scripts/check_draft4_email.py`. One was a
  tautology when first written — it checked that the note says "124 words"
  rather than measuring the caption — and finding that is what surfaced the
  122/124 discrepancy above.
- **The thesis was not touched.** No file under `docs/thesis/`, no thesis
  `.docx`, no `.pptx`. `verify_thesis.py` stayed at 170/0 throughout, and it
  still asserts that `full_export.md` carries its original wording, so no pass
  can quietly tidy an examined document.

**Verifiers after this pass: 410 paper, 170 thesis, 58 deck. None failing.**

## Draft 4 sent, and his reply of 16 December 2026 — the science is closed

Draft 4 went to him with the covering note of `docs/paper/draft4_email.txt`:
the stem ablation he asked for in item 7, the item 4 correction to the fold
arithmetic, the determination for signature, and the fourteen other sections
of his 27 November review. He replied in nine lines:

> The scientific work is sufficiently mature. Do not keep searching for new
> analyses to increase significance. Finish the ethics determination. Freeze
> the repository. Generate the Zenodo DOI. Perform the JMI formatting
> precheck. Run iThenticate. Perform one final consistency audit. Submit.

Two things that reply settles, and one it does not.

It **closes the science**. No further experiments, re-fits or sensitivity
analyses, however tempting a wider interval looks. The stem ablation is the
last fit this paper reports. It also **approves draft 4**, which answers his
own note 3 on coauthor approval for everything except the release fields and
the determination wording, neither of which existed when he read it.

It does **not** supply the determination. "Finish the ethics determination"
is addressed to the authors, but the determination is the one artefact in
the bundle that only he can complete: it is his signature, his office, his
operative wording and his date, and the manuscript must quote that wording
verbatim rather than paraphrase it. He is the bottleneck on his own
instruction, and he may not have noticed. The ask back to him is narrow and
should not be mixed with anything else.

| His instruction | Status |
| --- | --- |
| Finish the ethics determination | **Blocked on him.** Four fields and a signature |
| Freeze the repository | Ready. No remote exists yet; history scanned clean |
| Generate the Zenodo DOI | Ready. `.zenodo.json` written, matches `CITATION.cff` |
| JMI formatting precheck | Waits on the submission build, which waits on the fields |
| Run iThenticate | Needs the institutional account |
| One final consistency audit | **Done.** `scripts/final_consistency_audit.py`, 24 checks |
| Submit | Last |

## The determination came back signed — 28 December 2026

He returned it as a PDF, signed, reference **ULR-P126**, dated **08/12/2026**
— 8 December, in day-month order, which is how the manuscript writes it so
no reader takes it for 12 August. His position as he signed it: *Associate
Professor - MIS department - Business Faculty building Office 301, Hadath
Campus, Lebanese University*.

His operative determination, quoted in the manuscript rather than
paraphrased, is that the study *"does not constitute research involving
human participants for the purposes of institutional review"* and that
*"institutional review board approval is accordingly not required for this
study"*.

Informed consent is recorded as **not applicable, not waived**. His Part 4
says the requirement "does not arise" because the study involves no human
participants. A waiver is a body setting aside a requirement that did arise;
this is not that, and the two are not interchangeable on a submission form.
He also makes no finding about the consent arrangements under which Duke
originally acquired the dataset, and the manuscript says so.

The manuscript's ethics passage is now filled and carries all three required
sentences, including the disclosure that the determination was issued by a
named individual rather than a committee, that the individual is the second
author and not independent, that the University has no body with
jurisdiction, and that no faculty determination was issued.

**Open fields: eight → four.** Only the release fields remain — repository
URL, version tag, commit hash, Zenodo DOI.

### Two things this raised

**The signed PDF must never be committed.** `docs/paper/` is tracked, and
this repository is about to be published to GitHub and archived on Zenodo.
Git history is permanent: a signature committed once is not withdrawn by
deleting the file in a later commit. The PDF is gitignored, the pattern is
in `check_release_ready.py`'s forbidden list, and the guard was tested
against the real filename. What the paper needs from that document is its
wording, which is quoted; nobody needs the image of the page.

**Part 3 is unsigned.** The determination is in two halves: the applicant
declares the facts and signs, then the issuing authority determines on that
declaration and signs. Part 4 and Part 7 carry his signature. The applicant's
signature block — *Nour Mostapha Daher, master's candidate* — is still blank,
with blank date. A determination made "on that declaration and on nothing
else", where the declaration is unsigned, is weaker than it needs to be. This
should be signed and the PDF reissued before anything is uploaded.

### Five checks were inverted, not deleted

Five checks asserted that these fields were *still open*, so that filling
them could not quietly drop the disclosures. Filling them made all five fail,
and deleting them would have been exactly the silent drop they guarded
against. They now assert the transcribed wording instead. The covering note
of 16 December says "eight bracketed fields"; it was sent, so it is **not**
edited to match — its checker now pins that claim as the historical statement
it is and checks today's count separately.

Twenty-three sabotage cases across the new and inverted checks: all caught,
including a reference one character out, the date read in US order, "waived"
substituted for "not applicable", each disclosure sentence trimmed, and the
sent note quietly rewritten.

## Frozen, archived and cited — 28 December 2026

The repository is public, the release is archived, and the manuscript cites
both. **Zero open bracketed fields**, and `--submission` builds for the first
time: *no open fields: uploadable*.

| What | Value |
| --- | --- |
| Repository | `https://github.com/NourDah/retinal-oct-fluid-segmentation` |
| Release tag | `v1.0.0` |
| Cited commit | `c2270f3` |
| **Concept DOI** | **`10.5281/zenodo.25727113`** |
| Version DOI (**not** cited) | `10.5281/zenodo.25727114` |

The concept DOI is the one in the paper. It always resolves to the latest
version; the version DOI would pin a reader to v1.0.0 even after a correction
is archived. A check asserts the version DOI appears nowhere in the
manuscript.

Zenodo's deposit was verified against `.zenodo.json`: title character-identical
to `CITATION.cff`, both creators with affiliations, type software, MIT,
open access, the description stating the archive contains no retinal imaging
data, and the Duke dataset's paper DOI as a related identifier.

The push was verified in both directions — the eleven required release
contents are present and fetchable, and `users.json`, `data/raw`,
`results/predictions` and `figures/screens` all return 404.

### The circularity, as the runbook predicted

The cited commit `c2270f3` does not contain the DOI that cites it. It cannot:
the fields were filled afterwards, which makes a later commit. What is
archived and citable is the code, protocol and per-fit results at the frozen
commit, which is all a reader needs to recompute every number in the paper.

### Nine checks inverted at the freeze

Four in `verify_paper.py`, three in `check_release_ready.py`, two in
`final_consistency_audit.py` and two in `check_draft4_email.py` asserted the
release fields were *still open*, so that nothing could claim an archive that
did not exist. The archive exists now, so they assert the published values
instead. Eight sabotage cases on the new ones, all caught — including the
version DOI substituted for the concept DOI, a transposed digit, a wrong
commit, a placeholder creeping back, and `CITATION.cff` drifting out of step
with the paper.

### Still open in the cover letter

`[date of submission]`, filled on the day it goes, and the optional suggested
reviewers slot.

## Formatting precheck run — 28 December 2026

The submission copy went to the SPIE-sponsored Penelope technical check
(`penelope.ai/journals/spie/jmi`), his item 1. It checks 30+ parameters
across ethics, declarations, title page, abstract, structure, figures and
tables, referencing and counts. The report is returned by e-mail to the
first author's university address, which is not recorded here.

The university address was used rather than a personal one, consistent
with the same day's work removing a personal mailbox from the repository
and its history.

Whatever it flags is formatting, not science: the science was closed by
his instruction of 16 December and nothing in this pass reopens it.

## Still to do before submission, as of 7 December 2026

| Item | Who | Note |
| --- | --- | --- |
| **Sign the determination** | Dr. El Moussaoui | Blocker 1. His position, wording, date and reference. Do not guess any of them |
| **Repository, release tag and Zenodo DOI** | The authors | Blocker 1b. There is still no remote. The release contents he listed in his item 1 are enumerated in his review |
| **Penelope.ai formatting precheck** | The authors | `https://www.penelope.ai/journals/spie/jmi`. His item 1 asks for it after the scientific corrections, on the final clean DOCX, then a PDF inspected page by page |
| **iThenticate or Turnitin similarity check** | The authors | His item 1. Also re-measures the thesis overlap — see below |
| ~~**Re-measure the thesis overlap**~~ | — | **Done 7 December.** 4.2% of 8-word sequences, longest run 32 words, by `scripts/measure_thesis_overlap.py`, which writes `results/thesis_overlap.json` and is checked against it. This is self-overlap between two documents the authors wrote and is **not** the similarity check the journal asks for; that is the iThenticate or Turnitin run above, against published literature |
| **Coauthor approval of this version** | Dr. El Moussaoui | His note 3. The cover letter asserts both authors approved *the submitted* manuscript, so it must be this draft and not an earlier one |
| **The journal's topical section** | The authors | Asked on the submission form; the section list has still not been seen |
| **Plain-language summary, 200 words** | The authors | Optional, on the form, not in the manuscript |
| **ORCID** | Both | Encouraged, not required |

## Submitted, 29 December 2026

Manuscript **JMI-260886P-1**, lodged through SPIE's Author Hub. The list above
is kept as it stood; what follows says how each open item actually closed, so
the record shows the outcome rather than the intention.

| Item above | How it closed |
| --- | --- |
| Sign the determination | Signed by both parties, 8 and 28 December. ULR-P126 |
| Repository, release tag, Zenodo DOI | `v1.0.0`, commit `c2270f3`, concept DOI `10.5281/zenodo.25727113` |
| Penelope.ai precheck | Run. 16 passed, 9 optional failures, one real: the abstract, trimmed 250 → 243 |
| iThenticate or Turnitin | Handled by the supervisor ahead of submission. The self-overlap re-measurement against the exact submitted copy is unchanged at 4.2%, longest run 32 words |
| Coauthor approval | Draft 4 approved across his sixteen sections. The four changes since — the ethics passage filled with his own signed wording, the repository fields filled with published values, the abstract trimmed, the first author's name spelling corrected — alter no result, no number and no claim |
| The journal's topical section | **Image Perception, Observer Performance, and Technology Assessment.** The list was finally visible on the form: nine categories, and this is the only one covering assessment methodology. The paper proposes no method, so Image Processing would have filed it beside the architecture papers it argues against |
| Plain-language summary | Drafted at 196 words and available, `docs/paper/plain_language_summary.md` |
| ORCID | Both. The first author registered one on the day; the second author's is `0000-0003-0343-8721`, verified against the public ORCID record, whose e-mail matches the corresponding address printed in the manuscript |

Open access was declined. SPIE's gold route is 1,675 USD against a paper that
states no funding supported it; their green route is free and permits
immediate deposit with no embargo, which is where the code archive already
sits. The choice has no bearing on review or on timing, and SPIE say so on the
form.

Nothing further is due from the authors until the editorial office responds.
