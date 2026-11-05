# Patient Independence and Metric Aggregation Can Outweigh Architecture Effects in Retinal OCT Fluid Segmentation

**Nour Mostapha Daher**^a^ and **Ali El Moussaoui**^a,\*^

^a^Lebanese University, Faculty of Economics and Business Administration, Place du Musée, Badaro, P.O. Box 6573/14, Beirut, Lebanon

^\*^Address all correspondence to Ali El Moussaoui, ali.elmoussaoui@ul.edu.lb

*Target: SPIE Journal of Medical Imaging. Draft 2, revised to the supervisor's notes of 30 October 2026. This line is a working note and is removed before submission.*

---

## Abstract

**Purpose.** Segmentation accuracy is reported as a property of a model, yet the same predictions give different figures depending on how the data were split and per-slice scores combined, neither always stated. We measure how far the two move a reported Dice, against an architectural comparison on one cohort.

**Approach.** Three configurations one variable apart — input dimensionality, encoder depth — were fitted to the Duke diabetic macular edema cohort (10 patients, 110 annotated B-scans) under nested leave-one-patient-out cross-validation at three seeds: 90 fits. The baseline was refitted at three seeds with a fifth of its training slices withheld before any gradient step, scored on those slices and on an unseen patient, and re-scored under three aggregations.

**Results.** No architectural difference exceeded +0.0265 Dice, every interval containing zero. The same weights differed by +0.1098 between the two evaluation sets (95% confidence interval +0.0388 to +0.1883), descriptively nine times that. Resampling patients then slices moves the interval onto −0.0035 to +0.1820, and two further seeds roughly halve the estimate: the direction holds throughout, the size and the exclusion of zero do not. Aggregated with equal weight per slice, the identical predictions reverse the sign, to a −0.0271 whose interval contains zero.

**Conclusions.** Evaluation independence and aggregation moved reported performance further than the architectures under test, one aggregation reversed the sign, and the larger effect's size was seed-dependent. They were not varied independently, which is itself the finding: a segmentation result reported without its splitting protocol and aggregation rule is incompletely specified.

**Keywords:** retinal optical coherence tomography; fluid segmentation; evaluation methodology; data leakage; aggregation; reproducibility.

---

## 1 Introduction

Reported accuracy in medical image segmentation is routinely treated as a property of a model. A paper proposes an architecture, scores it against a benchmark, and compares the resulting Dice coefficient^1^ with figures from other papers. That comparison carries two assumptions: that the number is a property of the network, and that it was produced in a way comparable to the numbers beside it. Retinal fluid segmentation on optical coherence tomography (OCT)^2,3^ follows that pattern. Cascaded and attention-based architectures have been proposed for the task,^4,5^ and a multi-vendor benchmark was organized to compare such methods on common data.^6^

Two choices make those assumptions fragile. The first is the splitting protocol. Adjacent B-scans sample retinal tissue at intervals of 118 to 128 micrometers in the cohort used here,^7^ and are correspondingly correlated. That correlation is not merely assumed; it is exploited deliberately. A fluid-segmentation method learns representations from the similarity of adjacent slices within a volume,^8^ and a separate line of work synthesizes intermediate slices from it.^9^ A split performed at the level of the slice therefore may therefore place strongly correlated observations from the same volume on both sides of the training boundary. Kapoor and Narayanan surveyed machine-learning-based science and found leakage reported in seventeen fields, collectively affecting 294 papers. Their taxonomy names non-independence between training and test samples as one of its eight types, and describes the case in which training and test samples come from the same people or units as a common one.^10^ The second choice is aggregation. A Dice coefficient computed per slice and averaged is not the quantity obtained by accumulating the same predictions into one ratio per patient: the first gives a slice containing four fluid pixels the same weight as one containing four thousand, while the second weights by lesion area. Taha and Hanbury argued that metric selection should follow from the properties of the task and noted that incompatible definitions of the same metric circulate in the literature.^11^ Reporting of both choices is inconsistent. Across 400 papers from two major artificial-intelligence conference series, between 20% and 30% of the variables needed to reproduce an experiment were documented. Not one documented all of them.^12^

We did not identify a retinal fluid-segmentation study that compared the size of these effects against the size of the architectural effect it was built to test. The leakage literature establishes that optimism exists and catalogs its forms; it does not supply a figure for a given task that can be placed next to an architectural difference measured on the same cohort under the same protocol. Without that comparison a reader cannot tell whether a reported gain of a few Dice points is a property of the proposed network or an artifact of how it was scored.

This paper supplies that comparison for one task: segmenting intraretinal fluid in diabetic macular edema. That fluid threatens central vision in diabetic retinopathy,^13^ a leading cause of preventable blindness among adults of working age,^14^ and its volume is already being tested as an indicator of which eyes need treatment.^15^ We fit three configurations that differ in one variable each, under a design frozen before any experiment ran. We then refit the baseline with a fifth of its training slices withheld before any gradient step, so that one set of weights can be scored under two evaluation designs and, afterwards, under three aggregations. The two comparisons cannot share checkpoints, because withholding slices from training requires its own fits; what they do share is the cohort, the pipeline, the frozen protocol and the endpoint, and both are reported as paired differences over the same ten patients. That is what makes their magnitudes comparable.

We report three results. Architectural differences are inconclusive at this sample size. The evaluation-design contrast is descriptively nine times the single-variable architectural contrast the study was built to test, and about four times the largest difference between any two of its arms. And the same predictions, re-scored under an equal-weight slice mean, reverse the sign of that gap.

Our third result bounds what the second may be attributed to, and we give that bound its weight up front instead of reporting a headline figure and qualifying it afterwards. Our two evaluation sets differ in two respects at once: patient independence, which is the question, and the breadth over which per-slice scores are pooled, which followed from the fold. The second is on its own large enough to account for the whole of the measured gap. This paper's claim is therefore about evaluation independence and aggregation taken together, and not about leakage alone.

## 2 Methods

### 2.1 Data

