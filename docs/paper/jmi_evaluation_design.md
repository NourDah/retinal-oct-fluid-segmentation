# Patient Independence, Metric Aggregation, and Architecture Effects in Retinal OCT Fluid Segmentation

**Nour Mostapha Daher**^a^ and **Ali El Moussaoui**^a,\*^

^a^Lebanese University, Faculty of Economics and Business Administration, Place du Musée, Badaro, P.O. Box 6573/14, Beirut, Lebanon

^\*^Address all correspondence to Ali El Moussaoui, ali.elmoussaoui@ul.edu.lb

---

## Abstract

**Purpose.** Segmentation performance is usually reported as a property of a model, although it also depends on the splitting protocol and aggregation rule. We measure how far those choices move a reported Dice, against an architectural comparison on one cohort.

**Approach.** Three configurations were fitted to the Duke diabetic macular edema cohort (10 patients, 110 annotated B-scans) under nested leave-one-patient-out cross-validation at three seeds, 90 fits: a 2D ResNet-18 baseline, a 2.5D ResNet-18 differing only in input dimensionality, and a 2D ResNet-50 only in encoder depth. The baseline was refitted with a fifth of its training slices withheld before any gradient step, scored on those slices and an unseen patient, and re-scored under three aggregations: ten folds at seed 42 as prespecified, repeated post hoc at 43 and 44.

**Results.** The largest observed mean difference between architectures was 0.0265 Dice, and every architectural interval included zero. Across three seeds the contrast between evaluation on held-out slices from training patients and on an unseen patient ranged +0.0494 to +0.1098 Dice, averaging +0.0724, every two-level interval including zero. It was positive at each seed, although fold-level direction and magnitude varied; the prespecified seed-42 estimate was the largest. Aggregated with equal weight per slice, the same predictions reverse the sign, to −0.0271, whose interval contains zero.

**Conclusions.** Observed evaluation-design contrasts were larger than the observed architecture contrasts, but were seed-dependent, statistically inconclusive under two-level resampling, and sensitive to aggregation. Reporting patient independence and aggregation is therefore essential for interpreting retinal OCT segmentation results.

**Keywords:** retinal optical coherence tomography; fluid segmentation; evaluation methodology; data leakage; aggregation; reproducibility.

---

## 1 Introduction

Reported accuracy in medical image segmentation is routinely treated as a property of a model. A paper proposes an architecture, scores it against a benchmark, and compares the resulting Dice coefficient^1^ with figures from other papers. That comparison carries two assumptions: that the number is a property of the network, and that it was produced in a way comparable to the numbers beside it. Retinal fluid segmentation on optical coherence tomography (OCT)^2,3^ follows that pattern. Cascaded and attention-based architectures have been proposed for the task,^4,5^ and a multi-vendor benchmark was organized to compare such methods on common data.^6^

Two choices make those assumptions fragile. The first is the splitting protocol. Adjacent B-scans sample retinal tissue at intervals of 118 to 128 micrometers in the cohort used here,^7^ and are correspondingly correlated. That correlation is not merely assumed; it is exploited deliberately. A fluid-segmentation method learns representations from the similarity of adjacent slices within a volume,^8^ and a separate line of work synthesizes intermediate slices from it.^9^ A split performed at the level of the slice may therefore place strongly correlated observations from the same volume on both sides of the training boundary. Kapoor and Narayanan surveyed machine-learning-based science and found leakage reported in seventeen fields, collectively affecting 294 papers. Their taxonomy names non-independence between training and test samples as one of its eight types, and describes the case in which training and test samples come from the same people or units as a common one.^10^ The second choice is aggregation. A Dice coefficient computed per slice and averaged is not the quantity obtained by accumulating the same predictions into one ratio per patient: the first gives a slice containing four fluid pixels the same weight as one containing four thousand, while the second weights by lesion area. Taha and Hanbury argued that metric selection should follow from the properties of the task and noted that incompatible definitions of the same metric circulate in the literature.^11^ Reporting of both choices is inconsistent. Across 400 papers from two major artificial-intelligence conference series, between 20% and 30% of the variables needed to reproduce an experiment were documented in each of the three groups into which the authors sorted them. Not one documented all of them.^12^

We did not identify a retinal fluid-segmentation study that compared the size of these effects against the size of the architectural effect it was built to test. The leakage literature establishes that optimism exists and catalogs its forms; it does not supply a figure for a given task that can be placed next to an architectural difference measured on the same cohort under the same protocol. Without that comparison a reader cannot tell whether a reported gain of a few Dice points is a property of the proposed network or an artifact of how it was scored.

This paper supplies that comparison for one task: segmenting intraretinal fluid in diabetic macular edema. That fluid threatens central vision in diabetic retinopathy,^13^ a leading cause of preventable blindness among adults of working age,^14^ and its volume is already being tested as an indicator of which eyes need treatment.^15^ We fit three configurations that differ in one variable each, under a design frozen before any experiment ran. We then refit the baseline with a fifth of its training slices withheld before any gradient step, so that one set of weights can be scored under two evaluation designs and, afterwards, under three aggregations. The two comparisons cannot share checkpoints, because withholding slices from training requires its own fits; what they do share is the cohort, the pipeline, the frozen protocol and the endpoint, and both are reported as paired differences over the same ten patients. That is what makes their magnitudes comparable.

We report three results. Architectural differences are inconclusive at this sample size. The evaluation-design contrast averaged +0.0724 Dice over three seeds, descriptively about six times the single-variable architectural contrast the study was built to test and about three times the largest difference between any two of its arms; at the prespecified seed it was +0.1098, the largest of the three, and no two-level interval around it excludes zero. And the same predictions, re-scored under an equal-weight slice mean, reverse the sign of that contrast.

The aggregation analysis limits the interpretation of the evaluation-design contrast, and that limit is stated before the figure rather than after it. The two evaluation sets differ in two respects at once: patient independence, which is the question, and the breadth over which per-slice scores are pooled, which followed from the fold. The second is on its own large enough to account for the whole of the measured contrast. The claim made here is therefore about evaluation independence and aggregation taken together, and not about leakage alone.

## 2 Methods

### 2.1 Data

