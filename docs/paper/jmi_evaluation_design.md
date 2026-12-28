# Patient Independence, Metric Aggregation, and Architecture Effects in Retinal OCT Fluid Segmentation

**Nour Mostapha Daher**^a^ and **Ali El Moussaoui**^a,\*^

^a^Lebanese University, Faculty of Economics and Business Administration, Place du Musée, Badaro, P.O. Box 6573/14, Beirut, Lebanon

^\*^Address all correspondence to Ali El Moussaoui, ali.elmoussaoui@ul.edu.lb

---

## Abstract

**Purpose.** Segmentation performance is usually reported as a property of a model, although it also depends on the splitting protocol and the aggregation rule. We compare the magnitudes of architecture-associated differences with differences observed under two evaluation-set constructions and three aggregation rules in one retinal OCT cohort.

**Approach.** Three configurations were fitted to the Duke diabetic macular edema cohort (10 patients, 110 annotated B-scans) under nested leave-one-patient-out cross-validation at three seeds, 90 fits: a 2D ResNet-18 baseline, a 2.5D ResNet-18 differing in input dimensionality and stem adaptation, and a 2D ResNet-50 in encoder depth. Separately, 20% of annotated slices from the training patients were withheld before optimization; each selected checkpoint was evaluated on those slices and on an unseen patient, and re-scored under three aggregations. This was prespecified at seed 42, repeated post hoc at seeds 43 and 44.

**Results.** The largest observed mean difference between architectures was 0.0265 Dice, and every architectural interval included zero. The evaluation-design contrast was positive at each seed — +0.1098, +0.0581 and +0.0494 Dice, a descriptive mean of +0.0724 — with each seed-specific two-level interval including zero. Under an equal-weight slice mean the same predictions reversed the sign, to −0.0271, whose interval contains zero.

**Conclusions.** Observed evaluation-design contrasts exceeded the observed architecture contrasts, but were seed-dependent, inconclusive under two-level resampling, and sensitive to aggregation. These findings support explicit reporting of patient independence and aggregation when interpreting retinal OCT segmentation results. This is a single-cohort measurement case study, not a general estimate of leakage magnitude.

**Keywords:** retinal optical coherence tomography; fluid segmentation; evaluation methodology; data leakage; aggregation; reproducibility.

---

## 1 Introduction

Reported accuracy in medical image segmentation is routinely treated as a property of a model. A paper proposes an architecture, scores it against a benchmark, and compares the resulting Dice coefficient^1^ with figures from other papers. That comparison carries two assumptions: that the number is a property of the network, and that it was produced in a way comparable to the numbers beside it. Retinal fluid segmentation on optical coherence tomography (OCT)^2,3^ follows that pattern. Cascaded and attention-based architectures have been proposed for the task,^4,5^ and a multi-vendor benchmark was organized to compare such methods on common data.^6^

Two choices make those assumptions fragile. The first is the splitting protocol. Adjacent B-scans sample retinal tissue at intervals of 118 to 128 micrometers in the cohort used here,^7^ and are correspondingly correlated. That correlation is not merely assumed; it is exploited deliberately. A fluid-segmentation method learns representations from the similarity of adjacent slices within a volume,^8^ and a separate line of work synthesizes intermediate slices from it.^9^ A split performed at the level of the slice may therefore place strongly correlated observations from the same volume on both sides of the training boundary. Kapoor and Narayanan surveyed machine-learning-based science and found leakage reported in seventeen fields, collectively affecting 294 papers. Their taxonomy names non-independence between training and test samples as one of its eight types, and describes the case in which training and test samples come from the same people or units as a common one.^10^ The second choice is aggregation. A Dice coefficient computed per slice and averaged is not the quantity obtained by accumulating the same predictions into one ratio per patient: the first gives a slice containing four fluid pixels the same weight as one containing four thousand, while the second weights by lesion area. Taha and Hanbury argued that metric selection should follow from the properties of the task and noted that incompatible definitions of the same metric circulate in the literature.^11^ Reporting of both choices is inconsistent. Across 400 papers from two major artificial-intelligence conference series, between 20% and 30% of the variables needed to reproduce an experiment were documented in each of the three groups into which the authors sorted them. Not one documented all of them.^12^

Within the literature reviewed for this study, we did not identify a retinal fluid-segmentation experiment that placed an architecture contrast and an evaluation-design contrast on the same cohort and endpoint. The leakage literature establishes that optimism exists and catalogs its forms; it does not supply a figure for a given task that can be placed next to an architectural difference measured on the same cohort under the same protocol. Without that comparison a reader cannot tell whether a reported gain of a few Dice points is a property of the proposed network or an artifact of how it was scored.

This paper supplies that comparison for one task: segmenting intraretinal fluid in diabetic macular edema. It is a single-cohort measurement case study. Ten patients from one scanner family, one lesion compartment and one public dataset cannot support a general estimate of how much patient non-independence inflates reported Dice in retinal OCT segmentation, and none is offered; what is offered is the two magnitudes measured side by side on one cohort under one frozen protocol, and the method by which any group could measure them on theirs. That fluid threatens central vision in diabetic retinopathy,^13^ a leading cause of preventable blindness among adults of working age,^14^ and its volume is already being tested as an indicator of which eyes need treatment.^15^ We fit three configurations that differ in one variable each, under a design frozen before any experiment ran. We then refit the baseline with a fifth of its training slices withheld before any gradient step, so that one set of weights can be scored under two evaluation designs and, afterwards, under three aggregations. The two comparisons cannot share checkpoints, because withholding slices from training requires its own fits. They share the cohort, pipeline, frozen protocol and endpoint, allowing descriptive comparison on the Dice scale without implying identical uncertainty structures, and both are reported as paired differences over the same ten patients. The shared cohort, pipeline, protocol and endpoint place the observed magnitudes on the same Dice scale, but the experiments differ in training-set composition and uncertainty and are not used for a direct inferential comparison.

We report three results. Architectural differences are inconclusive at this sample size. The evaluation-design contrast averaged +0.0724 Dice over three seeds, descriptively about six times the single-variable architectural contrast the study was built to test and about three times the largest difference between any two of its arms; at the prespecified seed it was +0.1098, the largest of the three, and no two-level interval around it excludes zero. And the same predictions, re-scored under an equal-weight slice mean, reverse the sign of that contrast.

The aggregation analysis limits the interpretation of the evaluation-design contrast, and that limit is stated before the figure rather than after it. The two evaluation sets differ in two respects at once: patient independence, which is the question, and the breadth over which per-slice scores are pooled, which followed from the fold. The descriptive change produced by switching aggregation exceeded the seed-42 evaluation contrast, demonstrating that the latter cannot be attributed to patient non-independence alone. The claim made here is therefore about evaluation independence and aggregation taken together, and not about leakage alone.

## 2 Methods