The Duke diabetic macular edema cohort provides optical coherence tomography volumes from ten patients acquired on a Heidelberg Spectralis device, with fluid and layer annotations from two independent graders.^7^ Each volume holds 61 B-scans, of which 11 carry pixel-level annotation, giving 110 annotated B-scans and 41,902,080 labeled pixels in total. Grader 1 was declared the reference annotation in advance. Both the union and the intersection of the two graders were rejected: the union produces systematically larger masks and the intersection systematically smaller masks than either grader alone, and either would change the quantity the endpoint measures.

Two properties of this cohort shape the analysis, and both are reported in full. Inter-grader Dice is 0.4939, ranging from 0.3427 to 0.6390 across patients, so the reference annotation is itself uncertain; speckle is intrinsic to the modality and limits how sharply a fluid boundary can be defined.^16^ Lesion burden varies twenty-fold between patients, from 0.104% to 2.123% of annotated pixels, so heterogeneity between folds is a property of the cohort and not an artifact of the split.

All 610 B-scans of the cohort were converted and verified pixel-identical to the source arrays, including the 500 unannotated slices, because a network given a window of neighboring slices requires unannotated neighbors as input even when it is supervised only on the annotated center slice.

### 2.2 Configurations

All three configurations use a U-Net decoder with an ImageNet-pretrained residual encoder.^17,18^ They differ in one variable each (Table 1). Arm A is the baseline: a ResNet-18 encoder taking a single B-scan. Arm B differs from A only in input dimensionality, taking a window of 2K+1 = 7 contiguous B-scans stacked as input channels and supervised on the annotated center slice alone, with the window clamped at volume boundaries so that no window crosses from one patient's volume into another's. Arm C differs from A only in encoder depth, substituting a ResNet-50.

Everything else is held fixed: image size 256 × 256 px, batch size 4 with 2 gradient-accumulation steps for an effective batch of 8, Adam at a learning rate of 1 × 10⁻³ with no scheduler, ImageNet weights from a single source with the first convolution adapted to the input channel count, and no augmentation of any kind. Augmentation was omitted to avoid introducing an additional uncontrolled factor into the comparison: any transform would have to be applied identically to all three arms to leave the contrast intact. That reasoning also ruled out two substitutions for the baseline: a self-configuring pipeline, which adapts many settings to a dataset at once,^19^ and a transformer-based segmentation architecture.^20^ Either would have differed from the baseline in more than the one variable under test.

### 2.3 Training and model selection

Fold construction is nested leave-one-patient-out with ten outer folds. Within each fold eight patients train, one patient is the inner validation set driving early stopping and checkpoint selection, and one patient is the held-out test set, read once after the weights are fixed. Patient-level disjointness across all three sets is asserted in code, and a violation raises rather than warns.

The nesting is not incidental. An earlier implementation ran early stopping, checkpoint selection and the reported score on the same held-out patient, so the reported figure was a maximum over epochs taken on the data meant to estimate generalization. That bias grows with the epoch budget and is larger for whichever arm has the noisier validation curve — that is, it is unequal between precisely the arms being compared — and no patient-level disjointness check detects it, because no patient crosses a boundary. The leak runs through the stopping rule and not through the data.

The checkpoint is the epoch of highest inner-validation macro Dice, ties breaking to the earliest such epoch at a tolerance of 1 × 10⁻⁶. Early stopping uses the same signal, with patience 15 epochs, a minimum of 20 and a maximum of 100. Training loss is never consulted for either purpose. The loss is an equally weighted sum of a cross-entropy and a macro soft Dice term excluding background. The cross-entropy takes the raw logits and is weighted by measured pixel frequency: the inverse square root of frequency, normalized to mean 1.0 and clamped to the range 1/50 to 50. Those frequency weights are measured on each fold's training subset alone, from at most 200 sampled items. The Dice term is computed on softmax probabilities rather than on thresholded labels, with a smoothing constant of 1.0 added to both the numerator and the denominator of the ratio. A class absent from a sample's reference annotation whose summed predicted probability is at most 0.5 contributes no term to that sample's mean, so a slice empty of fluid is not scored a spurious 1.0; a class absent from the annotation but predicted above that mass is retained, so a hallucinated compartment is still penalized. A sample in which no class is present on either side contributes no Dice term at all.

The architectural experiment is 90 fits: three arms by three seeds (42, 43, 44) by ten folds, each in its own process.

### 2.4 The two evaluation designs

The comparison of interest scores one set of weights twice, and it is its own experiment. Slices cannot be withheld from training without training again, so the baseline configuration was refitted ten times at seed 42 for this purpose. Those ten fits are not among the 90 of Sec. 2.3: they train on 71 annotated slices where those train on 88, and they draw their own inner validation patient in each fold. For each of the ten outer folds, 20% of the training patients' annotated slices were removed from the training index before any gradient step and held as a slice-level evaluation set; the remaining annotated slices of those eight patients trained the model. The held-out patient's eleven annotated slices form the patient-level evaluation set. Each fold therefore partitions all 110 annotated slices as 71 training, 11 inner validation, 17 slice-level evaluation and 11 patient-level evaluation (Fig. 1).

Three properties of this design bound the interpretation. No slice in the slice-level evaluation set received a gradient step, so the comparison measures evaluation on slices from training patients and not reuse of training slices. No input window crosses the training–evaluation boundary within a volume. And lesion burden was not matched between the two evaluation sets; it could not be, because each is determined by the fold.

A fourth property governs what the result can be read as, so it belongs here and not in the discussion. The two sets differ not only in patient independence but in the breadth over which scores are pooled: the slice-level set pools 17 slices drawn from eight patients, the patient-level set 11 slices from one. Because the declared endpoint is a pooled ratio, breadth is itself capable of moving the score, and this design cannot separate the two effects. Sec. 3.3 measures the pooling component directly, and the contrast reported in Sec. 3.2 should be read with that measurement beside it rather than as a measurement of non-independence.

That contrast is therefore between two whole evaluation designs — a patient-non-independent set pooled over eight patients, and an independent set pooled over one — and not between patient independence and its absence with everything else held equal. It is not claimed to be equivalent to every published slice-level split.

### 2.5 The three aggregations

Each of the 90 architectural fits records its held-out predictions, their targets and their identifiers — volume and slice index for every scored B-scan — so that any statistic can be recomputed from them without retraining. The ten evaluation fits instead compute all three aggregations as they score, and record the three figures for each of their two evaluation sets. Either way the same predictions are scored three ways, with no model refitted:

