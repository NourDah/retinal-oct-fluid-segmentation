# Supplementary material

*Patient Independence, Metric Aggregation, and Architecture Effects in
Retinal OCT Fluid Segmentation.* Nour Moustapha Daher and Ali El Moussaoui.

This file holds material moved out of the main manuscript on review: the
operational detail behind Recommendation 4 (S1), the record of generative-AI
use (S2), the properties and limits of the absent-class rule in the loss (S3),
the two-level resampling procedure step by step (S4), and the
protocol-deviation audit trail (S5). Nothing here is required to follow the
argument of the paper, and no result depends on it; S4 is the one section a
reader reproducing the sensitivity analysis of Sec. 3.4 will need.

---

## S1 Storage and run-time figures behind Recommendation 4

Recommendation 4 asks that held-out predictions, targets and identifiers be
retained whenever data-governance constraints permit, and states that the cost
of doing so was negligible while the cost of not doing so was two complete
reruns. The figures are these.

**What retention costs.** The retained per-slice predictions, targets and
identifiers of the 90 architectural fits occupy 478,557 bytes as compressed
NumPy archives. Those of the 30 evaluation-design fits occupy 376,348 bytes.
Those of the 10 stem-initialisation fits of Sec. 3.1 occupy 51,998 bytes.
The three sets are counted separately because they come from different
experiments.

**What the first omission cost.** The architectural sweep originally saved no
prediction arrays. When the declared pooled endpoint was found to have been
computed as a mean of per-batch scores (Sec. 2.7.1), the correct statistic
could not be recomputed from what had been kept, so all 90 fits were refitted.

**What the second omission cost.** The ten evaluation-design fits of Sec. 2.4
saved no per-slice output either. Answering the objection to their dependence
structure therefore required fitting them again. That rerun reproduced the ten
seed-42 fits exactly and extended the experiment to seeds 43 and 44.

**Summary of the accounting.** Stored output was 478,557 bytes for the
architectural sweep, 376,348 bytes for the evaluation-design experiment
and 51,998 bytes for the stem-initialisation ablation, each reported
against the experiment it belongs to. Two complete reruns were
required: 90
architectural fits and 30 evaluation-design fits. The 30 evaluation-design
fits took approximately four hours of CPU time on the single-threaded host
described in Sec. 2.8. The 90 architectural fits took 24.0 hours in total, at
a median of 879 seconds per fit. Retention of the prediction arrays was
therefore inexpensive relative to recomputation, by a margin of under one
megabyte of storage against approximately 28 hours of CPU time. The ten
stem-initialisation fits of Sec. 3.1 were a new experiment rather than a
rerun and are not part of that total; they took 2.7 hours and retained
their per-slice output from the outset.

---

## S2 Generative AI use

Sec. 2.8 states that Claude (Anthropic) was used to assist with manuscript
drafting, language editing, and generation of analysis and figure-production
scripts under author direction. The scripts so produced include the
aggregation sensitivity analysis of Sec. 2.5, the two-level resampling
analysis of Sec. 2.6.1, and the verification scripts that re-check every
figure in the manuscript against the per-fit result files. The authors
reviewed each script, executed it themselves and read its output. No AI tool
generated, selected, altered or filtered any research datum, and none set a
hypothesis, an endpoint, an aggregation rule, a threshold or a
model-selection criterion. The authors are responsible for all content.

---

## S3 The absent-class rule in the Dice term

Sec. 2.3 gives the operative definition: within the macro soft Dice term, a
class absent from a sample's reference annotation whose summed predicted
softmax probability over the slice is at most 0.5 contributes no term to that
sample's mean; a class absent from the annotation but predicted above that
mass is retained and penalized; and a sample in which no class is present on
either side contributes no Dice term at all. Three properties of that rule
are reported here rather than in the main text.

**What is thresholded.** The quantity is the summed softmax mass for the class
over all 65,536 pixels of the slice, not a maximum probability. The threshold
is therefore half a pixel of such mass: high enough to ignore numerical
leakage from the softmax, low enough that a genuine one-pixel false positive
is retained and penalized.

**Where the value came from.** 0.5 was the implementation default. It was not
a parameter of the frozen design, and no sensitivity analysis over it was run.