### 2.1 Data

The Duke diabetic macular edema cohort provides optical coherence tomography volumes from ten patients acquired on a Heidelberg Spectralis device, with fluid and layer annotations from two independent graders.^7^ Each volume holds 61 B-scans, of which 11 carry pixel-level annotation, giving 110 annotated B-scans and 41,902,080 labeled pixels in total. Grader 1 was declared the reference annotation in advance. Both the union and the intersection of the two graders were rejected: the union produces systematically larger masks and the intersection systematically smaller masks than either grader alone, and either would change the quantity the endpoint measures.

Two properties of this cohort shape the analysis, and both are reported in full. Inter-grader Dice is 0.4939, ranging from 0.3427 to 0.6390 across patients, so the reference annotation is itself uncertain; speckle is intrinsic to the modality and limits how sharply a fluid boundary can be defined.^16^ Lesion burden varies twenty-fold between patients, from 0.104% to 2.123% of annotated pixels, so heterogeneity between folds is a property of the cohort and not an artifact of the split.

All 610 B-scans of the cohort were converted and verified pixel-identical to the source arrays, including the 500 unannotated slices, because a network given a window of neighboring slices requires unannotated neighbors as input even when it is supervised only on the annotated center slice.

### 2.2 Configurations

All three configurations use a U-Net decoder with an ImageNet-pretrained residual encoder.^17,18^ They differ in one variable each (Table 1). Arm A is the baseline: a ResNet-18 encoder taking a single B-scan. Arm B differs from A in input dimensionality and in the stem adaptation that follows from it, taking a window of 2K+1 = 7 contiguous B-scans stacked as input channels and supervised on the annotated center slice alone. Windows were restricted to the source volume and clamped at volume boundaries. Arm C differs from A only in encoder depth, substituting a ResNet-50.

Everything else is held fixed: image size 256 × 256 px, batch size 4 with 2 gradient-accumulation steps for an effective batch of 8, Adam at a learning rate of 1 × 10⁻³ with no scheduler, ImageNet weights from a single source, and no augmentation of any kind. The first convolution is adapted to the input channel count as follows: the pretrained three-channel kernel is averaged across its channel dimension to a single-channel kernel, and that kernel is then tiled across the required number of input channels. No other pretrained weight is altered, no layer is frozen, and the whole encoder is fine-tuned. The tiled weights are not divided by the channel count, so the stem of the seven-channel arm begins training with a larger pre-activation scale than the one-channel arms on comparable input; the batch-normalization layer immediately after it absorbs that difference over training, but at initialization the two arms differ in initialization scale as well as in input dimensionality. Arm B therefore differs from Arm A in one configured variable and in one consequence of adapting the stem to it, and that consequence is not separable from the variable within this design. Section 3.1 measures that consequence in a separate paired experiment. ImageNet weights are ResNet18\_Weights.IMAGENET1K\_V1 and ResNet50\_Weights.IMAGENET1K\_V2 from torchvision. Augmentation was omitted to avoid introducing an additional uncontrolled factor into the comparison: any transform would have to be applied identically to all three arms to leave the contrast intact. That reasoning also ruled out two substitutions for the baseline: a self-configuring pipeline, which adapts many settings to a dataset at once,^19^ and a transformer-based segmentation architecture.^20^ Either would have differed from the baseline in more than the one variable under test.

### 2.3 Training and model selection

Fold construction is nested leave-one-patient-out with ten outer folds. Within each fold eight patients train, one patient is the inner validation set driving early stopping and checkpoint selection, and one patient is the held-out test set, read once after the weights are fixed. Patient-level disjointness across all three sets is asserted in code, and a violation raises rather than warns.

The nesting is not incidental. An earlier implementation ran early stopping, checkpoint selection and the reported score on the same held-out patient, so the reported figure was a maximum over epochs taken on the data meant to estimate generalization. That bias grows with the epoch budget, is larger for whichever arm has the noisier validation curve — that is, it is unequal between precisely the arms being compared — and is not detected by any patient-level disjointness check, because no patient crosses a boundary: the leak runs through the stopping rule and not through the data. It was found and corrected before the fits reported here; Sec. 2.7.1 records it with the other two protocol deviations.

The checkpoint is the epoch of highest inner-validation macro Dice, ties breaking to the earliest such epoch at a tolerance of 1 × 10⁻⁶. Early stopping uses the same signal, with patience 15 epochs, a minimum of 20 and a maximum of 100. Training loss was not used for early stopping or checkpoint selection. The loss is an equally weighted sum of a cross-entropy and a macro soft Dice term excluding background. The cross-entropy takes the raw logits and is weighted by measured pixel frequency: the inverse square root of frequency, normalized to mean 1.0 and clamped to the range 1/50 to 50. Those frequency weights are measured on each fold's training subset alone, from at most 200 sampled items. The Dice term is computed on softmax probabilities rather than on thresholded labels, with a smoothing constant of 1.0 added to both the numerator and the denominator of the ratio. A class absent from a sample's reference annotation whose summed predicted softmax probability over the slice is at most 0.5 contributes no term to that sample's mean, so a slice empty of fluid is not scored a spurious 1.0; a class absent from the annotation but predicted above that mass is retained, so a hallucinated compartment is still penalized; and a sample in which no class is present on either side contributes no Dice term at all. The rule is eligible on the 32 of 110 annotated B-scans (29%) that carry no annotated intraretinal fluid. The 0.5 was the implementation default rather than a parameter of the frozen design, no sensitivity analysis over it was run, and because triggering was not logged during training the frequency and architecture-specific impact of this rule cannot be quantified retrospectively. Supplementary Sec. S3 gives the properties of the rule, what the retained files can and cannot establish about it, and the formulations a replication should prefer.

The architectural experiment is 90 fits: three arms by three seeds (42, 43, 44) by ten folds, each in its own process.

### 2.4 The two evaluation designs

The comparison of interest scores one set of weights twice, and it is its own experiment. Slices cannot be withheld from training without training again. The baseline configuration was initially refitted across ten outer folds at the prespecified seed 42. Following review of the dependence structure, the same ten-fold experiment was repeated at seeds 43 and 44 as a post-hoc robustness analysis, giving 30 evaluation-design fits in total. Every patient is held out exactly once. These fits are not among the 90 of Sec. 2.3: they train on 71 annotated slices where those train on 88, and they draw their own inner validation patient in each fold.

Four analyses must be distinguished, and the paper keeps them distinct throughout. (i) The prespecified seed-42 analysis, whose endpoint and interval were frozen before any experiment ran and are reported in Table 3. (ii) The post-hoc extension to seeds 43 and 44, specified after the seed-42 result was visible. (iii) The original seed-42 run, which recorded the three aggregate statistics at scoring time and retained no prediction arrays. (iv) The verification run, which reproduced those ten fits exactly, extended them to the two further seeds, and retained the per-slice predictions, targets and identifiers that Sec. 3.4 resamples. Results from (i) are prespecified; results from (ii) and from the two-level analysis of (iv) are post hoc and labeled as such wherever they appear.