1. Pooled patient-level Dice over the annotated B-scans, the primary endpoint declared in advance: the annotated slices of a patient are concatenated and one ratio is computed over the union, so a slice contributes in proportion to its lesion area.
2. Equal weight per slice: a Dice computed per slice and averaged, so every slice counts the same regardless of how much fluid it holds.
3. Batch mean: the mean of per-batch scores, which is the quantity an implementation produces when it averages whatever the evaluation loop happens to hand it, and which varies with the evaluation batch size.

The third is included because it is not a hypothetical. A previous version of this pipeline computed it in place of the declared endpoint; on a constructed test case the same predictions scored 0.158 at batch size one and 0.900 at batch size eleven, while the pooled figure was 0.900 at every batch size. All 90 fits were re-run once this was found.

### 2.6 Statistical treatment

With ten annotated patients a superiority test cannot be powered to detect the differences at stake, and a null result would be indistinguishable from an underpowered one. Every comparison is therefore reported as a point estimate with a confidence interval (CI), and an interval containing zero is reported as an inconclusive difference at this sample size and never as evidence that two configurations perform alike.

Patients are the resampling unit and are paired across arms. Intervals are percentile bootstrap at 10,000 resamples with a bias-corrected and accelerated interval reported beside them.

What is resampled differs between the two experiments, and the second case carries a limitation that we state rather than leave to be inferred. For the architectural comparison (Table 2) the unit is the patient: a patient's scores under the arms being compared are held together, the paired difference is formed first, and the ten differences are then resampled with replacement. For the evaluation-design comparison (Table 3) the unit is the outer fold: each fold contributes one difference between its two scorings, and those ten fold-level differences are resampled with replacement as if they were independent.

They are not independent. Each of the ten fits trains on nine of the same ten patients, so the ten models share most of their training data, and the held-out slices that form the slice-level set are drawn from those same overlapping training patients. The ten differences are therefore not ten independent experimental units, and an interval computed over them understates the true uncertainty by an amount this design cannot quantify. The interval in Table 3 should be read as a descriptive cross-validation interval that summarizes the spread across folds, not as an inferential interval over a population of studies; in particular, its excluding zero is not confirmatory evidence. A hierarchical analysis addresses part of this, and we report one. For the architectural comparison, where the per-slice predictions were retained, resampling patients and then slices within each drawn patient widens the three intervals by 6% to 10% and changes no verdict (Table 2): the between-patient level dominates and the slice level adds little. It fixes that level only. The overlap between folds remains, because the stored predictions came from models which had already shared their training data, so the hierarchical intervals are wider and still not confirmatory. The same analysis for Table 3 required those ten fits to be run again, because they retained no per-slice output; we did so, and Sec. 3.4 reports the result. It does not agree with the architectural case, which is why the figure above was not substituted for it.

### 2.7 Reproducibility controls

Hypotheses, endpoints and their aggregation, splitting scheme, loss, selection rule, image and batch sizes, seeds, statistical plan, and an explicit list of circumstances that would require a result to be discarded — all of it was fixed before any experiment ran, and every subsequent change is recorded with the evidence that prompted it.

Determinism was verified rather than assumed. An earlier pipeline seeded fold assignment and inner-patient choice but not weight initialization or batch order. Two fits of an identical configuration differed by up to 0.117 Dice — larger than any difference the arms are compared for, and material because the analysis pairs arms on the assumption that paired fits differ only in architecture. After the fix an identical fit repeated bit-for-bit, verified at three scales up to a 34-epoch fit returning identical test Dice to sixteen decimal places.

Every figure is generated from the recorded per-fit result files rather than drawn by hand — Figs. 1 to 3 by `scripts/fig_journal.py` and Fig. 4 by `scripts/fig_aggregation.py` in the released repository — so no figure can disagree with the table beside it, and the released results regenerate them.

### 2.8 Software and tools

The pipeline is Python 3.13.3 with PyTorch 2.13.0 built for the central processing unit (CPU),^21^ NumPy 2.5.1^22^ and SciPy 1.18.1,^23^ pinned in a lock file and recorded in every result row. All fits ran on a single eight-core, sixteen-thread CPU host with 6.3 gigabytes of usable memory and no graphics processing unit (GPU) available to it; one fit per process.

A generative artificial intelligence (AI) assistant, Claude (Anthropic), was used during this study and during preparation of this manuscript. Its use was as follows. It drafted and revised manuscript text under the authors' direction and edited that text for language and consistency. It wrote analysis and verification scripts — among them the aggregation sensitivity analysis of Sec. 2.5 and the scripts that check every figure reported here against the per-fit result files — which the authors reviewed, executed and read the output of. It generated the vector source of the figures from the recorded results. Prompts fell into four kinds: requests to draft or revise a named section; requests to write or run a named analysis or verification script; requests to check stated figures against the result files and report any mismatch; and requests to reduce repetition in the prose.

The limits of that use are as follows. No AI tool selected, generated, altered or filtered any research datum. None set a hypothesis, an endpoint, an aggregation rule, a threshold or a model-selection criterion; those were fixed in a design document before any experiment ran (Sec. 2.7) and every subsequent change to them is logged. Every reference cited here was checked by the authors against the published source. Every numerical value reported here was verified by the authors against the per-fit result files from which it derives. Every analysis was re-executed by the authors, and every interpretation of a result is the authors' own and is asserted by them. The authors accept full responsibility for the entire content of this manuscript, including any part of it that was drafted or revised with the assistance of an AI tool.

## 3 Results

### 3.1 The architectural comparison is inconclusive

Table 2 gives the three paired comparisons and Fig. 2 the per-patient differences behind them. No interval excludes zero under any of the three resampling schemes. The deepest encoder is nominally ahead of the baseline by +0.0140 Dice (95% CI −0.0146 to +0.0468); inter-slice context is nominally behind it by 0.0125 (95% CI for the baseline-minus-2.5D difference, −0.0326 to +0.0661), and splits five to five across the ten patients. The third row, +0.0265 (95% CI −0.0123 to +0.0740), is the largest figure in the table and the only one that is not a single-variable contrast: Arms B and C differ from each other in input dimensionality and in encoder depth at once. We report it because it bounds how large an architectural difference these three configurations produced at all, and because the evaluation effects below are set against it. The per-patient spread dwarfs all three: pooled Dice runs from 0.3336 to 0.7531 across patients in the baseline arm.

