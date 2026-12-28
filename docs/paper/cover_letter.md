# Cover letter

*Draft for the supervisor's approval. The bracketed fields are the ones still
outstanding. Not to be sent until the institutional determination of
`determination.md` is signed and inserted into the manuscript.*

---

**To:** The Editor-in-Chief, *Journal of Medical Imaging*, SPIE

**Subject:** Submission of an original research paper

**Date:** *[date of submission]*

---

Dear Editor,

We submit for your consideration a research paper entitled "Patient
Independence, Metric Aggregation, and Architecture Effects in Retinal OCT
Fluid Segmentation."

The paper addresses a question the segmentation literature raises constantly
and rarely measures. Reported Dice coefficients are compared across papers as
though they were properties of the networks that produced them, yet the same
predictions yield different figures depending on how the data were split and
how per-slice scores were combined. The leakage and metrics literatures
establish that both choices matter. What has been missing is a figure for how
much they matter *relative to the effect a study is actually testing*, measured
on the same cohort, with the same pipeline and the same frozen protocol, so
that the two magnitudes can be set side by side.

We supply that comparison for one task. Three configurations were fitted
under nested leave-one-patient-out cross-validation at three seeds: ninety
fits. Two of the three contrasts between them isolate a single variable; the
second arm differs from the baseline in input dimensionality and in the stem
adaptation its channel count forces, and we report a ten-fold ablation that
sizes that second difference rather than only declaring it. The baseline was then refitted
ten times with a fifth of its training slices withheld before any gradient
step, and each of those checkpoints was scored under two evaluation designs
and, with no model refitted, three aggregation rules. The two comparisons are
separate sets of fits, as they have to be — slices cannot be withheld from
training without training again — and what makes their magnitudes comparable
is that both are paired differences over the same ten patients, on the same
task, under the same endpoint. The architectural differences were inconclusive
at ten patients, none larger than +0.0265 Dice. Changing the evaluation design
moved the identical weights by +0.1098 Dice — descriptively 8.8 times the
+0.0125 that separates the two architectures the study was built to compare,
and 4.1 times the +0.0265 that is the largest difference between any two of its
arms — and re-aggregating the identical predictions with equal weight per slice
reversed that contrast to −0.0271. Both ratios are descriptive: numerator and
denominator come from separate experiments, and no inferential comparison
between them is claimed.

**Why this journal.** The result is not a new segmentation method, and it would
sit badly in a venue that asks for one. It is a measurement of how much the
measuring instrument moves, made under the conditions a medical-imaging study
actually runs in: one cohort, ten patients, annotations from a single public
source, a laptop-class compute budget. The *Journal of Medical Imaging*
publishes both the development of medical image analysis methods and their
assessment, and its readership is the audience that compares Dice coefficients
across papers and has to decide what a difference between two of them means. The paper is addressed to that reader
rather than to a methods reader: it asks what a reported accuracy figure is a
property of, and answers with an experiment rather than an argument. We also
believe it is more useful to this readership than to a machine-learning one,
because the confound it quantifies is specific to how imaging cohorts are built
— many slices per patient, few patients — and not to learning algorithms in
general.

We draw the Editor's attention to what we have deliberately not claimed. Our
two evaluation sets differ in two respects at once, patient independence and
pooling breadth, and the pooling component alone is +0.1369, which exceeds the
headline figure. We therefore do not present +0.1098 as a measurement of data
leakage, and we report the decomposition in the Results rather than in a
limitation. The claim that survives is about evaluation independence and
aggregation taken together, and it is the claim the title makes.

Three further points for the record.

**Relation to a thesis.** This manuscript derives from the first author's
master's thesis, *OCT retina image recognition and machine learning for increasing diagnosis accuracy*,
submitted at the Lebanese University in 2026. The thesis is not a refereed publication. The present manuscript
reports a focused analysis drawn from that work and has been substantially
rewritten for this submission; some methodological description is necessarily
shared, and we expect a similarity screening report to reflect that. The work
has not been published elsewhere, is not under consideration elsewhere, and
has not appeared in any conference proceedings.

**Human participants.** The study is a secondary analysis of a published,
fully de-identified imaging dataset obtained from its originating laboratory
under that laboratory's stated terms of use. No new human-participant data
were collected, no participant was recruited or contacted, and no identifiable
record was accessed. The determination is stated in the manuscript's *Use of
Human Participants* section and names the issuing body and the position under
which it was issued. We draw your attention to one feature of it rather than
leave it to be noticed: Lebanese University has no research ethics committee or
institutional review board with jurisdiction over this work, so the
determination was issued by a named individual holding a University position
who is also the second author of this manuscript. It is therefore not a
determination from a body independent of the authors, and we do not describe it
as an institutional review board approval. Before seeking it we asked whether
a university-level or faculty-level ethics committee had jurisdiction over the
question; none does, and none would issue a determination, which is why the
document takes the form it does. We will supply the signed document, and will
follow whatever course the editorial office considers appropriate.

We have also written to the originating laboratory, on 30 October 2026, to ask
whether the source acquisition carried an institutional review board approval
and under what reference. No reply has been received. If a reference is
supplied it will be added, and if none is, the manuscript will say so rather
than imply otherwise.

**Use of a generative AI assistant.** This is disclosed in Sec. 2.8 of the
Materials and Methods, as the journal requires, including what the tool was
used for and the kinds of prompt involved. No AI tool selected, generated,
altered or filtered any research datum, and none set a hypothesis, endpoint,
threshold or model-selection rule. Every reference, numerical value, analysis
and interpretation was independently verified by the authors against the
published sources and the per-fit result files. The authors accept full
responsibility for the entire content of the manuscript.

The analysis code, the design document that fixed the hypotheses and endpoints
before any experiment ran together with its amendment record, and the per-fit
result files are available at https://github.com/NourDah/retinal-oct-fluid-segmentation (doi: 10.5281/zenodo.25727113). The held-out predictions and their
identifiers are retained, so any statistic reported in the paper can be
recomputed without retraining.

The four figures are supplied as PNG at 2400 px across, which is 356 ppi at the
two-column width of 6 3/4 in. None carries an embedded title or commentary, the
captions being set in the manuscript; the smallest type in any of them sets at
8.3 pt at that width, no line is lighter than 0.5 pt, and all four were checked
for legibility in grayscale.

We declare no conflicts of interest. This research received no specific grant
from any funding agency in the public, commercial, or not-for-profit sectors.
Both authors have read and approved the submitted manuscript and agree to its
submission, and the contributor roles are stated in the manuscript.

*[Optional, if wanted: suggested reviewers — three names with affiliations and
e-mail addresses, none of them at either author's institution and none a
recent collaborator.]*

Thank you for considering the paper.

Yours sincerely,

**Ali El Moussaoui**, PhD
Corresponding author
Faculty of Economics and Business Administration, Lebanese University
ali.elmoussaoui@ul.edu.lb · +961 3 088288

on behalf of both authors: Nour Mostapha Daher and Ali El Moussaoui.