For each of the ten outer folds, 20% of the training patients' annotated slices were removed from the training index before any gradient step and held as the **held-out slices from training patients** — a patient-non-independent held-out-slice set; the remaining annotated slices of those eight patients trained the model. The held-out patient's eleven annotated slices form the **unseen-patient set**. Each fold therefore partitions all 110 annotated slices as 71 training, 11 inner validation, 17 held-out-slice evaluation and 11 unseen-patient evaluation (Fig. 1). The 17 is twenty percent of the 88 slices the eight training patients contribute, about two annotated B-scans from each of them. The two evaluation sets therefore differ in patient count and in slice count as well as in patient independence, a confound treated below and measured in Sec. 3.3. Those two names are used throughout in place of “slice-level” and “patient-level” evaluation, which would imply a cleaner contrast than the one conducted.

Three properties of this design bound the interpretation. No slice in the held-out-slice set received a gradient step, so the comparison measures evaluation on slices from training patients and not reuse of training slices. No input window crosses the training–evaluation boundary within a volume. And lesion burden was not matched between the two evaluation sets; it could not be, because each is determined by the fold.

The evaluation sets also differ in pooling breadth, which limits attribution of the observed contrast, so it belongs here and not in the discussion: the held-out-slice set pools 17 slices drawn from eight patients, the unseen-patient set 11 slices from one. Because the declared endpoint is a pooled ratio, breadth is itself capable of moving the score, and this design cannot separate the two effects. Sec. 3.3 measures the pooling component directly, and the contrast reported in Sec. 3.2 should be read with that measurement beside it rather than as a measurement of non-independence.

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

What is resampled differs between the two experiments, and the second case carries a limitation that we state rather than leave to be inferred. For the architectural comparison (Table 2) the unit is the patient: a patient's scores under the arms being compared are held together, the paired difference is formed first, and the ten differences are then resampled with replacement. For the evaluation-design comparison (Table 3) the unit is the outer fold: each fold contributes one difference between its two scorings, and those ten fold-level differences are resampled with replacement as if they were independent. That is the prespecified analysis; Sec. 2.6.1 defines the two-level post-hoc resampling sensitivity analysis reported beside it. That analysis partially represents within-evaluation-set variation. It does not remove the dependence caused by overlapping development cohorts, and so does not yield fully population-valid inference for the cross-validation experiment.

They are not independent. The outer folds reuse substantially overlapping development cohorts: each fit uses eight patients for gradient training and one separate patient for inner validation. Consequently, predictions from different folds are statistically dependent even though their held-out test patients differ. The held-out slices that form the held-out-slice set are drawn from those same overlapping development patients. The ten differences are therefore not ten independent experimental units, and an interval computed over them understates the true uncertainty by an amount this design cannot quantify. The interval in Table 3 should be read as a descriptive cross-validation interval that summarizes the spread across folds, not as an inferential interval over a population of studies; in particular, its excluding zero is not confirmatory evidence. A hierarchical analysis addresses part of this, and we report one. For the architectural comparison, where the per-slice predictions were retained, resampling patients and then slices within each drawn patient widens the three intervals by 6% to 10% and changes no verdict (Table 2): the between-patient level dominates and the slice level adds little. It fixes that level only. The overlap between folds remains, because the stored predictions came from models which had already shared their training data, so the hierarchical intervals are wider and still not confirmatory. The same analysis for Table 3 required those fits to be run again, because the original run retained no per-slice output; we did so, and extended the experiment to seeds 43 and 44 in the same run, for 30 fits in total. Sec. 2.6.1 defines the procedure and Sec. 3.4 reports the result. It does not agree with the architectural case, which is why the figure above was not substituted for it.

#### 2.6.1 The two-level post-hoc resampling sensitivity analysis

A fold's contrast is pooled Dice on its held-out-slice set minus pooled Dice
on its unseen-patient set, both computed on one set of weights; pooled Dice
over any set of slices is 2 x sum(inter) / (sum(pred) + sum(gold)), accumulated
across slices before dividing. One replicate draws ten folds with replacement
from the ten, then resamples within each drawn fold's two evaluation sets. The
two sets are resampled at different depths, which follows from their structure
rather than from a choice: the unseen-patient set's 11 slices all belong to one
patient, so only slices are drawn, while the held-out-slice set's 17 slices
come from eight patients, so its patients are drawn with replacement and then
each drawn patient's own slices are drawn from its own. The two sides are
resampled independently, there being no correspondence to preserve. Dice
numerators and denominators are rebuilt from the resampled arrays rather than
averaged from precomputed per-slice values, so the replicate statistic is the
declared endpoint. The replicate statistic is the mean contrast of the ten
drawn folds, and the interval is the 2.5th and 97.5th percentiles of 10,000
such means. Supplementary Sec. S4 gives the procedure step by step, including
the treatment of draws in which pooled Dice is undefined and the two
verification gates on the implementation.

The three seeds are not combined. Each is analyzed separately, with its own
10,000 replicates and its own interval, under one fixed bootstrap seed
(20261013, the seed the prespecified analysis used). The three-seed mean of
+0.0724 is the mean of three point estimates and carries no interval of its
own; Table 5 reports the three intervals and not an interval around their
mean.

This analysis partially represents within-evaluation-set variation. It does not
remove the dependence caused by the overlapping development cohorts described
in Sec. 2.6, so it is reported as a sensitivity analysis and not as a
population-valid interval for the cross-validation experiment.

### 2.7 Reproducibility controls

Hypotheses, endpoints and their aggregation, splitting scheme, loss, selection rule, image and batch sizes, seeds, statistical plan, and an explicit list of circumstances that would require a result to be discarded — all of it was fixed before any experiment ran, and every subsequent change is recorded with the evidence that prompted it.

Determinism was verified rather than assumed: an identical fit repeats bit-for-bit, checked at three scales up to a 34-epoch fit returning identical test Dice to sixteen decimal places.

#### 2.7.1 Protocol deviations and implementation verification

Three implementation defects were found during the study, all before the fits
reported here. A checkpoint-selection leak drove early stopping and selection
from the held-out patient that also produced the reported score, and was
corrected by the nested design of Sec. 2.3, with patient-level disjointness
across all three sets asserted in code. Incomplete random-number control left
weight initialization and batch order unseeded, so two fits of an identical
configuration differed by up to 0.117 Dice; every source is now seeded, and
the bit-for-bit repetition above verifies it. A batch-dependent endpoint
reported a mean of per-batch scores in place of the declared pooled ratio, and
was corrected to the declared endpoint, with the batch mean retained as the
third aggregation of Sec. 2.5 so that its effect is reported rather than
removed. All affected fits were discarded and refitted: the last of these
required all 90 architectural fits to be run again. A fourth change was an
extension rather than a defect: following review of the dependence structure
of the evaluation-design experiment, its ten fits were repeated with per-slice
output retained and extended to two further seeds (Secs. 2.4, 2.6.1 and 3.4).
Supplementary Sec. S5 gives the chronology, the diagnostic output that
established each defect, the correcting commits and the discarded runs.