With ten patients the intervals are wide relative to the observed mean differences, which limits the ability to resolve a difference of this size; the result is reported as inconclusive rather than as equivalence. Its role here is to supply the scale against which the next two results are read.

### 3.2 The same weights score higher under the slice-level evaluation design

Scoring the identical selected checkpoints under the two evaluation designs gives a mean optimism of +0.1098 Dice (95% CI +0.0388 to +0.1883), with a median of +0.1256 and a positive gap in nine of the ten patients (Table 3, Fig. 3). The interval excludes zero, but for the reason given in Sec. 2.6 it is a descriptive interval over ten dependent folds, so that exclusion is not confirmatory and the gap rests on the nine-of-ten count and the size of the point estimate rather than on the interval. Sec. 3.4 bears that caution out: a bootstrap resampling patients and then slices within them puts the interval at −0.0035 to +0.1820, which contains zero.

The magnitude is the point. The evaluation-design contrast is descriptively 8.8 times the +0.0125 that separates the two architectures the study was built to compare, and about four times the +0.0265 that is the largest difference between any two of its arms. The two estimates arise from different fitting experiments — ten fits at one seed against ninety at three — and carry different uncertainty, so the ratio compares two reported numbers rather than measuring a ratio of effects. A reader given only the final Dice could not distinguish an architecture that is better from one that was scored differently.

What that figure may be attributed to is narrower than the figure itself, and the next section settles it. Our two evaluation sets differ in aggregation breadth as well as in patient independence, so +0.1098 is the size of both changes together and not of either alone.

### 3.3 The same predictions, aggregated differently, reverse the sign

The design varies two things between its two evaluation sets, and only one of them is intended. The slice-level set holds slices from patients the model fitted, which is the question. It also pools 17 slices from eight patients where the patient-level set pools 11 from one — a difference that followed from the design and was never chosen.

The endpoint is a pooled ratio, so each slice enters weighted by its lesion area. Drawing from eight patients gives the ratio access to whichever of them carries the heaviest burden, and in a set of eight there is almost always one; a single patient affords no such draw. Under pooled Dice the multi-patient evaluation set receives lesion-area weighting across a broader and more heterogeneous set of slices. This can change the contrast relative to equal slice weighting, but the present design cannot identify how much of that change is attributable to pooling breadth, to lesion burden, or to patient non-independence.

Re-scoring the same ten pairs of runs under the aggregations each already recorded puts a size on it (Table 4, Fig. 4). Under an equal-weight slice mean the gap is −0.0271 (95% CI −0.0884 to +0.0247), positive in three of ten rather than nine. Under the batch mean it is +0.0590 (−0.0094 to +0.1291), positive in seven. Both of those intervals contain zero; the declared endpoint's does not. All three resample the ten fold-level differences, which Sec. 2.6 notes are not independent, so each is narrower than a correct interval would be. That cuts one way only. An interval that is too narrow and still contains zero would contain zero if it were drawn correctly, so the two containing zero are the safe readings, whereas the declared endpoint's exclusion of zero is not confirmatory.

Because those intervals rest on an assumption that does not hold, we also removed each fold in turn, which assumes nothing. No single deletion changes the sign of any of the three differences: across the ten deletions the pooled difference ranges from +0.0792 to +0.1331, the equal-weight difference from −0.0441 to −0.0019, and the batch mean from +0.0369 to +0.0794. The equal-weight difference is therefore consistently negative but small, and concentrated: removing Subject_07 alone takes it from −0.0271 to −0.0019, so one patient carries 93% of its magnitude. The change of sign is a stable feature of these ten folds; its size is not.

Comparing the two: under pooling the slice-level side is +0.2666 higher than under equal slice weighting, and the patient-level side +0.1297 higher. The difference between the pooled and equal-slice-weight contrasts is +0.1369, which is larger than the +0.1098 reported as optimism. This is a descriptive sensitivity analysis: it shows that the reported evaluation contrast depends heavily on the aggregation rule, but it does not isolate a causal effect of aggregation, because patient composition, patient count, slice count and lesion burden differ between the two evaluation sets as well. The +0.1098 therefore cannot be attributed to patient non-independence alone: the difference between the two aggregations by itself exceeds it, and under equal slice weighting the contrast changes sign, to a difference not distinguishable from zero. What this experiment measures is the joint effect of evaluation independence and aggregation, and that joint effect is what exceeds the architectural differences under test.

### 3.4 The optimism interval does not survive a two-level bootstrap, and the gap halves across seeds

This subsection was specified after the results above were visible, in
response to a reviewer's objection, and is reported beside the pre-specified
analysis rather than in place of it. Table 3 and the frozen run record stand.

The ten evaluation fits were run again with their per-slice predictions,
targets and identifiers retained, and reproduced the earlier record exactly:
all ten folds identical on every recorded figure, the mean gap again +0.1098.
What follows is therefore a second analysis of one experiment, not a second
experiment. Because the declared H4 experiment used one seed where the
architectural sweep used three, the re-run was extended to the other two.

**Table 5** reports both changes. Resampling patients and then slices within
them widens the interval at the declared seed by 24% and shifts it left, from
+0.0388 to +0.1883 onto −0.0035 to +0.1820: it now contains zero, narrowly,
with 2.9% of resamples below zero against the 2.5% an exclusion requires. At
the two further seeds it contains zero comfortably. The direction is what
holds. The sign survives the deletion of every single fold at every seed, and
the gap is positive in nine, seven and six of the ten folds. The magnitude
does not hold: it roughly halves between seeds, the declared seed produced the
largest of the three, and the three-seed mean is +0.0724. At seed 44 one
patient carries 74% of what remains.

Two consequences follow for how this paper's figures should be read. The
+0.1098 of Sec. 3.2 is the upper end of what three seeds give rather than a
central estimate, and the nine-times ratio of Sec. 3.2 is correspondingly the
upper end of a range. And the architectural widening of 6% to 10% must not be
read as a general correction: here the same procedure widens by 24%, so a
factor measured on one experiment does not transfer to another, which is the
objection this paper already makes to its own ratio.