The Duke diabetic macular edema cohort provides optical coherence tomography volumes from ten patients acquired on a Heidelberg Spectralis device, with fluid and layer annotations from two independent graders.^7^ Each volume holds 61 B-scans, of which 11 carry pixel-level annotation, giving 110 annotated B-scans and 41,902,080 labeled pixels in total. Grader 1 was declared the reference annotation in advance. Both the union and the intersection of the two graders were rejected: the union produces systematically larger masks and the intersection systematically smaller masks than either grader alone, and either would change the quantity the endpoint measures.

Two properties of this cohort shape the analysis, and both are reported in full. Inter-grader Dice is 0.4939, ranging from 0.3427 to 0.6390 across patients, so the reference annotation is itself uncertain; speckle is intrinsic to the modality and limits how sharply a fluid boundary can be defined.^16^ Lesion burden varies twenty-fold between patients, from 0.104% to 2.123% of annotated pixels, so heterogeneity between folds is a property of the cohort and not an artifact of the split.

All 610 B-scans of the cohort were converted and verified pixel-identical to the source arrays, including the 500 unannotated slices, because a network given a window of neighboring slices requires unannotated neighbors as input even when it is supervised only on the annotated center slice.

### 2.2 Configurations

All three configurations use a U-Net decoder with an ImageNet-pretrained residual encoder.^17,18^ They differ in one variable each (Table 1). Arm A is the baseline: a ResNet-18 encoder taking a single B-scan. Arm B differs from A only in input dimensionality, taking a window of 2K+1 = 7 contiguous B-scans stacked as input channels and supervised on the annotated center slice alone, with the window clamped at volume boundaries so that no window crosses from one patient's volume into another's. Arm C differs from A only in encoder depth, substituting a ResNet-50.

Everything else is held fixed: image size 256 × 256 px, batch size 4 with 2 gradient-accumulation steps for an effective batch of 8, Adam at a learning rate of 1 × 10⁻³ with no scheduler, ImageNet weights from a single source, and no augmentation of any kind. The first convolution is adapted to the input channel count as follows: the pretrained three-channel kernel is averaged across its channel dimension to a single-channel kernel, and that kernel is then tiled across the required number of input channels. No other pretrained weight is altered, no layer is frozen, and the whole encoder is fine-tuned. The tiled weights are not divided by the channel count, so the stem of the seven-channel arm begins training with a larger pre-activation scale than the one-channel arms on comparable input; the batch-normalization layer immediately after it absorbs that difference over training, but at initialization the two arms differ in initialization scale as well as in input dimensionality. Arm B therefore differs from Arm A in one configured variable and in one consequence of adapting the stem to it, and that consequence is not separable from the variable within this design. ImageNet weights are ResNet18\_Weights.IMAGENET1K\_V1 and ResNet50\_Weights.IMAGENET1K\_V2 from torchvision. Augmentation was omitted to avoid introducing an additional uncontrolled factor into the comparison: any transform would have to be applied identically to all three arms to leave the contrast intact. That reasoning also ruled out two substitutions for the baseline: a self-configuring pipeline, which adapts many settings to a dataset at once,^19^ and a transformer-based segmentation architecture.^20^ Either would have differed from the baseline in more than the one variable under test.

### 2.3 Training and model selection

Fold construction is nested leave-one-patient-out with ten outer folds. Within each fold eight patients train, one patient is the inner validation set driving early stopping and checkpoint selection, and one patient is the held-out test set, read once after the weights are fixed. Patient-level disjointness across all three sets is asserted in code, and a violation raises rather than warns.

The nesting is not incidental. An earlier implementation ran early stopping, checkpoint selection and the reported score on the same held-out patient, so the reported figure was a maximum over epochs taken on the data meant to estimate generalization. That bias grows with the epoch budget, is larger for whichever arm has the noisier validation curve — that is, it is unequal between precisely the arms being compared — and is not detected by any patient-level disjointness check, because no patient crosses a boundary: the leak runs through the stopping rule and not through the data. It was found and corrected before the fits reported here; Sec. 2.7.1 records it with the other two protocol deviations.

The checkpoint is the epoch of highest inner-validation macro Dice, ties breaking to the earliest such epoch at a tolerance of 1 × 10⁻⁶. Early stopping uses the same signal, with patience 15 epochs, a minimum of 20 and a maximum of 100. Training loss is never consulted for either purpose. The loss is an equally weighted sum of a cross-entropy and a macro soft Dice term excluding background. The cross-entropy takes the raw logits and is weighted by measured pixel frequency: the inverse square root of frequency, normalized to mean 1.0 and clamped to the range 1/50 to 50. Those frequency weights are measured on each fold's training subset alone, from at most 200 sampled items. The Dice term is computed on softmax probabilities rather than on thresholded labels, with a smoothing constant of 1.0 added to both the numerator and the denominator of the ratio. A class absent from a sample's reference annotation whose summed predicted probability is at most 0.5 contributes no term to that sample's mean, so a slice empty of fluid is not scored a spurious 1.0; a class absent from the annotation but predicted above that mass is retained, so a hallucinated compartment is still penalized. A sample in which no class is present on either side contributes no Dice term at all. Three properties of that rule should be stated. The quantity thresholded is the summed softmax mass over all 65,536 pixels of the slice, not a maximum probability, and the threshold is half a pixel of such mass — high enough to ignore numerical leakage from the softmax, low enough that a genuine false positive of one pixel is retained and penalized. The value was the implementation default rather than a parameter of the frozen design, and no sensitivity analysis over it was run. Because the head has two classes, the rule can omit the whole Dice term for a sample rather than one class of several, and it is eligible on the 32 of 110 annotated B-scans (29%) that carry no annotated intraretinal fluid, ranging from 1 to 7 of the 11 slices of a patient; whether it fired on any given one of those also depended on the prediction, which was not logged per sample. The rule is a hard threshold on a continuous quantity and is therefore discontinuous in the prediction at that point, which is a defect of the formulation we report rather than defend; the cross-entropy term, which carries half the loss, is continuous everywhere and is computed on every sample.

The architectural experiment is 90 fits: three arms by three seeds (42, 43, 44) by ten folds, each in its own process.

### 2.4 The two evaluation designs