Every figure is generated from the recorded per-fit result files rather than drawn by hand — Figs. 1 to 3 by `scripts/fig_journal.py` and Fig. 4 by `scripts/fig_aggregation.py` in the released repository — so no figure can disagree with the table beside it, and the released results regenerate them.

### 2.8 Software and tools

The pipeline is Python 3.13.3 with PyTorch 2.13.0 built for the central processing unit (CPU),^21^ NumPy 2.5.1^22^ and SciPy 1.18.1,^23^ pinned in a lock file and recorded in every result row. All fits ran on a single eight-core, sixteen-thread CPU host with 6.3 gigabytes of usable memory and no graphics processing unit (GPU) available to it; one fit per process.

**Generative AI use.** Claude (Anthropic), accessed between September and November 2026, was used to assist with manuscript drafting, language editing, and generation of analysis and figure-production scripts under author direction. The authors inspected and executed all code, verified every numerical result and every reference against the archived research record and the original sources, and made all methodological and interpretive decisions; those decisions were fixed in a design document before any experiment ran (Sec. 2.7) and every subsequent change to them is logged. No AI tool generated, selected, altered or filtered research data or outcomes, and none set a hypothesis, an endpoint, an aggregation rule, a threshold or a model-selection criterion. The authors accept full responsibility for the manuscript. Supplementary Sec. S2 records which scripts were so produced.

## 3 Results

### 3.1 The architectural comparison is inconclusive

Table 2 gives the three paired comparisons and Fig. 2 the per-patient differences behind them. No interval excludes zero under any of the three resampling schemes. The deepest encoder is nominally ahead of the baseline by +0.0140 Dice (95% CI −0.0146 to +0.0468); inter-slice context is nominally behind it by 0.0125 (95% CI for the baseline-minus-2.5D difference, −0.0326 to +0.0661), and splits five to five across the ten patients. The third row, +0.0265 (95% CI −0.0123 to +0.0740), is the largest figure in the table and the only one that is not a single-variable contrast: Arms B and C differ from each other in input dimensionality and in encoder depth at once. We report it because it bounds how large an architectural difference these three configurations produced at all, and because the evaluation effects below are set against it. The per-patient spread dwarfs all three: pooled Dice runs from 0.3336 to 0.7531 across patients in the baseline arm.

With ten patients the intervals are wide relative to the observed mean differences, which limits the ability to resolve a difference of this size; the result is reported as inconclusive rather than as equivalence. Its role here is to supply the scale against which the next two results are read.

The stem adaptation that Arm B's channel count forces (Sec. 2.2) was measured rather than left as a declared confound. Ten further fits were run at Arm B, seed 42, over the same ten outer folds, identical in every respect except that the tiled first-convolution kernel was divided by the input channel count — which removes the initialization-scale difference and leaves input dimensionality as the only change from Arm A. Mean pooled Dice was 0.5692 with the divided stem against 0.6044 with the tiled stem as reported, a paired mean difference of −0.0352 Dice (95% CI −0.0842 to +0.0168; 91.5% of resamples below zero), the divided stem ahead in 2 of the 10 folds. The interval contains zero, so ten paired folds at one seed do not resolve the effect of the stem adaptation. Two things are nonetheless true of the point estimate: it is larger in magnitude than any of the three architectural contrasts in Table 2, though measured at one seed where those are averaged over three, and its sign is negative under every single-fold deletion (−0.0536 to −0.0195). Dividing the stem did not recover accuracy, and the confound is now sized rather than only declared. It is not thereby removed from Table 2: the reported Arm A-minus-Arm B contrast was run with the tiled stem and stands as such.

One fold warrants separate mention. Fold 3 is the only fit among all 90 in the protocol sweep whose pooled Dice was exactly zero, and it is a tiled-stem fit of this arm and seed; the divided stem reached 0.1302 on the same held-out patient. That fold is the largest single contributor in favour of the divided stem, and deleting it moves the paired difference to −0.0536 with an interval that excludes zero (−0.0949 to −0.0151). The ten-fold result is the result: that deletion was not prespecified, and one fold is too thin a basis for a claim about stability. The observation is recorded because two configurations whose mean Dice cannot be separated are still not interchangeable if one of them collapsed completely on a patient and the other did not.

### 3.2 The same weights score higher on held-out slices from training patients than on an unseen patient

Across the three tested seeds, scoring the identical selected checkpoints on the two evaluation sets gives a contrast ranging from +0.0494 to +0.1098 Dice and averaging +0.0724 (Table 5). At the prespecified seed 42 it is +0.1098, which is the largest of the three; its fold-level interval is +0.0388 to +0.1883, its median +0.1256, and the contrast is positive in nine of that seed's ten folds (Table 3, Fig. 3). That interval excludes zero, but for the reason given in Sec. 2.6 it is a descriptive interval over ten dependent folds, so the exclusion is not confirmatory and the result rests on the fold counts and on the size of the point estimates rather than on the interval. Sec. 3.4 bears that caution out: the two-level procedure of Sec. 2.6.1 puts the seed-42 interval at −0.0035 to +0.1820, and every two-level interval at every seed contains zero.

The seed-specific and three-seed descriptive estimates exceeded the architecture point estimates, although they arose from separate experiments with different uncertainty structures. The three-seed mean of +0.0724 is descriptively 5.8 times the +0.0125 that separates the two architectures the study was built to compare and 2.7 times the +0.0265 that is the largest difference between any two of its arms; at the prespecified seed the same two ratios are 8.8 and 4.1. Every one of those ratios is descriptive. Numerator and denominator come from different fitting experiments — thirty evaluation-design fits against ninety architectural ones — and carry different uncertainty, so each compares two reported numbers rather than measuring a ratio of effects, and no inferential comparison between the two effects was performed. A reader given only the final Dice could not distinguish an architecture that is better from one that was scored differently.

What these figures may be attributed to is narrower than the figures themselves, and the next section bounds it. The two evaluation sets differ in aggregation breadth as well as in patient independence, so each contrast is the size of both changes together and not of either alone.

### 3.3 The same predictions, aggregated differently, reverse the sign

The design varies two things between its two evaluation sets, and only one of them is intended. The held-out-slice set holds slices from patients the model fitted, which is the question. It also pools 17 slices from eight patients where the unseen-patient set pools 11 from one — a difference that followed from the design and was never chosen.