What no resampling of these files can reach is the overlap between folds. The
ten models share nine of their ten training patients, and the predictions were
produced by models that had already shared their training data; removing that
dependence needs the fits repeated under a resampling scheme on a larger
cohort. The intervals in Table 5 are better than the pre-specified one and
still not confirmatory.

### 3.5 What survives

Three of these results are negative or qualified, and the one that survives is the comparison between them. On this task, and on the same weights, changing how the evaluation set was constituted moved the reported accuracy upward at every seed tried, by +0.1098 at the seed declared in advance and by roughly half that averaged over three, with no two-level interval excluding zero; changing how the per-slice scores were combined moved it by enough to invert the sign of that movement; and the architectural difference under test was 0.0125, with an interval containing zero. In this design the two evaluation choices cannot be separated from each other, and neither can be separated from the comparison that survives: together they outweigh the architecture.

## 4 Discussion

### 4.1 What the measurement licenses

Our claim is narrow and, we think, durable: on this task evaluation independence and aggregation choices together moved reported performance further than the tested architectural differences did, and one defensible change of aggregation inverted the direction of that movement. It follows that a segmentation result reported without its splitting protocol and its aggregation rule is incompletely specified — not merely incompletely documented, since two readers applying different defensible conventions to the same predictions would disagree about the direction of the effect. That claim rests on the direction of the two evaluation effects and on their ordering against the architectural ones, not on any single magnitude: Sec. 3.4 shows the leakage magnitude to be sensitive to the seed and to individual patients, and no interval around it that resamples patients and slices excludes zero.

We do not claim a clean measurement of leakage, and the +0.1098 of Sec. 3.2 should not be read as one. Sec. 3.3 shows why it cannot be: the same predictions summarized by pooling rather than by equal slice weighting differ by +0.1369, which exceeds it, and equal slice weighting changes the sign of the contrast, to a −0.0271 whose interval contains zero. Separating the two would require a third evaluation set pooled over eight unseen patients, which a ten-patient cohort cannot supply. Reporting that sensitivity alongside the headline figure is what the data support, and the conclusion that survives is the one stated above: these two evaluation decisions, taken together, move a reported Dice further than the architectures under comparison do.

### 4.2 Relation to prior work

The leakage literature supplies the taxonomy and the evidence that the problem is widespread.^10^ The metrics literature establishes that aggregation is a choice rather than a default.^11^ What this study adds is the two magnitudes measured on one cohort under one frozen protocol, which is what permits the comparison a reader actually needs: not whether leakage inflates a score, but whether it inflates it more than the thing being studied.

The architectural question itself has an established literature. Networks given a window of neighboring slices — variously 2.5D or pseudo-3D — are adopted on the argument that two-dimensional methods suffer slice-to-slice inconsistency while three-dimensional methods are computationally expensive.^24,25^ That argument is quantified on the accuracy axis and seldom on the cost axis. The closer of the two validated its cross-slice module partly on the same public Duke cohort used here.^24^ It segmented retinal layer boundaries and reported boundary distance, where this study segments intraretinal fluid and reports Dice, so the two sets of figures are not directly comparable. Our inconclusive result at K = 3 on ten patients is not evidence against those designs; it is a statement about what ten patients can resolve.

Deep learning on retinal OCT is established clinically as well as methodologically. A large labeled corpus with published classification baselines exists,^26^ as does a system that turns a tissue map into a referral urgency.^27^ This paper adds nothing to that line of work; it asks a narrower question about how any of it is scored.

### 4.3 Limitations

**Ten patients.** This is the binding constraint. The architectural intervals are wide, no equivalence claim is available, and none is made.

**One cohort, one task, one compartment.** The cohort is from a single device family, and the segmentation target is intraretinal fluid alone. Whether the magnitudes transfer to other tasks is untested; what transfers is the method of measuring them.

**Sparse annotation.** Eleven of sixty-one B-scans per patient carry masks, so the window-based arm is supervised on a center slice whose neighbors are unlabeled, and no dense volumetric evaluation is possible.

**One reference annotator.** Scores are computed against Grader 1 alone. That the mean of every arm exceeds 0.4939, the agreement measured between the two graders, is permitted by the design and expected: a network fitted to one annotator's conventions can match them more closely than an independent annotator does. The arms therefore reproduce one annotator, and no claim of human-level segmentation follows.

**The two evaluation decisions are not separable here.** The slice-level and patient-level sets differ both in patient independence and in pooling breadth, and this cohort cannot supply the third evaluation set that would separate them. The paper therefore reports their joint effect together with the decomposition of Sec. 3.3, and makes no quantitative claim about either in isolation.

### 4.4 Recommendations

1. Split by patient; if a slice-level split is used, measure what it costs on that task rather than citing a general figure.
2. State the aggregation. Pooled and per-slice means are different quantities, and in this study they differed by 0.2285 on a single fold.
3. Report at least three seeds and publish the spread. A single seed cannot distinguish the effect from the noise when the seed moves a patient's score several times as far as the architecture does.
4. Save the held-out predictions and their identifiers. Correcting one endpoint definition here cost a full re-run of 90 fits purely because nothing had been saved from which the correct statistic could be recomputed. Retaining them costs 478,557 bytes. The same omission then cost a second re-run: the ten evaluation fits of Section 2.5 saved no per-slice output either, so answering a reviewer's objection about their dependence structure meant fitting them again, at 30 fits and four hours, to produce 376,348 bytes that the first run could have written for nothing. The cost of saving is known in advance and trivial; the cost of not saving is discovered later and is a re-run.

## 5 Conclusion

Three configurations, each differing from the baseline in one variable, produced architectural differences no larger than 0.0265 Dice, every interval containing zero; the largest single-variable difference was +0.0140. The same selected weights, scored under a slice-level rather than a patient-level evaluation, scored higher at every seed tried — by 0.1098 Dice at the seed declared in advance, by roughly half that averaged over three, and with every two-level interval containing zero; and those identical predictions, aggregated with equal weight per slice, changed the sign of that difference, to −0.0271 (95% CI −0.0884 to +0.0247). On this task evaluation independence and aggregation choices together moved the reported number further than the tested architectural differences did, and under one defensible aggregation rule the contrast changes sign and ceases to be distinguishable from zero. The +0.1098 is neither a measurement of leakage nor an established rate of inflation: the difference between the two aggregations of the same predictions exceeds it, and its own interval does not survive resampling at two levels. Both choices belong in the reported method.