**The discontinuity.** The rule is a hard threshold on a continuous quantity
and is therefore discontinuous in the prediction at that point. We report this
as a defect of the formulation rather than defend it. The cross-entropy term,
which carries half the loss, is continuous everywhere and is computed on every
sample. Because the head has two classes, the rule can omit a sample's whole
Dice term rather than one class of several. It is eligible on the 32 of 110
annotated B-scans (29%) that carry no annotated intraretinal fluid, ranging
from 1 to 7 of the 11 annotated slices of a patient.

**What cannot be established.** Because triggering was not logged during
training, the frequency and architecture-specific impact of this rule cannot
be quantified retrospectively. The retained prediction arrays hold held-out
predictions from each selected checkpoint, not the per-sample loss state of
the training batches on which the rule acted, so the number of times it fired,
whether it fired at different rates in the two architectural arms, and whether
it influenced the epoch at which early stopping triggered are all unrecoverable
from what was kept. A formulation without a discontinuous exception --
generalized Dice, Tversky, or a Dice ratio accumulated over the batch rather
than averaged per sample -- would avoid the issue, and we note it as the
correction a replication should adopt rather than as a change made here, since
changing the loss would require all 90 architectural fits to be repeated.

---

## S4 The two-level resampling procedure, step by step

Sec. 2.6.1 defines the analysis; this is the procedure in full, because it is
asymmetric between the two evaluation sets and a reader cannot reconstruct it
from a short description. A fold's contrast is pooled Dice on its
held-out-slice set minus pooled Dice on its unseen-patient set, both computed
on one set of weights. One replicate is formed as follows.

1. **Outer level.** Ten folds are drawn with replacement from the ten. A fold
   is indexed by its held-out patient, so this is the patient level.
2. **Inner level, unseen-patient set.** Its 11 annotated slices all belong to
   one patient, so there is no patient level to draw on this side: 11 slices
   are drawn with replacement from those 11, and no patient-level draw is
   performed.
3. **Inner level, held-out-slice set.** Its 17 slices come from eight
   patients, about two each. Its eight contributing patients are drawn with
   replacement from those eight; then, within each drawn patient, that
   patient's own slices are drawn with replacement from its own, preserving
   its slice count. The number of patients drawn equals the number observed;
   the number of slices in a replicate is the sum of the drawn patients'
   slice counts and so varies between replicates.
4. **No pairing between the two sides.** They are resampled independently.
   They hold different slices scored by the same weights, and the held-out
   patient is asserted in code to be absent from its own held-out-slice set,
   so there is no correspondence to preserve. This differs from the
   architectural comparison, where the arms share slices and the paired
   difference is formed before resampling.
5. **The ratio is rebuilt, not averaged.** Dice numerators and denominators
   are recomputed from the resampled prediction and target arrays; precomputed
   per-slice Dice values are never averaged. A patient carrying a heavier
   lesion burden therefore contributes more to the ratio, which is a property
   of the declared endpoint rather than of the resampling.
6. **Undefined draws are counted, not scored.** A drawn set in which
   intraretinal fluid is absent from both prediction and annotation leaves
   pooled Dice undefined. That fold contributes no contrast to the replicate
   rather than a score of 1.0, and the occurrence is recorded: 71, 80 and 62
   of the 100,000 fold draws at seeds 42, 43 and 44 respectively. No replicate
   lost every fold, so all 10,000 replicates were used at every seed.
7. **The interval.** The replicate statistic is the mean contrast of the ten
   drawn folds; the interval is the 2.5th and 97.5th percentiles of 10,000
   such means.

The reference implementation is `scripts/analysis_h4_hierarchical.py` in the
released repository. Two gates abort it rather than warn: each side's pooled
Dice recomputed from the saved arrays must reproduce the figure its fit
recorded, and the full-data mean contrast must reproduce the recorded
endpoint.

---

## S5 Protocol-deviation audit trail

Sec. 2.7.1 names three implementation defects found during the study:
the checkpoint-selection leak, incomplete random-number control, and the
batch-dependent endpoint. The full audit trail for each — the diagnostic
output that established it, the commit that corrected it, the runs that were
discarded, and the determinism checks that followed — is in the released
repository under `audit/`, together with the frozen design document and its
amendment record.