The endpoint is a pooled ratio, so each slice enters weighted by its lesion area. Drawing from eight patients gives the ratio access to whichever of them carries the heaviest burden, and in a set of eight there is almost always one; a single patient affords no such draw. Under pooled Dice the multi-patient evaluation set receives lesion-area weighting across a broader and more heterogeneous set of slices. This can change the contrast relative to equal slice weighting, but the present design cannot identify how much of that change is attributable to pooling breadth, to lesion burden, or to patient non-independence.

Re-scoring the same ten pairs of runs under the aggregations each already recorded puts a size on it (Table 4, Fig. 4). Under an equal-weight slice mean the gap is −0.0271 (95% CI −0.0884 to +0.0247), positive in three of ten rather than nine. Under the batch mean it is +0.0590 (−0.0094 to +0.1291), positive in seven. Both of those intervals contain zero; the declared endpoint's does not. All three resample the ten fold-level differences, which Sec. 2.6 notes are not independent. The equal-slice and batch-mean intervals already include zero under that descriptive fold-level bootstrap. Because fold dependence is expected to understate uncertainty, neither provides evidence of a nonzero contrast. A more appropriate resampling procedure would nevertheless be required for formal inference, and such a procedure can shift an interval as well as widen it: the two-level analysis of Sec. 3.4 moves the declared endpoint's interval to the left as well as widening it. The declared endpoint's exclusion of zero is therefore not confirmatory, and no claim here rests on it.

Because those intervals rest on an assumption that does not hold, we additionally performed a leave-one-fold-out influence analysis. It does not correct the dependence between folds; it shows how strongly each reported contrast depends on any single outer fold. No single deletion changes the sign of any of the three differences: across the ten deletions the pooled difference ranges from +0.0792 to +0.1331, the equal-weight difference from −0.0441 to −0.0019, and the batch mean from +0.0369 to +0.0794. The equal-weight difference is therefore consistently negative but small, and concentrated: removing Subject_07 alone takes it from −0.0271 to −0.0019, so one patient carries 93% of its magnitude. The change of sign is a stable feature of these ten folds; its size is not.

Comparing the two: under pooling the held-out-slice side is +0.2666 higher than under equal slice weighting, and the unseen-patient side +0.1297 higher. The difference between the pooled and equal-slice-weight contrasts is +0.1369, which is larger than the +0.1098 reported as optimism. This is a descriptive sensitivity analysis: it shows that the reported evaluation contrast depends heavily on the aggregation rule, but it does not isolate a causal effect of aggregation, because patient composition, patient count, slice count and lesion burden differ between the two evaluation sets as well. The descriptive difference between the pooled and equal-slice-weight contrasts exceeded the prespecified seed-42 evaluation contrast. Because patient composition, patient count, slice count, lesion burden and pooling breadth differed simultaneously, this comparison does not estimate an isolated aggregation effect. The +0.1098 therefore cannot be attributed to patient non-independence alone, and under equal slice weighting the contrast changes sign, to a difference not distinguishable from zero. What this experiment measures is the joint effect of evaluation independence and aggregation, and the observed point estimates of that joint effect were larger than the observed architecture point estimates.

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
halves between seeds and the declared seed produced the largest of the three.
The three seed-specific point estimates were +0.1098, +0.0581 and +0.0494
Dice; their range is +0.0494 to +0.1098, their median +0.0581, and their
descriptive mean +0.0724. Each seed-specific two-level interval included zero:
-0.0035 to +0.1820 at seed 42, -0.0457 to +0.1546 at seed 43 and -0.0570 to
+0.1424 at seed 44 (Table 5). With three seeds we do not construct an ordinary
confidence interval for the mean of the three, and the mean is reported as a
descriptive summary of them rather than as an independently estimated
population effect. At seed 44, deleting one patient reduced the estimated
contrast by 74%, indicating substantial influence from that patient: the
leave-one-patient-out mean falls from +0.0494 to +0.0129 when Subject_09 is
removed, a reduction of (0.0494 - 0.0129) / 0.0494 = 73.9%.

Two consequences follow for how this paper's figures should be read. The
+0.1098 of Sec. 3.2 is the upper end of what three seeds give rather than a
central estimate, which is why Sec. 3.2 leads with the three-seed mean and why
the ratios it reports against the architectural contrasts are given for both
and labeled descriptive. And the architectural widening of 6% to 10% must not be
read as a general correction: here the same procedure widens by 24%, so a
factor measured on one experiment does not transfer to another, which is the
objection this paper already makes to its own ratio.

What no resampling of these files can reach is the overlap between folds. The
outer folds reuse substantially overlapping development cohorts -- eight
gradient-training patients and one inner-validation patient per fit -- so
predictions from different folds are statistically dependent even though their
held-out test patients differ; removing that dependence needs the fits
repeated under a resampling scheme on a larger cohort. The intervals in Table 5 are better than the pre-specified one and
still not confirmatory.

## 4 Discussion

### 4.1 Interpretation of the evaluation-design contrasts

The supported conclusion is that reported performance depends materially on evaluation-set construction and aggregation. On this task the observed evaluation-design point estimates were larger than the observed architecture point estimates, and one defensible change of aggregation inverted the direction of that movement. It follows that a segmentation result reported without its splitting protocol and its aggregation rule is incompletely specified — not merely incompletely documented, since two readers applying different defensible conventions to the same predictions would disagree about the direction of the effect. This interpretation is based on the ordering of the observed point estimates and their sensitivity to aggregation, rather than on a statistically significant contrast between architecture and evaluation effects: Sec. 3.4 shows the leakage magnitude to be sensitive to the seed and to individual patients, and no interval around it that resamples patients and slices excludes zero.

We do not claim a clean measurement of leakage, and the +0.1098 of Sec. 3.2 should not be read as one. Sec. 3.3 shows why it cannot be: the same predictions summarized by pooling rather than by equal slice weighting differ by +0.1369, which exceeds it, and equal slice weighting changes the sign of the contrast, to a −0.0271 whose interval contains zero. Separating the two would require a third evaluation set pooled over eight unseen patients, which a ten-patient cohort cannot supply. Reporting that sensitivity alongside the figure itself is what the data support. The conclusion that survives is the one stated above: a reported Dice depends materially on how the evaluation set was constituted and on how per-slice scores were combined, and in this cohort the point estimates of those two decisions were larger than those of the architectures under comparison.

### 4.2 Relation to prior work

The leakage literature supplies the taxonomy and the evidence that the problem is widespread.^10^ The metrics literature establishes that aggregation is a choice rather than a default.^11^ What this study adds is the two magnitudes measured on one cohort under one frozen protocol, which is what permits the comparison a reader actually needs: not whether leakage inflates a score, but whether it inflates it more than the thing being studied.