The comparison of interest scores one set of weights twice, and it is its own experiment. Slices cannot be withheld from training without training again. The baseline configuration was initially refitted across ten outer folds at the prespecified seed 42. Following review of the dependence structure, the same ten-fold experiment was repeated at seeds 43 and 44 as a post-hoc robustness analysis, giving 30 evaluation-design fits in total. These fits are not among the 90 of Sec. 2.3: they train on 71 annotated slices where those train on 88, and they draw their own inner validation patient in each fold.

Four analyses must be distinguished, and the paper keeps them distinct throughout. (i) The prespecified seed-42 analysis, whose endpoint and interval were frozen before any experiment ran and are reported in Table 3. (ii) The post-hoc extension to seeds 43 and 44, specified after the seed-42 result was visible. (iii) The original seed-42 run, which recorded the three aggregate statistics at scoring time and retained no prediction arrays. (iv) The verification run, which reproduced those ten fits exactly, extended them to the two further seeds, and retained the per-slice predictions, targets and identifiers that Sec. 3.4 resamples. Results from (i) are prespecified; results from (ii) and from the two-level analysis of (iv) are post hoc and labeled as such wherever they appear.

For each of the ten outer folds, 20% of the training patients' annotated slices were removed from the training index before any gradient step and held as the **held-out slices from training patients** — a patient-non-independent held-out-slice set; the remaining annotated slices of those eight patients trained the model. The held-out patient's eleven annotated slices form the **unseen-patient set**. Each fold therefore partitions all 110 annotated slices as 71 training, 11 inner validation, 17 held-out-slice evaluation and 11 unseen-patient evaluation (Fig. 1). Those two names are used throughout in place of “slice-level” and “patient-level” evaluation, which would imply a cleaner contrast than the one conducted.

Three properties of this design bound the interpretation. No slice in the held-out-slice set received a gradient step, so the comparison measures evaluation on slices from training patients and not reuse of training slices. No input window crosses the training–evaluation boundary within a volume. And lesion burden was not matched between the two evaluation sets; it could not be, because each is determined by the fold.

A fourth property governs what the result can be read as, so it belongs here and not in the discussion. The two sets differ not only in patient independence but in the breadth over which scores are pooled: the held-out-slice set pools 17 slices drawn from eight patients, the unseen-patient set 11 slices from one. Because the declared endpoint is a pooled ratio, breadth is itself capable of moving the score, and this design cannot separate the two effects. Sec. 3.3 measures the pooling component directly, and the contrast reported in Sec. 3.2 should be read with that measurement beside it rather than as a measurement of non-independence.

That contrast is therefore between two whole evaluation designs — a patient-non-independent set pooled over eight patients, and an unseen patient's set pooled over one — and not between patient independence and its absence with everything else held equal. It is not a comparison of two splitting protocols: one selected checkpoint is evaluated on two populations, and two complete training protocols were never compared. It is not claimed to be equivalent to every published slice-level split.

### 2.5 The three aggregations

Each of the 90 architectural fits records its held-out predictions, their targets and their identifiers — volume and slice index for every scored B-scan — so that any statistic can be recomputed from them without retraining. The initial ten seed-42 evaluation fits recorded the three aggregate statistics during scoring. The subsequent 30-fit reproducibility and robustness run retained the per-slice predictions, targets, patient identifiers and slice identifiers, enabling the two-level resampling analysis reported in Sec. 3.4. Either way the same predictions are scored three ways, with no model refitted:

1. Pooled Dice across annotated B-scans, the primary endpoint declared in advance — pooled patient-level Dice across annotated B-scans when applied to the unseen patient. Only 11 of the 61 B-scans of a volume carry annotation, so this is not a densely annotated volumetric Dice and is not called one: the annotated slices of a patient are concatenated and one ratio is computed over the union, so a slice contributes in proportion to its lesion area.
2. Equal weight per slice: a Dice computed per slice and averaged, so every slice counts the same regardless of how much fluid it holds.
3. Batch mean: the mean of per-batch scores, which is the quantity an implementation produces when it averages whatever the evaluation loop happens to hand it, and which varies with the evaluation batch size.

The third is included because this statistic was produced by an earlier implementation of the evaluation loop, in place of the declared endpoint. On a constructed test case the same predictions scored 0.158 at batch size one and 0.900 at batch size eleven, while the pooled figure was 0.900 at every batch size (Sec. 2.7.1).

### 2.6 Statistical treatment

With ten annotated patients a superiority test cannot be powered to detect the differences at stake, and a null result would be indistinguishable from an underpowered one. Every comparison is therefore reported as a point estimate with a confidence interval (CI), and an interval containing zero is reported as an inconclusive difference at this sample size and never as evidence that two configurations perform alike.

Patients are the resampling unit and are paired across arms. Intervals are percentile bootstrap at 10,000 resamples with a bias-corrected and accelerated interval reported beside them.

What is resampled differs between the two experiments, and the second case carries a limitation that we state rather than leave to be inferred. For the architectural comparison (Table 2) the unit is the patient: a patient's scores under the arms being compared are held together, the paired difference is formed first, and the ten differences are then resampled with replacement. For the evaluation-design comparison (Table 3) the unit is the outer fold: each fold contributes one difference between its two scorings, and those ten fold-level differences are resampled with replacement as if they were independent. That is the prespecified analysis; Sec. 2.6.1 defines the two-level procedure that replaces its assumption.

They are not independent. Each of the ten fits trains on nine of the same ten patients, so the ten models share most of their training data, and the held-out slices that form the held-out-slice set are drawn from those same overlapping training patients. The ten differences are therefore not ten independent experimental units, and an interval computed over them understates the true uncertainty by an amount this design cannot quantify. The interval in Table 3 should be read as a descriptive cross-validation interval that summarizes the spread across folds, not as an inferential interval over a population of studies; in particular, its excluding zero is not confirmatory evidence. A hierarchical analysis addresses part of this, and we report one. For the architectural comparison, where the per-slice predictions were retained, resampling patients and then slices within each drawn patient widens the three intervals by 6% to 10% and changes no verdict (Table 2): the between-patient level dominates and the slice level adds little. It fixes that level only. The overlap between folds remains, because the stored predictions came from models which had already shared their training data, so the hierarchical intervals are wider and still not confirmatory. The same analysis for Table 3 required those fits to be run again, because the original run retained no per-slice output; we did so, and extended the experiment to seeds 43 and 44 in the same run, for 30 fits in total. Sec. 2.6.1 defines the procedure and Sec. 3.4 reports the result. It does not agree with the architectural case, which is why the figure above was not substituted for it.