---

## Disclosures

The authors declare that there are no financial interests, commercial affiliations, or other potential conflicts of interest that could have influenced the objectivity of this research or the writing of this paper. This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.

## Code, Data, and Materials Availability

The Duke diabetic macular edema cohort is publicly available from its original publication.^7^ The analysis code, the frozen design document with its amendment record, and the per-fit result files are available at [repository URL to be inserted]. Neither the source images nor the derived annotation masks are redistributed, in accordance with the terms under which the source data were released. The held-out predictions of the 90 architectural fits, with their identifiers, are retained and available on request, so that any statistic drawn from them can be recomputed without retraining. The ten evaluation fits did not retain prediction arrays; they recorded all three aggregations of both of their evaluation sets at scoring time, and those per-run figures are in the released result file, which is what Tables 3 and 4 and Figs. 3 and 4 are computed from.

## Use of Human Participants

This work is a secondary analysis of a published, de-identified imaging dataset. No new human-participant data were collected, no participants were recruited or contacted, no intervention was performed, and no identifiable record was accessed.

The source cohort was assembled at the Duke Eye Center, where patients carrying a diabetic macular edema billing code were identified retrospectively and imaged under a standard clinical volume-scan protocol.^7^ The images were subsequently released by the originating laboratory, which states that all of them "have been fully de-identified", that any dates they carry "do not relate to the subject or to date of image acquisition", and that they are "intended for use in research and educational settings" with redistribution prohibited and citation required.^28^ This study used the released data under those terms and redistributes neither the images nor the derived masks. The original publication does not itself report an institutional review board determination, and none is asserted here on its behalf.