The architectural question itself has an established literature. Networks given a window of neighboring slices — variously 2.5D or pseudo-3D — are adopted on the argument that two-dimensional methods suffer slice-to-slice inconsistency while three-dimensional methods are computationally expensive.^24^ That argument is quantified on the accuracy axis and seldom on the cost axis. The same window-based idea is pursued outside segmentation, where a pseudo-three-dimensional network fuses information from neighboring B-scans for optical coherence tomography angiography reconstruction, on the argument that confining a model to single slices leaves neighborhood information unused.^25^ The closer of the two validated its cross-slice module partly on the same public Duke cohort used here.^24^ It segmented retinal layer boundaries and reported boundary distance, where this study segments intraretinal fluid and reports Dice, so the two sets of figures are not directly comparable. Our inconclusive result at K = 3 on ten patients is not evidence against those designs; it is a statement about what ten patients can resolve.

Deep learning on retinal OCT is established clinically as well as methodologically. A large labeled corpus with published classification baselines exists,^26^ as does a system that turns a tissue map into a referral urgency.^27^ This paper adds nothing to that line of work; it asks a narrower question about how any of it is scored.

### 4.3 Limitations

**Ten patients.** This is the binding constraint. The architectural intervals are wide, no equivalence claim is available, and none is made.

**No external replication, and no clinician evaluation.** The study draws on one public dataset from one scanner family, with sparse annotation on 11 of each patient's 61 B-scans, one lesion compartment, one reference annotator and no independent external cohort. A multi-vendor cohort such as RETOUCH would be the natural confirmatory dataset and could not be obtained under terms this study could satisfy. The paper is therefore a measurement case study on one cohort: the magnitudes it reports are properties of this cohort, this pipeline and this protocol, and whether evaluation-set construction and aggregation move a reported Dice similarly on a second dataset is exactly the question a replication should ask. No clinician read the segmentations, so no claim about clinical utility is made.

**One cohort, one task, one compartment.** The cohort is from a single device family, and the segmentation target is intraretinal fluid alone. Whether the magnitudes transfer to other tasks is untested; what transfers is the method of measuring them.

**Sparse annotation.** Eleven of sixty-one B-scans per patient carry masks, so the window-based arm is supervised on a center slice whose neighbors are unlabeled, and no dense volumetric evaluation is possible.

**One reference annotator.** Scores are computed against Grader 1 alone. That the mean of every arm exceeds 0.4939, the agreement measured between the two graders, is permitted by the design and expected: a network fitted to one annotator's conventions can match them more closely than an independent annotator does. The arms therefore reproduce one annotator, and no claim of human-level segmentation follows.

**The two experiments are not interchangeable.** The architectural contrasts come from 90 fits that train on 88 annotated slices, and the evaluation-design contrasts from 30 fits that train on 71 and draw their own inner validation patient in each fold. The two therefore differ in training-set size and in the population of selected checkpoints as well as in the question they answer. What they share is the cohort, the pipeline, the frozen protocol, the endpoint and the resampling unit, which is what makes their magnitudes placeable on one scale; it is not what would license a test of the difference between them, and none is performed.

**The 2.5D arm is the simplest of its family.** Arm B stacks seven contiguous B-scans as input channels. Stronger designs exist — cross-slice feature fusion among them^24^ — and would very likely score differently. They were excluded because each differs from the baseline in more than the one variable under test, which is the constraint the whole design is built on. The inconclusive result at K = 3 is therefore a statement about this configuration on ten patients and not about window-based methods in general, and the figures and their captions say so.

**The stem adaptation is sized, not removed.** Arm B's seven-channel stem is initialized by tiling without division, so Arm B differs from Arm A in input dimensionality and in initial activation scale together (Sec. 2.2). Section 3.1 measures that second difference in a separate paired experiment rather than leaving it declared, and finds it inconclusive at ten paired folds and one seed with a point estimate larger in magnitude than any architectural contrast in Table 2. The reported contrasts were run with the tiled stem and are not corrected by that measurement; what the measurement establishes is the size of what the contrast confounds, not a value for the contrast with the confound removed.

**The two evaluation decisions are not separable here.** The held-out-slice and unseen-patient sets differ in patient independence, in patient count, in slice count, in lesion burden and in pooling breadth, and this cohort cannot supply the third evaluation set that would separate them. The paper therefore reports their joint effect together with the decomposition of Sec. 3.3, and makes no quantitative claim about either in isolation.

### 4.4 Recommendations

1. Split by patient; if a slice-level split is used, quantify the resulting change in performance estimates on the study task rather than citing a general figure.
2. State the aggregation. Pooled and per-slice means are different quantities, and in this study they differed by 0.2285 on a single fold.
3. Report at least three seeds and publish the spread. A single seed cannot distinguish the effect from the noise when the seed moves a patient's score several times as far as the architecture does.
4. Retain held-out predictions, targets and identifiers whenever data-governance constraints permit. Their storage cost was negligible in this study, whereas omitting them required complete reruns to correct an endpoint and to perform a requested robustness analysis. Exact volumes and run times are in Supplementary Sec. S1.

## 5 Conclusion

Three configurations, each differing from the baseline in one variable, produced architectural differences no larger than 0.0265 Dice, every interval containing zero; the largest single-variable difference was +0.0140. The same selected weights, scored on held-out slices from their training patients rather than on an unseen patient, scored higher at every seed tried — by +0.0724 Dice averaged over three seeds, by +0.1098 at the prespecified seed, which was the largest of the three, and with every two-level interval containing zero; and those identical predictions, aggregated with equal weight per slice, changed the sign of that difference, to −0.0271 (95% CI −0.0884 to +0.0247). The observed evaluation-design point estimates were larger than the observed architecture point estimates, and under one defensible aggregation rule the contrast changes sign and ceases to be distinguishable from zero. No direct inferential comparison between the two effects was performed, and none is claimed. The +0.1098 is neither a measurement of leakage nor an established rate of inflation: the difference between the two aggregations of the same predictions exceeds it, and its own interval does not survive resampling at two levels. Both choices belong in the reported method. These are measurements on one cohort of ten patients from a single scanner family, reported as a case study rather than as a general estimate of leakage in retinal OCT segmentation; the contribution is the pair of magnitudes placed on one scale and the protocol by which they were obtained.

---

## Disclosures

The authors declare that there are no financial interests, commercial affiliations, or other potential conflicts of interest that could have influenced the objectivity of this research or the writing of this paper. This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.

## Code, Data, and Materials Availability

**Code.** The analysis code, the frozen design document with its amendment record, the figure-generation scripts and the verification scripts are released as *OCT segmentation and evaluation harness* at https://github.com/NourDah/retinal-oct-fluid-segmentation, version tag v1.0.0, commit c2270f3, archived at doi: 10.5281/zenodo.25727113, under the MIT license. The repository's README gives the commands that regenerate every table and every figure in this paper from the released result files, with no access to the imaging data required; `scripts/verify_paper.py` re-checks every figure in this manuscript against those files.