#### 2.6.1 The two-level bootstrap, in full

The fold-level interval above treats a fold's contrast as one observation. The
procedure that replaces that assumption is defined here in full, because it is
asymmetric between the two evaluation sets and a reader cannot reconstruct it
from a one-line description.

A fold's contrast is pooled Dice on its held-out-slice set minus pooled Dice on
its unseen-patient set, both computed on one set of weights. Pooled Dice over
any set of slices is 2·Σ inter / (Σ pred + Σ gold),
accumulated across slices before dividing. One bootstrap replicate is formed
as follows.

1. **Outer level.** Ten folds are drawn with replacement from the ten. A fold
   is indexed by its held-out patient, so this is the patient level.
2. **Inner level, unseen-patient set.** Its 11 annotated slices all belong to
   one patient, so there is no patient level to draw on this side: 11 slices
   are drawn with replacement from those 11, and no patient-level draw is
   performed. The two sides are therefore resampled at different depths, which
   follows from their structure and not from a choice.
3. **Inner level, held-out-slice set.** Its 17 slices come from eight
   patients, about two each. Its eight contributing patients are drawn with
   replacement from those eight; then, within each drawn patient, that
   patient's own slices are drawn with replacement from its own slices,
   preserving its slice count. The number of patients drawn equals the number
   observed; the number of slices in a replicate is the sum of the drawn
   patients' slice counts and so varies between replicates.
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

The three seeds are not combined. Each is analyzed separately, with its own
10,000 replicates and its own interval, under one fixed bootstrap seed
(20261013, the seed the prespecified analysis used), so the draw sequence is
common to the three rather than varied across them. The three-seed mean of
+0.0724 is the mean of three point estimates and carries no interval of its
own; Table 5 reports the three intervals and not an interval around their
mean.

The reference implementation is `scripts/analysis_h4_hierarchical.py` in the
released repository. Two gates abort it rather than warn: each side's pooled
Dice recomputed from the saved arrays must reproduce the figure its fit
recorded, and the full-data mean contrast must reproduce the recorded
endpoint.

### 2.7 Reproducibility controls

Hypotheses, endpoints and their aggregation, splitting scheme, loss, selection rule, image and batch sizes, seeds, statistical plan, and an explicit list of circumstances that would require a result to be discarded — all of it was fixed before any experiment ran, and every subsequent change is recorded with the evidence that prompted it.

Determinism was verified rather than assumed: an identical fit repeats bit-for-bit, checked at three scales up to a 34-epoch fit returning identical test Dice to sixteen decimal places.

#### 2.7.1 Protocol deviations and implementation verification

Three implementation defects were found during the study, all of them before the fits reported here, and each is summarized below. The full audit history — the diagnostic output, the commits and the discarded runs — is in the released repository rather than in this paper.

**Checkpoint-selection leak.** An earlier implementation drove early stopping and checkpoint selection from the held-out patient that also produced the reported score (Sec. 2.3). Corrected by the nested design: a separate inner validation patient in each fold, with patient-level disjointness across all three sets asserted in code. Every affected fit was discarded and refitted.

**Incomplete random-number control.** An earlier pipeline seeded fold assignment and the inner-patient draw but not weight initialization or batch order. Two fits of an identical configuration differed by up to 0.117 Dice — larger than any difference the arms are compared for, and material because the analysis pairs arms on the assumption that paired fits differ only in architecture. Corrected by seeding every source, and verified by the bit-for-bit repetition above.

**Batch-dependent endpoint.** An earlier evaluation loop reported a mean of per-batch scores in place of the declared pooled ratio, a quantity that varies with the evaluation batch size (Sec. 2.5). Corrected to the declared endpoint, with the batch mean retained as the third aggregation of Sec. 2.5 so that its effect is reported rather than removed. All 90 architectural fits were refitted.

A fourth change was an extension rather than a defect: following review of the dependence structure of the evaluation-design experiment, its ten fits were repeated with per-slice output retained and extended to two further seeds (Secs. 2.4, 2.6.1 and 3.4).

Every figure is generated from the recorded per-fit result files rather than drawn by hand — Figs. 1 to 3 by `scripts/fig_journal.py` and Fig. 4 by `scripts/fig_aggregation.py` in the released repository — so no figure can disagree with the table beside it, and the released results regenerate them.

### 2.8 Software and tools

The pipeline is Python 3.13.3 with PyTorch 2.13.0 built for the central processing unit (CPU),^21^ NumPy 2.5.1^22^ and SciPy 1.18.1,^23^ pinned in a lock file and recorded in every result row. All fits ran on a single eight-core, sixteen-thread CPU host with 6.3 gigabytes of usable memory and no graphics processing unit (GPU) available to it; one fit per process.

**Generative AI use.** Claude (Anthropic), accessed between September and November 2026, was used to assist with manuscript drafting, language editing, and generation of analysis and figure-production scripts under author direction. The authors inspected and executed all code, verified every numerical result and every reference against the archived research record and the original sources, and made all methodological and interpretive decisions; those decisions were fixed in a design document before any experiment ran (Sec. 2.7) and every subsequent change to them is logged. No AI tool generated, selected, altered or filtered research data or outcomes, and none set a hypothesis, an endpoint, an aggregation rule, a threshold or a model-selection criterion. The authors accept full responsibility for the manuscript. A fuller account of the prompt categories is in the supplementary material.

## 3 Results

### 3.1 The architectural comparison is inconclusive

Table 2 gives the three paired comparisons and Fig. 2 the per-patient differences behind them. No interval excludes zero under any of the three resampling schemes. The deepest encoder is nominally ahead of the baseline by +0.0140 Dice (95% CI −0.0146 to +0.0468); inter-slice context is nominally behind it by 0.0125 (95% CI for the baseline-minus-2.5D difference, −0.0326 to +0.0661), and splits five to five across the ten patients. The third row, +0.0265 (95% CI −0.0123 to +0.0740), is the largest figure in the table and the only one that is not a single-variable contrast: Arms B and C differ from each other in input dimensionality and in encoder depth at once. We report it because it bounds how large an architectural difference these three configurations produced at all, and because the evaluation effects below are set against it. The per-patient spread dwarfs all three: pooled Dice runs from 0.3336 to 0.7531 across patients in the baseline arm.