*[INSERT, AND THE ONE REMAINING BLOCKER: the authors' institutional determination. A determination has been drafted for signature by whichever body at Lebanese University holds human-subjects jurisdiction (see docs/paper/determination.md, which asks that question rather than assuming the answer). When it is signed, replace this note with its operative sentence, in this frame: "The present secondary analysis was reviewed by the Faculty of Economics and Business Administration, Lebanese University, and determined [not to require institutional review board approval / to be approved] on [date] under reference [number]." Use the determination's own operative wording wherever it differs from this. JMI's policy asks separately for a statement on informed consent — "obtained from all subjects or this requirement was waived by the oversight body" — so whatever the determination says about consent must be carried over here as well; the determination has been asked to address it explicitly for that reason. Do not submit without it: JMI requires the oversight body to be named.]*

*[SENT, AWAITING REPLY: the enquiry to the originating laboratory went to Prof. Sina Farsiu (sina.farsiu@duke.edu) on 30 October 2026, asking whether the original acquisition carried an institutional review board approval and under what reference. If a reference comes back before submission, add one sentence here naming the oversight body for the source data and its reference. If no reply comes, delete this note and submit: the paragraph above already says that the original publication reports no determination and asserts none on its behalf, which is accurate either way. This note blocks nothing.]*

## CRediT Contributor Roles

**Nour Mostapha Daher:** software, formal analysis, investigation, data curation, validation, visualization, writing – original draft; and methodology, shared with the second author.
**Ali El Moussaoui:** conceptualization, supervision, project administration, validation, writing – review and editing; and methodology, shared with the first author.

Neither author claims funding acquisition, no funding having supported the work. Both authors confirmed these roles in writing before submission.

## Acknowledgments

The authors thank the Vision and Image Processing Laboratory at Duke University for releasing the diabetic macular edema cohort analyzed here. Use of a generative AI assistant is disclosed in Sec. 2.8. No other contribution meets the criteria for acknowledgment, and no funding supported this work.

## References

1. L. R. Dice, "Measures of the amount of ecologic association between species," *Ecology* **26**(3), 297–302 (1945) [doi: 10.2307/1932409].
2. D. Huang et al., "Optical coherence tomography," *Science* **254**(5035), 1178–1181 (1991) [doi: 10.1126/science.1957169].
3. A. F. Fercher et al., "Optical coherence tomography — principles and applications," *Rep. Prog. Phys.* **66**(2), 239–303 (2003) [doi: 10.1088/0034-4885/66/2/204].
4. F. G. Venhuizen et al., "Deep learning approach for the detection and quantification of intraretinal cystoid fluid in multivendor optical coherence tomography," *Biomed. Opt. Express* **9**(4), 1545–1569 (2018) [doi: 10.1364/BOE.9.001545].
5. R. Rasti et al., "RetiFluidNet: a self-adaptive and multi-attention deep convolutional network for retinal OCT fluid segmentation," *IEEE Trans. Med. Imaging* **42**(5), 1413–1423 (2023) [doi: 10.1109/TMI.2022.3228285].
6. H. Bogunović et al., "RETOUCH: the retinal OCT fluid detection and segmentation benchmark and challenge," *IEEE Trans. Med. Imaging* **38**(8), 1858–1874 (2019) [doi: 10.1109/TMI.2019.2901398].
7. S. J. Chiu et al., "Kernel regression based segmentation of optical coherence tomography images with diabetic macular edema," *Biomed. Opt. Express* **6**(4), 1172–1194 (2015) [doi: 10.1364/BOE.6.001172].
8. X. He et al., "Intra- and inter-slice contrastive learning for point supervised OCT fluid segmentation," *IEEE Trans. Image Process.* **31**, 1870–1881 (2022) [doi: 10.1109/TIP.2022.3148814].
9. E. López-Varela et al., "Generation of synthetic intermediate slices in 3D OCT cubes for improving pathology detection and monitoring," *Comput. Biol. Med.* **163**, 107214 (2023) [doi: 10.1016/j.compbiomed.2023.107214].
10. S. Kapoor and A. Narayanan, "Leakage and the reproducibility crisis in machine-learning-based science," *Patterns* **4**(9), 100804 (2023) [doi: 10.1016/j.patter.2023.100804].
11. A. A. Taha and A. Hanbury, "Metrics for evaluating 3D medical image segmentation: analysis, selection, and tool," *BMC Med. Imaging* **15**(1), Article 29 (2015) [doi: 10.1186/s12880-015-0068-x].
12. O. E. Gundersen and S. Kjensmo, "State of the art: reproducibility in artificial intelligence," in *Proc. AAAI Conf. Artif. Intell.* **32**(1) (2018) [doi: 10.1609/aaai.v32i1.11503].
13. A. Das, P. G. McGuire, and S. Rangasamy, "Diabetic macular edema: pathophysiology and novel therapeutic targets," *Ophthalmology* **122**(7), 1375–1394 (2015) [doi: 10.1016/j.ophtha.2015.03.024].
14. Z. L. Teo et al., "Global prevalence of diabetic retinopathy and projection of burden through 2045," *Ophthalmology* **128**(11), 1580–1591 (2021) [doi: 10.1016/j.ophtha.2021.04.027].
15. K. Tsuboi et al., "Automated macular fluid volume as a treatment indicator for diabetic macular edema," *J. Vitreoretin. Dis.* **7**(3), 226–231 (2023) [doi: 10.1177/24741264231164846].
16. J. M. Schmitt, S. H. Xiang, and K. M. Yung, "Speckle in optical coherence tomography," *J. Biomed. Opt.* **4**(1), 95–105 (1999) [doi: 10.1117/1.429925].
17. O. Ronneberger, P. Fischer, and T. Brox, "U-Net: convolutional networks for biomedical image segmentation," in *MICCAI 2015*, 234–241 (2015) [doi: 10.1007/978-3-319-24574-4_28].
18. K. He et al., "Deep residual learning for image recognition," in *CVPR 2016*, 770–778 (2016) [doi: 10.1109/CVPR.2016.90].
19. F. Isensee et al., "nnU-Net: a self-configuring method for deep learning-based biomedical image segmentation," *Nat. Methods* **18**(2), 203–211 (2021) [doi: 10.1038/s41592-020-01008-z].
20. H. Cao et al., "Swin-Unet: Unet-like pure transformer for medical image segmentation," in *ECCV 2022 Workshops*, 205–218 (2022) [doi: 10.1007/978-3-031-25066-8_9].
21. A. Paszke et al., "PyTorch: an imperative style, high-performance deep learning library," in *Adv. Neural Inf. Process. Syst.* **32** (2019) [doi: 10.48550/arXiv.1912.01703].
22. C. R. Harris et al., "Array programming with NumPy," *Nature* **585**(7825), 357–362 (2020) [doi: 10.1038/s41586-020-2649-2].
23. P. Virtanen et al., "SciPy 1.0: fundamental algorithms for scientific computing in Python," *Nat. Methods* **17**(3), 261–272 (2020) [doi: 10.1038/s41592-019-0686-2].
24. H. Kim et al., "Retinal layer segmentation in OCT images with a 2.5D cross-slice feature fusion module for glaucoma assessment," *Biomed. Opt. Express* **17**(7), 3576–3591 (2026) [doi: 10.1364/BOE.599609].
25. Z. Jiang et al., "Rethinking the neighborhood information for deep learning-based optical coherence tomography angiography," *Med. Phys.* **49**(6), 3705–3716 (2022) [doi: 10.1002/mp.15618].
26. D. S. Kermany et al., "Identifying medical diagnoses and treatable diseases by image-based deep learning," *Cell* **172**(5), 1122–1131.e9 (2018) [doi: 10.1016/j.cell.2018.02.010].
27. J. De Fauw et al., "Clinically applicable deep learning for diagnosis and referral in retinal disease," *Nat. Med.* **24**(9), 1342–1350 (2018) [doi: 10.1038/s41591-018-0107-6].
28. Vision and Image Processing Laboratory, Duke University, "Chiu_BOE_2015 dataset," https://people.duke.edu/~sf59/Chiu_BOE_2014_dataset.htm (accessed 30 October 2026).


## Biographies

Nour Mostapha Daher is a candidate for the Master 2 in management information systems at the Faculty of Economics and Business Administration, Lebanese University, expected in 2026. The master's thesis develops the segmentation pipeline and the evaluation harness reported in this paper. Current research interests are medical image analysis, intraretinal fluid segmentation in optical coherence tomography, and how splitting and aggregation choices affect reported accuracy.

Ali El Moussaoui received his PhD in computer science from the University of Perpignan, France, in 2011. He is an associate professor at Lebanese University, where he teaches computer science, management information systems, data analysis, machine learning, and artificial intelligence. His research interests include machine learning, data science, reproducible computational research, processor architecture, and decision support systems. He also has professional experience in healthcare information systems and technology consultancy.


---

## Tables

**Table 1** The three configurations. Each differs from the baseline in one variable.

| Arm | Input | Encoder | Differs from A in |
| --- | --- | --- | --- |
| A | one B-scan | ResNet-18 | — (baseline) |
| B | 7 contiguous B-scans (K = 3) | ResNet-18 | input dimensionality |
| C | one B-scan | ResNet-50 | encoder depth |

**Table 2** Paired architectural comparisons, pooled per-patient Dice, ten patients, three seeds. Percentile bootstrap, 10,000 resamples, with the BCa interval beside it and a hierarchical interval that resamples patients and then slices within each drawn patient. The hierarchical column addresses the within-patient level only; the overlap between folds described in Sec. 2.6 remains in all three.

| Comparison | Mean difference | 95% percentile CI | 95% BCa CI | 95% hierarchical CI | SD |
| --- | --- | --- | --- | --- | --- |
| C − A (encoder depth) | +0.0140 | −0.0146 to +0.0468 | −0.0129 to +0.0491 | −0.0184 to +0.0464 | 0.0508 |
| A − B (inter-slice context) | +0.0125 | −0.0326 to +0.0661 | −0.0260 to +0.0812 | −0.0361 to +0.0720 | 0.0844 |
| C − B | +0.0265 | −0.0123 to +0.0740 | −0.0074 to +0.0857 | −0.0155 to +0.0770 | 0.0743 |

**Table 3** The same weights under two evaluation designs, primary endpoint. Bold marks the endpoint declared before any experiment ran. These intervals resample the ten fold-level values as whole units and inherit the dependence described in Sec. 2.6. Table 5 gives the mean optimism under a two-level scheme, where the interval contains zero.

| Statistic | Estimate | 95% CI |
| --- | --- | --- |
| Mean optimism | **+0.1098** | +0.0388 to +0.1883 |
| Median optimism | +0.1256 | +0.0427 to +0.1598 |
| Mean slice-level Dice | 0.7632 | — |
| Mean patient-level Dice | 0.6533 | 0.5807 to 0.7158 |

**Table 4** The same ten pairs of runs under three aggregations. No model was refitted. Bold marks the two differences the text turns on: the one produced by the declared endpoint, and the one that changes its sign. The intervals resample the ten fold-level differences as whole units and inherit the dependence described in Sec. 2.6, so they are descriptive: the two that contain zero are the robust readings, and the one that excludes it is not confirmatory — Table 5 shows that it does not exclude zero under a two-level scheme. Removing any single fold leaves all three signs unchanged (Sec. 3.3).

| Aggregation | Slice-level | Patient-level | Difference | 95% CI | Positive in |
| --- | --- | --- | --- | --- | --- |
| Pooled volumetric (declared endpoint) | 0.7632 | 0.6533 | **+0.1098** | +0.0388 to +0.1883 | 9 of 10 |
| Equal weight per slice | 0.4966 | 0.5236 | **−0.0271** | −0.0884 to +0.0247 | 3 of 10 |
| Batch mean | 0.6198 | 0.5607 | +0.0590 | −0.0094 to +0.1291 | 7 of 10 |

**Table 5** The optimism gap under a bootstrap that resamples patients and
then slices within them, at each of the three fitting seeds. Specified after
the results were visible, in response to a reviewer's objection, and reported
beside Table 3 rather than in place of it. *Below zero* is the share of the
10,000 resamples falling below zero; an interval excludes zero exactly when
that share is under 2.5%, so the column distinguishes 2.9% from 24.4% where
"contains zero" would not. Seed 42 is the one the experiment declared; the
other two were fitted for this analysis, so only seed 42 has a pre-specified
interval to be compared with. The two-level scheme addresses the
within-patient level only; the overlap between folds described in Sec. 2.6
remains in all three rows.

| Seed | Mean gap | Pre-specified 95% CI | Two-level 95% CI | Below zero | Positive in |
| --- | --- | --- | --- | --- | --- |
| 42 (declared) | **+0.1098** | +0.0388 to +0.1883 | −0.0035 to +0.1820 | 2.9% | 9 of 10 |
| 43 | +0.0581 | — | −0.0457 to +0.1546 | 14.6% | 7 of 10 |
| 44 | +0.0494 | — | −0.0570 to +0.1424 | 24.4% | 6 of 10 |

## Figures

**Fig. 1** `figures/fig-nested-cv-journal.svg` — *Nested leave-one-patient-out, and the two evaluation sets drawn from one fold.* (a) The three roles a patient takes in one outer fold: eight patients supply the gradient steps, one drives early stopping and checkpoint selection, and one is scored once after the weights are fixed. (b) How that fold's 110 annotated slices divide between those roles: 71 are trained on, 11 belong to the inner validation patient, 17 are withheld from the eight training patients' slices before any gradient step and form the slice-level evaluation set, and the held-out patient's 11 form the patient-level set. The 17 is twenty percent of the 88 slices the eight training patients contribute, about two annotated B-scans from each of them. The two evaluation sets differ in both dimensions, not only in patient independence: seventeen slices drawn from eight patients against eleven drawn from one, so patient count and slice count vary alongside the variable of interest, which is what Sec. 3.3 quantifies and why Sec. 3.2's figure cannot be read as leakage alone. No input window crosses the boundary between a training patient's trained and withheld slices: this experiment is two-dimensional and every input is a single B-scan, so the question does not arise, and a 2.5D run would have to clamp the window at that boundary as it already does at a volume edge. (c) The role of each of the ten patients, P01 to P10, in each of the ten outer folds of this experiment; every patient is held out exactly once, and the inner validation patient is drawn afresh in each fold.

**Fig. 2** `figures/fig-paired-h1-journal.svg` — *Per-patient architectural differences with their paired intervals.* Upper panel: for each of the ten patients, the Dice difference between the two-dimensional ResNet-18 arm and the 2.5-dimensional ResNet-18 arm on that patient, drawn from the vertical zero line, positive to the right where the two-dimensional arm scores higher. Lower panel: the three paired contrasts, written as r18 for ResNet-18 and r50 for ResNet-50, each with its mean difference and 95% confidence interval. The ten patients split five to five on inter-slice context, and every interval contains zero.

**Fig. 3** `figures/fig-leakage-journal.svg` — *The same selected checkpoints, evaluated on an unseen patient and on held-out slices from their training patients.* Each line joins one fold's intraretinal fluid Dice on the held-out patient to the same fold's Dice on slices held out from its own training patients; the one fold that falls rather than rises is drawn dashed. The two heavy horizontal marks are the means of the two columns. Only the scoring differs; no model was refitted. Mean optimism +0.1098 Dice (95% CI +0.0388 to +0.1883), positive in nine of ten; the two-level interval of Table 5 contains zero, and the two further seeds give +0.0581 and +0.0494.

**Fig. 4** `figures/fig-aggregation-journal.svg` — *The same predictions, aggregated three ways.* Each row shows the move from the patient-level mean to the slice-level mean for one aggregation of the identical ten pairs of runs, with no model refitted; the arrowhead points to the slice-level mean and the figure beside each row is the gap, with its 95% interval and the count of folds in which it is positive. The gap is +0.1098 under the pooled endpoint declared in advance, −0.0271 under an equal-weight slice mean, and +0.0590 under a mean of per-batch scores; the second points the other way. The intervals resample ten dependent folds and are descriptive rather than tests, so the two that contain zero are the robust readings and the one that excludes it is not confirmatory, and Table 5 shows that it ceases to exclude zero once those folds are resampled at two levels. Sec. 3.3 gives these gaps under deletion of each fold in turn.