**Data.** The Duke diabetic macular edema cohort is publicly available from its original publication^7^ and from the originating laboratory's dataset page,^28^ which is where it must be obtained; the repository's conversion script reproduces the arrays used here from that download. Neither the source images nor the derived annotation masks are redistributed, because the terms under which the source data were released prohibit redistribution.

**Derived predictions.** The held-out predictions of the 90 architectural fits, of the 30 evaluation-design fits and of the 10 stem-initialisation fits of Sec. 3.1, with their targets and identifiers, are not included in the release: a prediction array is paired with the reference mask it was scored against, and releasing the pair would redistribute the annotations. They are retained in full and available from the corresponding author for verification, so that any statistic drawn from them can be recomputed without retraining. The aggregate per-fit result files, which contain no annotation content, are in the release and are what Tables 2 to 5 and Figs. 2 to 4 are computed from.

**Provenance of the evidence behind Table 5.** The original ten seed-42 evaluation fits did not retain prediction arrays; they recorded all three aggregations of both evaluation sets at scoring time, and those figures are what Tables 3 and 4 report. The later verification run reproduced those ten fits exactly, extended the experiment to seeds 43 and 44, and retained the predictions, targets and identifiers required for the two-level analysis of Sec. 2.6.1 and Table 5.

## Use of Human Participants

This work is a secondary analysis of a published, de-identified imaging dataset. No new human-participant data were collected, no participants were recruited or contacted, no intervention was performed, and no identifiable record was accessed.

The source cohort was assembled at the Duke Eye Center and released by the originating laboratory, which states that the images "have been fully de-identified" and are "intended for use in research and educational settings", with redistribution prohibited and citation required.^7,28^ This study used the released data under those terms and redistributes neither the images nor the derived masks. The original publication does not itself report an institutional review board determination, and none is asserted here on its behalf.

Dr. Ali El Moussaoui, Associate Professor in the MIS Department of the Lebanese University, reviewed this secondary analysis and determined that it "does not constitute research involving human participants for the purposes of institutional review" and that "institutional review board approval is accordingly not required for this study", reference ULR-P126, dated 8 December 2026. The requirement for informed consent for this secondary analysis was not applicable, the determination recording that because the study involves no human participants the requirement of participant consent does not arise; the determination makes no finding as to the consent arrangements under which the source dataset was originally acquired, that acquisition having taken place outside the University. This determination was issued by a named individual holding a Lebanese University position and not by a committee, and that individual is the second author of this manuscript and is therefore not independent of the study; the Lebanese University has no research ethics committee or institutional review board with jurisdiction over this work, and no faculty determination was issued. It is not an institutional review board approval and is not represented as one.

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
21. A. Paszke et al., "PyTorch: an imperative style, high-performance deep learning library," in *Adv. Neural Inf. Process. Syst.* **32** (2019), https://papers.nips.cc/paper_files/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html (accessed 6 December 2026).
22. C. R. Harris et al., "Array programming with NumPy," *Nature* **585**(7825), 357–362 (2020) [doi: 10.1038/s41586-020-2649-2].
23. P. Virtanen et al., "SciPy 1.0: fundamental algorithms for scientific computing in Python," *Nat. Methods* **17**(3), 261–272 (2020) [doi: 10.1038/s41592-019-0686-2].
24. H. Kim et al., "Retinal layer segmentation in OCT images with a 2.5D cross-slice feature fusion module for glaucoma assessment," *Biomed. Opt. Express* **17**(7), 3576–3591 (2026) [doi: 10.1364/BOE.599609].
25. Z. Jiang et al., "Rethinking the neighborhood information for deep learning-based optical coherence tomography angiography," *Med. Phys.* **49**(6), 3705–3716 (2022) [doi: 10.1002/mp.15618].
26. D. S. Kermany et al., "Identifying medical diagnoses and treatable diseases by image-based deep learning," *Cell* **172**(5), 1122–1131.e9 (2018) [doi: 10.1016/j.cell.2018.02.010].
27. J. De Fauw et al., "Clinically applicable deep learning for diagnosis and referral in retinal disease," *Nat. Med.* **24**(9), 1342–1350 (2018) [doi: 10.1038/s41591-018-0107-6].
28. Vision and Image Processing Laboratory, Duke University, "Chiu_BOE_2015 dataset," https://people.duke.edu/~sf59/Chiu_BOE_2014_dataset.htm (accessed 6 December 2026).


## Biographies

Nour Mostapha Daher is a candidate for the Master 2 in management information systems at the Faculty of Economics and Business Administration, Lebanese University, expected in 2026. The master's thesis develops the segmentation pipeline and the evaluation harness reported in this paper. Current research interests are medical image analysis, intraretinal fluid segmentation in optical coherence tomography, and how splitting and aggregation choices affect reported accuracy.

Ali El Moussaoui received his PhD in computer science from the University of Perpignan, France, in 2011. He is an associate professor at Lebanese University, where he teaches computer science, management information systems, data analysis, machine learning, and artificial intelligence. His research interests include machine learning, data science, reproducible computational research, processor architecture, and decision support systems. He also has professional experience in healthcare information systems and technology consultancy.


---

## Tables

**Table 1** The three configurations. Each differs from the baseline in one intended variable. Arm B's change of input dimensionality necessarily changes the first convolution's channel count with it, and the adaptation of the pretrained stem to that channel count is reported in Sec. 2.2 and measured in Sec. 3.1.

| Arm | Input | Encoder | Differs from A in |
| --- | --- | --- | --- |
| A | one B-scan | ResNet-18 | — (baseline) |
| B | 7 contiguous B-scans (K = 3) | ResNet-18 | input dimensionality and resulting stem adaptation |
| C | one B-scan | ResNet-50 | encoder depth |

**Table 2** Paired architectural comparisons, pooled per-patient Dice, ten patients, three seeds. Percentile bootstrap, 10,000 resamples, with the BCa interval beside it and a hierarchical interval that resamples patients and then slices within each drawn patient. The hierarchical column addresses the within-patient level only; the overlap between folds described in Sec. 2.6 remains in all three.

| Comparison | Mean difference | 95% percentile CI | 95% BCa CI | 95% hierarchical CI | SD |
| --- | --- | --- | --- | --- | --- |
| C − A (encoder depth) | +0.0140 | −0.0146 to +0.0468 | −0.0129 to +0.0491 | −0.0184 to +0.0464 | 0.0508 |
| A − B (inter-slice context) | +0.0125 | −0.0326 to +0.0661 | −0.0260 to +0.0812 | −0.0361 to +0.0720 | 0.0844 |
| C − B | +0.0265 | −0.0123 to +0.0740 | −0.0074 to +0.0857 | −0.0155 to +0.0770 | 0.0743 |