With ten patients the intervals are wide relative to the observed mean differences, which limits the ability to resolve a difference of this size; the result is reported as inconclusive rather than as equivalence. Its role here is to supply the scale against which the next two results are read.

### 3.2 The same weights score higher on held-out slices from training patients than on an unseen patient

Across the three tested seeds, scoring the identical selected checkpoints on the two evaluation sets gives a contrast ranging from +0.0494 to +0.1098 Dice and averaging +0.0724 (Table 5). At the prespecified seed 42 it is +0.1098, which is the largest of the three; its fold-level interval is +0.0388 to +0.1883, its median +0.1256, and the contrast is positive in nine of that seed's ten folds (Table 3, Fig. 3). That interval excludes zero, but for the reason given in Sec. 2.6 it is a descriptive interval over ten dependent folds, so the exclusion is not confirmatory and the result rests on the fold counts and on the size of the point estimates rather than on the interval. Sec. 3.4 bears that caution out: the two-level procedure of Sec. 2.6.1 puts the seed-42 interval at −0.0035 to +0.1820, and every two-level interval at every seed contains zero.

The observed magnitude was larger than the architectural point estimates, although the estimates arose from different experiments. The three-seed mean of +0.0724 is descriptively 5.8 times the +0.0125 that separates the two architectures the study was built to compare and 2.7 times the +0.0265 that is the largest difference between any two of its arms; at the prespecified seed the same two ratios are 8.8 and 4.1. Every one of those ratios is descriptive. Numerator and denominator come from different fitting experiments — thirty evaluation-design fits against ninety architectural ones — and carry different uncertainty, so each compares two reported numbers rather than measuring a ratio of effects, and no inferential comparison between the two effects was performed. A reader given only the final Dice could not distinguish an architecture that is better from one that was scored differently.

What these figures may be attributed to is narrower than the figures themselves, and the next section bounds it. The two evaluation sets differ in aggregation breadth as well as in patient independence, so each contrast is the size of both changes together and not of either alone.

### 3.3 The same predictions, aggregated differently, reverse the sign

The design varies two things between its two evaluation sets, and only one of them is intended. The held-out-slice set holds slices from patients the model fitted, which is the question. It also pools 17 slices from eight patients where the unseen-patient set pools 11 from one — a difference that followed from the design and was never chosen.

The endpoint is a pooled ratio, so each slice enters weighted by its lesion area. Drawing from eight patients gives the ratio access to whichever of them carries the heaviest burden, and in a set of eight there is almost always one; a single patient affords no such draw. Under pooled Dice the multi-patient evaluation set receives lesion-area weighting across a broader and more heterogeneous set of slices. This can change the contrast relative to equal slice weighting, but the present design cannot identify how much of that change is attributable to pooling breadth, to lesion burden, or to patient non-independence.

Re-scoring the same ten pairs of runs under the aggregations each already recorded puts a size on it (Table 4, Fig. 4). Under an equal-weight slice mean the gap is −0.0271 (95% CI −0.0884 to +0.0247), positive in three of ten rather than nine. Under the batch mean it is +0.0590 (−0.0094 to +0.1291), positive in seven. Both of those intervals contain zero; the declared endpoint's does not. All three resample the ten fold-level differences, which Sec. 2.6 notes are not independent. The equal-slice and batch-mean intervals already include zero under that descriptive fold-level bootstrap. Because fold dependence is expected to understate uncertainty, neither provides evidence of a nonzero contrast. A more appropriate resampling procedure would nevertheless be required for formal inference, and such a procedure can shift an interval as well as widen it: the two-level analysis of Sec. 3.4 moves the declared endpoint's interval to the left as well as widening it. The declared endpoint's exclusion of zero is therefore not confirmatory, and no claim here rests on it.

Because those intervals rest on an assumption that does not hold, we additionally performed a leave-one-fold-out influence analysis. It does not correct the dependence between folds; it shows how strongly each reported contrast depends on any single outer fold. No single deletion changes the sign of any of the three differences: across the ten deletions the pooled difference ranges from +0.0792 to +0.1331, the equal-weight difference from −0.0441 to −0.0019, and the batch mean from +0.0369 to +0.0794. The equal-weight difference is therefore consistently negative but small, and concentrated: removing Subject_07 alone takes it from −0.0271 to −0.0019, so one patient carries 93% of its magnitude. The change of sign is a stable feature of these ten folds; its size is not.

Comparing the two: under pooling the held-out-slice side is +0.2666 higher than under equal slice weighting, and the unseen-patient side +0.1297 higher. The difference between the pooled and equal-slice-weight contrasts is +0.1369, which is larger than the +0.1098 reported as optimism. This is a descriptive sensitivity analysis: it shows that the reported evaluation contrast depends heavily on the aggregation rule, but it does not isolate a causal effect of aggregation, because patient composition, patient count, slice count and lesion burden differ between the two evaluation sets as well. The +0.1098 therefore cannot be attributed to patient non-independence alone: the difference between the two aggregations by itself exceeds it, and under equal slice weighting the contrast changes sign, to a difference not distinguishable from zero. What this experiment measures is the joint effect of evaluation independence and aggregation, and the observed point estimates of that joint effect were larger than the observed architecture point estimates.

### 3.4 The optimism interval does not survive a two-level bootstrap, and the gap halves across seeds

This subsection was specified after the results above were visible, in
response to a reviewer's objection, and is reported beside the pre-specified
analysis rather than in place of it. Table 3 and the frozen run record stand.

The ten seed-42 evaluation fits were run again with their per-slice
predictions, targets and identifiers retained, and reproduced the earlier
record exactly: all ten folds identical on every recorded figure, the mean
contrast again +0.1098. What follows for that seed is therefore a second
analysis of one experiment, not a second experiment. Because the declared
experiment used one seed where the architectural sweep used three, the same
ten-fold experiment was then repeated at seeds 43 and 44 in the same run, for
30 evaluation-design fits in total. Sec. 2.6.1 defines the resampling.

**Table 5** reports both changes. Resampling patients and then slices within
them widens the interval at the declared seed by 24% and shifts it left, from
+0.0388 to +0.1883 onto −0.0035 to +0.1820: it now contains zero, narrowly,
with 2.9% of resamples below zero against the 2.5% an exclusion requires. At
the two further seeds it contains zero comfortably. The mean contrast was
positive at each seed and its sign survives the deletion of every single fold
at every seed, but patient-level direction varied: the contrast is positive in
nine, seven and six of the ten folds respectively, so at the third seed four
folds of ten run the other way. The magnitude does not hold either. It roughly
halves between seeds, the declared seed produced the largest of the three, and
the three-seed mean is +0.0724. At seed 44 one patient carries 74% of what
remains.

Two consequences follow for how this paper's figures should be read. The
+0.1098 of Sec. 3.2 is the upper end of what three seeds give rather than a
central estimate, which is why Sec. 3.2 leads with the three-seed mean and why
the ratios it reports against the architectural contrasts are given for both
and labeled descriptive. And the architectural widening of 6% to 10% must not be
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

Although the individual contrasts were statistically inconclusive, their relative scales and their sensitivity to aggregation illustrate the importance of complete evaluation reporting. On this task, and on the same weights, changing how the evaluation set was constituted moved the reported accuracy upward at every seed tried — by +0.1098 at the prespecified seed, by +0.0724 averaged over three, with no two-level interval excluding zero; changing how the per-slice scores were combined moved it by enough to invert the sign of that movement; and the architectural difference under test was +0.0125, with an interval containing zero. In this design the two evaluation choices cannot be separated from each other. The observed evaluation-design point estimates were larger than the observed architecture point estimates, and no inferential comparison between the two effects was performed.

## 4 Discussion

### 4.1 What the measurement licenses

The supported conclusion is that reported performance depends materially on evaluation-set construction and aggregation. On this task the observed evaluation-design point estimates were larger than the observed architecture point estimates, and one defensible change of aggregation inverted the direction of that movement. It follows that a segmentation result reported without its splitting protocol and its aggregation rule is incompletely specified — not merely incompletely documented, since two readers applying different defensible conventions to the same predictions would disagree about the direction of the effect. That conclusion rests on the direction of the two evaluation effects and on the ordering of the observed point estimates, not on any single magnitude and not on a test of the difference between the effects: Sec. 3.4 shows the leakage magnitude to be sensitive to the seed and to individual patients, and no interval around it that resamples patients and slices excludes zero.

We do not claim a clean measurement of leakage, and the +0.1098 of Sec. 3.2 should not be read as one. Sec. 3.3 shows why it cannot be: the same predictions summarized by pooling rather than by equal slice weighting differ by +0.1369, which exceeds it, and equal slice weighting changes the sign of the contrast, to a −0.0271 whose interval contains zero. Separating the two would require a third evaluation set pooled over eight unseen patients, which a ten-patient cohort cannot supply. Reporting that sensitivity alongside the figure itself is what the data support. The conclusion that survives is the one stated above: a reported Dice depends materially on how the evaluation set was constituted and on how per-slice scores were combined, and in this cohort the point estimates of those two decisions were larger than those of the architectures under comparison.

### 4.2 Relation to prior work

The leakage literature supplies the taxonomy and the evidence that the problem is widespread.^10^ The metrics literature establishes that aggregation is a choice rather than a default.^11^ What this study adds is the two magnitudes measured on one cohort under one frozen protocol, which is what permits the comparison a reader actually needs: not whether leakage inflates a score, but whether it inflates it more than the thing being studied.

The architectural question itself has an established literature. Networks given a window of neighboring slices — variously 2.5D or pseudo-3D — are adopted on the argument that two-dimensional methods suffer slice-to-slice inconsistency while three-dimensional methods are computationally expensive.^24^ That argument is quantified on the accuracy axis and seldom on the cost axis. The same window-based idea is pursued outside segmentation, where a pseudo-three-dimensional network fuses information from neighboring B-scans for optical coherence tomography angiography reconstruction, on the argument that confining a model to single slices leaves neighborhood information unused.^25^ The closer of the two validated its cross-slice module partly on the same public Duke cohort used here.^24^ It segmented retinal layer boundaries and reported boundary distance, where this study segments intraretinal fluid and reports Dice, so the two sets of figures are not directly comparable. Our inconclusive result at K = 3 on ten patients is not evidence against those designs; it is a statement about what ten patients can resolve.

Deep learning on retinal OCT is established clinically as well as methodologically. A large labeled corpus with published classification baselines exists,^26^ as does a system that turns a tissue map into a referral urgency.^27^ This paper adds nothing to that line of work; it asks a narrower question about how any of it is scored.

### 4.3 Limitations

**Ten patients.** This is the binding constraint. The architectural intervals are wide, no equivalence claim is available, and none is made.

**One cohort, one task, one compartment.** The cohort is from a single device family, and the segmentation target is intraretinal fluid alone. Whether the magnitudes transfer to other tasks is untested; what transfers is the method of measuring them.

**Sparse annotation.** Eleven of sixty-one B-scans per patient carry masks, so the window-based arm is supervised on a center slice whose neighbors are unlabeled, and no dense volumetric evaluation is possible.

**One reference annotator.** Scores are computed against Grader 1 alone. That the mean of every arm exceeds 0.4939, the agreement measured between the two graders, is permitted by the design and expected: a network fitted to one annotator's conventions can match them more closely than an independent annotator does. The arms therefore reproduce one annotator, and no claim of human-level segmentation follows.

**The two experiments are not interchangeable.** The architectural contrasts come from 90 fits that train on 88 annotated slices, and the evaluation-design contrasts from 30 fits that train on 71 and draw their own inner validation patient in each fold. The two therefore differ in training-set size and in the population of selected checkpoints as well as in the question they answer. What they share is the cohort, the pipeline, the frozen protocol, the endpoint and the resampling unit, which is what makes their magnitudes placeable on one scale; it is not what would license a test of the difference between them, and none is performed.

**The 2.5D arm is the simplest of its family.** Arm B stacks seven contiguous B-scans as input channels. Stronger designs exist — cross-slice feature fusion among them^24^ — and would very likely score differently. They were excluded because each differs from the baseline in more than the one variable under test, which is the constraint the whole design is built on. The inconclusive result at K = 3 is therefore a statement about this configuration on ten patients and not about window-based methods in general, and the figures and their captions say so.