**Table 3** Seed 42 only. The same weights evaluated on held-out slices from their training patients and on an unseen patient, primary endpoint, at the prespecified seed 42. This table reports one seed and is not a three-seed result; Table 5 gives all three. Bold marks the endpoint declared before any experiment ran. These intervals resample the ten fold-level values as whole units and inherit the dependence described in Sec. 2.6. Table 5 gives the mean optimism under a two-level scheme, where the interval contains zero.

| Statistic (seed 42) | Estimate | 95% CI |
| --- | --- | --- |
| Mean optimism | **+0.1098** | +0.0388 to +0.1883 |
| Median optimism | +0.1256 | +0.0427 to +0.1598 |
| Mean Dice, held-out slices from training patients | 0.7632 | — |
| Mean Dice, unseen patient | 0.6533 | 0.5807 to 0.7158 |

**Table 4** Seed 42 only. The same ten pairs of runs at the prespecified seed 42 under three aggregations. This table reports one seed and is not a three-seed result. No model was refitted. Bold marks the two differences the text turns on: the one produced by the declared endpoint, and the one that changes its sign. The intervals resample the ten fold-level differences as whole units and inherit the dependence described in Sec. 2.6, so they are descriptive: the two that contain zero are the robust readings, and the one that excludes it is not confirmatory — Table 5 shows that it does not exclude zero under a two-level scheme. Removing any single fold leaves all three signs unchanged (Sec. 3.3).

| Aggregation (seed 42) | Held-out slices | Unseen patient | Difference | 95% CI | Positive in |
| --- | --- | --- | --- | --- | --- |
| Pooled across annotated B-scans (declared endpoint) | 0.7632 | 0.6533 | **+0.1098** | +0.0388 to +0.1883 | 9 of 10 |
| Equal weight per slice | 0.4966 | 0.5236 | **−0.0271** | −0.0884 to +0.0247 | 3 of 10 |
| Batch mean | 0.6198 | 0.5607 | +0.0590 | −0.0094 to +0.1291 | 7 of 10 |

**Table 5** The optimism gap under a bootstrap that resamples patients and
then slices within them, at each of the three fitting seeds. Specified after
the results were visible, in response to a reviewer's objection, and reported
beside Table 3 rather than in place of it. *Bootstrap replicates with contrast < 0* is the share of the
10,000 resamples falling below zero; an interval excludes zero exactly when
that share is under 2.5%, so the column distinguishes 2.9% from 24.4% where
"contains zero" would not. Seed 42 is the one the experiment declared; the
other two were fitted for this analysis, so only seed 42 has a pre-specified
interval to be compared with. The two-level scheme addresses the
within-patient level only; the overlap between folds described in Sec. 2.6
remains in all three rows.

| Seed | Mean gap | Pre-specified 95% CI | Two-level 95% CI | Bootstrap replicates with contrast < 0 | Positive in |
| --- | --- | --- | --- | --- | --- |
| 42 (declared) | **+0.1098** | +0.0388 to +0.1883 | −0.0035 to +0.1820 | 2.9% | 9 of 10 |
| 43 | +0.0581 | — | −0.0457 to +0.1546 | 14.6% | 7 of 10 |
| 44 | +0.0494 | — | −0.0570 to +0.1424 | 24.4% | 6 of 10 |

## Figures

**Fig. 1** `figures/fig-nested-cv-journal.svg` — *Nested leave-one-patient-out, and the two evaluation sets drawn from one fold.* (a) The three roles a patient takes in one outer fold: eight patients supply the gradient steps, one drives early stopping and checkpoint selection, and one is scored once after the weights are fixed. (b) How that fold's 110 annotated slices divide between those roles: 71 are trained on, 11 belong to the inner validation patient, 17 are withheld from the eight training patients' slices and form the held-out-slice set, and the unseen patient's 11 form the unseen-patient set. (c) The role of each of the ten patients, P01 to P10, in each of the ten outer folds. Sec. 2.4 gives the design and the confounds between the two evaluation sets.

**Fig. 2** `figures/fig-paired-h1-journal.svg` — *Per-patient architectural differences with their paired intervals.* Drawn from all 90 architectural fits: three arms by three fitting seeds (42, 43, 44) by ten outer folds. Upper panel: for each of the ten patients, the Dice difference between the two-dimensional ResNet-18 arm and the 2.5-dimensional ResNet-18 arm on that patient, drawn from the vertical zero line, positive to the right where the two-dimensional arm scores higher. Each patient point is that patient's score averaged over the three seeds in each arm, the difference being taken after averaging; the intervals in the lower panel resample patients, not seeds. Lower panel: the three paired contrasts, written as r18 for ResNet-18 and r50 for ResNet-50, each with its mean difference and 95% confidence interval. The ten patients split five to five on inter-slice context, and every interval contains zero. Positive values favor the tested 2D ResNet-18 configuration and negative values favor the tested seven-slice stacked-input ResNet-18 configuration; the figure does not generalize to other 2.5D architectures.

**Fig. 3** `figures/fig-leakage-journal.svg` — *The prespecified seed-42 analysis: the same selected checkpoints, evaluated on an unseen patient and on held-out slices from their training patients, with a three-seed summary.* Each line joins one fold's intraretinal fluid Dice on the held-out patient to the same fold's Dice on slices held out from its own training patients; the one fold that falls rather than rises is drawn dashed. The two heavy horizontal marks are the means of the two columns. Only the scoring differs; no model was refitted. The vertical axis is pooled intraretinal fluid Dice over each evaluation set, not a per-patient quantity: the right-hand value pools 17 slices across this fold's eight training patients and is therefore not a patient-level clinical estimate, while the left-hand value pools the 11 annotated slices of one unseen patient. Drawn at the prespecified seed 42, whose mean contrast is +0.1098 Dice (fold-level 95% CI +0.0388 to +0.1883) and is positive in nine of ten folds; the two-level interval of Table 5 contains zero, and the two further seeds give +0.0581 and +0.0494, with a three-seed mean of +0.0724.

**Fig. 4** `figures/fig-aggregation-journal.svg` — *The same predictions, aggregated three ways: prespecified seed 42 only.* Each row shows the move from the unseen-patient mean to the held-out-slice mean for one aggregation of the identical ten pairs of runs at the prespecified seed, with no model refitted; the arrowhead points to the held-out-slice mean and the figure beside each row is the contrast, with its 95% interval and the count of folds in which it is positive. The gap is +0.1098 under the pooled endpoint declared in advance, −0.0271 under an equal-weight slice mean, and +0.0590 under a mean of per-batch scores; the second points the other way. The intervals resample ten dependent folds and are descriptive rather than tests, so the two that contain zero are the robust readings and the one that excludes it is not confirmatory, and Table 5 shows that it ceases to exclude zero once those folds are resampled at two levels. Sec. 3.3 gives these gaps under deletion of each fold in turn.