**The two evaluation decisions are not separable here.** The held-out-slice and unseen-patient sets differ in patient independence, in patient count, in slice count, in lesion burden and in pooling breadth, and this cohort cannot supply the third evaluation set that would separate them. The paper therefore reports their joint effect together with the decomposition of Sec. 3.3, and makes no quantitative claim about either in isolation.

### 4.4 Recommendations

1. Split by patient; if a slice-level split is used, measure what it costs on that task rather than citing a general figure.
2. State the aggregation. Pooled and per-slice means are different quantities, and in this study they differed by 0.2285 on a single fold.
3. Report at least three seeds and publish the spread. A single seed cannot distinguish the effect from the noise when the seed moves a patient's score several times as far as the architecture does.
4. Retain held-out predictions, targets and identifiers whenever data-governance constraints permit. Their storage cost was negligible in this study, whereas omitting them required complete reruns to correct an endpoint and to perform a requested robustness analysis. Exact volumes and run times are in the supplementary material.

## 5 Conclusion

Three configurations, each differing from the baseline in one variable, produced architectural differences no larger than 0.0265 Dice, every interval containing zero; the largest single-variable difference was +0.0140. The same selected weights, scored on held-out slices from their training patients rather than on an unseen patient, scored higher at every seed tried — by +0.0724 Dice averaged over three seeds, by +0.1098 at the prespecified seed, which was the largest of the three, and with every two-level interval containing zero; and those identical predictions, aggregated with equal weight per slice, changed the sign of that difference, to −0.0271 (95% CI −0.0884 to +0.0247). The observed evaluation-design point estimates were larger than the observed architecture point estimates, and under one defensible aggregation rule the contrast changes sign and ceases to be distinguishable from zero. No direct inferential comparison between the two effects was performed, and none is claimed. The +0.1098 is neither a measurement of leakage nor an established rate of inflation: the difference between the two aggregations of the same predictions exceeds it, and its own interval does not survive resampling at two levels. Both choices belong in the reported method.

---

## Disclosures

The authors declare that there are no financial interests, commercial affiliations, or other potential conflicts of interest that could have influenced the objectivity of this research or the writing of this paper. This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.

## Code, Data, and Materials Availability

**Code.** The analysis code, the frozen design document with its amendment record, the figure-generation scripts and the verification scripts are released as *OCT segmentation and evaluation harness* at [REPOSITORY URL], version tag [VERSION TAG], commit [COMMIT HASH], archived at [ZENODO DOI], under the MIT license. The repository's README gives the commands that regenerate every table and every figure in this paper from the released result files, with no access to the imaging data required; `scripts/verify_paper.py` re-checks every figure in this manuscript against those files.

**Data.** The Duke diabetic macular edema cohort is publicly available from its original publication^7^ and from the originating laboratory's dataset page,^28^ which is where it must be obtained; the repository's conversion script reproduces the arrays used here from that download. Neither the source images nor the derived annotation masks are redistributed, because the terms under which the source data were released prohibit redistribution.

**Derived predictions.** The held-out predictions of the 90 architectural fits and of the 30 evaluation-design fits, with their targets and identifiers, are not included in the release: a prediction array is paired with the reference mask it was scored against, and releasing the pair would redistribute the annotations. They are retained in full and available from the corresponding author for verification, so that any statistic drawn from them can be recomputed without retraining. The aggregate per-fit result files, which contain no annotation content, are in the release and are what Tables 2 to 5 and Figs. 2 to 4 are computed from.

**Provenance of the evidence behind Table 5.** The original ten seed-42 evaluation fits did not retain prediction arrays; they recorded all three aggregations of both evaluation sets at scoring time, and those figures are what Tables 3 and 4 report. The later verification run reproduced those ten fits exactly, extended the experiment to seeds 43 and 44, and retained the predictions, targets and identifiers required for the two-level analysis of Sec. 2.6.1 and Table 5.

## Use of Human Participants

This work is a secondary analysis of a published, de-identified imaging dataset. No new human-participant data were collected, no participants were recruited or contacted, no intervention was performed, and no identifiable record was accessed.

The source cohort was assembled at the Duke Eye Center and released by the originating laboratory, which states that the images "have been fully de-identified" and are "intended for use in research and educational settings", with redistribution prohibited and citation required.^7,28^ This study used the released data under those terms and redistributes neither the images nor the derived masks. The original publication does not itself report an institutional review board determination, and none is asserted here on its behalf.

[TO BE COMPLETED BEFORE SUBMISSION, FROM THE INSTITUTIONAL DETERMINATION'S OWN WORDING, NOT PARAPHRASED: "The [full name of the body] reviewed this secondary analysis and determined [exact operative determination], reference [number], dated [date]. The requirement for informed consent for this secondary analysis was [waived / not applicable], as determined by that body." JMI requires the oversight body to be named and asks separately about informed consent, so both sentences are needed. The request is drafted in docs/paper/determination.md.]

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
11. A. A. Taha and A. Hanbury, "Metrics for evaluating 3D medical image segmentation: analysis, selection, and tool," *BMC Med. Imaging* **15**(1), 29 (2015) [doi: 10.1186/s12880-015-0068-x].
12. O. E. Gundersen and S. Kjensmo, "State of the art: reproducibility in artificial intelligence," in *Proc. AAAI Conf. Artif. Intell.* **32**(1) (2018) [doi: 10.1609/aaai.v32i1.11503].
13. A. Das, P. G. McGuire, and S. Rangasamy, "Diabetic macular edema: pathophysiology and novel therapeutic targets," *Ophthalmology* **122**(7), 1375–1394 (2015) [doi: 10.1016/j.ophtha.2015.03.024].
14. Z. L. Teo et al., "Global prevalence of diabetic retinopathy and projection of burden through 2045," *Ophthalmology* **128**(11), 1580–1591 (2021) [doi: 10.1016/j.ophtha.2021.04.027].
15. K. Tsuboi et al., "Automated macular fluid volume as a treatment indicator for diabetic macular edema," *J. Vitreoretin. Dis.* **7**(3), 226–231 (2023) [doi: 10.1177/24741264231164846].
16. J. M. Schmitt, S. H. Xiang, and K. M. Yung, "Speckle in optical coherence tomography," *J. Biomed. Opt.* **4**(1), 95–105 (1999) [doi: 10.1117/1.429925].
17. O. Ronneberger, P. Fischer, and T. Brox, "U-Net: convolutional networks for biomedical image segmentation," in *Medical Image Computing and Computer-Assisted Intervention – MICCAI 2015*, 234–241 (2015) [doi: 10.1007/978-3-319-24574-4_28].
18. K. He et al., "Deep residual learning for image recognition," in *2016 IEEE Conf. on Computer Vision and Pattern Recognition (CVPR)*, 770–778 (2016) [doi: 10.1109/CVPR.2016.90].
19. F. Isensee et al., "nnU-Net: a self-configuring method for deep learning-based biomedical image segmentation," *Nat. Methods* **18**(2), 203–211 (2021) [doi: 10.1038/s41592-020-01008-z].
20. H. Cao et al., "Swin-Unet: Unet-like pure transformer for medical image segmentation," in *Computer Vision – ECCV 2022 Workshops*, 205–218 (2023) [doi: 10.1007/978-3-031-25066-8_9].
21. A. Paszke et al., "PyTorch: an imperative style, high-performance deep learning library," in *Adv. Neural Inf. Process. Syst.* **32** (2019) [preprint doi: 10.48550/arXiv.1912.01703].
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

**Table 3** The same weights evaluated on held-out slices from their training patients and on an unseen patient, primary endpoint, at the prespecified seed 42. Bold marks the endpoint declared before any experiment ran. These intervals resample the ten fold-level values as whole units and inherit the dependence described in Sec. 2.6. Table 5 gives the mean optimism under a two-level scheme, where the interval contains zero.

| Statistic | Estimate | 95% CI |
| --- | --- | --- |
| Mean optimism | **+0.1098** | +0.0388 to +0.1883 |
| Median optimism | +0.1256 | +0.0427 to +0.1598 |
| Mean Dice, held-out slices from training patients | 0.7632 | — |
| Mean Dice, unseen patient | 0.6533 | 0.5807 to 0.7158 |

**Table 4** The same ten pairs of runs at the prespecified seed under three aggregations. No model was refitted. Bold marks the two differences the text turns on: the one produced by the declared endpoint, and the one that changes its sign. The intervals resample the ten fold-level differences as whole units and inherit the dependence described in Sec. 2.6, so they are descriptive: the two that contain zero are the robust readings, and the one that excludes it is not confirmatory — Table 5 shows that it does not exclude zero under a two-level scheme. Removing any single fold leaves all three signs unchanged (Sec. 3.3).

| Aggregation | Held-out slices | Unseen patient | Difference | 95% CI | Positive in |
| --- | --- | --- | --- | --- | --- |
| Pooled across annotated B-scans (declared endpoint) | 0.7632 | 0.6533 | **+0.1098** | +0.0388 to +0.1883 | 9 of 10 |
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

**Fig. 1** `figures/fig-nested-cv-journal.svg` — *Nested leave-one-patient-out, and the two evaluation sets drawn from one fold.* (a) The three roles a patient takes in one outer fold: eight patients supply the gradient steps, one drives early stopping and checkpoint selection, and one is scored once after the weights are fixed. (b) How that fold's 110 annotated slices divide between those roles: 71 are trained on, 11 belong to the inner validation patient, 17 are withheld from the eight training patients' slices before any gradient step and form the held-out-slice set, and the unseen patient's 11 form the unseen-patient set. The 17 is twenty percent of the 88 slices the eight training patients contribute, about two annotated B-scans from each of them. The two sets differ in patient count and slice count as well as in patient independence; Secs. 2.4 and 3.3 treat that confound. (c) The role of each of the ten patients, P01 to P10, in each of the ten outer folds; every patient is held out exactly once, and the inner validation patient is drawn afresh in each fold.

**Fig. 2** `figures/fig-paired-h1-journal.svg` — *Per-patient architectural differences with their paired intervals.* Upper panel: for each of the ten patients, the Dice difference between the two-dimensional ResNet-18 arm and the 2.5-dimensional ResNet-18 arm on that patient, drawn from the vertical zero line, positive to the right where the two-dimensional arm scores higher. Lower panel: the three paired contrasts, written as r18 for ResNet-18 and r50 for ResNet-50, each with its mean difference and 95% confidence interval. The ten patients split five to five on inter-slice context, and every interval contains zero. Positive values favor the tested 2D ResNet-18 configuration and negative values favor the tested seven-slice stacked-input ResNet-18 configuration; the figure does not generalize to other 2.5D architectures.

**Fig. 3** `figures/fig-leakage-journal.svg` — *The same selected checkpoints, evaluated on an unseen patient and on held-out slices from their training patients.* Each line joins one fold's intraretinal fluid Dice on the held-out patient to the same fold's Dice on slices held out from its own training patients; the one fold that falls rather than rises is drawn dashed. The two heavy horizontal marks are the means of the two columns. Only the scoring differs; no model was refitted. The vertical axis is pooled intraretinal fluid Dice over each evaluation set, not a per-patient quantity: the right-hand value pools 17 slices across this fold's eight training patients and is therefore not a patient-level clinical estimate, while the left-hand value pools the 11 annotated slices of one unseen patient. Drawn at the prespecified seed 42, whose mean contrast is +0.1098 Dice (fold-level 95% CI +0.0388 to +0.1883) and is positive in nine of ten folds; the two-level interval of Table 5 contains zero, and the two further seeds give +0.0581 and +0.0494, with a three-seed mean of +0.0724.

**Fig. 4** `figures/fig-aggregation-journal.svg` — *The same predictions, aggregated three ways.* Each row shows the move from the unseen-patient mean to the held-out-slice mean for one aggregation of the identical ten pairs of runs at the prespecified seed, with no model refitted; the arrowhead points to the held-out-slice mean and the figure beside each row is the contrast, with its 95% interval and the count of folds in which it is positive. The gap is +0.1098 under the pooled endpoint declared in advance, −0.0271 under an equal-weight slice mean, and +0.0590 under a mean of per-batch scores; the second points the other way. The intervals resample ten dependent folds and are descriptive rather than tests, so the two that contain zero are the robust readings and the one that excludes it is not confirmatory, and Table 5 shows that it ceases to exclude zero once those folds are resampled at two levels. Sec. 3.3 gives these gaps under deletion of each fold in turn.
